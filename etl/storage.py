"""Paths and CSV helpers for the persistent raw history (data/raw)."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import pandas as pd

from etl import config

_DATE_RE = re.compile(r"_(\d{4}-\d{2}-\d{2})\.csv$")


def listings_dir() -> Path:
    return config.DATA_DIR / "raw" / "listings"


def fx_dir() -> Path:
    return config.DATA_DIR / "raw" / "fx"


def listings_path(snapshot_date: date) -> Path:
    return listings_dir() / f"listings_{snapshot_date.isoformat()}.csv"


def fx_path(snapshot_date: date) -> Path:
    return fx_dir() / f"fx_{snapshot_date.isoformat()}.csv"


def write_csv(df: pd.DataFrame, path: Path) -> Path:
    """Write a DataFrame, replacing any file for the same snapshot (idempotent)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path


def read_csv(path: Path) -> pd.DataFrame:
    """Read a raw CSV as strings so nothing is silently coerced before validation."""
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])


def list_snapshot_files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.glob("*.csv") if _DATE_RE.search(p.name))


def snapshot_date_of(path: Path) -> date:
    match = _DATE_RE.search(path.name)
    if not match:
        raise ValueError(f"Cannot read a snapshot date from {path.name}")
    return date.fromisoformat(match.group(1))
