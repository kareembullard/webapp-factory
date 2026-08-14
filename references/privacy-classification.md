# Privacy classification

Every app built through this framework gets exactly one classification, decided at intake (SKILL.md step 0) **before** any data leaves its source. This is the single most consequential decision in the pipeline — it determines what's allowed to be public, what the README has to disclose, and whether a stop-and-ask gate fires before publish.

Classification is recorded in `apps.local.json` (gitignored — see `apps.local.json.example`), never in the public `apps.json`.

## The three classes

### 1. `real-data-public`

Real data from a real source, reviewed and approved for public sharing.

- **Example:** systems-catalog-explorer-web — 72 real personal systems from an Airtable base, explicitly approved for public sharing after review.
- **Requirements:** the human must explicitly approve public sharing of this *specific* data — don't infer approval from "well, it's not that sensitive." Ship raw CSVs in `data/` with a README provenance section. See `app-anatomy.md` for the real-data archetype's edit-overlay + cross-linking pattern.
- **Precedent decisions logged in `WEBAPP_UPGRADE_PLAN.md`:** text expansions (snippet-launcher) approved public; real product pricing (income calculator) approved public.

### 2. `features-only`

The app and its features are real and useful; the *data* is not published, because it's perishable, low public value, or simply not something worth exposing (a grocery list, a private capture stream).

- **Examples:** food-inventory-web, quick-capture-web.
- **Requirements:** ship the working app with empty or trivial default state (or nothing at all), plus CSV/JSON import-export so the real data can be loaded locally without ever being committed. No `data/` folder of real records in the repo.

### 3. `fictional-mirror`

The app models a real, sensitive personal data source (schema, structure, field names) but is seeded **entirely with fabricated data** — because the real records themselves are too personal to publish, even though the *pattern* (a journal, a habit tracker, a wellness log) is worth showcasing.

- **Example:** journal-web — modeled on a real Airtable Journal base (40+ habit checkboxes including quit-smoking/quit-drinking tracking, mood ratings, weekly/monthly reviews), but every entry in the shipped app is fictional. The habit list itself was also generalized — two of the most personally-identifying real habits were replaced with generic wellness habits rather than reproduced verbatim, because the point is to demonstrate the *pattern*, not mirror the user's private struggles.
- **Requirements:**
  - **Fetch schema only, never real records.** When exploring a candidate source (e.g. via the Airtable MCP connector), call `list_tables_for_base` / `get_table_schema` — never `list_records_for_table` on a fictional-mirror candidate.
  - The build must explicitly ask the human to confirm "fictional data only" before writing a single seed record — this is a stop-and-ask gate, not a default.
  - Consider softening or generalizing individual fields that are unusually personally-identifying, even within a fictional-mirror app — the goal is "the same *kind* of app," not "the same specific private facts with the names changed."
  - README carries an explicit disclaimer section (see `templates/README.seed-data.md`) — "portfolio demo, not a production product, fictional sample data."

## Decision guide

| Question | If yes → |
|---|---|
| Is this specific data explicitly approved by the human for public sharing? | `real-data-public` |
| Is the *app* worth building but the *data* perishable/private/low-value? | `features-only` |
| Does the source contain personally sensitive real records (health, habits, finances, relationships) but the *pattern* is worth showcasing? | `fictional-mirror` |
| None of the above / genuinely unsure | **Stop and ask the human** — do not guess |

## What NOT to do

- Do not default to `real-data-public` because a source "seems fine." Explicit approval, every time, for every distinct source.
- Do not build a `fictional-mirror` app by lightly obfuscating real records (e.g. changing a few words) — generate genuinely fictional content that follows the schema's shape, not the source's actual entries.
- Do not mix classes within one app (e.g. real habit names but fictional entries) without calling that mixture out explicitly in the README — a reader should never have to guess which parts are real.
