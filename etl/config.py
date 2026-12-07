"""Central configuration. Everything tunable comes from environment variables."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

REPO_ROOT = Path(__file__).resolve().parents[1]

# Where the persistent raw history (CSV) and exported marts live. Override for temp runs.
DATA_DIR = Path(os.getenv("DATA_DIR", REPO_ROOT / "data"))
REPORTS_DIR = Path(os.getenv("REPORTS_DIR", REPO_ROOT / "reports"))
FIXTURES_DIR = REPO_ROOT / "tests" / "fixtures"

# Scraping target (public sandbox built for scraping practice).
SOURCE_NAME = "webscraper.io/test-sites/e-commerce/static"
BASE_URL = "https://webscraper.io"
LISTING_URL = f"{BASE_URL}/test-sites/e-commerce/static/computers/laptops"
MAX_PAGES = int(os.getenv("MAX_PAGES", "50"))
REQUEST_DELAY_SECONDS = float(os.getenv("REQUEST_DELAY_SECONDS", "1.0"))
REQUEST_TIMEOUT_SECONDS = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "30"))
USER_AGENT = (
    "laptop-price-etl/1.0 (+https://github.com/juandgocv/laptop-price-etl; "
    "educational portfolio project, 1 request per second)"
)

# FX providers, tried in order. All are free and need no API key.
FX_BASE = "USD"
FX_CURRENCIES = ["MXN", "COP", "BRL", "ARS", "CLP", "PEN"]
FX_URL_PRIMARY = "https://open.er-api.com/v6/latest/USD"
FX_URL_FALLBACK = "https://api.frankfurter.app/latest?from=USD"
FX_URL_FALLBACK_2 = "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/usd.json"

# Data quality thresholds.
MIN_ROWS = int(os.getenv("MIN_ROWS", "50"))
MAX_PRICE_USD = float(os.getenv("MAX_PRICE_USD", "10000"))

# Database (PostgreSQL).
PG_HOST = os.getenv("PGHOST", "localhost")
PG_PORT = int(os.getenv("PGPORT", "5432"))
PG_USER = os.getenv("PGUSER", "postgres")
PG_PASSWORD = os.getenv("PGPASSWORD", "postgres")
PG_DATABASE = os.getenv("PGDATABASE", "laptop_prices")

# Column contracts for the raw layer.
LISTING_COLUMNS = [
    "snapshot_date",
    "scraped_at_utc",
    "source",
    "page",
    "product_id",
    "title",
    "price_raw",
    "description",
    "reviews_raw",
    "rating_raw",
    "url",
]
FX_COLUMNS = [
    "snapshot_date",
    "fetched_at_utc",
    "source",
    "base_currency",
    "currency",
    "rate",
    "provider_updated_utc",
]
