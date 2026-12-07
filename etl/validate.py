"""Pre-load data quality checks on the raw snapshot. Fails hard with a clear message."""

from __future__ import annotations

import json
import re
from datetime import UTC, date, datetime
from pathlib import Path

import pandas as pd

from etl import config, storage

REQUIRED_LISTING_COLUMNS = ["snapshot_date", "product_id", "title", "price_raw", "url"]


class DataQualityError(RuntimeError):
    """Raised when one or more blocking checks fail."""


def parse_price(value: object) -> float | None:
    """Same rule as the dbt staging model: keep digits, the dot and a minus sign."""
    cleaned = re.sub(r"[^0-9.\-]", "", str(value)) if value is not None else ""
    try:
        return float(cleaned)
    except ValueError:
        return None


def _check(name: str, passed: bool, detail: str) -> dict:
    return {"check": name, "passed": bool(passed), "detail": detail}


def run_checks(
    listings: pd.DataFrame,
    fx: pd.DataFrame,
    snapshot_date: date,
    min_rows: int = config.MIN_ROWS,
    max_price: float = config.MAX_PRICE_USD,
) -> dict:
    """Run every check and return a report dict (does not raise)."""
    checks: list[dict] = []

    checks.append(_check("listings_not_empty", len(listings) > 0, f"{len(listings)} rows"))
    checks.append(
        _check("listings_min_rows", len(listings) >= min_rows, f"{len(listings)} rows, minimum {min_rows}")
    )

    missing_cols = [c for c in REQUIRED_LISTING_COLUMNS if c not in listings.columns]
    checks.append(
        _check("required_columns_present", not missing_cols, f"missing: {missing_cols or 'none'}")
    )

    if not missing_cols and len(listings) > 0:
        nulls = {
            c: int((listings[c].isna() | (listings[c].astype(str).str.strip() == "")).sum())
            for c in REQUIRED_LISTING_COLUMNS
        }
        bad = {c: n for c, n in nulls.items() if n}
        checks.append(_check("required_columns_not_null", not bad, f"null or blank counts: {bad or 'none'}"))

        dupes = listings.duplicated(subset=["snapshot_date", "product_id"], keep=False)
        checks.append(
            _check(
                "unique_snapshot_product",
                not dupes.any(),
                f"{int(dupes.sum())} rows share a (snapshot_date, product_id)",
            )
        )

        prices = listings["price_raw"].map(parse_price)
        bad_price = prices.isna() | (prices <= 0) | (prices >= max_price)
        checks.append(
            _check(
                "price_parses_and_in_range",
                not bad_price.any(),
                f"{int(bad_price.sum())} prices outside (0, {max_price:g}) or unparseable",
            )
        )

        dates = set(listings["snapshot_date"].astype(str))
        checks.append(
            _check(
                "snapshot_date_matches_run",
                dates == {snapshot_date.isoformat()},
                f"found {sorted(dates)}, expected {snapshot_date.isoformat()}",
            )
        )

    present = set(fx["currency"]) if "currency" in fx.columns else set()
    missing_fx = sorted(set(config.FX_CURRENCIES) - present)
    checks.append(_check("fx_all_currencies_present", not missing_fx, f"missing: {missing_fx or 'none'}"))
    if "rate" in fx.columns and len(fx) > 0:
        rates = pd.to_numeric(fx["rate"], errors="coerce")
        bad_rates = rates.isna() | (rates <= 0)
        checks.append(
            _check(
                "fx_rates_positive",
                not bad_rates.any(),
                f"{int(bad_rates.sum())} missing or non positive rates",
            )
        )
    else:
        checks.append(_check("fx_rates_positive", False, "no FX rows"))

    return {
        "snapshot_date": snapshot_date.isoformat(),
        "generated_at_utc": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "listing_rows": int(len(listings)),
        "fx_rows": int(len(fx)),
        "passed": all(c["passed"] for c in checks),
        "checks": checks,
    }


def write_report(report: dict, reports_dir: Path | None = None) -> Path:
    folder = reports_dir or config.REPORTS_DIR
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"dq_{report['snapshot_date']}.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return path


def validate_snapshot(snapshot_date: date, min_rows: int = config.MIN_ROWS) -> dict:
    """Validate the CSVs of one snapshot, write the JSON report, raise on any failure."""
    listings_file = storage.listings_path(snapshot_date)
    fx_file = storage.fx_path(snapshot_date)
    for f in (listings_file, fx_file):
        if not f.exists():
            raise DataQualityError(f"Missing input file {f}. Run the extract step first.")
    report = run_checks(storage.read_csv(listings_file), storage.read_csv(fx_file), snapshot_date, min_rows)
    path = write_report(report)
    if not report["passed"]:
        failed = "; ".join(f"{c['check']} ({c['detail']})" for c in report["checks"] if not c["passed"])
        raise DataQualityError(f"Data quality checks failed for {snapshot_date}: {failed}. See {path}")
    return report
