"""
Random Forest etterspørselsprognose med ekstern SSB-prisindeks
(vedlikehold/reparasjon) som eksogen variabel, i tillegg til
lag-features og sesongvariabler.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_percentage_error

LAGS = [1, 2, 4, 8]
ROLLING_WINDOWS = [4, 8]


def build_features(df: pd.DataFrame, ssb_weekly: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["sku_id", "location", "date"]).copy()
    df["weekly_demand"] = df.groupby(["sku_id", "location"])["weekly_demand"].transform(
        lambda s: s.interpolate().ffill().bfill()
    )

    for lag in LAGS:
        df[f"lag_{lag}"] = df.groupby(["sku_id", "location"])["weekly_demand"].shift(lag)
    for w in ROLLING_WINDOWS:
        df[f"roll_mean_{w}"] = (
            df.groupby(["sku_id", "location"])["weekly_demand"]
            .transform(lambda s: s.shift(1).rolling(w).mean())
        )

    df["week_of_year"] = df["date"].dt.isocalendar().week.astype(int)
    df["sin_week"] = np.sin(2 * np.pi * df["week_of_year"] / 52)
    df["cos_week"] = np.cos(2 * np.pi * df["week_of_year"] / 52)

    df = df.merge(ssb_weekly, on="date", how="left")
    df["ssb_maintenance_index"] = df["ssb_maintenance_index"].ffill().bfill()

    df = pd.get_dummies(df, columns=["location", "sku_id"], prefix=["loc", "sku"])

    return df.dropna(subset=[f"lag_{max(LAGS)}"])


def feature_columns(df: pd.DataFrame) -> list[str]:
    cols = [c for c in df.columns if c.startswith(("lag_", "roll_mean_", "loc_", "sku_"))]
    cols += ["sin_week", "cos_week", "lead_time_weeks", "ssb_maintenance_index"]
    return cols


def train_and_evaluate(df: pd.DataFrame, ssb_weekly: pd.DataFrame, test_weeks: int = 12):
    feat_df = build_features(df, ssb_weekly)
    cols = feature_columns(feat_df)

    cutoff = feat_df["date"].max() - pd.Timedelta(weeks=test_weeks)
    train = feat_df[feat_df["date"] <= cutoff]
    test = feat_df[feat_df["date"] > cutoff]

    model = RandomForestRegressor(
        n_estimators=300, max_depth=10, min_samples_leaf=3, random_state=42, n_jobs=-1
    )
    model.fit(train[cols], train["weekly_demand"])

    preds = model.predict(test[cols])
    actual = test["weekly_demand"].clip(lower=1)  # unngå divisjon med 0 i MAPE
    mape = mean_absolute_percentage_error(actual, np.clip(preds, 0, None))

    importances = pd.Series(model.feature_importances_, index=cols).sort_values(ascending=False)

    result_df = test[["date", "weekly_demand"]].copy()
    result_df["predicted"] = np.clip(preds, 0, None)

    return {
        "model": model,
        "mape": mape,
        "importances": importances,
        "test_results": result_df,
        "feature_columns": cols,
    }
