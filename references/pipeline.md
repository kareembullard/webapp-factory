# Pipeline — CSV in, live app out

The end-to-end narrative. `~/.claude/skills/webapp-factory/SKILL.md` is the numbered, actionable version of this; read this doc first for the "why," that one for the "do this command."

```
   source data                CSV                 index.html              live app
  (Airtable /    --adapter-->  in    --scripts-->  in a fresh   --push-->  at kareembullard
   markdown /                 data/                repo                    .github.io/<repo>/
   spreadsheet)
```

## 1. Intake

Before touching data, decide four things (SKILL.md step 0 walks through these as explicit questions):
- **Where's the data, and is it (or can it become) CSV?** CSV is the pipeline's contract — everything downstream assumes `data/*.csv`. If the source is Airtable, markdown tables, or something else, an adapter produces CSV first; nothing past that point knows or cares what the original source format was.
- **Privacy classification** — `real-data-public` / `features-only` / `fictional-mirror`. See `privacy-classification.md`. Decided before any data is fetched, not after.
- **Archetype** — real-data (entity/detail pages, cross-linking, edit-overlay) or seed-data (single state blob, flat tabs). See `app-anatomy.md`. Usually falls out of the classification: `real-data-public` → real-data archetype; the other two → seed-data archetype, though a `real-data-public` source with only one simple table can still choose seed-data if entity cross-linking doesn't apply.
- **Cross-app integrations wanted** — does this app need to read or be read by a sibling app's data? See `cross-app-cookbook.md`. If yes, write-on-first-load is non-negotiable from the start.

## 2. Get CSVs

If the source isn't already CSV, run the relevant adapter:
- `scripts/adapters/airtable_export.py --base <id> --table <name> [--table <name> ...] --out data/` — Airtable → CSV.
- `scripts/adapters/md_table_export.py <source.md> --out data/` — markdown tables/bulleted lists → CSV, for System_Notes-style sources.

If neither fits, write CSV by hand or with a one-off script — the pipeline doesn't care how the CSV was produced, only that it exists and is clean.

## 3. Clean & validate

`scripts/validate_data.py data/` — applies every rule in `data-cleaning.md` and reports `NEEDS_REVIEW` / `WHITESPACE` / `POSSIBLE_DUPE` / broken-cross-ref findings. Fix at the source where the rules say to fix at the source (not just in the CSV). Re-run until clean or until remaining findings are explicitly accepted with a documented reason.

## 4. Scaffold

`scripts/scaffold_app.py --repo <name>-web --title "<Display Name>" --archetype real-data|seed-data` — creates `repos\<name>-web\` from `templates/app-skeleton.html` with the chosen archetype's region kept (the other stripped), `CURRENT_REPO` filled in, storage-key prefix set, the current nav block injected, a `data/` folder (real-data) or nothing (seed-data), and a README stub from the matching template.

## 5. Generate the data block

`scripts/csv_to_datablock.py data/ --into repos\<name>-web\index.html` — reads the validated CSVs, applies the dedup-by-suffix rule, and writes (or replaces) the `const DATA = [...]` block between `// <kb-data>` / `// </kb-data>` markers in the skeleton. Never hand-edit this block afterward — if the data needs to change, fix the CSV and regenerate.

## 6. Build features

This step is still human/agent judgment, not scripted — the point of the framework is to make everything *around* this step fast and consistent, not to auto-generate UI. Reference `app-anatomy.md` for the archetype's expected shape (routing, render functions, helpers) and `cross-app-cookbook.md` if integrations were scoped at intake.

## 7. Test

`scripts/check_js.py repos\<name>-web\index.html` (syntax) then a functional test built from `templates/test-template.js` against `lib/harness.js` (behavior). See `qa-gates.md` for required coverage.

## 8. README

Fill in `templates/README.real-data.md` or `templates/README.seed-data.md` — live URL, provenance/disclaimer, run-locally, screenshot.

## 9. Publish

Invoke the `push-to-github` skill (see `publishing.md` for the webapp-suite-specific extras: always public, always enable Pages). **Stop-and-ask gate** — a new public repo is a real published action; confirm with the human first, every time, regardless of privacy classification.

## 10. Register

Add the new app to `apps.json`. Run `scripts/update_nav.py --dry-run`, review the diff across every registered repo, then on explicit confirm `--write --push` to update the nav everywhere in one run. See `scripts/update_nav.py` for the adopt-markers one-time step needed on repos that predate this framework.

## 11. Report back

Summarize: what was built, its classification and archetype, what was tested, the live URL, and anything explicitly skipped or deferred (unclean data rows accepted, sync-back pending, etc. — see `qa-gates.md` gate 7).
