#!/usr/bin/env python3
"""scaffold_app.py — generate a new app from templates/app-skeleton.html.

  python scaffold_app.py --repo learning-hub-web --title "Learning & Media Tracker" \\
      --archetype seed-data --description "Track podcasts, courses, and books." \\
      --out C:/Users/kashk/OneDrive/03_Projects/App_Projects/repos

Fills the skeleton's {{PLACEHOLDER}} tokens, keeps only the chosen archetype's
marked regions (see templates/app-skeleton.html for the marker convention:
HTML regions use <!-- kb-archetype:X --> ... <!-- /kb-archetype:X -->, JS
regions use // kb-archetype:X ... // /kb-archetype:X on their own lines),
injects the current nav block (KB_APPS generated from apps.json, matching
scripts/update_nav.py's own generation so a freshly scaffolded app's nav is
never out of sync with the rest of the suite), creates data/ for real-data
apps, and writes a README from the matching template.

Does NOT touch git, does NOT publish anything — scaffolding produces a local
folder only. Registration in apps.json and nav sync are a separate step
(scripts/update_nav.py), and publishing goes through the push-to-github skill
(see references/publishing.md). This script never runs those on its own.
"""
import argparse
import json
import re
import sys
from pathlib import Path

FRAMEWORK_ROOT = Path(__file__).resolve().parent.parent
HTML_REGION_RE = re.compile(
    r"<!-- kb-archetype:(\S+?) -->\n?(.*?)<!-- /kb-archetype:\1 -->\n?", re.DOTALL
)
JS_REGION_RE = re.compile(
    r"^[ \t]*// kb-archetype:(\S+)\n(.*?)^[ \t]*// /kb-archetype:\1\n", re.DOTALL | re.MULTILINE
)


def strip_archetypes(text, keep):
    def html_repl(m):
        name, body = m.group(1), m.group(2)
        return body if name == keep else ""

    def js_repl(m):
        name, body = m.group(1), m.group(2)
        return body if name == keep else ""

    text = HTML_REGION_RE.sub(html_repl, text)
    text = JS_REGION_RE.sub(js_repl, text)
    return text


def build_nav_block(current_repo):
    """Same generation logic as update_nav.py — kept in sync by both reading apps.json
    and templates/nav-block.html the same way. If apps.json doesn't list current_repo
    yet (new app, not registered), that's fine — it just won't show as "current" until
    scripts/update_nav.py --write registers it and re-syncs every repo."""
    registry = json.loads((FRAMEWORK_ROOT / "apps.json").read_text(encoding="utf-8"))
    lines = []
    for app in registry["apps"]:
        lines.append(
            '    { group: "%s", name: "%s", repo: "%s" },'
            % (app["group"], app["name"], app["repo"])
        )
    nav_template = (FRAMEWORK_ROOT / "templates" / "nav-block.html").read_text(encoding="utf-8")
    # strip the leading comment header (everything before the first real tag)
    nav_template = nav_template.split("-->", 1)[1].lstrip("\n") if nav_template.startswith("<!--") else nav_template
    nav_html = nav_template.replace(
        "    // <kb-nav>\n    // </kb-nav>",
        "    // <kb-nav>\n" + "\n".join(lines) + "\n    // </kb-nav>",
    )
    nav_html = nav_html.replace("{{CURRENT_REPO}}", current_repo)
    return nav_html


def main():
    p = argparse.ArgumentParser(description="Scaffold a new app from the framework skeleton.")
    p.add_argument("--repo", required=True, help="repo slug, e.g. learning-hub-web")
    p.add_argument("--title", required=True, help="display title, e.g. 'Learning & Media Tracker'")
    p.add_argument("--archetype", required=True, choices=["real-data", "seed-data"])
    p.add_argument("--description", default="", help="one-line description")
    p.add_argument("--privacy-note", default="Portfolio demo — this app's data is fictional sample data, not real records.")
    p.add_argument("--out", required=True, help="parent directory to create <repo>/ inside")
    args = p.parse_args()

    out_dir = Path(args.out) / args.repo
    if out_dir.exists() and any(out_dir.iterdir()):
        print(f"ERROR: {out_dir} already exists and is non-empty — not overwriting.", file=sys.stderr)
        sys.exit(1)
    out_dir.mkdir(parents=True, exist_ok=True)

    skeleton = (FRAMEWORK_ROOT / "templates" / "app-skeleton.html").read_text(encoding="utf-8")
    nav_block = build_nav_block(args.repo)

    html = skeleton.replace("{{NAV_BLOCK}}", nav_block)
    html = strip_archetypes(html, args.archetype)
    html = html.replace("{{TITLE}}", args.title)
    html = html.replace("{{DESCRIPTION}}", args.description)
    html = html.replace("{{REPO}}", args.repo)
    html = html.replace("{{PRIVACY_NOTE}}", args.privacy_note)

    (out_dir / "index.html").write_text(html, encoding="utf-8")

    if args.archetype == "real-data":
        (out_dir / "data").mkdir(exist_ok=True)
        readme_template_name = "README.real-data.md"
    else:
        readme_template_name = "README.seed-data.md"

    readme_template = (FRAMEWORK_ROOT / "templates" / readme_template_name).read_text(encoding="utf-8")
    readme = readme_template.replace("{{TITLE}}", args.title)
    readme = readme.replace("{{DESCRIPTION}}", args.description)
    readme = readme.replace("{{REPO}}", args.repo)
    (out_dir / "README.md").write_text(readme, encoding="utf-8")

    (out_dir / ".gitignore").write_text(".DS_Store\nThumbs.db\n", encoding="utf-8")

    print(f"Scaffolded {args.archetype} app at {out_dir}")
    print("Next: scripts/csv_to_datablock.py to populate data, then build features per references/app-anatomy.md")


if __name__ == "__main__":
    main()
