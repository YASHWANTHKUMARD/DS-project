"""
Walmart Weekly Sales Predictor — Flask REST API
================================================
Endpoints:
  GET  /health          — liveness check
  GET  /metrics         — model evaluation results & feature importance
  POST /predict         — predict weekly sales
  POST /train           — retrain model on demand
"""

import os
import json
import math
import logging
import traceback
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from flask import Flask, jsonify, request

# ─── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s  %(levelname)s  %(message)s")
log = logging.getLogger(__name__)

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR  = os.path.join(BASE_DIR, "model")
TRAIN_SCRIPT = os.path.join(BASE_DIR, "train_model.py")

# ─── App ──────────────────────────────────────────────────────────────────────
app = Flask(__name__)

@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"]  = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response

@app.route("/", defaults={"path": ""}, methods=["OPTIONS"])
@app.route("/<path:path>", methods=["OPTIONS"])
def options_handler(path=""):
    return "", 204

# ─── Model State (lazy-loaded) ─────────────────────────────────────────────────
_model  = None
_scaler = None
_meta   = None


def load_artefacts():
    """Load model, scaler, and metadata from disk. Thread-safe for single-worker."""
    global _model, _scaler, _meta
    model_path  = os.path.join(MODEL_DIR, "best_model.joblib")
    scaler_path = os.path.join(MODEL_DIR, "scaler.joblib")
    meta_path   = os.path.join(MODEL_DIR, "metadata.json")

    if not all(os.path.exists(p) for p in [model_path, scaler_path, meta_path]):
        raise FileNotFoundError(
            "Model files not found. Run `python backend/train_model.py` first."
        )

    _model  = joblib.load(model_path)
    _scaler = joblib.load(scaler_path)
    with open(meta_path) as f:
        _meta = json.load(f)

    log.info("✅ Model artefacts loaded  (best=%s  R²=%.4f)",
             _meta["best_model"], _meta["best_r2"])


# ─── Feature Engineering (must mirror train_model.py exactly) ─────────────────
FEATURE_COLS = [
    "Store", "Holiday_Flag", "Temperature", "Fuel_Price", "CPI", "Unemployment",
    "Year", "Month", "WeekOfYear", "Quarter",
    "Month_sin", "Month_cos", "Week_sin", "Week_cos",
    "Prev_Week_Sales", "Prev4Week_Sales", "Rolling4_Mean"
]

# Lookup table: store → typical weekly sales (used to fill lag features
#               when the caller doesn't supply them)
_STORE_MEDIANS = {}

def _build_store_medians():
    """Pre-compute per-store median sales for lag feature defaults."""
    data_path = os.path.join(BASE_DIR, "walmart_sales.csv")
    df = pd.read_csv(data_path)
    global _STORE_MEDIANS
    _STORE_MEDIANS = df.groupby("Store")["Weekly_Sales"].median().to_dict()


def build_feature_vector(body: dict) -> np.ndarray:
    """
    Convert a prediction request body into the scaled feature vector
    expected by the model.

    Required fields: store, date (YYYY-MM-DD or DD-MM-YYYY),
                     temperature, fuel_price, cpi, unemployment, holiday_flag
    Optional fields: prev_week_sales, prev4week_sales, rolling4_mean
    """
    # ── Parse date ────────────────────────────────────────────────────────────
    raw_date = body.get("date", "")
    try:
        date = datetime.strptime(raw_date, "%Y-%m-%d")
    except ValueError:
        try:
            date = datetime.strptime(raw_date, "%d-%m-%Y")
        except ValueError:
            raise ValueError(f"Cannot parse date '{raw_date}'. Use YYYY-MM-DD.")

    store       = int(body["store"])
    holiday     = int(body.get("holiday_flag", 0))
    temperature = float(body["temperature"])
    fuel_price  = float(body["fuel_price"])
    cpi         = float(body["cpi"])
    unemployment= float(body["unemployment"])

    year         = date.year
    month        = date.month
    week_of_year = date.isocalendar()[1]
    quarter      = (month - 1) // 3 + 1

    month_sin = math.sin(2 * math.pi * month / 12)
    month_cos = math.cos(2 * math.pi * month / 12)
    week_sin  = math.sin(2 * math.pi * week_of_year / 52)
    week_cos  = math.cos(2 * math.pi * week_of_year / 52)

    # Lag features — use provided values or fall back to store medians
    store_median = _STORE_MEDIANS.get(store, 1_000_000)
    prev_week    = float(body.get("prev_week_sales", store_median))
    prev4week    = float(body.get("prev4week_sales", store_median))
    rolling4     = float(body.get("rolling4_mean",   store_median))

    row = [
        store, holiday, temperature, fuel_price, cpi, unemployment,
        year, month, week_of_year, quarter,
        month_sin, month_cos, week_sin, week_cos,
        prev_week, prev4week, rolling4
    ]
    X = np.array(row, dtype=float).reshape(1, -1)
    return _scaler.transform(X)


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "model_loaded": _model is not None})


@app.route("/metrics", methods=["GET"])
def metrics():
    """Return model comparison results and feature importances."""
    if _meta is None:
        return jsonify({"error": "Model not loaded"}), 503
    return jsonify(_meta)


@app.route("/predict", methods=["POST"])
def predict():
    """
    POST /predict
    Body (JSON):
      {
        "store": 1,
        "date": "2024-06-15",
        "temperature": 72.5,
        "fuel_price": 3.45,
        "cpi": 220.5,
        "unemployment": 7.2,
        "holiday_flag": 0,
        // optional:
        "prev_week_sales": 1500000,
        "prev4week_sales": 1480000,
        "rolling4_mean": 1490000
      }

    Returns:
      { "predicted_sales": 1524387.42, "store": 1, "date": "2024-06-15" }
    """
    if _model is None:
        return jsonify({"error": "Model not loaded"}), 503

    body = request.get_json(silent=True)
    if not body:
        return jsonify({"error": "Request body must be JSON"}), 400

    # Validate required fields
    required = ["store", "date", "temperature", "fuel_price", "cpi", "unemployment"]
    missing  = [f for f in required if f not in body]
    if missing:
        return jsonify({"error": f"Missing fields: {missing}"}), 400

    try:
        X_scaled        = build_feature_vector(body)
        predicted_sales = float(_model.predict(X_scaled)[0])
        predicted_sales = max(0, predicted_sales)  # clamp to non-negative

        log.info("Predicted %.0f for store=%s date=%s",
                 predicted_sales, body["store"], body["date"])

        return jsonify({
            "predicted_sales": round(predicted_sales, 2),
            "store":           body["store"],
            "date":            body["date"],
            "model_used":      _meta["best_model"],
        })

    except (KeyError, ValueError) as e:
        log.warning("Prediction input error: %s", e)
        return jsonify({"error": str(e)}), 422
    except Exception:
        log.error("Unexpected error:\n%s", traceback.format_exc())
        return jsonify({"error": "Internal server error"}), 500


@app.route("/train", methods=["POST"])
def retrain():
    """Retrain the model on demand (runs train_model.py in-process)."""
    try:
        import importlib.util, sys
        spec = importlib.util.spec_from_file_location("train_model", TRAIN_SCRIPT)
        mod  = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        result = mod.train()
        load_artefacts()
        return jsonify({"status": "retrained", "metrics": result})
    except Exception:
        log.error("Retrain failed:\n%s", traceback.format_exc())
        return jsonify({"error": "Training failed"}), 500


@app.route("/history", methods=["GET"])
def history():
    """
    Return last N weekly sales records for a given store (for chart display).
    Query params: store=1&n=52
    """
    try:
        store = int(request.args.get("store", 1))
        n     = int(request.args.get("n", 52))
        data_path = os.path.join(BASE_DIR, "..", "data", "walmart_sales.csv")
        df = pd.read_csv(data_path)
        df["Date"] = pd.to_datetime(df["Date"], format="%d-%m-%Y")
        store_df = (df[df["Store"] == store]
                    .sort_values("Date")
                    .tail(n)[["Date", "Weekly_Sales"]])
        records = [
            {"date": str(row.Date.date()), "sales": round(row.Weekly_Sales, 2)}
            for row in store_df.itertuples()
        ]
        return jsonify({"store": store, "history": records})
    except Exception:
        log.error(traceback.format_exc())
        return jsonify({"error": "Could not load history"}), 500


# ─── Boot ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    _build_store_medians()
    load_artefacts()
    app.run(host="0.0.0.0", port=5000, debug=False)
