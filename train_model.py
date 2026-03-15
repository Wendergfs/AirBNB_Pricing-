"""
train_model.py — Local training script (mirrors Notebook 03).

Usage:
    python train_model.py --data path/to/clean_listings.parquet
    python train_model.py --demo   # generate synthetic data and train

Outputs (saved to backend/app/ml/artifacts/):
    xgb_model.joblib
    label_encoders.joblib
    scaler.joblib
    feature_names.joblib
"""

import argparse
import logging
import sys
import os
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split, cross_val_score, KFold
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
log = logging.getLogger(__name__)

ARTIFACTS_DIR = Path(__file__).parent / "backend" / "app" / "ml" / "artifacts"
RANDOM_STATE  = 42

CITY_BASE_PRICES = {
    "New York": 185.0, "London": 160.0, "Paris": 140.0,
    "Amsterdam": 130.0, "Barcelona": 105.0, "Berlin": 95.0,
    "Tokyo": 110.0, "Sydney": 145.0, "Toronto": 120.0, "Los Angeles": 170.0,
}
ROOM_TYPES = ["Entire home/apt", "Private room", "Shared room", "Hotel room"]
ROOM_MULT  = {"Entire home/apt": 1.0, "Private room": 0.45,
               "Shared room": 0.25, "Hotel room": 0.70}
NEIGHBOURHOODS = {
    "New York": ["Manhattan","Brooklyn","Queens","Bronx","Staten Island"],
    "London": ["Westminster","Camden","Hackney","Shoreditch","Canary Wharf"],
    "Paris": ["Marais","Montmartre","Saint-Germain","Bastille","Pigalle"],
    "Amsterdam": ["Centrum","Jordaan","De Pijp","Oud-West","Oost"],
    "Barcelona": ["Eixample","Gothic Quarter","Gracia","Barceloneta","Sarria"],
    "Berlin": ["Mitte","Kreuzberg","Prenzlauer Berg","Friedrichshain","Charlottenburg"],
    "Tokyo": ["Shinjuku","Shibuya","Asakusa","Roppongi","Ginza"],
    "Sydney": ["CBD","Bondi","Surry Hills","Newtown","Manly"],
    "Toronto": ["Downtown","Kensington","Distillery","Yorkville","Annex"],
    "Los Angeles": ["Hollywood","Venice","Santa Monica","Silver Lake","Downtown"],
}
CITY_CENTRES = {
    "New York": (40.71, -74.01), "London": (51.51, -0.13),
    "Paris": (48.86, 2.35),     "Amsterdam": (52.37, 4.90),
    "Barcelona": (41.38, 2.17), "Berlin": (52.52, 13.40),
    "Tokyo": (35.68, 139.69),   "Sydney": (-33.87, 151.21),
    "Toronto": (43.65, -79.38), "Los Angeles": (34.05, -118.24),
}


# ── Synthetic data generator ──────────────────────────────────────────────────

def generate_demo_data(n: int = 30_000, seed: int = 42) -> pd.DataFrame:
    """Generate realistic synthetic Airbnb listings for demo training."""
    rng = np.random.default_rng(seed)
    cities      = rng.choice(list(CITY_BASE_PRICES.keys()), n)
    room_types  = rng.choice(ROOM_TYPES, n, p=[0.60, 0.30, 0.07, 0.03])
    bedrooms    = rng.choice([0, 1, 2, 3, 4, 5], n, p=[0.08, 0.35, 0.30, 0.15, 0.08, 0.04])
    bathrooms   = np.clip(bedrooms * rng.uniform(0.5, 1.2, n), 0.5, 6)
    accommodates = np.clip(bedrooms * 2 + rng.integers(0, 3, n), 1, 16)
    reviews     = rng.uniform(3.0, 5.0, n).round(1)
    n_reviews   = rng.integers(0, 300, n)
    avail       = rng.integers(30, 365, n)

    # Generate neighbourhoods per city
    neighbourhoods = np.array([
        rng.choice(NEIGHBOURHOODS[c]) for c in cities
    ])

    # Lat/lon with city-centre noise
    lats = np.array([CITY_CENTRES[c][0] + rng.uniform(-0.08, 0.08) for c in cities])
    lons = np.array([CITY_CENTRES[c][1] + rng.uniform(-0.08, 0.08) for c in cities])

    # Price construction (structured noise)
    base_prices = np.array([CITY_BASE_PRICES[c] for c in cities])
    room_mults  = np.array([ROOM_MULT[r] for r in room_types])
    bed_factor  = 1.0 + np.maximum(bedrooms - 1, 0) * 0.22
    rev_factor  = 1.0 + ((reviews - 3.0) / 2.0) * 0.15
    nb_factor   = 1.0 + rng.uniform(-0.15, 0.25, n)   # neighbourhood premium
    noise       = rng.uniform(0.85, 1.15, n)

    prices = (base_prices * room_mults * bed_factor * rev_factor * nb_factor * noise)
    prices = np.clip(prices, 10, 2000).round(2)

    return pd.DataFrame({
        "city": cities, "neighbourhood": neighbourhoods,
        "room_type": room_types, "bedrooms": bedrooms.astype(float),
        "bathrooms": bathrooms.round(1), "accommodates": accommodates,
        "review_score": reviews, "number_of_reviews": n_reviews,
        "availability_365": avail,
        "latitude": lats, "longitude": lons,
        "price_usd": prices,
    })


# ── Feature engineering ───────────────────────────────────────────────────────

FEATURE_COLS = [
    "city_enc", "room_type_enc", "neighbourhood_enc",
    "bedrooms", "bathrooms", "accommodates",
    "review_score", "number_of_reviews", "availability_365",
    "bed_bath_ratio", "guests_per_bed", "review_density",
    "city_mean_price", "city_median_price", "city_std_price",
    "nb_mean_price", "dist_centre",
    "latitude", "longitude",
]


def engineer_features(df: pd.DataFrame, encoders: dict | None = None, fit: bool = True):
    df = df.copy()
    df["log_price"] = np.log1p(df["price_usd"])

    # Ratios
    df["bed_bath_ratio"] = df["bedrooms"] / df["bathrooms"].replace(0, 0.5)
    df["guests_per_bed"] = df["accommodates"] / df["bedrooms"].replace(0, 0.5)
    df["review_density"] = df["number_of_reviews"] / df["availability_365"].replace(0, 1)

    # Distance from centre
    def dist(row):
        if row["city"] not in CITY_CENTRES:
            return 0.0
        clat, clon = CITY_CENTRES[row["city"]]
        return np.sqrt((row["latitude"] - clat) ** 2 + (row["longitude"] - clon) ** 2)
    df["dist_centre"] = df.apply(dist, axis=1)

    # City-level target stats
    global_mean = df["log_price"].mean()
    city_stats  = df.groupby("city")["log_price"].agg(
        city_mean_price="mean", city_median_price="median", city_std_price="std"
    ).reset_index()
    df = df.merge(city_stats, on="city", how="left")

    # Neighbourhood smoothed target encoding
    k = 10
    nb_stats = df.groupby("neighbourhood").agg(
        nb_count=("log_price", "count"), nb_sum=("log_price", "sum")
    ).reset_index()
    nb_stats["nb_mean_price"] = (
        (nb_stats["nb_sum"] + k * global_mean) / (nb_stats["nb_count"] + k)
    )
    df = df.merge(nb_stats[["neighbourhood", "nb_mean_price"]], on="neighbourhood", how="left")
    df["nb_mean_price"] = df["nb_mean_price"].fillna(global_mean)

    # Label encoding
    if encoders is None:
        encoders = {}
    for col in ["city", "room_type", "neighbourhood"]:
        df[col] = df[col].astype(str).fillna("Unknown")
        if fit:
            le = LabelEncoder()
            df[f"{col}_enc"] = le.fit_transform(df[col])
            encoders[col] = le
        else:
            le = encoders[col]
            df[f"{col}_enc"] = df[col].apply(
                lambda x: le.transform([x])[0] if x in le.classes_ else -1
            )

    return df, encoders


# ── Evaluation ────────────────────────────────────────────────────────────────

def evaluate(y_true_log, y_pred_log, y_true_usd, label=""):
    y_pred_usd = np.expm1(y_pred_log)
    mae_log    = mean_absolute_error(y_true_log, y_pred_log)
    rmse_log   = np.sqrt(mean_squared_error(y_true_log, y_pred_log))
    r2         = r2_score(y_true_log, y_pred_log)
    mae_usd    = mean_absolute_error(y_true_usd, y_pred_usd)
    mape       = np.mean(np.abs((y_true_usd - y_pred_usd) / y_true_usd)) * 100
    log.info(f"  [{label}] R²={r2:.4f}  MAE_log={mae_log:.4f}  "
             f"RMSE_log={rmse_log:.4f}  MAE_USD=${mae_usd:.2f}  MAPE={mape:.2f}%")
    return {"r2": r2, "mae_log": mae_log, "rmse_log": rmse_log,
            "mae_usd": mae_usd, "mape": mape}


# ── Built-in test suite ───────────────────────────────────────────────────────

def run_tests(metrics, model, scaler, X_test, y_test_log, y_test_usd):
    PASS, FAIL = "✅ PASS", "❌ FAIL"
    results = []

    def test(name, cond, detail=""):
        status = PASS if cond else FAIL
        results.append(cond)
        log.info(f"  {status}  {name}  {detail}")

    log.info("─" * 55)
    log.info("  MODEL QUALITY TESTS")
    log.info("─" * 55)

    test("R² ≥ 0.65",     metrics["r2"]     >= 0.65, f"(R²={metrics['r2']:.4f})")
    test("MAPE ≤ 35%",    metrics["mape"]   <= 35.0, f"(MAPE={metrics['mape']:.2f}%)")
    test("MAE USD ≤ $90", metrics["mae_usd"] <= 90.0, f"(MAE=${metrics['mae_usd']:.2f})")

    y_pred_usd = np.expm1(model.predict(X_test))
    test("No negative predictions", (y_pred_usd >= 0).all(),
         f"(min={y_pred_usd.min():.2f})")
    test("No NaN predictions",      not np.isnan(y_pred_usd).any())
    test(">95% predictions in $5–$3000",
         ((y_pred_usd >= 5) & (y_pred_usd <= 3000)).mean() > 0.95,
         f"(outside: {((y_pred_usd < 5)|(y_pred_usd > 3000)).mean()*100:.1f}%)")

    residuals = y_test_log - model.predict(X_test)
    test("|Residual mean| < 0.1", abs(residuals.mean()) < 0.1,
         f"(mean={residuals.mean():.4f})")
    test("Residual std < 0.6",    residuals.std() < 0.6,
         f"(std={residuals.std():.4f})")

    passed = sum(results)
    log.info(f"─" * 55)
    log.info(f"  {passed}/{len(results)} tests passed")
    return passed == len(results)


# ── Main training pipeline ────────────────────────────────────────────────────

def train(data_path: str | None = None, demo: bool = False):
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load data
    if demo or data_path is None:
        log.info("Generating synthetic demo dataset (30k rows)…")
        df_raw = generate_demo_data(30_000)
    else:
        log.info(f"Loading data from {data_path}…")
        df_raw = pd.read_parquet(data_path) if data_path.endswith(".parquet") \
                 else pd.read_csv(data_path)

    log.info(f"Dataset: {len(df_raw):,} rows × {df_raw.shape[1]} cols")

    # 2. Feature engineering
    log.info("Engineering features…")
    df, encoders = engineer_features(df_raw, fit=True)

    X = df[FEATURE_COLS].fillna(0).values
    y = df["log_price"].values
    y_usd = df["price_usd"].values

    # 3. Split
    X_tr, X_te, y_tr, y_te, y_usd_tr, y_usd_te = train_test_split(
        X, y, y_usd, test_size=0.15, random_state=RANDOM_STATE
    )

    # 4. Scale
    scaler = StandardScaler()
    X_tr_s = scaler.fit_transform(X_tr)
    X_te_s = scaler.transform(X_te)

    # 5. Train XGBoost
    log.info("Training XGBoost…")
    model = XGBRegressor(
        n_estimators=600,
        learning_rate=0.05,
        max_depth=7,
        subsample=0.8,
        colsample_bytree=0.8,
        min_child_weight=5,
        reg_alpha=0.1,
        reg_lambda=1.0,
        tree_method="hist",
        random_state=RANDOM_STATE,
        early_stopping_rounds=40,
        eval_metric="rmse",
        verbosity=0,
    )
    model.fit(
        X_tr_s, y_tr,
        eval_set=[(X_te_s, y_te)],
        verbose=100,
    )

    # 6. Evaluate
    log.info("Evaluating on held-out test set…")
    y_pred_log = model.predict(X_te_s)
    metrics    = evaluate(y_te, y_pred_log, y_usd_te, label="XGBoost")

    # 7. Cross-validation
    log.info("Running 5-fold cross-validation (sample 15k)…")
    n_cv = min(15_000, len(X))
    idx  = np.random.default_rng(RANDOM_STATE).choice(len(X), n_cv, replace=False)
    X_cv_s = scaler.transform(X[idx])
    cv_model = XGBRegressor(
        n_estimators=400, learning_rate=0.05, max_depth=7,
        subsample=0.8, colsample_bytree=0.8,
        tree_method="hist", random_state=RANDOM_STATE, verbosity=0,
    )
    cv_scores = cross_val_score(
        cv_model, X_cv_s, y[idx],
        cv=KFold(5, shuffle=True, random_state=RANDOM_STATE),
        scoring="r2", n_jobs=-1,
    )
    log.info(f"  CV R²: {cv_scores.round(4)}  mean={cv_scores.mean():.4f} ± {cv_scores.std():.4f}")

    # 8. Test suite
    all_passed = run_tests(metrics, model, scaler, X_te_s, y_te, y_usd_te)

    # 9. Retrain on full data & save
    log.info("Retraining on full dataset…")
    X_all_s = scaler.transform(X)
    final_model = XGBRegressor(
        n_estimators=model.best_iteration + 50,
        learning_rate=0.05, max_depth=7,
        subsample=0.8, colsample_bytree=0.8,
        min_child_weight=5, reg_alpha=0.1, reg_lambda=1.0,
        tree_method="hist", random_state=RANDOM_STATE, verbosity=0,
    )
    final_model.fit(X_all_s, y)

    joblib.dump(final_model,  ARTIFACTS_DIR / "xgb_model.joblib")
    joblib.dump(encoders,     ARTIFACTS_DIR / "label_encoders.joblib")
    joblib.dump(scaler,       ARTIFACTS_DIR / "scaler.joblib")
    joblib.dump(FEATURE_COLS, ARTIFACTS_DIR / "feature_names.joblib")

    log.info(f"✅ Artifacts saved to {ARTIFACTS_DIR}/")
    log.info(f"   xgb_model.joblib | label_encoders.joblib | scaler.joblib | feature_names.joblib")

    # 10. Quick smoke test on loaded model
    loaded = joblib.load(ARTIFACTS_DIR / "xgb_model.joblib")
    sample = loaded.predict(X_all_s[:5])
    assert len(sample) == 5 and (np.expm1(sample) > 0).all(), "Loaded model smoke test failed!"
    log.info(f"   Smoke test predictions (USD): {np.expm1(sample).round(2)}")
    log.info(f"   Best iteration: {model.best_iteration}  |  Final estimators: {final_model.n_estimators}")

    return all_passed


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train Airbnb Smart Pricing model")
    parser.add_argument("--data",  type=str, default=None,
                        help="Path to clean_listings.parquet (from Notebook 01)")
    parser.add_argument("--demo",  action="store_true",
                        help="Use synthetic data (no real dataset needed)")
    args = parser.parse_args()

    success = train(data_path=args.data, demo=args.demo or args.data is None)
    sys.exit(0 if success else 1)
