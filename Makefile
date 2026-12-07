.PHONY: up install run backfill dbt test export lint down demo

PY ?= python
DBT = cd dbt && dbt

up:
	docker compose up -d postgres
	@echo "Waiting for Postgres..."
	@until docker compose exec -T postgres pg_isready -U $${PGUSER:-postgres} >/dev/null 2>&1; do sleep 1; done

install:
	$(PY) -m pip install -r requirements.txt

# Live run: scrape today's snapshot, validate it and load it.
run:
	$(PY) -m etl all

# Rebuild the raw tables from every CSV in data/raw.
backfill:
	$(PY) -m etl backfill

dbt:
	$(DBT) build --profiles-dir .

test:
	$(PY) -m pytest -q

lint:
	ruff check .

export:
	$(PY) -m etl export

# Two synthetic snapshots from tests/fixtures, useful for a demo without internet.
# Use a throwaway DATA_DIR so the real history is never touched.
demo:
	DATA_DIR=/tmp/laptop_demo REPORTS_DIR=/tmp/laptop_demo/reports MIN_ROWS=10 \
	  $(PY) -m etl all --offline-fixtures --fixtures-variant day1 --snapshot-date 2024-01-01
	DATA_DIR=/tmp/laptop_demo REPORTS_DIR=/tmp/laptop_demo/reports MIN_ROWS=10 \
	  $(PY) -m etl all --offline-fixtures --fixtures-variant day2 --snapshot-date 2024-01-02
	DATA_DIR=/tmp/laptop_demo $(PY) -m etl backfill
	$(DBT) build --profiles-dir .
	DATA_DIR=/tmp/laptop_demo $(PY) -m etl export

down:
	docker compose down
