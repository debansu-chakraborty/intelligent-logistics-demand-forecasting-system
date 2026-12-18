import math
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from optimization.costs import calculate_trips
from optimization.optimizer import run_optimization
from optimization.solver import calculate_extra_shortage
from backend.forecasting.data import validate_and_clean_demand

client = TestClient(app)


def W(name, stock, demand, lat=None, lon=None):
    return {"name": name, "stock": stock, "demand": demand, "lat": lat, "lon": lon}


def test_surplus_shortage_logic():
    s, d = calculate_extra_shortage({"A": 10, "B": 5, "C": 7}, {"A": 4, "B": 9, "C": 7})
    assert s == {"A": 6} and d == {"B": 4}          # C balanced -> excluded


@pytest.mark.parametrize("q,t", [(999, 1), (1000, 1), (1001, 2), (2500, 3)])
def test_trip_counts(q, t):
    assert calculate_trips(q) == t


def test_report_demo_full_coverage():
    r = run_optimization([W("Purulia", 522, 100), W("Manbazar", 20, 400)])
    assert r["decision_type"] == "FULL_DEMAND_OPTIMIZATION"
    assert r["transfers"] == {"Purulia->Manbazar": 380.0}
    assert r["demand_coverage_percentage"] == 100.0
    assert r["route_details"][0]["trips_required"] == 1
    assert 590 < r["total_cost"] < 620               # report: Rs 605.06
    inv = r["updated_inventory"]
    assert inv["Purulia"]["post_transfer_stock"] == 142 and inv["Manbazar"]["post_transfer_stock"] == 400


def test_no_transfer_and_no_surplus():
    assert run_optimization([W("Kolkata", 10, 5), W("Howrah", 8, 8)])["decision_type"] == "NO_TRANSFER_REQUIRED"
    assert run_optimization([W("Kolkata", 1, 5), W("Howrah", 2, 8)])["decision_type"] == "NO_SURPLUS_AVAILABLE"


def test_limited_supply_and_conservation():
    r = run_optimization([W("Kolkata", 100, 0), W("Purulia", 0, 80), W("Durgapur", 0, 80)])
    assert r["decision_type"] == "LIMITED_SUPPLY_ALLOCATION"
    assert sum(r["transfers"].values()) <= 100
    assert math.isclose(sum(r["unmet_demand"].values()), 60)


def test_custom_coordinates():
    r = run_optimization([W("X1", 500, 0, 22.5, 88.3), W("X2", 0, 300, 23.0, 87.0)])
    assert r["route_details"][0]["distance_km"] > 100


def test_api_endpoints():
    assert client.get("/api/health").json()["status"] == "ok"
    ok = client.post("/optimize", json=[W("Purulia", 522, 100), W("Manbazar", 20, 400)])
    assert ok.status_code == 200
    assert client.post("/optimize", json=[W("A", -1, 1), W("B", 1, 1)]).status_code == 422
    assert client.post("/optimize", json=[W("Atlantis", 9, 0), W("Manbazar", 0, 5)]).status_code == 400
    assert client.post("/optimize", json=[W("Kolkata", 9, 0)]).status_code == 400
    assert client.post("/optimize", json=[W("Kolkata", 9, 0), W("kolkata", 0, 5)]).status_code == 400


def test_validation_utility():
    rows = [{"date": "2026-08-02", "warehouse": "K", "demand": 5},
            {"date": "2026-08-01", "warehouse": "K", "demand": 3},
            {"date": "2026-08-01", "warehouse": "k", "demand": 3}]
    out = validate_and_clean_demand(rows)
    assert [r["date"] for r in out] == ["2026-08-01", "2026-08-02"]
    with pytest.raises(ValueError):
        validate_and_clean_demand([{"date": "x"}])


def test_forecast_beats_baseline_and_integrates():
    f = client.post("/api/v1/forecast/generate", json={"horizon_days": 14}).json()
    assert len(f["daily"]["Kolkata"]) == 14
    assert f["metrics"]["7"]["mae"] < f["metrics"]["baseline_7day_avg"]["mae"]
    stock = client.get("/api/v1/warehouses").json()
    body = {"horizon_days": 7, "warehouses": [{"name": s["warehouse"], "stock": s["stock"]} for s in stock]}
    r = client.post("/api/v1/optimize-with-forecast", json=body)
    assert r.status_code == 200 and "forecast_demand" in r.json()
    bad = client.post("/api/v1/optimize-with-forecast",
                      json={"horizon_days": 7, "warehouses": [{"name": "Nowhere", "stock": 1}, {"name": "Kolkata", "stock": 1}]})
    assert bad.status_code == 400
