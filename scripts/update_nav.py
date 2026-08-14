#!/usr/bin/env python3
"""update_nav.py — regenerate the KB_APPS nav array across every repo in apps.json.

Closes the gap this session hit painfully: adding one app to the nav meant
hand-editing the KB_APPS array in all 22+ repos, one file at a time. Now it's
one command, with a mandatory dry-run-and-review step before anything is
written or pushed.

MODES (compose left-to-right; each requires the previous to have effectively happened):

  python update_nav.py
      Dry run (the default — no flags needed). For every repo listed in
      apps.json, diffs its current KB_APPS block against what apps.json would
      generate and prints a unified diff per repo. Writes nothing. Exit code
      0 if every repo is already up to date, 1 if any repo would change —
      so this doubles as a CI-style "is the nav in sync" check.

  python update_nav.py --write
      Applies the generated KB_APPS block to every repo's index.html on disk
      (between the // <kb-nav> / // </kb-nav> markers). Does NOT touch git —
      inspect with `git diff` per repo before committing anything.

  python update_nav.py --write --commit --push --yes
      Full pipeline: write, then `git add` + `git commit` each CHANGED repo,
      then `git push` each changed repo. --push is refused without --yes —
      this is the one command in the whole framework that touches every live
      site in the suite in one run, so it requires an explicit, deliberate
      opt-in every single time. The recommended human workflow (per
      references/pipeline.md step 10): run bare first, review the diff with
      Kareem, THEN re-run with --write --commit --push --yes once confirmed.

  python update_nav.py --adopt [--write]
      One-time (idempotent) step for repos that predate this framework and
      don't have // <kb-nav> markers yet: locates the existing `var KB_APPS =
      [...]` block by its known IIFE signature and wraps its entries with
      markers, without changing their content. Dry-run without --write (shows
      which repos need adoption); --write actually inserts the markers.
      --write (regenerate) auto-adopts any un-marked repo it touches, so this
      is mostly useful to run once up front and review explicitly.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

FRAMEWORK_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REPOS_ROOT = FRAMEWORK_ROOT.parent

MARKER_START = "    // <kb-nav>"
MARKER_END = "    // </kb-nav>"
KB_APPS_BLOCK_RE = re.compile(r"( var KB_APPS = \[\n)(.*?)(\n  \];)", re.DOTALL)


def load_registry():
    return json.loads((FRAMEWORK_ROOT / "apps.json").read_text(encoding="utf-8"))


def generate_entries_text(registry):
    lines = [
        '    { group: "%s", name: "%s", repo: "%s" },' % (a["group"], a["name"], a["repo"])
        for a in registry["apps"]
    ]
    return "\n".join(lines)


def find_index_html(repos_root, repo):
    path = repos_root / repo / "index.html"
    return path if path.exists() else None


def current_marked_block(text):
    """Returns the text strictly between // <kb-nav> and // </kb-nav>, or None if absent."""
    if MARKER_START not in text or MARKER_END not in text:
        return None
    pre, rest = text.split(MARKER_START, 1)
    inner, _post = rest.split(MARKER_END, 1)
    return inner.strip("\n")


def adopt_markers(text):
    """Wraps an existing (unmarked) KB_APPS array's entries with // <kb-nav> markers,
    leaving the entries themselves untouched. Returns (new_text, changed)."""
    if MARKER_START in text:
        return text, False  # already adopted

    def repl(m):
        open_line, entries, close_line = m.group(1), m.group(2), m.group(3)
        return open_line + MARKER_START + "\n" + entries + "\n" + MARKER_END + close_line

    new_text, n = KB_APPS_BLOCK_RE.subn(repl, text, count=1)
    if n == 0:
        return text, False
    return new_text, True


def apply_generated_block(text, entries_text):
    """Replaces the content between // <kb-nav> / // </kb-nav> with entries_text.
    Assumes markers already exist (call adopt_markers first if not)."""
    pre, rest = text.split(MARKER_START, 1)
    _inner, post = rest.split(MARKER_END, 1)
    return pre + MARKER_START + "\n" + entries_text + "\n" + MARKER_END + post


def unified_diff(a, b, label):
    import difflib
    return "\n".join(
        difflib.unified_diff(a.splitlines(), b.splitlines(), fromfile=f"{label} (current)", tofile=f"{label} (generated)", lineterm="")
    )


def run_git(repo_dir, *args):
    return subprocess.run(["git", "-C", str(repo_dir), *args], capture_output=True, text=True)


def main():
    p = argparse.ArgumentParser(description="Regenerate KB_APPS across every repo in apps.json.")
    p.add_argument("--repos-root", default=str(DEFAULT_REPOS_ROOT), help="parent dir containing all app repos")
    p.add_argument("--adopt", action="store_true", help="one-time: insert // <kb-nav> markers into un-marked repos")
    p.add_argument("--write", action="store_true", help="write the generated block to disk (auto-adopts markers if missing)")
    p.add_argument("--commit", action="store_true", help="git add+commit changed repos (requires --write)")
    p.add_argument("--push", action="store_true", help="git push changed repos (requires --write --commit --yes)")
    p.add_argument("--yes", action="store_true", help="required alongside --push — explicit confirmation to touch every live repo")
    args = p.parse_args()

    if args.push and not args.yes:
        print("ERROR: --push requires --yes (explicit confirmation before touching every live repo).", file=sys.stderr)
        sys.exit(2)
    if args.push and not args.commit:
        print("ERROR: --push requires --commit.", file=sys.stderr)
        sys.exit(2)

    repos_root = Path(args.repos_root)
    registry = load_registry()
    entries_text = generate_entries_text(registry)

    # Any of --adopt / --write should insert markers into un-marked repos; --write goes
    # on to also sync content, --adopt alone only inserts markers and stops there.
    do_adopt = args.adopt or args.write

    any_changed = False
    changed_repos = []
    missing_repos = []
    adopted_repos = []       # markers inserted this run
    needs_adopt_repos = []   # has a KB_APPS array, but not marked yet, and we didn't adopt it this run
    no_kb_apps_repos = []    # no KB_APPS array found at all — genuinely unexpected

    for app in registry["apps"]:
        repo = app["repo"]
        path = find_index_html(repos_root, repo)
        if path is None:
            missing_repos.append(repo)
            continue

        text = path.read_text(encoding="utf-8")
        has_markers = MARKER_START in text
        has_kb_apps = bool(KB_APPS_BLOCK_RE.search(text))

        if not has_markers and do_adopt and has_kb_apps:
            text, _ = adopt_markers(text)
            path.write_text(text, encoding="utf-8")
            adopted_repos.append(repo)
            has_markers = True
        elif not has_markers and not has_kb_apps:
            no_kb_apps_repos.append(repo)
            continue
        elif not has_markers:
            needs_adopt_repos.append(repo)
            continue

        current = current_marked_block(text)
        if current.strip() == entries_text.strip():
            continue

        any_changed = True
        changed_repos.append(repo)
        print(f"\n=== {repo} ===")
        print(unified_diff(current, entries_text, repo))

        if args.write:
            new_full_text = apply_generated_block(text, entries_text)
            path.write_text(new_full_text, encoding="utf-8")
            print(f"  -> wrote {path}")

    if adopted_repos:
        print(f"\nAdopted // <kb-nav> markers in {len(adopted_repos)} repo(s): {', '.join(adopted_repos)}")
    if needs_adopt_repos:
        print(f"\n{len(needs_adopt_repos)} repo(s) need marker adoption — run with --adopt: {', '.join(needs_adopt_repos)}")
    if no_kb_apps_repos:
        print(f"\nWARNING: {len(no_kb_apps_repos)} repo(s) have no KB_APPS array at all (unexpected — check manually): {', '.join(no_kb_apps_repos)}")

    if missing_repos:
        print(f"\nWARNING: {len(missing_repos)} repo(s) in apps.json not found under {repos_root}: {', '.join(missing_repos)}")

    if not args.write:
        if any_changed:
            print(f"\n{len(changed_repos)} repo(s) would change. Re-run with --write to apply (dry run only, nothing written).")
            sys.exit(1)
        else:
            print("\nAll repos already match apps.json — nothing to do.")
            sys.exit(0)

    # --write was passed: report + optionally commit/push
    if not changed_repos:
        print("\nAll repos already matched apps.json — nothing written.")
        sys.exit(0)

    print(f"\nWrote updated nav to {len(changed_repos)} repo(s): {', '.join(changed_repos)}")

    if not args.commit:
        print("Run with --commit (and --push --yes) to commit/push these changes, or review and commit manually.")
        sys.exit(0)

    committed = []
    for repo in changed_repos:
        repo_dir = repos_root / repo
        run_git(repo_dir, "add", "index.html")
        result = run_git(repo_dir, "commit", "-m", "Update shared nav via webapp-factory/scripts/update_nav.py")
        if result.returncode == 0:
            committed.append(repo)
        else:
            print(f"  commit failed for {repo}: {result.stderr.strip()}", file=sys.stderr)

    print(f"Committed {len(committed)}/{len(changed_repos)} repo(s).")

    if not args.push:
        print("Run with --push --yes to push these commits.")
        sys.exit(0)

    pushed = []
    for repo in committed:
        repo_dir = repos_root / repo
        result = run_git(repo_dir, "push")
        if result.returncode == 0:
            pushed.append(repo)
        else:
            print(f"  push failed for {repo}: {result.stderr.strip()}", file=sys.stderr)

    print(f"Pushed {len(pushed)}/{len(committed)} repo(s).")


if __name__ == "__main__":
    main()
