"""Command line entry point: python -m etl <command>."""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import UTC, date, datetime

from etl import config, storage


def _parse_date(value: str) -> date:
    return date.fromisoformat(value)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="etl", description="LATAM Laptop Price Tracker ETL")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument(
            "--snapshot-date",
            type=_parse_date,
            default=None,
            help="Snapshot date (YYYY-MM-DD). Defaults to today in UTC.",
        )

    def add_extract_opts(p: argparse.ArgumentParser) -> None:
        p.add_argument(
            "--offline-fixtures",
            action="store_true",
            help="Read tests/fixtures instead of calling the network (demos and tests).",
        )
        p.add_argument(
            "--fixtures-variant",
            default="day1",
            help="Fixture folder under tests/fixtures (day1 or day2). Default: day1.",
        )
        p.add_argument("--max-pages", type=int, default=config.MAX_PAGES)

    def add_validate_opts(p: argparse.ArgumentParser) -> None:
        p.add_argument("--min-rows", type=int, default=config.MIN_ROWS)

    p = sub.add_parser("extract", help="Scrape listings and fetch FX, write raw CSVs")
    add_common(p)
    add_extract_opts(p)
    p = sub.add_parser("validate", help="Run pre-load data quality checks")
    add_common(p)
    add_validate_opts(p)
    p = sub.add_parser("load", help="Load one snapshot into PostgreSQL (schema raw)")
    add_common(p)
    sub.add_parser("backfill", help="Rebuild raw tables from every CSV in data/raw")
    p = sub.add_parser("export", help="Export analytics marts to data/marts/*.csv")
    p = sub.add_parser("all", help="extract, validate, load")
    add_common(p)
    add_extract_opts(p)
    add_validate_opts(p)
    return parser


def cmd_extract(args: argparse.Namespace, snapshot_date: date) -> None:
    from etl import extract

    fixtures = config.FIXTURES_DIR / args.fixtures_variant if args.offline_fixtures else None
    listings = extract.scrape_listings(snapshot_date, fixtures_dir=fixtures, max_pages=args.max_pages)
    fx = extract.fetch_fx(snapshot_date, fixtures_dir=fixtures)
    lp = storage.write_csv(listings, storage.listings_path(snapshot_date))
    fp = storage.write_csv(fx, storage.fx_path(snapshot_date))
    logging.getLogger("etl").info("Wrote %s (%s rows) and %s (%s rows)", lp, len(listings), fp, len(fx))


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = build_parser().parse_args(argv)
    snapshot_date = getattr(args, "snapshot_date", None) or datetime.now(UTC).date()

    try:
        if args.command in ("extract", "all"):
            cmd_extract(args, snapshot_date)
        if args.command in ("validate", "all"):
            from etl.validate import validate_snapshot

            report = validate_snapshot(snapshot_date, min_rows=args.min_rows)
            logging.getLogger("etl").info("Data quality passed (%s checks)", len(report["checks"]))
        if args.command in ("load", "all"):
            from etl.load import load_snapshot

            load_snapshot(snapshot_date)
        if args.command == "backfill":
            from etl.load import backfill

            backfill()
        if args.command == "export":
            from etl.export_marts import export_marts

            export_marts()
    except Exception as exc:  # noqa: BLE001 - report a clean message and a non zero exit code
        logging.getLogger("etl").error("%s: %s", type(exc).__name__, exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

