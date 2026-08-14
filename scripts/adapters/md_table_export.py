#!/usr/bin/env python3
"""md_table_export.py — markdown tables or bulleted lists -> CSV.

For System_Notes-style sources (see webapp-factory\\references\\pipeline.md) that
aren't already CSV: a markdown pipe-table, or a flat bulleted list of the shape
`- **Key**: Value` (the "shortcut bullets" pattern used throughout Kareem's
Scripts_and_Tools notes).

  python md_table_export.py source.md --out data/ [--name shortcuts]

Detects whichever pattern is present (a file can have both — each becomes its
own CSV, named <source-stem>_table<N>.csv / <source-stem>_bullets.csv unless
--name is given). Does not attempt fence/heading-aware parsing the way the
desktop snippet-launcher parser does — this is the "80% case, fast" adapter;
for a source that needs that level of care, extract it by hand into CSV once
and treat the CSV as the source of truth from then on.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

TABLE_ROW_RE = re.compile(r"^\|(.+)\|\s*$")
TABLE_SEP_RE = re.compile(r"^\|[\s:|-]+\|\s*$")
BULLET_RE = re.compile(r"^\s*[-*]\s+\*\*(.+?)\*\*\s*:\s*(.+)$")


def extract_tables(lines):
    """Returns a list of tables, each a list of row-lists (first row = header)."""
    tables = []
    current = []
    in_table = False
    for line in lines:
        if TABLE_ROW_RE.match(line):
            if TABLE_SEP_RE.match(line):
                continue  # the |---|---| separator row
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            current.append(cells)
            in_table = True
        else:
            if in_table and current:
                tables.append(current)
                current = []
            in_table = False
    if current:
        tables.append(current)
    return tables


def extract_bullets(lines):
    """Returns [(key, value), ...] for every `- **Key**: Value` bullet line."""
    rows = []
    for line in lines:
        m = BULLET_RE.match(line)
        if m:
            rows.append((m.group(1).strip(), m.group(2).strip()))
    return rows


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"Wrote {path} ({len(rows)} rows)")


def main():
    p = argparse.ArgumentParser(description="Markdown tables/bullets -> CSV.")
    p.add_argument("source_md")
    p.add_argument("--out", default="data", help="output directory (default: data)")
    p.add_argument("--name", help="base name for output file(s); default derived from source filename")
    args = p.parse_args()

    src = Path(args.source_md)
    if not src.exists():
        print(f"ERROR: {src} not found", file=sys.stderr)
        sys.exit(1)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    base = args.name or src.stem.lower().replace(" ", "_")

    lines = src.read_text(encoding="utf-8", errors="replace").splitlines()

    tables = extract_tables(lines)
    bullets = extract_bullets(lines)

    if not tables and not bullets:
        print(f"No markdown tables or `- **Key**: Value` bullets found in {src}.", file=sys.stderr)
        sys.exit(1)

    for i, table in enumerate(tables, start=1):
        if len(table) < 2:
            continue  # header only, no data rows
        header, rows = table[0], table[1:]
        suffix = "" if len(tables) == 1 else f"_table{i}"
        write_csv(out_dir / f"{base}{suffix}.csv", header, rows)

    if bullets:
        write_csv(out_dir / f"{base}_bullets.csv", ["title", "value"], bullets)

    print("Review the output with scripts/validate_data.py before generating a data block from it.")


if __name__ == "__main__":
    main()
