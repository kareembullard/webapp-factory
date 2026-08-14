# App anatomy — the two archetypes

Every app in the suite is a single `index.html` — no build step, no bundler, no framework. This is deliberate: it means `git clone` + open in a browser (or GitHub Pages) is the entire deployment story, and any future editor (human or agent) can read the whole app in one file. `scripts/scaffold_app.py` generates from `templates/app-skeleton.html`, which contains both archetypes below as marked regions; the scaffolder keeps one and strips the other.

Reference apps (read these when in doubt — they're the ground truth this doc was extracted from):
- Real-data archetype: `repos\systems-catalog-explorer-web\index.html`
- Seed-data archetype: `repos\learning-hub-web\index.html`

## Shared shell (identical in both archetypes)

- **Nav/theme block** — `templates/nav-block.html`, inserted first thing in `<body>`. `kb-app-nav` div + an IIFE handling theme toggle (`kb-theme` localStorage key) and the Apps dropdown (`KB_APPS`, generated from `apps.json` — see `scripts/update_nav.py`). Self-hides when framed in an iframe (`window.self !== window.top`).
- **Theming** — CSS custom properties on `:root` for light mode, overridden under `@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { ... } }` for system-dark, and again under `:root[data-theme="dark"] { ... }` so the manual toggle wins in both directions. Never define a color only inside a media/attribute block.
- **Storage key convention** — every localStorage key is namespaced `<repo-name>:<slice>`, e.g. `learning-hub-web:data`, `systems-catalog-explorer-web:edits`, `systems-catalog-explorer-web:crosslinks`. This namespacing is what makes cross-app reads safe (see `cross-app-cookbook.md`) — sibling apps share one browser origin (`kareembullard.github.io`), so key collisions would be silent data corruption.
- **Shared UI helpers** (copy-in snippets, documented in `lib/ui-helpers.md` since apps are single-file and can't import them): `pillGroup`, `tag`, `emptyMsg`, `renderEditToolbar` (Export JSON / Import JSON / Reset), `structuredCloneish`, `nextId`.
- **Test harness** — `lib/harness.js`, a Node DOM-stub (no real browser/JSDOM dependency) used to functionally verify every app before commit. See `qa-gates.md`.

## Archetype A — real-data

Use when the classification is `real-data-public` (see `privacy-classification.md`) and the source has enough structure to support entity/cross-reference pages.

**Persistence: immutable baked-in data + localStorage edit-overlay.**
- The generated data block (`const SYSTEMS = [...]`, or whatever the app calls it) is treated as read-only ground truth — never mutated in place.
- User edits go into a separate overlay key (`<repo>:edits`), keyed by entity id, storing only the changed fields.
- An `effectiveX()` function merges overlay onto baked-in data at render time: `function effectiveSystems() { return SYSTEMS.map(s => ({ ...s, ...(edits[s.id] || {}) })); }`. This is the single most reusable idea in the pattern — it lets a user "edit" a page without ever losing the ability to regenerate from source.
- A parallel `<repo>:crosslinks` key can hold *additional* undirected edges the user adds between entities beyond what the source data encoded, keyed by a canonical pair string (`pairKey(a, b)` sorting the two names so `"Tool|Use Case"` and `"Use Case|Tool"` collide to the same key).

**Routing: entity/detail hash routing.**
- `#/<entity-plural>` (list), `#/<entity-singular>/<id>` (detail), `#/<entity-singular>/<id>/edit` (edit mode as a route segment, not separate state).
- `render()` is a flat if-chain over routes, parsed via `parseRoute()` splitting `location.hash`.
- **Generic-by-kind pattern** for secondary entity types that share behavior (Tool, Use Case, Data all behave the same way relative to Systems): one `renderXrefDetail(kind, name, systemsFinder, editing)` + one `renderXrefEditForm(kind, name, systemsFinder)`, driven by a `KIND_CONFIG` lookup table rather than three near-duplicate functions. Reach for this whenever a source has 2+ secondary entity types that cross-reference the same primary entity.

**Cross-linking:** every reference is bidirectional. If a System lists a Tool, the Tool's own page must show that System back. Implement via derived reverse-lookup functions computed from the primary data (`systemsUsingTool(name)`), not stored twice.

**Data shipped in repo:** `data/*.csv` — the raw exported tables, committed alongside the generated `index.html`. This is what makes the app's data provenance checkable and regeneratable; never ship the generated JS without also shipping the CSVs it came from.

**README:** `templates/README.real-data.md` — provenance section (raw vs. curated, explicit note if the shipped data is a *curated superset* of the raw source, sync-back note).

## Archetype B — seed-data

Use when the classification is `features-only` or `fictional-mirror`.

**Persistence: single mutable state blob + write-on-first-load.**
- One `STORAGE_KEY` (e.g. `learning-hub-web:data`) holding the entire app state as one JSON blob (`{ items: [...], user: {...}, stats: {...} }`).
- `const SEED = {...}` — the fictional or empty starting data.
- `loadState()`: read `STORAGE_KEY`; if missing, malformed, or shape-mismatched (validate the top-level keys exist), fall back to a fresh clone of `SEED` **and persist it immediately** via `persistSeed()` — this write-on-first-load step matters because sibling apps reading this app's data via `cross-app-cookbook.md` need something to read the very first time this app is opened, not only after the user's first edit.
- `saveState()` / `resetState()` round out the trio. `structuredCloneish(o)` (`JSON.parse(JSON.stringify(o))`) is the cloning helper used throughout.
- An id allocator (`nextIdCounter` seeded from `Math.max(...state.items.map(i => i.id)) + 1`, `nextId()`) avoids id collisions across seed data and user-added records.

**Routing: flat tab routing.** `goRoute(route)` sets the hash; `render()` reads the first hash segment (default to a home tab), toggles nav `.active` classes, dispatches to one of a handful of `renderX()` functions, then always calls `renderEditToolbar()`. No detail-page segment — pages are top-level tabs (Dashboard, Library, Progress, Profile, etc.), not per-entity.

**README:** `templates/README.seed-data.md` — explicit disclaimer section ("portfolio demo, not a production product… all data shown is fictional sample data" or "features-only, no real data shipped").

## Escape hatch — when an app outgrows single-file

`repos\BUILD_NOTES.md` documents a different build path used for a few apps (pm-dashboard, portfolio-dashboard, king-gemini-os) that grew past what's comfortable as one hand-edited HTML file: Vite 6 + `@vitejs/plugin-react`, built with `--base ./`, producing both a `dist/` (GitHub Pages-ready, needs a server — ES modules are blocked on `file://`) and a `<app>-standalone.html` (via `vite-plugin-singlefile`, double-click-runnable).

This framework's pipeline targets the single-file no-build pattern by default. If a scaffolded app's feature set genuinely outgrows single-file (component count, state complexity), that's a deliberate escalation, not something to attempt silently — flag it to the human before switching build paths, and note the known gotchas from BUILD_NOTES.md if you do (duplicate default exports, two component trees existing in the same repo, missing `@vitejs/plugin-react` in devDependencies from certain export tools).
