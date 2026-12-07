"""Static checks for the Power BI project in powerbi/pbip.

1. Every .json, .pbir, .pbism and .pbip file parses as JSON.
2. Every Entity/Property used in a visual exists as a column or measure in the TMDL tables.
3. Every TMDL column of a CSV-backed table exists in the header of data/marts/<table>.csv.
4. Every relationship endpoint exists.

Run: python scripts/validate_pbip.py
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PBIP = REPO / "powerbi" / "pbip"
MARTS = REPO / "data" / "marts"
JSON_SUFFIXES = {".json", ".pbir", ".pbism", ".pbip"}
NON_CSV_TABLES = {"_Measures", "dim_date"}

errors: list[str] = []


def unquote(name: str) -> str:
    name = name.strip()
    return name[1:-1] if len(name) > 1 and name[0] == name[-1] == "'" else name


def parse_tmdl_table(path: Path) -> tuple[str, set[str], set[str]]:
    table, columns, measures = path.stem, set(), set()
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^table (.+)$", line)
        if m:
            table = unquote(m.group(1))
        m = re.match(r"^\tcolumn (.+?)\s*$", line)
        if m:
            columns.add(unquote(m.group(1)))
        m = re.match(r"^\tmeasure (.+?)\s*=", line)
        if m:
            measures.add(unquote(m.group(1)))
    return table, columns, measures


def walk_fields(node, found: list[tuple[str, str, str]]) -> None:
    if isinstance(node, dict):
        for kind in ("Column", "Measure"):
            if kind in node and isinstance(node[kind], dict):
                body = node[kind]
                try:
                    entity = body["Expression"]["SourceRef"]["Entity"]
                    found.append((kind, entity, body["Property"]))
                except (KeyError, TypeError):
                    errors.append(f"malformed field reference: {body}")
        for v in node.values():
            walk_fields(v, found)
    elif isinstance(node, list):
        for v in node:
            walk_fields(v, found)


def main() -> int:
    # 1. JSON parse
    json_files = [p for p in PBIP.rglob("*") if p.is_file() and p.suffix in JSON_SUFFIXES]
    for p in json_files:
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"invalid JSON: {p.relative_to(REPO)}: {exc}")

    # 2/3. TMDL model
    model: dict[str, tuple[set[str], set[str]]] = {}
    tables_dir = next(PBIP.glob("*.SemanticModel")) / "definition" / "tables"
    for p in sorted(tables_dir.glob("*.tmdl")):
        table, cols, meas = parse_tmdl_table(p)
        model[table] = (cols, meas)
        if table in NON_CSV_TABLES:
            continue
        csv_path = MARTS / f"{table}.csv"
        if not csv_path.exists():
            errors.append(f"no CSV for table {table}")
            continue
        with csv_path.open(newline="", encoding="utf-8") as f:
            header = next(csv.reader(f))
        for c in cols - set(header):
            errors.append(f"{table}.{c} is not in the CSV header")
        for c in set(header) - cols:
            errors.append(f"CSV column {table}.{c} is missing in TMDL")

    # relationships
    rel = next(PBIP.glob("*.SemanticModel")) / "definition" / "relationships.tmdl"
    for line in rel.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\t(?:fromColumn|toColumn): (\w+)\.(\w+)$", line)
        if m and (m.group(1) not in model or m.group(2) not in model[m.group(1)][0]):
            errors.append(f"relationship endpoint not found: {m.group(1)}.{m.group(2)}")

    # visual references
    n_refs = 0
    for p in PBIP.rglob("visual.json"):
        found: list[tuple[str, str, str]] = []
        walk_fields(json.loads(p.read_text(encoding="utf-8")), found)
        for kind, entity, prop in found:
            n_refs += 1
            cols, meas = model.get(entity, (set(), set()))
            ok = prop in (cols if kind == "Column" else meas)
            if not ok:
                errors.append(f"{p.relative_to(REPO)}: {kind} {entity}[{prop}] not in model")

    # pages listed in pages.json exist
    pages = next(PBIP.rglob("pages.json"))
    meta = json.loads(pages.read_text(encoding="utf-8"))
    for name in meta["pageOrder"]:
        if not (pages.parent / name / "page.json").exists():
            errors.append(f"page folder missing: {name}")

    print(f"JSON files parsed: {len(json_files)}; tables: {len(model)}; field references checked: {n_refs}")
    if errors:
        print("\n".join(f"ERROR: {e}" for e in errors))
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
