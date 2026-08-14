# webapp-factory

A CSV-first framework for turning structured data into small, single-file GitHub Pages webapps — the toolkit behind [kareembullard.github.io](https://kareembullard.github.io)'s suite of ~22 apps, extracted into a reusable pipeline after building enough of them by hand to see the repeatable shape.

```
   source data                CSV                 index.html              live app
  (Airtable /    --adapter-->  in    --scripts-->  in a fresh   --push-->  at kareembullard
   markdown /                 data/                repo                    .github.io/<repo>/
   spreadsheet)
```

No build step, no bundler, no framework in the output — every generated app is one `index.html` file, styled with CSS custom properties for light/dark, persisted via `localStorage`, and wired into a shared cross-app navigation bar. The framework's job is to make getting *to* that file fast, consistent, and tested — not to change what the file itself is.

## Why CSV-first

Airtable is one way to produce structured data; it isn't the only one, and this framework doesn't assume it. Every pipeline script (`csv_to_datablock.py`, `validate_data.py`, `scaffold_app.py`, `update_nav.py`) reads and writes CSV — nothing downstream of "get a CSV" knows or cares whether that CSV came from Airtable, a spreadsheet, or a hand-parsed markdown table. `scripts/adapters/` holds optional converters (`airtable_export.py`, `md_table_export.py`) that produce CSV from other formats; they're the only place Airtable-specific code lives.

## Quick start

```
python scripts\validate_data.py data\
python scripts\scaffold_app.py --repo my-new-app-web --title "My New App" --archetype seed-data --description "..." --out ..\
python scripts\csv_to_datablock.py data\items.csv --var DATA --title-field name --into ..\my-new-app-web\index.html
python scripts\check_js.py ..\my-new-app-web\index.html
```

The full step-by-step SOP — including the privacy classification and archetype decisions that come before any of this — lives in the paired Claude Code skill at `~/.claude/skills/webapp-factory/SKILL.md`, and in narrative form at `references/pipeline.md`.

## Two archetypes

- **real-data** — a baked-in, immutable data array plus a localStorage edit-overlay; entity/detail hash routing; bidirectional cross-linking between entity types. For real data explicitly approved for public sharing. See `references/app-anatomy.md`.
- **seed-data** — a single mutable state blob, write-on-first-load seeding, flat tab routing. For features-only builds (real features, no real data shipped) or fictional-mirror builds (a real schema, entirely fictional content).

Which one applies follows from a privacy classification decision made at intake — see `references/privacy-classification.md`.

## Layout

```
apps.json                  minimal public app registry (drives the shared nav)
apps.local.json.example    shape of the gitignored private registry overlay
templates/                 app-skeleton.html, nav-block.html, README templates, test template
lib/                       harness.js (DOM-stub test harness), ui-helpers.md (copy-in snippets)
scripts/                   csv_to_datablock.py, validate_data.py, scaffold_app.py, update_nav.py,
                            check_js.py, adapters/ (airtable_export.py, md_table_export.py)
references/                the 8 reference docs — pipeline, data-cleaning, privacy-classification,
                            app-anatomy, cross-app-cookbook, qa-gates, publishing, sync-back
```

## Status

Built and verified against the real app suite: `csv_to_datablock.py`'s relational mode round-trips correctly against `systems-catalog-explorer-web`'s live data (where raw source links exist — the live app's data is a documented curated superset beyond that); `scaffold_app.py` + `csv_to_datablock.py` together produce a fully working, tested app from a sample CSV with zero manual edits to the generated HTML; `update_nav.py`'s adopt-then-diff-then-write pipeline was verified end-to-end against all 22 real repos in a dry-run-and-revert pass, confirming zero drift between `apps.json` and the live nav.

Not yet built: automated Airtable sync-back (`references/sync-back.md` documents the manual procedure); syncing a new app onto the portfolio hub's card grid is still a manual step (`update_nav.py` manages the nav dropdown only).
