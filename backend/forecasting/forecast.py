"""Demand forecasting with LightGBM (gradient boosted trees).

Method: one model learns next-day demand from lags, rolling averages and
calendar features. For 7/14/30-day forecasts we predict day by day
(recursive) and add the days up.  Accuracy (MAE, RMSE) is measured on the
most recent 30 days, which are held out of training (no data leakage)."""
import math
from functools import lru_cache

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor

from .data import load_history

LAGS = [1, 2, 7, 14, 28]
HORIZONS = [7, 14, 30]


def _features(df: pd.DataFrame, wh_codes: dict) -> pd.DataFrame:
    """df: one row per (warehouse, date) sorted; adds feature columns."""
    out = df.copy()
    g = out.groupby("warehouse")["demand"]
    for l in LAGS:
        out[f"lag_{l}"] = g.shift(l)
    shifted = g.shift(1)
    out["roll7"] = shifted.groupby(out["warehouse"]).transform(lambda s: s.rolling(7).mean())
    out["roll28"] = shifted.groupby(out["warehouse"]).transform(lambda s: s.rolling(28).mean())
    out["dow"] = out["date"].dt.dayofweek
    out["month"] = out["date"].dt.month
    out["doy"] = out["date"].dt.dayofyear
    out["dom"] = out["date"].dt.day
    out["wh"] = out["warehouse"].map(wh_codes)
    return out


FEATURE_COLS = [f"lag_{l}" for l in LAGS] + ["roll7", "roll28", "dow", "month", "doy", "dom", "wh"]


def _fit(df: pd.DataFrame, wh_codes: dict) -> LGBMRegressor:
    feat = _features(df, wh_codes).dropna(subset=FEATURE_COLS)
    model = LGBMRegressor(n_estimators=300, learning_rate=0.05, num_leaves=31,
                          min_child_samples=20, subsample=0.9, colsample_bytree=0.9,
                          random_state=42, verbose=-1)
    model.fit(feat[FEATURE_COLS], feat["demand"])
    return model


def _recursive_forecast(model, history: pd.DataFrame, wh_codes: dict, days: int) -> pd.DataFrame:
    """Predict `days` days after the last date in history, for every warehouse."""
    work = history[["date", "warehouse", "demand"]].copy()
    last = work["date"].max()
    preds = []
    for step in range(1, days + 1):
        day = last + pd.Timedelta(days=step)
        new = pd.DataFrame({"date": day, "warehouse": list(wh_codes), "demand": np.nan})
        work = pd.concat([work, new], ignore_index=True).sort_values(["warehouse", "date"])
        feat = _features(work, wh_codes)
        rows = feat[feat["date"] == day]
        yhat = np.maximum(0, model.predict(rows[FEATURE_COLS]))
        for wh, y in zip(rows["warehouse"], yhat):
            work.loc[(work["date"] == day) & (work["warehouse"] == wh), "demand"] = y
            preds.append({"date": day, "warehouse": wh, "predicted": float(y)})
    return pd.DataFrame(preds)


@lru_cache(maxsize=1)
def _trained():
    """Train once, remember in memory. Returns (model, history, wh_codes, metrics)."""
    hist = load_history()
    wh_codes = {w: i for i, w in enumerate(sorted(hist["warehouse"].unique()))}
    cutoff = hist["date"].max() - pd.Timedelta(days=max(HORIZONS))
    train, test = hist[hist["date"] <= cutoff], hist[hist["date"] > cutoff]

    # --- backtest on held-out last 30 days ---
    bt_model = _fit(train, wh_codes)
    bt = _recursive_forecast(bt_model, train, wh_codes, max(HORIZONS))
    merged = bt.merge(test, on=["date", "warehouse"])
    merged["step"] = (merged["date"] - cutoff).dt.days
    metrics = {}
    for h in HORIZONS:
        m = merged[merged["step"] <= h]
        err = m["predicted"] - m["demand"]
        metrics[str(h)] = {"mae": round(float(err.abs().mean()), 2),
                           "rmse": round(float(math.sqrt((err ** 2).mean())), 2),
                           "mape_pct": round(float((err.abs() / m["demand"].clip(lower=1)).mean() * 100), 2)}
    # naive baseline for comparison: repeat the last 7 days' average
    base = train.groupby("warehouse").tail(7).groupby("warehouse")["demand"].mean()
    b = test.assign(pred=test["warehouse"].map(base))
    metrics["baseline_7day_avg"] = {"mae": round(float((b["pred"] - b["demand"]).abs().mean()), 2)}

    # --- final model on ALL data ---
    model = _fit(hist, wh_codes)
    return model, hist, wh_codes, metrics


def get_metrics() -> dict:
    return _trained()[3]


def forecast_demand(horizon_days: int = 7) -> dict:
    """Total predicted demand per warehouse over the next `horizon_days` days."""
    model, hist, wh_codes, _ = _trained()
    daily = _recursive_forecast(model, hist, wh_codes, horizon_days)
    totals = daily.groupby("warehouse")["predicted"].sum().round(0).to_dict()
    return {"horizon_days": horizon_days,
            "forecast_start": str((hist["date"].max() + pd.Timedelta(days=1)).date()),
            "total_demand": {k: int(v) for k, v in totals.items()},
            "daily": {wh: [{"date": str(r.date.date()), "predicted": round(r.predicted, 1)}
                           for r in grp.itertuples()]
                      for wh, grp in daily.groupby("warehouse")}}


def history_tail(warehouse: str, days: int = 60) -> list:
    _, hist, _, _ = _trained()
    h = hist[hist["warehouse"] == warehouse].tail(days)
    return [{"date": str(d.date()), "demand": float(v)} for d, v in zip(h["date"], h["demand"])]
