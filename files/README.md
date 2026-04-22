# WalSight — Walmart Weekly Sales Predictor

A full-stack ML application that predicts Walmart store weekly sales using
Gradient Boosting Regression with an R² of **0.97** and RMSE of ~$66K.

---

## Project Structure

```
walmart-sales-predictor/
├── backend/
│   ├── app.py              ← Flask REST API (5 endpoints)
│   └── train_model.py      ← ML pipeline: preprocessing → training → evaluation
├── frontend/
│   └── index.html          ← Single-file React-style SPA (vanilla JS + Chart.js)
├── model/                  ← Auto-created on first train
│   ├── best_model.joblib
│   ├── scaler.joblib
│   └── metadata.json
├── data/
│   └── walmart_sales.csv
└── requirements.txt
```

---

## Quick Start (3 steps)

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Train the Model

```bash
python backend/train_model.py
```

Expected output:
```
Model                   RMSE       R²   CV-R² (mean)
LinearRegression     104,939   0.9272         0.9177
Ridge                104,691   0.9276         0.9178
RandomForest          68,468   0.9690         0.9597
GradientBoosting      66,337   0.9709         0.9534

Best model: GradientBoosting  RMSE=66,337  R²=0.9709
```

### 3. Start the API Server

```bash
python backend/app.py
```

Server starts at `http://localhost:5000`

### 4. Open the Frontend

Open `frontend/index.html` in your browser directly. No build step needed.

> **Note**: If your browser blocks `fetch` to localhost from a file:// URL, serve
> the frontend with Python's built-in HTTP server:
> ```bash
> python -m http.server 3000 --directory frontend
> # Then open http://localhost:3000
> ```

---

## API Endpoints

### `GET /health`
```json
{ "status": "ok", "model_loaded": true }
```

### `GET /metrics`
Returns model comparison, feature importances, and training stats.

### `POST /predict`
**Body:**
```json
{
  "store": 1,
  "date": "2024-06-15",
  "temperature": 72.5,
  "fuel_price": 3.45,
  "cpi": 220.5,
  "unemployment": 7.2,
  "holiday_flag": 0,
  "prev_week_sales": 1500000   // optional
}
```
**Response:**
```json
{
  "predicted_sales": 1524387.42,
  "store": 1,
  "date": "2024-06-15",
  "model_used": "GradientBoosting"
}
```

### `GET /history?store=1&n=52`
Returns last N weeks of actual sales for a store (used for chart).

### `POST /train`
Retrains the model on demand. Returns updated metrics.

---

## Example cURL Calls

```bash
# Predict
curl -X POST http://localhost:5000/predict \
  -H "Content-Type: application/json" \
  -d '{"store":1,"date":"2024-06-15","temperature":72,"fuel_price":3.4,"cpi":220,"unemployment":7.2,"holiday_flag":0}'

# Metrics
curl http://localhost:5000/metrics

# History
curl "http://localhost:5000/history?store=1&n=12"
```

---

## ML Architecture

### Why Gradient Boosting?

| Model             | RMSE     | R²     |
|-------------------|----------|--------|
| Linear Regression | $104,939 | 0.9272 |
| Ridge Regression  | $104,691 | 0.9276 |
| Random Forest     | $ 68,468 | 0.9690 |
| **Gradient Boosting** | **$ 66,337** | **0.9709** |

Gradient Boosting wins because:
- It learns sequentially — each tree corrects errors of previous trees
- Captures non-linear interactions (e.g., holiday × store-size effects)
- Handles the strong lag-feature signals without overfitting
- Better bias/variance tradeoff than Random Forest on this dataset size

### Feature Engineering

Beyond the raw features, the model uses:
- **Lag sales** (prev week, 4 weeks ago) — most predictive signals (~93% combined importance)
- **Rolling 4-week mean** — captures trend
- **Cyclical encoding** of month/week — preserves seasonal periodicity
- **Quarter** — captures broad seasonal patterns

### How Predictions Work

1. User inputs store, date, and environmental features
2. Date is parsed → year/month/week/quarter extracted
3. Cyclical encodings computed (sin/cos)
4. Lag features filled from store median if not provided
5. Feature vector is StandardScaler-transformed
6. GradientBoostingRegressor predicts weekly sales
7. Result clamped to ≥ 0 and returned as JSON

---

## Extending the Project

- **Add XGBoost**: `pip install xgboost`, add to models dict in `train_model.py`
- **Add SQLite**: Store predictions in a DB; add `GET /predictions` history endpoint
- **Deploy**: Use `gunicorn backend.app:app -w 2 -b 0.0.0.0:5000` for production
- **Docker**: Wrap in a Dockerfile with `python:3.11-slim` base image
