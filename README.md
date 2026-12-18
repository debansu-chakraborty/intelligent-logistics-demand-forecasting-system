# Intelligent Logistics & Demand Forecasting System

Predicts demand per warehouse with machine learning (LightGBM), then decides the
cheapest way to move surplus stock to warehouses that will run short, using
Mixed-Integer Linear Programming (PuLP/CBC), truck capacity and a rupee cost model.
Comes with a REST API (FastAPI) and a web dashboard.

## Run it (5 minutes)
Needs Python 3.10+.
```
pip install -r requirements.txt
python -m data_pipeline.generate_sample_data     # creates sample data (also automatic)
uvicorn backend.main:app --port 8000
```
Open **http://127.0.0.1:8000** (dashboard) and **/docs** (API explorer).
Mac/Linux shortcut: `./run.sh`.  Docker: `cp .env.example .env && docker compose up --build`.
Tests: `python -m pytest -q`  (12 tests).

## How to use the dashboard
* **Forecast + Optimize**: stock of each warehouse is pre-filled; pick 7/14/30 days; the ML model
  predicts demand; the optimizer plans transfers. (Projected position = stock - forecast demand.)
* **Manual Input**: type warehouse, stock, demand yourself. "Load report demo" reproduces the
  Purulia -> Manbazar example from the report (380 units, 1 truck, about Rs 605).

## Project structure
| Path | What it does |
|---|---|
| `optimization/solver.py` | MILP model (equations 1-7), decision categories |
| `optimization/costs.py`, `config.py` | trips = ceil(q/Q), transport/toll/handling/loading cost; **change vehicle & cost numbers in config.py** |
| `optimization/distance.py` | Google Routes API if `GOOGLE_ROUTES_API_KEY` is set in `.env`, otherwise offline estimate from city coordinates |
| `optimization/locations.py` | built-in city coordinates (add cities here) |
| `backend/main.py` | API: `POST /optimize`, `POST /api/v1/forecast/generate`, `POST /api/v1/optimize-with-forecast`, `GET /api/v1/warehouses` |
| `backend/forecasting/` | data loading/validation + LightGBM forecasting + MAE/RMSE backtest |
| `data_pipeline/` | sample-data generator, optional Kaggle M5 ingestion, PostgreSQL `schema.sql` |
| `frontend/index.html` | dashboard (Chart.js bundled, works offline) |
| `tests/` | automated tests |

## Honest notes / limitations
* Demo demand data is **synthetic** (weekly/yearly seasonality, festivals, noise), not real. To use real data
  put a CSV with columns `date,warehouse,demand` at `data/processed/demand_history.csv`
  (or use `data_pipeline/ingest_data.py` for Walmart M5 - needs a Kaggle token), and `stock_snapshot.csv`
  (`warehouse,stock,lat,lon`).
* Without a Google key, distance = straight line x 1.22 (about 52.3 km for Purulia-Manbazar vs 52.53 km from Google), no tolls.
* Single-commodity (aggregate units), not multi-SKU. PostgreSQL schema is provided but the app reads CSV files.

## Further work
LightGBM per-SKU models, XGBoost/SARIMA comparison, map polylines, database persistence of
recommendations, multi-SKU optimization, authentication, cloud deployment.
