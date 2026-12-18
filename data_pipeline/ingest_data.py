"""OPTIONAL: use the real Walmart M5 dataset instead of the synthetic sample.

Two ways to get the files into data/raw/  (calendar.csv, sales_train_validation.csv, ...):
  A) Manual: download m5-forecasting-accuracy.zip from kaggle.com, unzip into data/raw/
  B) Automatic: set up a Kaggle token (see README) then  python -m data_pipeline.ingest_data --download

Then run:  python -m data_pipeline.ingest_data
It converts M5 to the project format:
  data/processed/demand_history.csv   (date, warehouse, demand)  - daily total units per store
  data/processed/stock_snapshot.csv   (warehouse, stock, lat, lon)
"""
import argparse
import logging
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
log = logging.getLogger("DataIngest")
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

# M5 does not publish store locations; these are approximate city positions per state
# (CA, TX, WI) used only so the optimizer can estimate distances.
STORE_COORDS = {
    "CA_1": (34.05, -118.24), "CA_2": (37.77, -122.42), "CA_3": (32.72, -117.16), "CA_4": (36.74, -119.79),
    "TX_1": (29.76, -95.37), "TX_2": (32.78, -96.80), "TX_3": (30.27, -97.74),
    "WI_1": (43.04, -87.91), "WI_2": (43.07, -89.40), "WI_3": (44.51, -88.01),
}


def download() -> None:
    import kagglehub  # only needed for the automatic download
    RAW.mkdir(parents=True, exist_ok=True)
    src = Path(kagglehub.competition_download("m5-forecasting-accuracy"))
    for f in src.rglob("*"):
        if f.suffix == ".zip":
            zipfile.ZipFile(f).extractall(RAW)
        elif f.is_file():
            (RAW / f.name).write_bytes(f.read_bytes())
    log.info("Files placed in %s", RAW)


def build_history() -> None:
    sales_file = RAW / "sales_train_validation.csv"
    if not sales_file.exists():
        sales_file = RAW / "sales_train_evaluation.csv"
    if not sales_file.exists():
        raise SystemExit(f"M5 files not found in {RAW}. Put calendar.csv and "
                         f"sales_train_validation.csv there first.")
    header = pd.read_csv(sales_file, nrows=0).columns
    day_cols = [c for c in header if c.startswith("d_")]
    # Downcast while reading: int16 instead of int64 -> ~70% less memory
    dtypes = {c: "int16" for c in day_cols}
    sales = pd.read_csv(sales_file, dtype=dtypes, usecols=["store_id"] + day_cols)
    by_store = sales.groupby("store_id")[day_cols].sum().astype("int32")
    cal = pd.read_csv(RAW / "calendar.csv", usecols=["d", "date"])
    long = by_store.reset_index().melt(id_vars="store_id", var_name="d", value_name="demand")
    long = long.merge(cal, on="d")[["date", "store_id", "demand"]]
    long.columns = ["date", "warehouse", "demand"]
    long = long.sort_values(["warehouse", "date"])
    OUT.mkdir(parents=True, exist_ok=True)
    long.to_csv(OUT / "demand_history.csv", index=False)

    # Current stock snapshot: random mix of over/under stock vs next-7-day typical demand
    rng = np.random.default_rng(7)
    rows = []
    for w, grp in long.groupby("warehouse"):
        lat, lon = STORE_COORDS.get(w, (None, None))
        stock = int(grp.tail(28)["demand"].mean() * 7 * rng.uniform(0.35, 2.0))
        rows.append({"warehouse": w, "stock": stock, "lat": lat, "lon": lon})
    pd.DataFrame(rows).to_csv(OUT / "stock_snapshot.csv", index=False)
    log.info("Wrote demand_history.csv (%d rows, %d stores) and stock_snapshot.csv",
             len(long), long["warehouse"].nunique())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--download", action="store_true", help="download from Kaggle first")
    a = ap.parse_args()
    if a.download:
        download()
    build_history()