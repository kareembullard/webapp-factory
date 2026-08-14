# Publishing

This framework generates and tests the app locally; the actual GitHub push is handled by the existing **push-to-github** Claude Code skill (`~/.claude/skills/push-to-github/SKILL.md`) — don't duplicate that logic here. This doc records the webapp-suite-specific extras that skill doesn't know about on its own.

## Before invoking push-to-github

- All QA gates in `qa-gates.md` pass.
- Privacy classification (`privacy-classification.md`) has been decided and, for anything other than `real-data-public` with prior blanket approval, the human has explicitly confirmed this specific app is OK to publish. **This is a stop-and-ask gate, not a default** — creating a new public repo is a real, externally-visible action.

## Repo-specific notes for push-to-github

- **Visibility:** public, matching every other app in the suite (GitHub Pages requires public on the free plan anyway, and the whole suite is intentionally public-portfolio).
- **Description:** one line, matches the README's one-liner.
- **GitHub Pages:** always enable — every app in this suite is meant to be live at `kareembullard.github.io/<repo>/`, not just source-available.
- **Entry point:** `scaffold_app.py` always names the entry file `index.html` at repo root, so push-to-github's "check for a root index.html" step should pass without needing a redirect stub.

## The real `gh` CLI on this machine

`gh` on PATH may be shadowed by an unrelated Python package's shim. The known-good binary:
```
C:\Program Files\GitHub CLI\gh.exe
```
Verify with `"$GH" --version` — the real one prints `gh version X.Y.Z (YYYY-MM-DD)` with a `github.com/cli/cli` release URL. push-to-github's SKILL.md already covers locating this; just be aware if you're scripting `gh` calls directly instead of going through that skill.

## After publish — register in the nav

Publishing a new app is not complete until it's discoverable:
1. Add it to `apps.json` (repo, name, group).
2. Run `scripts/update_nav.py --dry-run` and review the diff across all registered repos.
3. On confirm, `update_nav.py --write --push` commits and pushes the updated nav block to every repo in one run (see `scripts/update_nav.py`'s own docstring for the exact flags — this always requires an explicit confirm before the push step, never runs unattended).
4. If the app should also appear on the portfolio hub (`kareembullard.github.io`)'s app-grid cards (richer than the nav — has a description and icon/screenshot), that's currently a manual addition to the hub repo's `APPS` object — `update_nav.py` only manages the `KB_APPS` nav dropdown, not the hub's card grid. A future version of this framework could extend it to also sync the hub; noted here so it isn't forgotten, not built in v1.

## GitHub Pages propagation

First-time Pages builds can take a minute or two to go live after `gh api repos/<owner>/<repo>/pages -X POST` — don't be alarmed by an initial 404, and don't repeat the API call.
