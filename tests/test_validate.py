from datetime import date

import pandas as pd
import pytest

from etl import config, extract, validate


@pytest.fixture
def good(fixtures_dir):
    d = date(2024, 1, 1)
    listings = extract.scrape_listings(d, fixtures_dir=fixtures_dir / "day1")
    fx = extract.fetch_fx(d, fixtures_dir=fixtures_dir / "day1")
    return d, listings, fx


def _failed(report):
    return {c["check"] for c in report["checks"] if not c["passed"]}


def test_good_data_passes(good):
    d, listings, fx = good
    report = validate.run_checks(listings, fx, d, min_rows=10)
    assert report["passed"], _failed(report)


def test_min_rows_is_enforced(good):
    d, listings, fx = good
    report = validate.run_checks(listings, fx, d, min_rows=config.MIN_ROWS)
    assert "listings_min_rows" in _failed(report)


def test_empty_listings_fail(good):
    d, listings, fx = good
    report = validate.run_checks(listings.iloc[0:0], fx, d, min_rows=1)
    assert "listings_not_empty" in _failed(report)


def test_duplicate_product_fails(good):
    d, listings, fx = good
    dup = pd.concat([listings, listings.iloc[[0]]], ignore_index=True)
    assert "unique_snapshot_product" in _failed(validate.run_checks(dup, fx, d, min_rows=10))


@pytest.mark.parametrize("bad_price", ["$0.00", "$-5", "$12000.00", "n/a", ""])
def test_bad_prices_fail(good, bad_price):
    d, listings, fx = good
    listings = listings.copy()
    listings.loc[0, "price_raw"] = bad_price
    assert _failed(validate.run_checks(listings, fx, d, min_rows=10)) & {
        "price_parses_and_in_range",
        "required_columns_not_null",
    }


def test_null_title_fails(good):
    d, listings, fx = good
    listings = listings.copy()
    listings.loc[3, "title"] = None
    assert "required_columns_not_null" in _failed(validate.run_checks(listings, fx, d, min_rows=10))


def test_missing_fx_currency_fails(good):
    d, listings, fx = good
    fx = fx[fx["currency"] != "COP"]
    assert "fx_all_currencies_present" in _failed(validate.run_checks(listings, fx, d, min_rows=10))


def test_non_positive_fx_rate_fails(good):
    d, listings, fx = good
    fx = fx.copy()
    fx.loc[fx.index[0], "rate"] = 0
    assert "fx_rates_positive" in _failed(validate.run_checks(listings, fx, d, min_rows=10))


def test_validate_snapshot_writes_report_and_raises(tmp_path, monkeypatch, fixtures_dir):
    from etl import storage

    monkeypatch.setattr(config, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")
    d = date(2024, 1, 1)
    day1 = fixtures_dir / "day1"
    storage.write_csv(extract.scrape_listings(d, fixtures_dir=day1), storage.listings_path(d))
    storage.write_csv(extract.fetch_fx(d, fixtures_dir=day1), storage.fx_path(d))

    assert validate.validate_snapshot(d, min_rows=10)["passed"]
    assert (tmp_path / "reports" / "dq_2024-01-01.json").exists()

    with pytest.raises(validate.DataQualityError, match="listings_min_rows"):
        validate.validate_snapshot(d, min_rows=50)
    assert (tmp_path / "reports" / "dq_2024-01-01.json").exists()


def test_parse_price():
    assert validate.parse_price("$1,033.99") == 1033.99
    assert validate.parse_price("abc") is None
