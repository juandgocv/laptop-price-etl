"""Export the analytics marts to CSV so Power BI can read them straight from GitHub."""

from __future__ import annotations

import logging

import pandas as pd
from sqlalchemy import Engine

from etl import config
from etl.load import get_engine

log = logging.getLogger(__name__)

MART_TABLES = [
    "dim_product",
    "fct_price_snapshot",
    "mart_brand_share",
    "mart_cpu_share",
    "mart_segment_prices",
    "mart_price_movers",
    "mart_prices_latam",
]


def export_marts(engine: Engine | None = None) -> dict[str, int]:
    engine = engine or get_engine()
    out_dir = config.DATA_DIR / "marts"
    out_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    with engine.connect() as conn:
        for table in MART_TABLES:
            df = pd.read_sql(f"SELECT * FROM analytics.{table} ORDER BY 1, 2", conn)
            df.to_csv(out_dir / f"{table}.csv", index=False)
            counts[table] = len(df)
            log.info("Exported %s (%s rows)", table, len(df))
    return counts


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    export_marts()
