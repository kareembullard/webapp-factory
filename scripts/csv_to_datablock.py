#!/usr/bin/env python3
"""csv_to_datablock.py — CSV(s) -> a `const DATA = [...]` JS block.

The missing piece in the original build process: every app's embedded data array
was hand-pasted once and never regenerated. This script makes that step scripted
and repeatable, in two modes.

FLAT MODE (default) — one CSV, one JS array of objects. Columns become fields
verbatim (snake_case or space-case headers are converted to camelCase). Applies
the dedup-by-suffix rule from references/data-cleaning.md: repeated values in
the --title-field get " (2)", " (3)", ... appended, never silently dropped.

  python csv_to_datablock.py data/items.csv --var ITEMS --title-field name

RELATIONAL MODE — a primary entity CSV plus one or more link-table CSVs, matching
the systems-catalog-explorer-web pattern (primary entity <-> secondary entities via
id-to-id link tables). Produces nested arrays of resolved names per primary record.

  python csv_to_datablock.py --primary data/systems.csv --var SYSTEMS \\
      --link tools|data/systems_tools.csv|data/tools.csv \\
      --link useCases|data/systems_use_cases.csv|data/use_cases.csv \\
      --link data|data/systems_data.csv|data/data.csv|io

  --link <field>|<link-csv>|<entity-csv>[|<extra-col>]
      ('|' is the delimiter, not ':', so Windows absolute paths like C:/... don't collide)
      field       the array field name on each primary record (e.g. "tools")
      link-csv    two columns: <primary>_id,linked_id (header names flexible,
                  first column = primary id, second = linked entity id)
      entity-csv  the linked entity table, id,name[,...]
      extra-col   optional: an extra column from entity-csv to carry into each
                  linked entry as {name, <extra-col>: value} instead of a bare name

OUTPUT — by default prints the JS block to stdout. With --into <index.html>,
writes (or replaces) the block in place between marker comments:

  // <kb-data>
  const SYSTEMS = [ ... ];
  // </kb-data>

If the markers don't exist yet in the target file, --into fails loudly rather
than guessing where to insert — add the markers to the app-skeleton first.

Never hand-edit the generated block. If the data needs to change, fix the CSV
(and the source, per references/data-cleaning.md rule 3) and regenerate.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

MARKER_START = "// <kb-data>"
MARKER_END = "// </kb-data>"


def camel_case(header):
    header = header.strip()
    parts = re.split(r"[\s_\-]+", header)
    parts = [p for p in parts if p]
    if not parts:
        return "field"
    # Only lowercase the leading char of the first part — if the header is already
    # camelCase (no separators, e.g. "wateringDays"), preserve its internal casing
    # instead of forcing the whole word to lowercase.
    first = parts[0]
    first = first[:1].lower() + first[1:]
    rest = "".join(p[:1].upper() + p[1:] for p in parts[1:])
    return first + rest


def read_csv_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = [dict(row) for row in reader]
    return rows


def dedupe_titles(rows, title_field):
    """Rule 2 (data-cleaning.md): repeated titles get ' (2)', ' (3)', ... — never dropped."""
    seen = {}
    for row in rows:
        title = row.get(title_field, "")
        seen[title] = seen.get(title, 0) + 1
        if seen[title] > 1:
            row[title_field] = f"{title} ({seen[title]})"
    return rows


def flat_mode(csv_path, var_name, title_field):
    rows = read_csv_rows(csv_path)
    if title_field:
        rows = dedupe_titles(rows, title_field)
    records = []
    for row in rows:
        rec = {camel_case(k): v for k, v in row.items() if k}
        records.append(rec)
    return var_name, records


def relational_mode(primary_path, var_name, link_specs):
    primary_rows = read_csv_rows(primary_path)
    # Build lookups for each link spec: entity id -> name (or {name, extra})
    parsed_links = []
    for spec in link_specs:
        parts = spec.split("|")
        if len(parts) not in (3, 4):
            raise ValueError(f"--link must be field|link-csv|entity-csv[|extra-col], got {spec!r}")
        field = parts[0]
        link_csv = Path(parts[1])
        entity_csv = Path(parts[2])
        extra_col = parts[3] if len(parts) == 4 else None
        entity_rows = read_csv_rows(entity_csv)
        entity_by_id = {r["id"]: r for r in entity_rows}
        link_rows = read_csv_rows(link_csv)
        # first column = primary id, second = linked id, regardless of header names
        if not link_rows:
            parsed_links.append((field, {}, extra_col))
            continue
        cols = list(link_rows[0].keys())
        primary_col, linked_col = cols[0], cols[1]
        by_primary = {}
        for row in link_rows:
            pid = row[primary_col]
            lid = row[linked_col]
            entity = entity_by_id.get(lid)
            if entity is None:
                continue  # broken cross-ref — validate_data.py's job to have caught this already
            by_primary.setdefault(pid, []).append(entity)
        parsed_links.append((field, by_primary, extra_col))

    records = []
    for row in primary_rows:
        pid = row["id"]
        rec = {"id": slugify(row.get("name", pid)), "name": row.get("name", "")}
        for field, by_primary, extra_col in parsed_links:
            linked = by_primary.get(pid, [])
            if extra_col:
                rec[field] = [{"name": e["name"], extra_col: e.get(extra_col, "")} for e in linked]
            else:
                rec[field] = [e["name"] for e in linked]
        records.append(rec)
    return var_name, records


def slugify(name):
    s = re.sub(r"[^a-zA-Z0-9]+", "-", name.strip().lower()).strip("-")
    return s or "item"


def to_js(var_name, records):
    lines = [f"const {var_name} = ["]
    for rec in records:
        lines.append("  " + json.dumps(rec, ensure_ascii=False) + ",")
    lines.append("];")
    return "\n".join(lines)


def write_into(target_path, block):
    target = Path(target_path)
    text = target.read_text(encoding="utf-8")
    if MARKER_START not in text or MARKER_END not in text:
        print(
            f"ERROR: {target_path} has no {MARKER_START} / {MARKER_END} markers. "
            "Add them (see templates/app-skeleton.html) before using --into.",
            file=sys.stderr,
        )
        sys.exit(1)
    pre, rest = text.split(MARKER_START, 1)
    _, post = rest.split(MARKER_END, 1)
    new_text = pre + MARKER_START + "\n" + block + "\n" + MARKER_END + post
    target.write_text(new_text, encoding="utf-8")
    print(f"Wrote data block into {target_path}")


def main():
    p = argparse.ArgumentParser(description="CSV -> `const DATA = [...]` JS block generator.")
    p.add_argument("csv_path", nargs="?", help="CSV file for flat mode")
    p.add_argument("--var", default="DATA", help="JS variable name (default: DATA)")
    p.add_argument("--title-field", help="Flat mode: field to dedupe-by-suffix on (e.g. name)")
    p.add_argument("--primary", help="Relational mode: primary entity CSV")
    p.add_argument(
        "--link",
        action="append",
        default=[],
        help="Relational mode: field:link-csv:entity-csv[:extra-col] (repeatable)",
    )
    p.add_argument("--into", help="index.html to write the block into (between kb-data markers)")
    args = p.parse_args()

    if args.primary:
        var_name, records = relational_mode(args.primary, args.var, args.link)
    elif args.csv_path:
        var_name, records = flat_mode(args.csv_path, args.var, args.title_field)
    else:
        p.error("provide a CSV path (flat mode) or --primary (relational mode)")
        return

    block = to_js(var_name, records)
    if args.into:
        write_into(args.into, block)
    else:
        print(block)


if __name__ == "__main__":
    main()
