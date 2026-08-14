# QA gates — standing checkpoints, no exceptions

Every app built through this framework passes all of these before it's committed, and again before it's pushed. Extracted verbatim in spirit from `WEBAPP_UPGRADE_PLAN.md`'s "Standing checkpoints" section, expanded with the specific commands this framework provides.

## 1. Data validated against source

`scripts/validate_data.py <data-dir>` must run clean (or with explicitly accepted+documented review rows — see `data-cleaning.md`) before `csv_to_datablock.py` generates the embedded JS. Never hand-write or hand-edit a generated data block; regenerate from CSV if something needs to change.

## 2. Syntax check

`scripts/check_js.py <app-dir>/index.html` — extracts every inline `<script>` block via regex, concatenates them, and runs `node --check` against the result. Catches typos and syntax errors before you ever open a browser. One command, always run before the functional test (a syntax error will make the functional test's `new Function(...)` call throw a much less legible error).

## 3. Functional test via the DOM-stub harness

Every app gets a test script built from `templates/test-template.js`, using `lib/harness.js` (`fakeEl`, `makeRegistry`, `makeDocWindow`). No real browser, no JSDOM dependency — the harness is a hand-rolled minimal DOM stub proven across ~10 apps this session.

**Minimum coverage for every app:**
- Fresh load: seed persists to localStorage (write-on-first-load — see `cross-app-cookbook.md`), initial render succeeds for every top-level route.
- Every form: fill fields, save, assert the resulting state shape is correct (right fields set, right types).
- Every list view: filters/search actually filter (assert count before/after, not just "it didn't crash").
- Every cross-app integration (if any): both the happy path (sibling data present, import/link works, dedup on re-open) and the fallback path (sibling never opened — see cookbook Pattern 3) must be exercised.
- Delete flows: confirm the record is actually gone from state, not just that the button didn't error.

**Known harness limitations (documented, not bugs to chase):** elements created via `innerHTML`/`insertAdjacentHTML` string parsing don't get their own `_textContent`; check `_className` or the *parent's* `_innerHTML` string instead when testing markup-string-inserted children. `document.querySelectorAll` at the top-level `document` (not a specific element) is stubbed to always return `[]` — if a feature needs global `document.querySelectorAll`, either register the elements you need in `makeRegistry` and query them via `getElementById`, or hand-build a minimal fake `document` object for that one test the way `test_hub_search.js` did for the portfolio hub's search feature.

## 4. Secrets scan before every commit

```
git diff --cached | grep -iE "AIza[A-Za-z0-9_-]{20,}|gho_[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}"
```
Run after `git add`, before `git commit`. A hit doesn't automatically mean a real secret, but it always means stop and look at the actual file content before proceeding.

Also `git status` after any broad `git add` — review exactly what's staged. Never trust that only the files you meant to touch got added, especially in a repo (like `project-showcase`) that has pre-existing untracked files you didn't create.

## 5. README completeness

Every app's README (from `templates/README.real-data.md` or `templates/README.seed-data.md`) must state: what it is, the live URL, data provenance (raw vs. curated, or the disclaimer for seed-data apps), how to run locally, and a screenshot (or an explicit placeholder if none exists yet).

## 6. Sync-back declared or performed

If the app's classification is `real-data-public` and curation improved on the source (fixed a typo, deduped an entity, added a cross-link that should exist upstream too), either perform the sync-back (see `sync-back.md`) or explicitly note in the README/commit message that sync-back is pending and why.

## 7. Skipped data always declared

If any column, table, sheet, or record subset from the source was deliberately excluded, it must be named in the README's provenance section — "X was not imported because Y." Silent partial imports that read as complete copies are not acceptable.

## Pre-push checklist (condensed)

- [ ] `validate_data.py` clean
- [ ] `check_js.py` passes
- [ ] Functional test passes (fresh-load, every form, every list filter, every cross-app path incl. fallback, every delete)
- [ ] Secrets grep on staged diff — clean
- [ ] `git status` reviewed — only intended files staged
- [ ] README has all five sections + is accurate
- [ ] Sync-back done or explicitly deferred with a reason
- [ ] Any skipped data is named in the README
