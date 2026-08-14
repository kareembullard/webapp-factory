#!/usr/bin/env python3
"""validate_data.py — lint a directory of CSVs against references/data-cleaning.md.

  python validate_data.py data/ [--check-refs --primary systems.csv --link ...]

Checks (see references/data-cleaning.md for the full rationale of each):

  NEEDS_REVIEW   nan/#NAME?/truncated ("...") values in any field — never publish
                 these half-complete; fix at the source or explicitly accept them.
  WHITESPACE     leading/trailing whitespace or embedded newlines in a name-like
                 field — fix upstream, not just in the CSV.
  POSSIBLE_DUPE  two rows in the same file whose name-like field matches after
                 trimming whitespace and lowercasing — a human should confirm
                 these are (or aren't) the same entity; never auto-merged.
  BROKEN_REF     (only with --check-refs) a link-table row pointing at an id
                 that doesn't exist in the referenced entity table.

Exit code is 0 if there are zero NEEDS_REVIEW / BROKEN_REF findings (warnings
alone don't block the pipeline, since POSSIBLE_DUPE and WHITESPACE can have
false positives that a human should judge) — non-zero otherwise, so this can
gate a build step. Findings are also written as plain text so they're easy to
paste into a review.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

NAME_LIKE = re.compile(r"name|title|label", re.IGNORECASE)
BAD_VALUES = {"nan", "#name?", "#ref!", "#value!", "n/a", "none"}


def read_csv_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        return [dict(row) for row in reader], reader.fieldnames or []


def name_like_fields(fieldnames):
    return [f for f in fieldnames if NAME_LIKE.search(f)]


def lint_file(path):
    findings = []
    rows, fieldnames = read_csv_rows(path)
    name_fields = name_like_fields(fieldnames)
    seen_normalized = {}

    for i, row in enumerate(rows, start=2):  # +1 header, +1 to make it 1-indexed data row
        for field, value in row.items():
            if value is None:
                continue
            v = value.strip()
            vlow = v.lower()
            if vlow in BAD_VALUES:
                findings.append(("NEEDS_REVIEW", path.name, i, field, f"value is {value!r}"))
            elif v.endswith("...") and len(v) > 3:
                findings.append(("NEEDS_REVIEW", path.name, i, field, "truncated (ends in '...')"))
            if value != v or "\n" in value or "\r" in value:
                if field in name_fields:
                    findings.append(("WHITESPACE", path.name, i, field, f"{value!r} has leading/trailing/embedded whitespace"))

        for field in name_fields:
            value = (row.get(field) or "").strip()
            if not value:
                continue
            key = (field, value.lower())
            if key in seen_normalized:
                findings.append((
                    "POSSIBLE_DUPE", path.name, i, field,
                    f"{value!r} matches row {seen_normalized[key]} ({field}) after trim/lowercase — confirm same entity before merging",
                ))
            else:
                seen_normalized[key] = i

    return findings


def check_refs(data_dir, primary, link_specs):
    findings = []
    primary_rows, _ = read_csv_rows(data_dir / primary)
    primary_ids = {r["id"] for r in primary_rows if "id" in r}
    for spec in link_specs:
        parts = spec.split("|")
        field, link_csv, entity_csv = parts[0], parts[1], parts[2]
        entity_rows, _ = read_csv_rows(data_dir / entity_csv)
        entity_ids = {r["id"] for r in entity_rows if "id" in r}
        link_rows, cols = read_csv_rows(data_dir / link_csv)
        if not cols or len(cols) < 2:
            continue
        primary_col, linked_col = cols[0], cols[1]
        for i, row in enumerate(link_rows, start=2):
            pid = row.get(primary_col)
            lid = row.get(linked_col)
            if pid not in primary_ids:
                findings.append(("BROKEN_REF", link_csv, i, primary_col, f"{pid!r} not found in {primary}"))
            if lid not in entity_ids:
                findings.append(("BROKEN_REF", link_csv, i, linked_col, f"{lid!r} not found in {entity_csv}"))
    return findings


def main():
    p = argparse.ArgumentParser(description="Lint CSVs against data-cleaning rules.")
    p.add_argument("data_dir", help="directory of CSVs to check")
    p.add_argument("--check-refs", action="store_true", help="also validate link-table cross-references")
    p.add_argument("--primary", help="primary entity CSV filename (relative to data_dir), for --check-refs")
    p.add_argument("--link", action="append", default=[], help="field|link-csv|entity-csv (repeatable, '|'-delimited), for --check-refs")
    args = p.parse_args()

    data_dir = Path(args.data_dir)
    csv_files = sorted(data_dir.glob("*.csv"))
    if not csv_files:
        print(f"No CSV files found in {data_dir}", file=sys.stderr)
        sys.exit(1)

    all_findings = []
    for path in csv_files:
        all_findings.extend(lint_file(path))

    if args.check_refs:
        if not args.primary:
            p.error("--check-refs requires --primary")
        all_findings.extend(check_refs(data_dir, args.primary, args.link))

    if not all_findings:
        print(f"validate_data.py: clean — {len(csv_files)} file(s), zero findings.")
        sys.exit(0)

    by_kind = {}
    for kind, file, row, field, msg in all_findings:
        by_kind.setdefault(kind, []).append((file, row, field, msg))

    for kind in ("NEEDS_REVIEW", "BROKEN_REF", "WHITESPACE", "POSSIBLE_DUPE"):
        items = by_kind.get(kind, [])
        if not items:
            continue
        print(f"\n{kind} ({len(items)}):")
        for file, row, field, msg in items:
            print(f"  {file}:{row} [{field}] {msg}")

    blocking = len(by_kind.get("NEEDS_REVIEW", [])) + len(by_kind.get("BROKEN_REF", []))
    total = len(all_findings)
    print(f"\n{total} finding(s) total, {blocking} blocking (NEEDS_REVIEW/BROKEN_REF).")
    sys.exit(1 if blocking else 0)


if __name__ == "__main__":
    main()
