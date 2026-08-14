"""
Reusable helper: dump one or more Airtable tables to CSV.

Usage:
    python airtable_export.py [--base BASE_ID] [--table NAME [--table NAME ...]] [--out DIR]

Defaults to the "Utility - Systems" base and its Systems, Tools, Use Cases,
and Data tables, writing CSVs into ./data/.

Reads AIRTABLE_TOKEN from a .env file next to this script (via python-dotenv).
Requires a Personal Access Token with scopes: data.records:read, schema.bases:read.
Create one at https://airtable.com/create/tokens

This module is shared across the AdminApps suite — copy it forward to later
apps unchanged where possible; see ~/AdminApps/CONVENTIONS.md.
"""

import argparse
import csv
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent

DEFAULT_BASE_ID = "appeL8wtbYB7KOdb6"  # Utility - Systems
DEFAULT_TABLES = ["Systems", "Tools", "Use Cases", "Data"]


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", name.strip()).strip("_").lower()
    return slug or "table"


def get_token() -> str:
    try:
        from dotenv import load_dotenv
    except ImportError:
        print("Missing dependency: python-dotenv. Run: pip install -r requirements.txt", file=sys.stderr)
        sys.exit(1)

    load_dotenv(SCRIPT_DIR / ".env")

    import os

    token = os.environ.get("AIRTABLE_TOKEN")
    if not token:
        print(
            "AIRTABLE_TOKEN is not set.\n\n"
            "1. Create a Personal Access Token at https://airtable.com/create/tokens\n"
            "   Scopes needed: data.records:read, schema.bases:read\n"
            "   Scope it to the base(s) you need (e.g. Utility - Systems).\n"
            "2. Copy .env.example to .env and paste the token in as AIRTABLE_TOKEN.\n",
            file=sys.stderr,
        )
        sys.exit(1)
    return token


def resolve_table_names(api, base_id: str, requested: list[str]) -> list[str]:
    if requested:
        return requested
    try:
        base = api.base(base_id)
        schema = base.schema()
        return [t.name for t in schema.tables]
    except Exception:
        # schema.bases:read may not be granted; fall back to known defaults
        print(
            "Could not read base schema (check schema.bases:read scope) — "
            f"falling back to default tables: {DEFAULT_TABLES}",
            file=sys.stderr,
        )
        return DEFAULT_TABLES


def export_table(api, base_id: str, table_name: str, out_dir: Path) -> int:
    table = api.table(base_id, table_name)
    records = table.all()

    columns = []
    seen = set()
    for record in records:
        for field in record.get("fields", {}):
            if field not in seen:
                seen.add(field)
                columns.append(field)

    out_path = out_dir / f"{slugify(table_name)}.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for record in records:
            fields = record.get("fields", {})
            row = {}
            for col in columns:
                value = fields.get(col, "")
                if isinstance(value, list):
                    value = ", ".join(str(v) for v in value)
                row[col] = value
            writer.writerow(row)

    print(f"Wrote {len(records)} records -> {out_path}")
    return len(records)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default=DEFAULT_BASE_ID, help=f"Airtable base ID (default: {DEFAULT_BASE_ID})")
    parser.add_argument("--table", action="append", default=[], help="Table name (repeatable). Default: Systems, Tools, Use Cases, Data.")
    parser.add_argument("--out", default="data", help="Output directory, relative to this script (default: data)")
    args = parser.parse_args()

    try:
        from pyairtable import Api
    except ImportError:
        print("Missing dependency: pyairtable. Run: pip install -r requirements.txt", file=sys.stderr)
        sys.exit(1)

    token = get_token()
    api = Api(token)

    out_dir = SCRIPT_DIR / args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    table_names = resolve_table_names(api, args.base, args.table)

    failures = 0
    for name in table_names:
        try:
            export_table(api, args.base, name, out_dir)
        except Exception as exc:
            print(f"FAILED to export table '{name}': {exc}", file=sys.stderr)
            failures += 1

    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
