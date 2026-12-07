"""Extract layer: polite paginated scraper for the laptops listing and the FX fetcher.

Only raw, minimally parsed values are produced here (strings as they appear on the
page). Business parsing (price, brand, CPU, segment...) lives in dbt staging models.
"""

from __future__ import annotations

import json
import logging
import re
import time
from datetime import UTC, date, datetime
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup, Tag
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from etl import config

log = logging.getLogger(__name__)

_PRODUCT_ID_RE = re.compile(r"/product/(\d+)")
_PRICE_RE = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?")
_REVIEWS_RE = re.compile(r"\d+\s+reviews?", re.IGNORECASE)
_WS_RE = re.compile(r"\s+")


def _clean(text: str | None) -> str:
    return _WS_RE.sub(" ", text or "").strip()


# --------------------------------------------------------------------------- HTTP


def build_session() -> requests.Session:
    """Session with an identifying User-Agent and retries with exponential backoff."""
    session = requests.Session()
    session.headers.update({"User-Agent": config.USER_AGENT, "Accept": "text/html,application/json"})
    retry = Retry(
        total=5,
        connect=5,
        read=5,
        backoff_factor=1.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        respect_retry_after_header=True,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


# ------------------------------------------------------------------------ parsing


def _find_cards(soup: BeautifulSoup) -> list[Tag]:
    """Locate product cards. Prefer div.thumbnail, fall back to the parent of a.title."""
    cards = [c for c in soup.select("div.thumbnail") if c.select_one("a.title, a[href*='/product/']")]
    if cards:
        return cards
    found: list[Tag] = []
    for link in soup.select("a.title, a[href*='/product/']"):
        parent = link.parent
        while parent is not None and parent.name != "body":
            if parent.name == "div" and _PRICE_RE.search(parent.get_text(" ")):
                if parent not in found:
                    found.append(parent)
                break
            parent = parent.parent
    return found


def _first_text(card: Tag, selectors: list[str]) -> str:
    for selector in selectors:
        el = card.select_one(selector)
        if el is not None:
            value = el.get("content") if el.get("content") else el.get_text(" ")
            value = _clean(str(value))
            if value:
                return value
    return ""


def _parse_price(card: Tag) -> str:
    text = _first_text(card, ["h4.price", "span[itemprop=price]", "[itemprop=price]", ".price"])
    if text and re.search(r"\d", text):
        return text
    match = _PRICE_RE.search(card.get_text(" "))
    return match.group(0) if match else ""


def _parse_title_and_url(card: Tag) -> tuple[str, str, str]:
    link = card.select_one("a.title") or card.select_one("a[href*='/product/']")
    if link is None:
        return "", "", ""
    # The title attribute holds the full name, the link text is truncated by the site.
    title = _clean(link.get("title")) or _clean(link.get_text(" "))
    href = str(link.get("href") or "")
    match = _PRODUCT_ID_RE.search(href)
    product_id = match.group(1) if match else ""
    url = urljoin(config.BASE_URL, href) if href else ""
    return title, product_id, url


def _parse_reviews(card: Tag) -> str:
    for selector in ("p.review-count", "p.pull-right", ".review-count"):
        for el in card.select(selector):
            text = _clean(el.get_text(" "))
            match = _REVIEWS_RE.search(text)
            if match:
                return match.group(0)
    match = _REVIEWS_RE.search(_clean(card.get_text(" ")))
    return match.group(0) if match else ""


def _parse_rating(card: Tag) -> str:
    el = card.select_one("[data-rating]")
    if el is not None and el.get("data-rating") not in (None, ""):
        return str(el.get("data-rating"))
    stars = card.select("span.ws-icon-star, span.glyphicon-star")
    return str(len(stars)) if stars else ""


def parse_listing_page(
    html: str,
    page: int,
    snapshot_date: date,
    scraped_at: datetime,
    source: str = config.SOURCE_NAME,
) -> list[dict]:
    """Parse one listing page into raw records. Returns an empty list for an empty page."""
    soup = BeautifulSoup(html, "lxml")
    records: list[dict] = []
    for card in _find_cards(soup):
        title, product_id, url = _parse_title_and_url(card)
        records.append(
            {
                "snapshot_date": snapshot_date.isoformat(),
                "scraped_at_utc": scraped_at.isoformat(),
                "source": source,
                "page": page,
                "product_id": product_id,
                "title": title,
                "price_raw": _parse_price(card),
                "description": _first_text(card, ["p.description", ".description", "p.card-text"]),
                "reviews_raw": _parse_reviews(card),
                "rating_raw": _parse_rating(card),
                "url": url,
            }
        )
    return records


# ------------------------------------------------------------------------ scraping


def _fetch_page(session: requests.Session, page: int) -> str:
    response = session.get(
        config.LISTING_URL, params={"page": page}, timeout=config.REQUEST_TIMEOUT_SECONDS
    )
    response.raise_for_status()
    return response.text


def _read_fixture_page(fixtures_dir: Path, page: int) -> str | None:
    path = fixtures_dir / f"page_{page}.html"
    return path.read_text(encoding="utf-8") if path.exists() else None


def scrape_listings(
    snapshot_date: date,
    session: requests.Session | None = None,
    fixtures_dir: Path | None = None,
    max_pages: int = config.MAX_PAGES,
    delay: float = config.REQUEST_DELAY_SECONDS,
) -> pd.DataFrame:
    """Walk the pagination until a page has zero products (or max_pages is reached)."""
    scraped_at = datetime.now(UTC).replace(microsecond=0)
    session = session or (None if fixtures_dir else build_session())
    records: list[dict] = []
    for page in range(1, max_pages + 1):
        if fixtures_dir is not None:
            html = _read_fixture_page(fixtures_dir, page)
            if html is None:
                break
        else:
            assert session is not None
            html = _fetch_page(session, page)
        page_records = parse_listing_page(html, page, snapshot_date, scraped_at)
        log.info("page %s: %s products", page, len(page_records))
        if not page_records:
            break
        records.extend(page_records)
        if fixtures_dir is None and delay > 0:
            time.sleep(delay)
    else:
        log.warning("Reached max_pages=%s without an empty page", max_pages)
    return pd.DataFrame.from_records(records, columns=config.LISTING_COLUMNS)


# ---------------------------------------------------------------------------- FX


def _fx_frame(
    snapshot_date: date,
    source: str,
    rates: dict[str, float],
    provider_updated: datetime | None,
    fetched_at: datetime,
) -> pd.DataFrame:
    rows = [
        {
            "snapshot_date": snapshot_date.isoformat(),
            "fetched_at_utc": fetched_at.isoformat(),
            "source": source,
            "base_currency": config.FX_BASE,
            "currency": code,
            "rate": rates.get(code),
            "provider_updated_utc": provider_updated.isoformat() if provider_updated else None,
        }
        for code in config.FX_CURRENCIES
        if code in rates
    ]
    return pd.DataFrame(rows, columns=config.FX_COLUMNS)


def parse_fx_er_api(payload: dict, snapshot_date: date, fetched_at: datetime) -> pd.DataFrame:
    """Parse open.er-api.com v6 (keys: rates, time_last_update_unix)."""
    if payload.get("result") not in (None, "success"):
        raise ValueError(f"FX provider reported failure: {payload.get('error-type')}")
    unix = payload.get("time_last_update_unix")
    updated = datetime.fromtimestamp(int(unix), tz=UTC) if unix else None
    return _fx_frame(snapshot_date, "open.er-api.com", payload["rates"], updated, fetched_at)


def parse_fx_frankfurter(payload: dict, snapshot_date: date, fetched_at: datetime) -> pd.DataFrame:
    """Parse api.frankfurter.app (ECB reference rates, only a subset of LATAM currencies)."""
    updated = datetime.fromisoformat(payload["date"]).replace(tzinfo=UTC)
    return _fx_frame(snapshot_date, "api.frankfurter.app", payload["rates"], updated, fetched_at)


def parse_fx_currency_api(payload: dict, snapshot_date: date, fetched_at: datetime) -> pd.DataFrame:
    """Parse the fawazahmed0 currency-api JSON (lowercase codes under the 'usd' key)."""
    rates = {code.upper(): value for code, value in payload["usd"].items()}
    updated = datetime.fromisoformat(payload["date"]).replace(tzinfo=UTC)
    return _fx_frame(snapshot_date, "currency-api.jsdelivr", rates, updated, fetched_at)


_FX_PROVIDERS = [
    (config.FX_URL_PRIMARY, parse_fx_er_api),
    (config.FX_URL_FALLBACK, parse_fx_frankfurter),
    (config.FX_URL_FALLBACK_2, parse_fx_currency_api),
]


def fetch_fx(
    snapshot_date: date,
    session: requests.Session | None = None,
    fixtures_dir: Path | None = None,
) -> pd.DataFrame:
    """Fetch USD based rates. Falls back to the next provider if one is down or incomplete."""
    fetched_at = datetime.now(UTC).replace(microsecond=0)
    if fixtures_dir is not None:
        payload = json.loads((fixtures_dir / "fx.json").read_text(encoding="utf-8"))
        return parse_fx_er_api(payload, snapshot_date, fetched_at)

    session = session or build_session()
    last_frame: pd.DataFrame | None = None
    for url, parser in _FX_PROVIDERS:
        try:
            response = session.get(url, timeout=config.REQUEST_TIMEOUT_SECONDS)
            response.raise_for_status()
            frame = parser(response.json(), snapshot_date, fetched_at)
        except (requests.RequestException, ValueError, KeyError) as exc:
            log.warning("FX provider %s failed: %s", url, exc)
            continue
        if set(frame["currency"]) >= set(config.FX_CURRENCIES):
            return frame
        log.warning("FX provider %s is missing currencies, trying the next one", url)
        last_frame = frame
    if last_frame is not None:
        return last_frame  # incomplete on purpose: the validation step will fail loudly
    raise RuntimeError("All FX providers failed")
