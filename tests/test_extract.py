from datetime import date
from pathlib import Path

import pandas as pd

from etl import config, extract


def _html(name: str) -> str:
    return (Path(__file__).parent / "fixtures" / "day1" / name).read_text(encoding="utf-8")


def test_parse_first_page(snapshot_date, scraped_at):
    records = extract.parse_listing_page(_html("page_1.html"), 1, snapshot_date, scraped_at)
    assert len(records) == 6
    first = records[0]
    assert first["product_id"] == "1"
    # The title attribute carries the full name, the link text is truncated.
    assert first["title"] == "Asus VivoBook X441NA-GA190"
    assert first["price_raw"] == "$295.99"
    assert first["reviews_raw"] == "14 reviews"
    assert first["rating_raw"] == "3"
    assert first["url"].endswith("/test-sites/e-commerce/static/product/1")
    assert "Celeron N3450" in first["description"]
    assert set(first) == set(config.LISTING_COLUMNS)


def test_parse_empty_page_returns_nothing(snapshot_date, scraped_at):
    assert extract.parse_listing_page(_html("page_3.html"), 3, snapshot_date, scraped_at) == []


def test_parser_falls_back_when_classes_change(snapshot_date, scraped_at):
    html = """
    <div class="col"><div class="item">
      <span itemprop="price">$1,234.50</span>
      <a href="/test-sites/e-commerce/static/product/77" title="Dell XPS 13 9300">Dell XPS...</a>
      <p>13.4", Core i7-1065G7, 16GB, 512GB SSD</p>
      <p class="pull-right">9 reviews</p>
    </div></div>
    """
    records = extract.parse_listing_page(html, 1, snapshot_date, scraped_at)
    assert len(records) == 1
    assert records[0]["product_id"] == "77"
    assert records[0]["title"] == "Dell XPS 13 9300"
    assert records[0]["price_raw"] == "$1,234.50"
    assert records[0]["reviews_raw"] == "9 reviews"


def test_scrape_listings_stops_at_empty_page(fixtures_dir, snapshot_date):
    df = extract.scrape_listings(snapshot_date, fixtures_dir=fixtures_dir / "day1")
    assert len(df) == 12
    assert list(df.columns) == config.LISTING_COLUMNS
    assert df["product_id"].is_unique
    assert sorted(df["page"].unique()) == [1, 2]


def test_scrape_listings_over_http_stops_on_empty_page(snapshot_date, monkeypatch):
    pages = {p: _html(f"page_{p}.html") for p in (1, 2, 3)}
    seen = []

    def fake_fetch(_session, page):
        seen.append(page)
        return pages[page]

    monkeypatch.setattr(extract, "_fetch_page", fake_fetch)
    df = extract.scrape_listings(snapshot_date, session=object(), delay=0)
    assert seen == [1, 2, 3]
    assert len(df) == 12


def test_fx_er_api_parser(fixtures_dir):
    import json

    payload = json.loads((fixtures_dir / "day1" / "fx.json").read_text())
    now = pd.Timestamp("2024-01-01", tz="UTC").to_pydatetime()
    df = extract.parse_fx_er_api(payload, date(2024, 1, 1), now)
    assert set(df["currency"]) == set(config.FX_CURRENCIES)
    assert (df["rate"] > 0).all()
    assert df.loc[df["currency"] == "MXN", "rate"].iloc[0] == 17.1
    assert df["provider_updated_utc"].notna().all()


def test_fx_fallback_parsers(fixtures_dir):
    import json

    now = pd.Timestamp("2024-01-02", tz="UTC").to_pydatetime()
    frank = json.loads((fixtures_dir / "fx_frankfurter.json").read_text())
    df = extract.parse_fx_frankfurter(frank, date(2024, 1, 2), now)
    assert set(df["currency"]) == {"MXN", "BRL"}  # ECB covers only part of LATAM

    fawaz = json.loads((fixtures_dir / "fx_currency_api.json").read_text())
    df = extract.parse_fx_currency_api(fawaz, date(2024, 1, 2), now)
    assert set(df["currency"]) == set(config.FX_CURRENCIES)


def test_cli_offline_fixtures_end_to_end(tmp_path, monkeypatch):
    """The --offline-fixtures flag produces both raw CSVs without touching the network."""
    from etl import cli, storage

    monkeypatch.setattr(config, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")
    code = cli.main(["extract", "--offline-fixtures", "--snapshot-date", "2024-01-01"])
    assert code == 0
    assert storage.listings_path(date(2024, 1, 1)).exists()
    assert storage.fx_path(date(2024, 1, 1)).exists()
    # 12 rows is below the production minimum, so validation must fail with exit code 1.
    assert cli.main(["validate", "--snapshot-date", "2024-01-01"]) == 1
    assert cli.main(["validate", "--snapshot-date", "2024-01-01", "--min-rows", "10"]) == 0
