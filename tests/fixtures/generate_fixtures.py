"""Generate the HTML/JSON fixtures used by the tests and by --offline-fixtures.

The product names, prices and descriptions below are synthetic. They only mimic the
card structure of the public scraping sandbox so the parser can be exercised offline.
They are NOT real observations and must never be loaded into the real data history.

Run from the repository root:  python tests/fixtures/generate_fixtures.py
"""

from __future__ import annotations

import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

# id, title, price, description, reviews, rating
DAY1 = [
    (1, "Asus VivoBook X441NA-GA190", 295.99, 'Black, 14", Celeron N3450, 4GB, 128GB SSD, Endless OS', 14, 3),
    (2, "Lenovo ThinkPad T540p", 1033.99, '15.6", Core i5-4300M, 8GB, 256GB SSD, Win7 Pro 64bit', 2, 4),
    (3, "Dell Inspiron 15 3567", 479.50, '15.6", Core i3-7100U, 4GB, 1TB HDD, Linux', 8, 3),
    (4, "HP 250 G6", 520.00, '15.6", Core i5-7200U, 8GB, 500GB, Windows 10 Home', 7, 4),
    (5, "Acer Aspire ES1-572", 364.99, '15.6", Pentium 4405U, 4GB, 500GB, FreeDOS', 11, 3),
    (6, "Asus ROG Strix GL553VD", 1349.00, '15.6" FHD, Core i7-7700HQ, GTX 1050, 16GB, 1TB + 128GB SSD, Win10', 21, 5),
    (7, "MSI GL62M 7RDX", 899.99, '15.6" Gaming, Core i5-7300HQ, GTX 1050, 8GB, 1TB, FreeDOS', 5, 4),
    (8, "Acer Predator Helios 300", 1179.00, '15.6" Gaming, Ryzen 7 2700, Radeon RX 560X, 16GB, 512GB SSD, Win10', 9, 4),
    (9, "HP Pavilion 15-cw1000", 449.99, '15.6", AMD A9-9425, 8GB, 1TB HDD, Windows 10 Home', 3, 3),
    (10, "Lenovo IdeaPad 330", 329.00, '15.6", AMD E2-9000, 4GB, 500GB, FreeDOS', 6, 2),
    (11, "Apple MacBook Air 13", 1099.00, '13.3" Retina, Core i5, 8GB, 128GB SSD, macOS', 30, 5),
    (12, "Dell Latitude E7450", 612.00, '14" Touch, Core i7-5600U, 16GB, 1TB SSD, Windows 10 Pro', 4, 4),
]

# Day 2: some price moves, product 12 disappears, product 13 appears.
DAY2_PRICE = {
    1: 279.99,
    2: 1033.99,
    3: 499.00,
    4: 489.00,
    5: 364.99,
    6: 1299.00,
    7: 929.99,
    8: 1179.00,
    9: 429.99,
    10: 329.00,
    11: 1149.00,
}
DAY2_NEW = (13, "Lenovo Legion Y530", 1249.00, '15.6" Gaming, Core i7-8750H, GTX 1060, 16GB, 256GB SSD, FreeDOS', 2, 4)

PER_PAGE = 6
PRODUCT_URL = "/test-sites/e-commerce/static/product/{pid}"


def card(pid: int, title: str, price: float, desc: str, reviews: int, rating: int) -> str:
    stars = "\n".join('<span class="ws-icon ws-icon-star"></span>' for _ in range(rating))
    short = title if len(title) <= 20 else title[:17] + "..."
    return f"""      <div class="col-md-4 col-xl-4 col-lg-4">
        <div class="card thumbnail">
          <img class="img-fluid card-img-top image img-responsive" src="/images/test-sites/e-commerce/items/cart2.png" alt="item">
          <div class="caption card-body">
            <h4 class="price float-end card-title pull-right">${price:.2f}</h4>
            <h4><a href="{PRODUCT_URL.format(pid=pid)}" class="title" title="{html.escape(title, quote=True)}">{html.escape(short)}</a></h4>
            <p class="description card-text">{html.escape(desc, quote=False)}</p>
          </div>
          <div class="ratings">
            <p class="review-count float-end"><span itemprop="reviewCount">{reviews}</span> reviews</p>
            <p data-rating="{rating}">
              {stars}
            </p>
          </div>
        </div>
      </div>"""


def page(cards: list[str], number: int) -> str:
    body = "\n".join(cards)
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Computers / Laptops | Web Scraper Test Sites (page {number})</title></head>
<body>
  <div class="container test-site">
    <h1>Test Sites</h1>
    <div class="row">
{body}
    </div>
    <ul class="pagination"><li><a href="?page=1">1</a></li><li><a href="?page=2">2</a></li></ul>
  </div>
</body>
</html>
"""


def write_day(name: str, items: list[tuple]) -> None:
    out = HERE / name
    out.mkdir(exist_ok=True)
    chunks = [items[i : i + PER_PAGE] for i in range(0, len(items), PER_PAGE)]
    for idx, chunk in enumerate(chunks, start=1):
        (out / f"page_{idx}.html").write_text(page([card(*c) for c in chunk], idx), encoding="utf-8")
    empty = len(chunks) + 1
    (out / f"page_{empty}.html").write_text(page([], empty), encoding="utf-8")


def write_fx(name: str, usd_to: dict[str, float], unix: int) -> None:
    payload = {
        "result": "success",
        "provider": "https://www.exchangerate-api.com",
        "time_last_update_unix": unix,
        "time_last_update_utc": "Mon, 01 Jan 2024 00:00:01 +0000",
        "base_code": "USD",
        "rates": {"USD": 1, "EUR": 0.92, "GBP": 0.79, **usd_to},
    }
    (HERE / name / "fx.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    write_day("day1", DAY1)
    day2 = [
        (pid, title, DAY2_PRICE[pid], desc, reviews, rating)
        for pid, title, _price, desc, reviews, rating in DAY1
        if pid in DAY2_PRICE
    ]
    day2.append(DAY2_NEW)
    write_day("day2", day2)
    write_fx("day1", {"MXN": 17.1, "COP": 3950.0, "BRL": 4.95, "ARS": 830.0, "CLP": 915.0, "PEN": 3.72}, 1704067201)
    write_fx("day2", {"MXN": 17.4, "COP": 3910.0, "BRL": 4.91, "ARS": 835.0, "CLP": 902.0, "PEN": 3.70}, 1704153601)

    frank = {"amount": 1.0, "base": "USD", "date": "2024-01-02", "rates": {"MXN": 17.1, "BRL": 4.95}}
    (HERE / "fx_frankfurter.json").write_text(json.dumps(frank, indent=2) + "\n", encoding="utf-8")
    fawaz = {"date": "2024-01-02", "usd": {"mxn": 17.1, "cop": 3950.0, "brl": 4.95, "ars": 830.0, "clp": 915.0, "pen": 3.72}}
    (HERE / "fx_currency_api.json").write_text(json.dumps(fawaz, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
