# Kaggle Notebooks — Airbnb Smart Pricing AI

## Setup on Kaggle

1. Create a new Kaggle notebook (GPU not required — CPU is enough).
2. Upload the Inside Airbnb CSV files as a dataset named `inside-airbnb`:
   - `new_york_listings.csv`, `london_listings.csv`, `paris_listings.csv`
   - `amsterdam_listings.csv`, `barcelona_listings.csv`, `berlin_listings.csv`
   - `tokyo_listings.csv`, `sydney_listings.csv`, `toronto_listings.csv`
   - `los_angeles_listings.csv`
3. Download CSVs from [Inside Airbnb](http://insideairbnb.com/get-the-data/).

## Notebook order

Run notebooks in sequence — each uses output from the previous:

| Step | Notebook | Input | Output |
|------|----------|-------|--------|
| 1 | `01_EDA.ipynb` | CSV files | `clean_listings.parquet` |
| 2 | `02_Feature_Engineering.ipynb` | `clean_listings.parquet` | `features.parquet`, `scaler.joblib`, `label_encoders.joblib`, `feature_names.joblib` |
| 3 | `03_Model_Training.ipynb` | `features.parquet` + joblib files | `xgb_model.joblib` |

## Deploying the trained model

After notebook 3 completes, download these four files from Kaggle output:

```
xgb_model.joblib
label_encoders.joblib
scaler.joblib
feature_names.joblib
```

Place them in:
```
backend/app/ml/artifacts/
```

Restart the FastAPI server — it will automatically load the real XGBoost model
instead of the rule-based fallback. No code changes needed.

## Expected model quality (on real Inside Airbnb data)

| Metric | Target |
|--------|--------|
| R² | ≥ 0.70 |
| MAPE | ≤ 30% |
| MAE (USD) | ≤ $80 |
| CV R² (5-fold) | ≥ 0.65 |
