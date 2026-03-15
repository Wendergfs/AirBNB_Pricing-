"""
train_tunisia_model.py — Train XGBoost on the Tunisia dataset locally.

Usage:
    python train_tunisia_model.py
    python train_tunisia_model.py --data path/to/other_csv.csv

Outputs saved to backend/app/ml/tunisia/:
    tunisia_xgb_model.joblib
    tunisia_meta.joblib
"""
import argparse
import logging
import sys
import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from sklearn.model_selection import train_test_split, KFold, cross_val_score
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
log = logging.getLogger(__name__)

ARTIFACTS_DIR = Path(__file__).parent / "backend" / "app" / "ml" / "tunisia"
DEFAULT_DATA  = ARTIFACTS_DIR / "tunisia_listings.csv"
RANDOM_STATE  = 42

AMENITIES = [
    "Air Conditioning", "Balcony", "Heating", "Kitchen",
    "Parking", "Pool", "Sea View", "Security", "Washer", "Wifi",
]


def load_data(path: Path) -> pd.DataFrame:
    log.info("Loading dataset from %s", path)
    df = pd.read_csv(path)
    log.info("Loaded %d rows × %d cols", len(df), df.shape[1])
    log.info("Cities: %s", sorted(df["city"].unique()))
    log.info("Property types: %s", sorted(df["property_type"].unique()))
    log.info("Seasons: %s", sorted(df["season"].unique()))
    log.info("Price range: %.2f – %.2f TND (avg: %.2f)",
             df["price"].min(), df["price"].max(), df["price"].mean())
    return df


def engineer_features(df: pd.DataFrame):
    data = df.copy()
    data["log_price"] = np.log1p(data["price"])

    # Encodings
    city_enc   = {c: i for i, c in enumerate(sorted(data["city"].unique()))}
    prop_enc   = {p: i for i, p in enumerate(sorted(data["property_type"].unique()))}
    season_enc = {"High": 2, "Medium": 1, "Low": 0}

    data["city_enc"]   = data["city"].map(city_enc)
    data["prop_enc"]   = data["property_type"].map(prop_enc)
    data["season_enc"] = data["season"].map(season_enc)

    # Binary amenity features
    for am in AMENITIES:
        col = f"am_{am.lower().replace(' ', '_')}"
        data[col] = data["amenities"].str.contains(am, na=False).astype(int)

    # City target encoding (smoothed)
    global_mean = data["log_price"].mean()
    city_means  = data.groupby("city")["log_price"].mean().to_dict()
    data["city_mean_log_price"] = data["city"].map(city_means)

    # Interaction: season × property type
    data["season_prop"] = data["season_enc"] * data["prop_enc"]

    feature_cols = [
        "city_enc", "prop_enc", "season_enc",
        "rooms", "rating", "reviews", "occupancy_rate",
        "city_mean_log_price", "season_prop",
    ] + [f"am_{am.lower().replace(' ', '_')}" for am in AMENITIES]

    return data, feature_cols, {
        "city_enc": city_enc,
        "prop_enc": prop_enc,
        "season_enc": season_enc,
        "city_means": city_means,
        "amenities": AMENITIES,
    }


def evaluate(y_true_log, y_pred_log, y_true_raw, label=""):
    y_pred_raw = np.expm1(y_pred_log)
    r2      = r2_score(y_true_log, y_pred_log)
    mae_log = mean_absolute_error(y_true_log, y_pred_log)
    mae_tnd = mean_absolute_error(y_true_raw, y_pred_raw)
    mape    = np.mean(np.abs((y_true_raw - y_pred_raw) / y_true_raw)) * 100
    log.info("  [%s]  R²=%.4f  MAE_log=%.4f  MAE_TND=%.2f  MAPE=%.2f%%",
             label, r2, mae_log, mae_tnd, mape)
    return {"r2": r2, "mae_log": mae_log, "mae_tnd": mae_tnd, "mape": mape}


def run_tests(metrics, y_pred_tnd, y_test_log, y_pred_log):
    PASS, FAIL = "✅ PASS", "❌ FAIL"
    results = []

    def test(name, cond, detail=""):
        results.append(cond)
        log.info("  %s  %s  %s", PASS if cond else FAIL, name, detail)

    log.info("─" * 55)
    log.info("  TUNISIA MODEL QUALITY TESTS")
    log.info("─" * 55)

    test("R² ≥ 0.65",         metrics["r2"]     >= 0.65,  f"(R²={metrics['r2']:.4f})")
    test("MAPE ≤ 30%",        metrics["mape"]   <= 30.0,  f"(MAPE={metrics['mape']:.2f}%)")
    test("MAE TND ≤ 50",      metrics["mae_tnd"] <= 50.0, f"(MAE={metrics['mae_tnd']:.2f} TND)")
    test("No negative preds", (y_pred_tnd >= 0).all())
    test("No NaN preds",      not np.isnan(y_pred_tnd).any())
    test(">95% preds in 50–650 TND",
         ((y_pred_tnd >= 50) & (y_pred_tnd <= 650)).mean() > 0.95,
         f"(outside={((y_pred_tnd<50)|(y_pred_tnd>650)).mean()*100:.1f}%)")

    residuals = y_test_log - y_pred_log
    test("|Residual mean| < 0.10", abs(residuals.mean()) < 0.10, f"({residuals.mean():.4f})")
    test("Residual std < 0.60",    residuals.std() < 0.60,        f"({residuals.std():.4f})")

    passed = sum(results)
    log.info("─" * 55)
    log.info("  %d/%d tests passed", passed, len(results))
    return passed == len(results)


def train(data_path: Path = DEFAULT_DATA):
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    df = load_data(data_path)
    data, feature_cols, encodings = engineer_features(df)
    log.info("Features (%d): %s", len(feature_cols), feature_cols)

    X       = data[feature_cols].fillna(0).values
    y       = data["log_price"].values
    y_raw   = data["price"].values

    X_tr, X_te, y_tr, y_te, y_raw_tr, y_raw_te = train_test_split(
        X, y, y_raw, test_size=0.15, random_state=RANDOM_STATE
    )
    log.info("Train: %d  |  Test: %d", len(X_tr), len(X_te))

    # Train
    log.info("Training XGBoost…")
    model = XGBRegressor(
        n_estimators=600, learning_rate=0.05, max_depth=7,
        subsample=0.8, colsample_bytree=0.8,
        min_child_weight=5, reg_alpha=0.1, reg_lambda=1.0,
        tree_method="hist", random_state=RANDOM_STATE,
        early_stopping_rounds=50, eval_metric="rmse", verbosity=0,
    )
    model.fit(X_tr, y_tr, eval_set=[(X_te, y_te)], verbose=100)
    log.info("Best iteration: %d", model.best_iteration)

    # Evaluate
    y_pred_log = model.predict(X_te)
    y_pred_tnd = np.expm1(y_pred_log)
    metrics    = evaluate(y_te, y_pred_log, y_raw_te, "XGBoost")

    # Cross-validation
    log.info("5-fold cross-validation (sample 8k)…")
    idx = np.random.default_rng(RANDOM_STATE).choice(len(X), min(8000, len(X)), replace=False)
    cv_model = XGBRegressor(
        n_estimators=300, learning_rate=0.05, max_depth=7,
        subsample=0.8, colsample_bytree=0.8,
        tree_method="hist", random_state=RANDOM_STATE, verbosity=0,
    )
    cv_scores = cross_val_score(
        cv_model, X[idx], y[idx],
        cv=KFold(5, shuffle=True, random_state=RANDOM_STATE),
        scoring="r2", n_jobs=-1,
    )
    log.info("CV R²: %s  mean=%.4f ± %.4f",
             cv_scores.round(3), cv_scores.mean(), cv_scores.std())

    # Tests
    all_passed = run_tests(metrics, y_pred_tnd, y_te, y_pred_log)

    # Retrain on full data
    log.info("Retraining on full dataset (%d rows)…", len(X))
    final = XGBRegressor(
        n_estimators=model.best_iteration + 50,
        learning_rate=0.05, max_depth=7,
        subsample=0.8, colsample_bytree=0.8,
        min_child_weight=5, reg_alpha=0.1, reg_lambda=1.0,
        tree_method="hist", random_state=RANDOM_STATE, verbosity=0,
    )
    final.fit(X, y)

    # Save
    meta = {
        "feature_names": feature_cols,
        **encodings,
    }
    joblib.dump(final, ARTIFACTS_DIR / "tunisia_xgb_model.joblib")
    joblib.dump(meta,  ARTIFACTS_DIR / "tunisia_meta.joblib")
    log.info("✅ Saved: tunisia_xgb_model.joblib  |  tunisia_meta.joblib")

    # Smoke test
    loaded = joblib.load(ARTIFACTS_DIR / "tunisia_xgb_model.joblib")
    sample = np.expm1(loaded.predict(X[:3]))
    assert (sample > 0).all(), "Smoke test failed!"
    log.info("Smoke test preds (TND): %s", sample.round(2))

    # Feature importance
    importance = pd.Series(
        final.feature_importances_, index=feature_cols
    ).sort_values(ascending=False)
    log.info("Top 5 features:\n%s", importance.head(5).to_string())

    return all_passed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train Tunisia Airbnb pricing model")
    parser.add_argument("--data", type=str, default=str(DEFAULT_DATA),
                        help="Path to Tunisia listings CSV")
    args = parser.parse_args()

    success = train(Path(args.data))
    sys.exit(0 if success else 1)
