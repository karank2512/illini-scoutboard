"""
features.py
-----------
Derived metrics + pool standardization (scikit-learn StandardScaler), plus a
check for whether the loaded pool actually has four-factor data.
"""

from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from .data_loader import NUMERIC_COLS, FOUR_FACTOR_COLS


def add_derived_metrics(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["net_rating"] = df["adj_oe"] - df["adj_de"]
    return df


def has_four_factors(df: pd.DataFrame) -> bool:
    """True only if every four-factor column exists and is mostly populated."""
    for c in FOUR_FACTOR_COLS:
        if c not in df.columns:
            return False
        if pd.to_numeric(df[c], errors="coerce").notna().mean() < 0.5:
            return False
    return True


def compute_pool_stats(df: pd.DataFrame, cols=None) -> dict:
    """Fit a StandardScaler over populated columns; return mean/scale per column."""
    if cols is None:
        cols = NUMERIC_COLS + ["net_rating"]
    present = [c for c in cols if c in df.columns
               and pd.to_numeric(df[c], errors="coerce").notna().any()]
    X = df[present].apply(pd.to_numeric, errors="coerce")
    X = X.fillna(X.mean())
    scaler = StandardScaler().fit(X.values)
    return {
        "cols": present,
        "mean": dict(zip(present, scaler.mean_)),
        "scale": dict(zip(present, scaler.scale_)),
    }


def z(value: float, col: str, pool_stats: dict) -> float:
    if col not in pool_stats.get("mean", {}) or pd.isna(value):
        return 0.0
    scale = pool_stats["scale"][col]
    if scale is None or scale == 0 or np.isnan(scale):
        return 0.0
    return float((value - pool_stats["mean"][col]) / scale)


def get_team_row(df: pd.DataFrame, team: str):
    sub = df[df["team"] == team]
    return None if sub.empty else sub.iloc[0]