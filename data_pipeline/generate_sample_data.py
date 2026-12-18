"""Creates a realistic SAMPLE daily-demand dataset so the whole system runs
without any download.  (The report used the Kaggle Walmart M5 dataset; see
ingest_data.py for how to use that instead.)

Output: data/processed/demand_history.csv   (date, warehouse, demand)
        data/processed/stock_snapshot.csv   (warehouse, stock, lat, lon)
Run:    python -m data_pipeline.generate_sample_data
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "data" / "processed"

# name, base daily demand, (lat, lon)
WAREHOUSES = [
    ("Kolkata", 140, (22.5726, 88.3639)), ("Howrah", 90, (22.5958, 88.2636)),
    ("Durgapur", 70, (23.5204, 87.3119)), ("Asansol", 60, (23.6739, 86.9524)),
    ("Purulia", 30, (23.3322, 86.3616)), ("Manbazar", 25, (23.0589, 86.6572)),
    ("Bankura", 35, (23.2324, 87.0746)), ("Siliguri", 80, (26.7271, 88.3953)),
]
# Rough festival dates (demand spikes) for 2024-2026
FESTIVALS = ["2024-10-09", "2024-10-10", "2024-10-11", "2024-10-31", "2024-11-01",
             "2025-03-14", "2025-09-30", "2025-10-01", "2025-10-02", "2025-10-20",
             "2025-10-21", "2026-03-04", "2026-10-19", "2026-10-20", "2026-11-08"]


def make_demand(start="2024-01-01", end="2026-12-10", seed=42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start, end, freq="D")
    fest = pd.to_datetime(FESTIVALS)
    rows = []
    for name, base, _ in WAREHOUSES:
        t = np.arange(len(dates))
        weekly = 1 + 0.18 * np.sin(2 * np.pi * (dates.dayofweek.values - 4) / 7)
        yearly = 1 + 0.12 * np.sin(2 * np.pi * (dates.dayofyear.values - 60) / 365)
        trend = 1 + 0.0003 * t
        spike = np.ones(len(dates))
        for f in fest:  # build-up before, peak on day
            for off, m in [(-2, 1.1), (-1, 1.2), (0, 1.4), (1, 1.15)]:
                spike[(dates == f + pd.Timedelta(days=off))] = m
        mean = base * weekly * yearly * trend * spike
        demand = np.maximum(0, rng.normal(mean, mean * 0.08)).round()
        rows.append(pd.DataFrame({"date": dates, "warehouse": name, "demand": demand}))
    return pd.concat(rows, ignore_index=True)


def make_stock(history: pd.DataFrame, seed=7) -> pd.DataFrame:
    """Current stock per warehouse: some over-stocked, some under-stocked
    relative to the next 7 days of typical demand."""
    rng = np.random.default_rng(seed)
    rows = []
    for name, _, (lat, lon) in WAREHOUSES:
        recent = history[history.warehouse == name].tail(28)["demand"].mean()
        stock = round(recent * 7 * rng.uniform(0.35, 2.0))
        rows.append({"warehouse": name, "stock": int(stock), "lat": lat, "lon": lon})
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    hist = make_demand()
    hist.to_csv(OUT / "demand_history.csv", index=False)
    stock = make_stock(hist)
    stock.to_csv(OUT / "stock_snapshot.csv", index=False)
    print(f"Wrote {len(hist):,} demand rows and {len(stock)} stock rows to {OUT}")


if __name__ == "__main__":
    main()
