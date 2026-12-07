-- Runs once when the local Postgres container is created.
-- raw:       landing tables written by the Python loader (text-heavy, untouched)
-- staging:   dbt staging and intermediate models (views)
-- analytics: dbt marts consumed by Power BI (tables)
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS analytics;
