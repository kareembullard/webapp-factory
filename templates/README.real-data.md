# {{REPO}}

**Live:** https://kareembullard.github.io/{{REPO}}/

{{DESCRIPTION}}

## What it is

- Single-file GitHub Pages app, no build step — everything is in `index.html`.
- Real data, reviewed and approved for public sharing (see `data/` and the provenance section below).
- Edits you make are stored in your browser only (`{{REPO}}:edits`, an overlay on top of the baked-in data — your changes are never lost by regenerating the app, and the original data is never mutated).
- Dark/light theme, shared nav across the app suite at kareembullard.github.io.

## Data provenance

- **Raw source:** the CSVs in `data/` are the exported source tables this app's data was built from.
- **Curated data:** the `DATA` array embedded in `index.html` <!-- If this app's data is a curated superset of the raw links/tables (i.e. some connections were added or fixed by hand beyond what the raw export contained), say so explicitly here, and roughly how much (e.g. "21 of N systems had raw cross-references; the rest were curated by hand"). If it's a straight 1:1 generation from the CSVs via csv_to_datablock.py, say that instead. Never leave this ambiguous. -->
- **Regenerating:** `python ../webapp-factory/scripts/csv_to_datablock.py ...` (see that script's docstring for flat vs. relational mode) — never hand-edit the `DATA` array directly; fix the CSV (and the source, per data-cleaning rule 3) and regenerate.
- **Skipped data:** <!-- name anything from the source that was deliberately excluded, and why. If nothing was skipped, say "Nothing was excluded — this is the full source." -->

## Run locally

Open `index.html` directly in a browser — no server, no build step required.

## Screenshot

_(placeholder — add a screenshot once the app has real content to show)_
