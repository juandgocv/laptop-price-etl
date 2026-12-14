# LATAM Laptop Price Tracker

[![ETL](https://github.com/juandgocv/laptop-price-etl/actions/workflows/etl.yml/badge.svg)](https://github.com/juandgocv/laptop-price-etl/actions/workflows/etl.yml)
[![CI](https://github.com/juandgocv/laptop-price-etl/actions/workflows/ci.yml/badge.svg)](https://github.com/juandgocv/laptop-price-etl/actions/workflows/ci.yml)

An end-to-end ETL project that scrapes laptop listings (price and specs) from a public scraping sandbox every day, converts prices into LATAM currencies with daily FX rates, loads everything into PostgreSQL, models it with dbt and publishes marts that feed a Power BI report. It mirrors a real retail price-tracking workflow: paginated scraping, Gaming vs Non-Gaming segmentation, Intel vs AMD CPU share, brand (OEM) share, period-over-period price changes and an accumulated history. No proprietary or company data is used.

## Highlights

- **Runs on its own every day.** A GitHub Actions schedule scrapes, validates, loads, models and exports, then commits the new snapshot back to the repository. It has collected daily snapshots since 7 December 2026, and every validation report so far has passed.
- **Data quality in two layers.** Pre-load checks write a JSON report per run and stop the pipeline before bad data is committed; dbt tests (generic and singular) check the modeled tables again.
- **Layered dbt model.** Staging, intermediate and marts, with a product dimension, a daily price fact and marts for brand share, Intel vs AMD CPU share, segment prices, top price movers and LATAM currency prices.
- **Idempotent by design.** The database is rebuilt from the CSV history on every run, so re-running a day is always safe.
- **Ready for BI.** Marts are published as CSV files that Power BI reads straight from GitHub, plus a Power BI Project (TMDL and PBIR) with DAX measures and a two-page report.
- **Engineering practices.** pytest suite, ruff linting and `dbt parse` in CI on every push, Docker Compose for local PostgreSQL, and an offline demo on synthetic fixtures.

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        A[webscraper.io test site<br/>laptop listings]
        B[open.er-api.com<br/>daily USD FX rates]
    end

    subgraph GH[GitHub Actions: daily schedule]
        C[Python extract<br/>pagination, retries, 1 req/s]
        D[Validate<br/>row count, uniqueness,<br/>price range, FX present]
        E[(CSV history in repo<br/>data/raw)]
        F[(PostgreSQL 16<br/>schema raw)]
        G[dbt<br/>staging, intermediate, marts<br/>plus tests]
        H[Export marts<br/>data/marts/*.csv]
    end

    I[Power BI]

    A --> C
    B --> C
    C --> D
    D -->|pass| E
    E -->|backfill all history| F
    F --> G
    G --> H
    H -->|commit back to main| E
    G -->|local option| I
    H -->|Get Data from Web| I
```

## Data model

```mermaid
erDiagram
    dim_product ||--o{ fct_price_snapshot : "product_id"
    dim_product ||--o| mart_price_movers : "product_id"

    dim_product {
        int product_id PK
        text title
        text brand
        text cpu_vendor
        text cpu_model
        int ram_gb
        int storage_gb
        numeric screen_in
        text os_family
        text segment
        date first_seen_date
        date last_seen_date
        bool is_active
    }
    fct_price_snapshot {
        text snapshot_product_key PK
        date snapshot_date
        int product_id FK
        numeric price_usd
        numeric price_mxn
        numeric price_cop
        numeric price_brl
        numeric price_ars
        numeric price_clp
        numeric price_pen
        numeric prev_price_usd
        numeric price_change_usd
        numeric price_change_pct
    }
    mart_brand_share {
        date snapshot_date
        text brand
        int listings
        numeric share_of_listings
        numeric avg_price_usd
        numeric median_price_usd
    }
    mart_cpu_share {
        date snapshot_date
        text segment
        text cpu_vendor
        int listings
        numeric share_within_segment
    }
    mart_segment_prices {
        date snapshot_date
        text segment
        numeric avg_price_usd
        numeric min_price_usd
        numeric max_price_usd
    }
    mart_price_movers {
        date snapshot_date
        int product_id FK
        text direction
        numeric price_change_pct
        int rank_in_direction
    }
    mart_prices_latam {
        date snapshot_date
        text brand
        numeric avg_price_usd
        numeric avg_price_mxn
        numeric avg_price_cop
        numeric avg_price_brl
    }
```

## Tech stack

| Layer | Tools |
| --- | --- |
| Extraction | Python 3.12, requests (urllib3 Retry), BeautifulSoup, lxml |
| Validation | pandas checks with a JSON report per run |
| Storage | CSV history in git, PostgreSQL 16 (SQLAlchemy 2 and psycopg 3) |
| Transformation | dbt Core (dbt-postgres), SQL with regex based parsing |
| Orchestration | GitHub Actions (daily cron, service container for Postgres) |
| Tooling | pytest, ruff, Docker Compose, Make |
| Consumption | Power BI (DAX, Power Query) |

## Repository structure

```
laptop-price-etl/
├── .github/workflows/
│   ├── etl.yml                 # daily pipeline: extract, validate, backfill, dbt, export, commit
│   └── ci.yml                  # ruff, pytest and dbt parse on every push and pull request
├── etl/
│   ├── config.py               # env vars, URLs, thresholds
│   ├── extract.py              # paginated scraper and FX fetcher (with fallbacks)
│   ├── validate.py             # pre-load data quality checks and JSON report
│   ├── load.py                 # idempotent loads and --backfill into schema raw
│   ├── export_marts.py         # marts to data/marts/*.csv
│   ├── storage.py              # CSV paths and helpers
│   └── cli.py                  # python -m etl extract|validate|load|backfill|export|all
├── dbt/
│   ├── models/
│   │   ├── staging/            # stg_laptop_listings, stg_fx_rates
│   │   ├── intermediate/       # int_listings_enriched
│   │   └── marts/              # dim_product, fct_price_snapshot, mart_*
│   ├── macros/                 # brand normalization, schema naming
│   ├── tests/                  # singular data tests
│   ├── dbt_project.yml
│   └── profiles.yml            # reads PG* env vars
├── data/
│   ├── raw/{listings,fx}/      # daily raw CSV history (written by the workflow)
│   └── marts/                  # exported marts for Power BI
├── reports/                    # dq_YYYY-MM-DD.json data quality reports
├── powerbi/                    # guide, measures.dax, powerquery_web.m, .pbids
│   └── pbip/                   # Power BI Project: LaptopPriceTracker.pbip, SemanticModel (TMDL), Report (PBIR)
├── docs/data_preview.png       # chart preview generated from data/marts
├── scripts/                    # validate_pbip.py (PBIP checks), make_preview.py (docs image)
├── sql/init.sql                # schemas raw, staging, analytics
├── tests/                      # pytest suite and HTML/JSON fixtures
├── docker-compose.yml
├── Makefile
├── pyproject.toml
├── requirements.txt
└── .env.example
```

## Quickstart (local)

Requirements: Python 3.11 or newer, Docker.

```bash
git clone https://github.com/juandgocv/laptop-price-etl.git
cd laptop-price-etl
cp .env.example .env

python -m venv .venv && source .venv/bin/activate
make install          # pip install -r requirements.txt
make up               # PostgreSQL 16 in Docker on port 5432

make run              # scrape today's snapshot, validate, load into schema raw
make backfill         # (optional) rebuild raw tables from every CSV in data/raw
make dbt              # dbt build: models and tests
make export           # write data/marts/*.csv
make test             # pytest
make down
```

No internet, or just want to see it work? Run the pipeline on the bundled synthetic fixtures with two simulated snapshot dates. It writes to `/tmp/laptop_demo`, so your real history is never touched:

```bash
make demo
```

The fixtures are synthetic, they only reproduce the HTML structure of the source site. The `--offline-fixtures` flag of `python -m etl extract` exists for the same reason, together with `--snapshot-date` and `--fixtures-variant day1|day2`.

## How the scheduled run works

The workflow in `.github/workflows/etl.yml` runs every day at 12:17 UTC (and on demand from the Actions tab). The database in CI is ephemeral, so the repository itself is the persistent store:

1. Start a `postgres:16` service container.
2. `python -m etl extract` scrapes all pages (until one comes back empty) and fetches the FX rates, writing `data/raw/listings/listings_YYYY-MM-DD.csv` and `data/raw/fx/fx_YYYY-MM-DD.csv`.
3. `python -m etl validate` runs the pre-load checks. Any failure stops the run before anything is committed.
4. `python -m etl backfill` rebuilds the `raw` tables from every CSV in `data/raw`, so the accumulated history is complete.
5. `dbt build` runs the models and all tests, then `dbt source freshness` runs in warn-only mode.
6. `python -m etl export` writes the marts to `data/marts/*.csv`.
7. The workflow commits `data/` and `reports/` back to `main` (skipped when nothing changed) and uploads the dbt docs as an artifact.

Re-running a day is safe: the same snapshot date overwrites its own CSV files and the backfill rebuilds the database from scratch.

## Data quality

Two layers, so problems are caught early and again after modeling.

**Before loading (`etl/validate.py`).** Each run writes `reports/dq_<date>.json` and fails with a clear message when a check does not pass:

- Listings are not empty and have at least 50 rows (`MIN_ROWS`).
- Required columns (`snapshot_date`, `product_id`, `title`, `price_raw`, `url`) exist and are not null or blank.
- `(snapshot_date, product_id)` is unique.
- Every price parses to a number greater than 0 and below 10000.
- The snapshot date in the file matches the run date.
- FX rates exist for MXN, COP, BRL, ARS, CLP and PEN and are all greater than 0.

**After modeling (dbt tests).**

- Generic: `unique`, `not_null`, `accepted_values` (`cpu_vendor`, `segment`, `direction`, currency codes) and `relationships` (fact to `dim_product`).
- Singular: no zero or negative prices, percentage change between snapshots within -90 and +500, positive FX rates, brand shares add up to 1, and every listing was converted to every currency.
- `dbt source freshness` flags a stale `raw` layer (warn after 36 hours).
- Every model and column is documented in the `schema.yml` files (`dbt docs generate`).

## Power BI

The marts are available in two ways: straight from the local PostgreSQL database, or as CSV files read from this repository with **Get Data > Web**. The step-by-step guide, the DAX measures (`Avg Price USD`, `WoW Price Change %`, `Intel Share %`, `AMD Share %`, `Gaming Share %`, `Listings`, `Price Index`, `Avg Price Change %`, `Price Drops`), the Power Query script and a suggested two-page layout are in [`powerbi/README_powerbi.md`](powerbi/README_powerbi.md).

The repository also ships a Power BI Project (`powerbi/pbip/LaptopPriceTracker.pbip`, TMDL and PBIR format) with the model, measures and a finished 2-page report (Overview and Price Movements). Open it in Power BI Desktop and select Refresh; see option C in the guide.

![Data preview](docs/data_preview.png)

Report screenshot: coming soon.

## Design decisions

- **Why a scraping sandbox.** The target is a site built to practice scraping, so there are no terms-of-service or ethical concerns, and the project can be public. The mechanics are the same as in real retail tracking: pagination, noisy spec text, daily repeatability, and a history that grows. The scraper identifies itself in the User-Agent, waits one second between requests and backs off on errors.
- **Raw parsing in Python, business parsing in dbt.** Python only stores what the page shows (strings). Brand normalization, CPU vendor, RAM, storage and the Gaming rule live in SQL, where they are versioned, tested and easy to change without re-scraping.
- **CSV history in git.** It is free, auditable (every day is a commit and a diff) and survives the ephemeral CI database. The database is rebuilt from the CSVs on every run, which also keeps the load idempotent.
- **Marts as CSV files.** Power BI can read them from `raw.githubusercontent.com` without any gateway or credentials.
- **Moving to a persistent database.** Replace the service container with a managed database (Azure SQL, Azure Database for PostgreSQL, Supabase or similar). For PostgreSQL, store `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD` and `PGDATABASE` as repository secrets and map them in the `env:` block of `etl.yml`; the backfill step then becomes optional and `python -m etl load` can append each day. Azure SQL would also need a SQL Server adapter (`dbt-sqlserver`) and small changes to the regex based parsing, which is PostgreSQL specific.

## Limitations and next steps

- The scraper was first developed against fixtures that mimic the site structure, because the live sources were not reachable from the build environment. The scheduled runs against the live site have succeeded since 7 December 2026. If the site changes its markup, the parser has several selector fallbacks but may still need an update.
- The sandbox serves fixed demo data, so real price movement will be small or zero. The pipeline, the history and the change logic are what this project demonstrates.
- The Gaming segment and RAM, storage and OS parsing are regex heuristics on free text. Edge cases exist (for example a GPU memory size read as RAM when the description has no RAM token).
- The FX fallback providers cover fewer currencies. If the primary provider is down and a fallback is incomplete, validation fails on purpose rather than loading partial rates.
- The `Price Index` follows the average of what is listed, so a change in product mix also moves it. A like-for-like index (same products only) is a natural next step.
- Ideas: a date dimension, price alerts, incremental dbt models once history grows, publishing `dbt docs` to GitHub Pages.

## Author

Juan Diego Carreño Vásquez, Data Science student at Pontificia Universidad Javeriana (Bogotá, Colombia).
GitHub: [@juandgocv](https://github.com/juandgocv)

Released under the [MIT License](LICENSE).
