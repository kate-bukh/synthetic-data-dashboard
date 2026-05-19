"""Serialization helpers for generated synthetic output."""
from __future__ import annotations

import pandas as pd


def export_csv(data: pd.DataFrame) -> bytes:
    """Serialize generated data as UTF-8 CSV bytes."""
    return data.to_csv(index=False).encode("utf-8")


def export_json(data: pd.DataFrame) -> bytes:
    """Serialize generated data as a JSON list of row objects."""
    return data.to_json(orient="records", indent=2).encode("utf-8")

