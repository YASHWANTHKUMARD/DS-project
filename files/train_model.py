"""
Walmart Weekly Sales Predictor - ML Training Script
=====================================================
Trains and evaluates multiple regression models, selects the best one,
and saves it to disk for use by the prediction API.
"""

import os
import json
import joblib
import warnings
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.inspection import permutation_importance

warnings.filterwarnings("ignore")

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_PATH = os.path.join(BASE_DIR, "walmart_sales.csv")

MODEL_DIR = os.path.join(BASE_DIR, "model")

os.makedirs(MODEL_DIR, exist_ok=True)


# ─── 1. Load & Inspect Data ──────────────────────────────────────────────────
def load_data(path: str) -> pd.DataFrame:
    """Load the Walmart sales CSV and perform initial inspection."""
    df = pd.read_csv(path)
    print(f"✅ Loaded {len(df):,} rows, {df.shape[1]} columns")
    print(f"   Columns: {list(df.columns)}")
    print(f"   Missing values:\n{df.isnull().sum()}")
    return df


# ─── 2. Feature Engineering ───────────────────────────────────────────────────
def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Parse dates → extract year/month/week_of_year.
    Add lag features and cyclical month encoding.
    Handle any missing values.
    """
    df = df.copy()

    # Parse Date column (format: DD-MM-YYYY)
    df["Date"] = pd.to_datetime(df["Date"], format="%d-%m-%Y")

    # Temporal features
    df["Year"]        = df["Date"].dt.year
    df["Month"]       = df["Date"].dt.month
    df["WeekOfYear"]  = df["Date"].dt.isocalendar().week.astype(int)
    df["Quarter"]     = df["Date"].dt.quarter

    # Cyclical encoding for month (captures seasonal periodicity)
    df["Month_sin"]   = np.sin(2 * np.pi * df["Month"] / 12)
    df["Month_cos"]   = np.cos(2 * np.pi * df["Month"] / 12)
    df["Week_sin"]    = np.sin(2 * np.pi * df["WeekOfYear"] / 52)
    df["Week_cos"]    = np.cos(2 * np.pi * df["WeekOfYear"] / 52)

    # Sort for lag feature computation
    df = df.sort_values(["Store", "Date"]).reset_index(drop=True)

    # Lag features: previous week's sales per store
    df["Prev_Week_Sales"] = df.groupby("Store")["Weekly_Sales"].shift(1)
    df["Prev4Week_Sales"] = df.groupby("Store")["Weekly_Sales"].shift(4)

    # Rolling 4-week mean per store (trend signal)
    df["Rolling4_Mean"] = (
        df.groupby("Store")["Weekly_Sales"]
          .shift(1)
          .rolling(4, min_periods=1)
          .mean()
          .reset_index(level=0, drop=True)
    )

    # Fill missing lags with store median (only affects first few rows per store)
    for col in ["Prev_Week_Sales", "Prev4Week_Sales", "Rolling4_Mean"]:
        store_medians = df.groupby("Store")["Weekly_Sales"].transform("median")
        df[col] = df[col].fillna(store_medians)

    # Fill any other missing values with median
    for col in df.select_dtypes(include=np.number).columns:
        if df[col].isnull().any():
            df[col] = df[col].fillna(df[col].median())

    print(f"✅ Feature engineering complete → {df.shape[1]} total columns")
    return df


# ─── 3. Define Feature Set ────────────────────────────────────────────────────
FEATURE_COLS = [
    "Store", "Holiday_Flag", "Temperature", "Fuel_Price", "CPI", "Unemployment",
    "Year", "Month", "WeekOfYear", "Quarter",
    "Month_sin", "Month_cos", "Week_sin", "Week_cos",
    "Prev_Week_Sales", "Prev4Week_Sales", "Rolling4_Mean"
]
TARGET_COL = "Weekly_Sales"


# ─── 4. Train / Evaluate Models ───────────────────────────────────────────────
def evaluate_models(X_train, X_test, y_train, y_test) -> dict:
    """
    Train Linear Regression, Ridge, Random Forest, and Gradient Boosting.
    Evaluate each using RMSE and R². Return results dict.
    """
    models = {
        "LinearRegression":    LinearRegression(),
        "Ridge":               Ridge(alpha=10.0),
        "RandomForest":        RandomForestRegressor(
                                   n_estimators=200, max_depth=15,
                                   min_samples_split=5, n_jobs=-1,
                                   random_state=42),
        "GradientBoosting":    GradientBoostingRegressor(
                                   n_estimators=300, max_depth=6,
                                   learning_rate=0.05, subsample=0.8,
                                   random_state=42),
    }

    results = {}
    trained  = {}

    print("\n📊 Model Comparison:")
    print(f"{'Model':<22} {'RMSE':>14} {'R²':>8} {'CV-R² (mean)':>14}")
    print("─" * 62)

    for name, model in models.items():
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)

        rmse   = np.sqrt(mean_squared_error(y_test, y_pred))
        r2     = r2_score(y_test, y_pred)
        cv_r2  = cross_val_score(model, X_train, y_train,
                                 cv=3, scoring="r2").mean()

        results[name] = {"rmse": rmse, "r2": r2, "cv_r2": cv_r2}
        trained[name] = model

        print(f"{name:<22} {rmse:>14,.0f} {r2:>8.4f} {cv_r2:>14.4f}")

    return results, trained


# ─── 5. Feature Importance ────────────────────────────────────────────────────
def compute_feature_importance(model, X_test, y_test, feature_names) -> list:
    """
    Compute feature importances. For tree-based models use built-in impurity
    importance; fall back to permutation importance for linear models.
    """
    if hasattr(model, "feature_importances_"):
        importances = model.feature_importances_
    else:
        perm = permutation_importance(model, X_test, y_test,
                                      n_repeats=10, random_state=42)
        importances = perm.importances_mean

    fi = sorted(
        zip(feature_names, importances),
        key=lambda x: x[1], reverse=True
    )
    return [{"feature": f, "importance": round(float(v), 6)} for f, v in fi]


# ─── 6. Main Training Pipeline ────────────────────────────────────────────────
def train():
    print("=" * 62)
    print("  Walmart Sales Predictor — Model Training")
    print("=" * 62)

    # Load & engineer
    df = load_data(DATA_PATH)
    df = engineer_features(df)

    X = df[FEATURE_COLS].values
    y = df[TARGET_COL].values

    # Train/test split — keep last 20% as test (temporal integrity)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, shuffle=False
    )
    print(f"\n✅ Train: {len(X_train):,}  |  Test: {len(X_test):,}")

    # Feature scaling (stored in scaler, applied before prediction)
    scaler = StandardScaler()
    X_train_sc = scaler.fit_transform(X_train)
    X_test_sc  = scaler.transform(X_test)

    # Evaluate
    results, trained = evaluate_models(X_train_sc, X_test_sc, y_train, y_test)

    # Select best model by R²
    best_name = max(results, key=lambda k: results[k]["r2"])
    best_model = trained[best_name]
    best_metrics = results[best_name]
    print(f"\n🏆 Best model: {best_name}")
    print(f"   RMSE = {best_metrics['rmse']:,.0f}  |  R² = {best_metrics['r2']:.4f}")

    # Feature importance for the best model
    fi = compute_feature_importance(best_model, X_test_sc, y_test, FEATURE_COLS)
    print("\n📈 Top 5 Features:")
    for item in fi[:5]:
        print(f"   {item['feature']:<22} {item['importance']:.4f}")

    # Persist model artefacts
    joblib.dump(best_model, os.path.join(MODEL_DIR, "best_model.joblib"))
    joblib.dump(scaler,     os.path.join(MODEL_DIR, "scaler.joblib"))

    # Save all metadata as JSON (consumed by /metrics API endpoint)
    all_results = {
        name: {
            "rmse":   round(v["rmse"], 2),
            "r2":     round(v["r2"],   4),
            "cv_r2":  round(v["cv_r2"],4),
        }
        for name, v in results.items()
    }
    metadata = {
        "best_model":        best_name,
        "feature_cols":      FEATURE_COLS,
        "best_rmse":         round(best_metrics["rmse"], 2),
        "best_r2":           round(best_metrics["r2"],   4),
        "train_size":        len(X_train),
        "test_size":         len(X_test),
        "all_model_results": all_results,
        "feature_importance":fi,
    }
    with open(os.path.join(MODEL_DIR, "metadata.json"), "w") as f:
        json.dump(metadata, f, indent=2)

    print("\n✅ Saved: model/best_model.joblib, model/scaler.joblib, model/metadata.json")
    print("=" * 62)
    return metadata


if __name__ == "__main__":
    train()
