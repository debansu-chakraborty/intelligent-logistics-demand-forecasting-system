"""Load + validate demand history (date, warehouse, demand)."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
HISTORY_CSV = ROOT / "data" / "processed" / "demand_history.csv"
STOCK_CSV = ROOT / "data" / "processed" / "stock_snapshot.csv"


def validate_and_clean_demand(records: list) -> list:
    """Checks keys, trims labels, removes duplicates, sorts by date."""
    required = {"date", "warehouse", "demand"}
    seen, cleaned = set(), []
    for row in records:
        if not required.issubset(row):
            raise ValueError(f"Missing required keys in record: {row}")
        key = (str(row["date"]).strip(), str(row["warehouse"]).strip().lower())
        if key in seen:
            continue
        seen.add(key)
        d = float(row["demand"])
        if d < 0:
            raise ValueError(f"Negative demand in record: {row}")
        cleaned.append({"date": key[0], "warehouse": str(row["warehouse"]).strip(),
                        "demand": d})
    cleaned.sort(key=lambda r: r["date"])
    return cleaned


def ensure_data():
    if not HISTORY_CSV.exists():
        from data_pipeline.generate_sample_data import main
        main()


def load_history() -> pd.DataFrame:
    ensure_data()
    df = pd.read_csv(HISTORY_CSV, parse_dates=["date"])
    df = df.drop_duplicates(["date", "warehouse"]).sort_values(["warehouse", "date"])
    df["demand"] = df["demand"].clip(lower=0)
    return df.reset_index(drop=True)


def load_stock() -> pd.DataFrame:
    ensure_data()
    return pd.read_csv(STOCK_CSV)
