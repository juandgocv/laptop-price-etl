"""Load layer: idempotent loads of the raw CSV history into PostgreSQL schema `raw`."""

from __future__ import annotations

import logging
from datetime import date

import pandas as pd
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import URL

from etl import config, storage

log = logging.getLogger(__name__)

DDL = [
    "CREATE SCHEMA IF NOT EXISTS raw",
    "CREATE SCHEMA IF NOT EXISTS staging",
    "CREATE SCHEMA IF NOT EXISTS analytics",
    """
    CREATE TABLE IF NOT EXISTS raw.laptop_listings (
        snapshot_date  date        NOT NULL,
        scraped_at_utc timestamptz NOT NULL,
        source         text,
        page           integer,
        product_id     text,
        title          text,
        price_raw      text,
        description    text,
        reviews_raw    text,
        rating_raw     text,
        url            text
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS raw.fx_rates (
        snapshot_date        date        NOT NULL,
        fetched_at_utc       timestamptz NOT NULL,
        source               text,
        base_currency        text,
        currency             text        NOT NULL,
        rate                 numeric,
        provider_updated_utc timestamptz
    )
    """,
]


def get_engine() -> Engine:
    url = URL.create(
        "postgresql+psycopg",
        username=config.PG_USER,
        password=config.PG_PASSWORD,
        host=config.PG_HOST,
        port=config.PG_PORT,
        database=config.PG_DATABASE,
    )
    return create_engine(url, future=True)


def ensure_schema(engine: Engine) -> None:
    with engine.begin() as conn:
        for statement in DDL:
            conn.execute(text(statement))


def _typed(df: pd.DataFrame, table: str) -> pd.DataFrame:
    out = df.copy()
    out["snapshot_date"] = pd.to_datetime(out["snapshot_date"]).dt.date
    ts_cols = ["scraped_at_utc"] if table == "laptop_listings" else ["fetched_at_utc", "provider_updated_utc"]
    for col in ts_cols:
        out[col] = pd.to_datetime(out[col], utc=True)
    if table == "laptop_listings":
        out["page"] = pd.to_numeric(out["page"]).astype("Int64")
    else:
        out["rate"] = pd.to_numeric(out["rate"])
    return out


def _insert(conn, df: pd.DataFrame, table: str) -> int:
    if df.empty:
        return 0
    _typed(df, table).to_sql(
        table, conn, schema="raw", if_exists="append", index=False, method="multi", chunksize=500
    )
    return len(df)


def load_snapshot(snapshot_date: date, engine: Engine | None = None) -> dict[str, int]:
    """Replace the rows of one snapshot date (delete then insert, safe to re-run)."""
    engine = engine or get_engine()
    ensure_schema(engine)
    listings = storage.read_csv(storage.listings_path(snapshot_date))
    fx = storage.read_csv(storage.fx_path(snapshot_date))
    with engine.begin() as conn:
        params = {"d": snapshot_date}
        conn.execute(text("DELETE FROM raw.laptop_listings WHERE snapshot_date = :d"), params)
        conn.execute(text("DELETE FROM raw.fx_rates WHERE snapshot_date = :d"), params)
        counts = {
            "laptop_listings": _insert(conn, listings, "laptop_listings"),
            "fx_rates": _insert(conn, fx, "fx_rates"),
        }
    log.info("Loaded snapshot %s: %s", snapshot_date, counts)
    return counts


def backfill(engine: Engine | None = None) -> dict[str, int]:
    """Rebuild the raw tables from every CSV in data/raw (used in CI, the DB is ephemeral)."""
    engine = engine or get_engine()
    ensure_schema(engine)
    listing_files = storage.list_snapshot_files(storage.listings_dir())
    fx_files = storage.list_snapshot_files(storage.fx_dir())
    if not listing_files:
        raise FileNotFoundError(f"No listing CSVs found in {storage.listings_dir()}")
    totals = {"laptop_listings": 0, "fx_rates": 0, "snapshots": len(listing_files)}
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE raw.laptop_listings, raw.fx_rates"))
        for path in listing_files:
            totals["laptop_listings"] += _insert(conn, storage.read_csv(path), "laptop_listings")
        for path in fx_files:
            totals["fx_rates"] += _insert(conn, storage.read_csv(path), "fx_rates")
    log.info("Backfill complete: %s", totals)
    return totals
