# Cross-app integration cookbook

Every app in the suite lives at `kareembullard.github.io/<repo>/` — same origin, so any app can read a sibling's localStorage directly. No servers, no APIs, no build-time coupling. This document is the pattern, extracted from four real integrations built this way: pm-dashboard↔portfolio-dashboard, wbs-portfolio→sprint-planner-web, asset-hub-web↔product-income-calculator-web, rss-feed-reader-web→learning-hub-web, and quick-capture-web→journal-web.

## Precondition: write-on-first-load

A sibling app can only read data that has actually been written to localStorage. If App B's `loadState()` only writes on the user's first *edit* (not first *load*), then App A reading App B's key before the user has ever touched App B will find nothing — even though App B "has" seed data conceptually.

**Fix:** every app's `loadState()` must persist its `SEED` to localStorage immediately on first visit, via a `persistSeed(seeded)` helper called from the missing/malformed/shape-mismatch branches — not only after the user's first save. See `app-anatomy.md`'s seed-data archetype section for the exact shape.

This is a one-line fix (`persistSeed(seeded); return seeded;` instead of `return seeded;`) but it's easy to miss when scaffolding an app that doesn't yet need to be a data *source* for anything else — build it in from the start via `scripts/scaffold_app.py`, don't retrofit it later.

## Pattern 1 — opt-in live link (record-level reference)

One app's record carries a field pointing at a specific record in a sibling app; rendering reads the sibling's localStorage live and shows a status tag.

**Example:** asset-hub-web's assets can carry `linkedProduct: "<product-id>"`; `product-income-calculator-web`'s catalog is read via `readProductCatalog()`, and if the linked product resolves, the asset row shows a `🔗 $6,000/yr` tag with live pricing. If the product doesn't resolve (sibling app never opened in this browser), no tag renders — no error, no broken link, just absence.

**Shape:**
```js
// In the READING app:
function readLinkedX() {
  try {
    const raw = localStorage.getItem("sibling-repo-web:data");
    if (!raw) return null;
    const data = JSON.parse(raw);
    if (!data || !Array.isArray(data.things)) return null; // shape-check, not just existence
    return data;
  } catch { return null; }
}
```
Render code checks `readLinkedX()` for null and shows either the live tag or nothing — never a broken-looking placeholder.

**Reverse direction (optional):** the sibling app can show its own "X asset built" indicator by reading the *other* app's data the same way — see product-income-calculator-web's `assetExistsForProduct(productId)` reading `asset-hub-web:data`.

## Pattern 2 — import picker (bulk pull with dedup)

A full-page picker lists importable records from a sibling app (filtered to exclude already-imported ones), with checkboxes, a "Cancel" / "Import selected" action pair, and a return route.

**Example:** `learning-hub-web`'s "Import from RSS Reader" picker reads `rss-feed-reader-web:data`, filters to `isSaved && !alreadyImported.has(id)`, and on import creates library items carrying a `sourceArticleId` back-reference.

**Shape:**
```js
function openXImportPicker() {
  const siblingData = readLinkedX();
  if (!siblingData) {
    // fallback message — see Pattern 3
    return;
  }
  const alreadyImported = new Set(state.items.filter(i => i.sourceXId).map(i => i.sourceXId));
  const importable = siblingData.things.filter(t => !alreadyImported.has(t.id));
  // render a .checklist of importable, each with a checkbox
  // "Import selected" pushes new records carrying sourceXId, then saveState() + goRoute back
}
```
`.checklist` CSS (used identically across sprint-planner-web, wbs-portfolio, learning-hub-web, journal-web): `max-height: 300px; overflow-y: auto; border: 1px solid var(--border); border-radius: var(--radius); padding: .5rem .7rem; background: var(--bg);`

**Write-back on completion (optional):** if completing an imported record in the destination app should update the source record (e.g. marking an imported article "completed" marks it `isRead: true` back in rss-feed-reader-web), write a `markSourceXDone(sourceId)` helper that reads the sibling's key, mutates the specific record, and writes the whole blob back. Wire it into the destination's save handler: `if (existing && existing.sourceXId && status === "completed") markSourceXDone(existing.sourceXId);`

**Merge-into-existing variant:** journal-web's Quick Capture importer merges captured text into an *existing* journal entry for the same date if one exists, rather than always creating a new record — check for a natural key match (date, in that case) before deciding create-vs-merge.

## Pattern 3 — fallback message (sibling never opened)

Every read of a sibling app's data must handle the "never opened in this browser" case explicitly and legibly:

> "\<Sibling App Name\>'s data hasn't loaded in this browser yet — open \<sibling-repo\> once (same browser) and come back."

Never show a blank list with no explanation, and never throw. This is the single most-tested case in every cross-app integration's functional test (see `qa-gates.md`) — write it first.

## Choosing a pattern

| Situation | Pattern |
|---|---|
| One record should visibly reference exactly one record elsewhere | Opt-in live link |
| A user wants to pull several records from another app into this one, once | Import picker |
| Either pattern, when the sibling might not have been opened yet | Always pair with the fallback message |

## Naming conventions to keep consistent

- Read helper: `readLinkedX()` (returns the sibling's parsed data or `null`)
- Back-reference field: `sourceXId` / `linkedX` (singular, camelCase, ends in the sibling's entity name)
- Import entry point: `openXImportPicker()`
- Write-back helper: `markSourceXDone(id)` or similarly named for whatever "done" means in that pair
