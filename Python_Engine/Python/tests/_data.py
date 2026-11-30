"""Shared test data (requires the "plot" extra)."""

from pathlib import Path

import pandas as pd

ASSETS_DIRECTORY = Path(__file__).parent / "assets"


def get_timeseries() -> pd.Series:
    df = pd.read_csv(ASSETS_DIRECTORY / "example_timeseries.csv", index_col="Timestamp")
    df = df.set_index(pd.to_datetime(df.index))
    return pd.Series(df["Value"], index=df.index)


TIMESERIES_COLLECTION = get_timeseries()
