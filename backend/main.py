"""FastAPI backend.  Run:  uvicorn backend.main:app --reload
Then open http://127.0.0.1:8000  (dashboard)  or  /docs  (API explorer)."""
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from optimization.distance import RouteError
from optimization.optimizer import run_optimization

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(title="Intelligent Logistics & Demand Forecasting System", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class WarehouseIn(BaseModel):
    name: str = Field(min_length=1)
    stock: float = Field(ge=0)
    demand: float = Field(ge=0)
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lon: Optional[float] = Field(default=None, ge=-180, le=180)


class ForecastWarehouse(BaseModel):
    name: str = Field(min_length=1)
    stock: float = Field(ge=0)


class ForecastRequest(BaseModel):
    horizon_days: int = Field(default=7, ge=1, le=30)


class ForecastOptimizeRequest(BaseModel):
    horizon_days: int = Field(default=7, ge=1, le=30)
    warehouses: List[ForecastWarehouse]


def _check_names(ws):
    names = [w.name.strip().lower() for w in ws]
    if len(set(names)) != len(names):
        raise HTTPException(400, "Warehouse names must be unique.")
    if len(ws) < 2:
        raise HTTPException(400, "Add at least two warehouses.")


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "Intelligent Logistics API"}


@app.post("/optimize")
def optimize(warehouses: List[WarehouseIn]):
    """Manual mode: you give stock AND demand for each warehouse."""
    _check_names(warehouses)
    try:
        return run_optimization([w.model_dump() for w in warehouses])
    except RouteError as e:
        raise HTTPException(400, str(e))


@app.get("/api/v1/warehouses")
def warehouses(horizon_days: Optional[int] = None):
    """Warehouses + current stock (for forecast mode).
    If horizon_days is given, the SAMPLE stock is scaled to that horizon
    (some warehouses over-stocked, some under-stocked) so the demo always
    shows meaningful transfers. With real stock data, just enter your numbers."""
    import numpy as np
    from backend.forecasting.data import load_stock
    rows = load_stock().to_dict(orient="records")
    if horizon_days:
        from backend.forecasting.forecast import forecast_demand
        f = forecast_demand(max(1, min(30, horizon_days)))["total_demand"]
        rng = np.random.default_rng(7)
        for r in rows:
            r["stock"] = int(round(f.get(r["warehouse"], 0) * rng.uniform(0.4, 1.8)))
    return rows


@app.post("/api/v1/forecast/generate")
def forecast_generate(req: ForecastRequest):
    from backend.forecasting.forecast import forecast_demand, get_metrics, history_tail
    f = forecast_demand(req.horizon_days)
    f["metrics"] = get_metrics()
    f["history"] = {w: history_tail(w, 60) for w in f["total_demand"]}
    return f


@app.post("/api/v1/optimize-with-forecast")
def optimize_with_forecast(req: ForecastOptimizeRequest):
    """Forecast mode: demand = ML forecast for the next N days;
    projected position = stock - forecast demand (Eq. 9 in the report)."""
    from backend.forecasting.data import load_stock
    from backend.forecasting.forecast import forecast_demand
    _check_names(req.warehouses)
    f = forecast_demand(req.horizon_days)["total_demand"]
    coords = {r["warehouse"]: (r["lat"], r["lon"]) for r in load_stock().to_dict("records")}
    rows = []
    for w in req.warehouses:
        if w.name not in f:
            raise HTTPException(400, f"No forecast available for '{w.name}'. "
                                     f"Known warehouses: {sorted(f)}")
        lat, lon = coords.get(w.name, (None, None))
        rows.append({"name": w.name, "stock": w.stock, "demand": f[w.name],
                     "lat": lat, "lon": lon})
    try:
        result = run_optimization(rows)
    except RouteError as e:
        raise HTTPException(400, str(e))
    result["forecast_demand"] = f
    result["horizon_days"] = req.horizon_days
    return result


app.mount("/static", StaticFiles(directory=ROOT / "frontend"), name="static")


@app.get("/")
def dashboard():
    return FileResponse(ROOT / "frontend" / "index.html")