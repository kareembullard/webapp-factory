# Data cleaning rules

Applied by `scripts/validate_data.py`, and manually if a source hasn't been run through it yet. Extracted from real problems hit importing the System_Notes corpus and various Airtable tables (see `WEBAPP_UPGRADE_PLAN.md` in the main repos folder for the original incident notes).

## Rule 1 — never silently drop broken records

Rows with `nan` names, `#NAME?` formula-error artifacts, or truncated content ending in `...` must be **flagged**, not published half-complete and not silently skipped.

- `validate_data.py` reports these as `NEEDS_REVIEW` rows in its output, with the row number and source file.
- The build does not proceed past `validate_data.py` while `NEEDS_REVIEW` rows exist, unless the human running the pipeline explicitly accepts them (`--allow-review-rows`, which requires a `--reason` string that gets written into the app's README under a "Known gaps" note).
- Never publish name-only stubs for content you don't have — either get the real content or leave the record out and declare it skipped (see `qa-gates.md`).

## Rule 2 — dedupe by suffixing, not dropping

When a source has genuine duplicate titles (e.g. multiple "Markdown Converter" bots, or repeated shortcut names across categories), **keep all of them** and disambiguate with a suffix: `Markdown Converter`, `Markdown Converter (2)`, `Markdown Converter (3)`.

- Never silently drop a "duplicate" without checking the body/content actually is identical — titles collide more often than content does.
- `csv_to_datablock.py` applies this automatically: it tracks seen titles per category and appends `(N)` to the Nth+ occurrence.

## Rule 3 — fix whitespace and casing upstream, not just in the export

Trailing whitespace/newlines in source names (`Mem.Ai\n`, `Instagram\n`, `Photoleap\n`) and inconsistent duplicate entities (`Excel` vs `Microsoft Excel`, `Power Bi` vs `Microsoft Power BI`) must be fixed **at the source** (the Airtable base, the markdown file) — not patched only in the CSV export or the generated JS.

Why: if you only fix it downstream, every future export reintroduces the bug, and any other app reading the same source inherits the same mess. `validate_data.py` flags these as `WHITESPACE` / `POSSIBLE_DUPE` warnings pointing at the source, not just the CSV.

- `POSSIBLE_DUPE` detection: case-insensitive, whitespace-trimmed name collision between two distinct rows — surfaced as a warning to review, not auto-merged (auto-merging can be wrong; a human should confirm two things are actually the same entity).

## Rule 4 — cross-reference integrity

If an app has cross-linking (real-data archetype — see `app-anatomy.md`), every reference from one entity to another must resolve. `validate_data.py --check-refs` walks all named references in a data block (e.g. a System's `tools: [...]` list) and confirms each name exists in the corresponding source table. Broken references are reported, not silently rendered as dead links in the app.

## Rule 5 — declare what's skipped

If a source column, sheet, or record set was deliberately excluded from a build (privacy, low value, not yet reviewed), say so explicitly in the app's README under "Data provenance" (real-data template) — never let an app quietly present itself as a complete copy of a source it only partially imported.

## Quick checklist before running `csv_to_datablock.py`

- [ ] `validate_data.py <csv-dir>` run, zero unreviewed `NEEDS_REVIEW` rows
- [ ] `POSSIBLE_DUPE` warnings reviewed — real dupes fixed at source, false positives noted
- [ ] Cross-refs check clean (real-data archetype only)
- [ ] Anything intentionally excluded is written down for the README
