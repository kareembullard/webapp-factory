# Airtable sync-back (manual, v1)

**This framework is CSV-first.** Its pipeline scripts (`csv_to_datablock.py`, `validate_data.py`, `scaffold_app.py`, `update_nav.py`) know nothing about Airtable — they read and write CSV files. Airtable is one *optional* way to produce a CSV (`scripts/adapters/airtable_export.py`), not a dependency of the pipeline itself. This keeps the framework usable for data that never touches Airtable at all (spreadsheets, markdown tables, exports from other tools).

Sync-back — pushing curation improvements made while building an app (fixed typos, deduped entities, newly-discovered cross-links) back to the *original* Airtable base so all copies agree — stays a **documented manual step**, not a script, for v1. Reasons:
1. It's a write to a real, personal Airtable workspace — the blast radius of a scripting mistake is your actual data, not a generated app.
2. It's infrequent relative to the rest of the pipeline (curation happens once per app build, not per-run).
3. Automating it well needs careful dedup/merge logic (a curated CSV row vs. the live Airtable record it came from) that isn't worth building until this has been done manually a few more times and the real shape of the problem is clear.

## When to sync back

Whenever building an app surfaces a concrete improvement to the *source* data — not the generated app's copy of it:
- A duplicate entity that should be merged at the source (e.g. "Excel" and "Microsoft Excel" are the same tool).
- Trailing whitespace/newline in a source field (`Mem.Ai\n`).
- A cross-link that logically exists but wasn't recorded in the source base.
- A typo or truncated field caught during `validate_data.py`'s review pass.

## How (via the Airtable MCP connector)

1. Identify the exact base, table, and record(s) — use `search_bases` / `list_tables_for_base` / `get_table_schema` to confirm you're targeting the right field IDs before writing anything.
2. Use `update_records_for_table` (or `create_field`/`update_field` if a schema change is needed) to apply the fix directly in Airtable.
3. Re-run the export adapter (`scripts/adapters/airtable_export.py`) to regenerate the CSV from the now-corrected source, confirming the fix round-tripped.
4. Re-run `csv_to_datablock.py` if the app's data block needs regenerating from the corrected CSV.

## What NOT to do

- Don't sync back speculative or uncertain fixes — if you're not sure a "duplicate" really is one, leave it as a `POSSIBLE_DUPE` warning (see `data-cleaning.md`) for the human to resolve, don't merge it in Airtable on a guess.
- Don't treat sync-back as required before publishing the app — the app can ship with the curated CSV even if the upstream fix hasn't landed yet; just note in the README or commit message that sync-back is pending (see `qa-gates.md` gate 6).
- Don't build a general Airtable write tool as a side effect of "just fixing this one thing" — if sync-back starts happening often enough to want automation, that's a deliberate future addition to this framework (`scripts/sync_back.py`), not something to improvise inline.
