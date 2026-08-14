#!/usr/bin/env python3
"""check_js.py — extract every inline <script> from an index.html and run `node --check`.

  python check_js.py repos/<app>-web/index.html

One-command syntax gate (qa-gates.md #2). Requires Node on PATH. Writes the
concatenated script to a temp file next to the target (deleted on success,
left in place on failure so the error's line numbers are inspectable).
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_RE = re.compile(r"<script>(.*?)</script>", re.DOTALL)


def main():
    p = argparse.ArgumentParser(description="Syntax-check an app's inline <script> blocks via node --check.")
    p.add_argument("html_path")
    args = p.parse_args()

    html_path = Path(args.html_path)
    if not html_path.exists():
        print(f"ERROR: {html_path} not found", file=sys.stderr)
        sys.exit(1)

    src = html_path.read_text(encoding="utf-8")
    blocks = SCRIPT_RE.findall(src)
    if not blocks:
        print(f"ERROR: no <script>...</script> blocks found in {html_path}", file=sys.stderr)
        sys.exit(1)

    combined = "\n;\n".join(blocks)
    tmp = Path(tempfile.gettempdir()) / f"check_js_{html_path.stem}.js"
    tmp.write_text(combined, encoding="utf-8")

    result = subprocess.run(["node", "--check", str(tmp)], capture_output=True, text=True)
    if result.returncode == 0:
        print(f"check_js.py: OK — {html_path} ({len(blocks)} script block(s), {len(combined.splitlines())} lines)")
        tmp.unlink(missing_ok=True)
        sys.exit(0)
    else:
        print(f"check_js.py: SYNTAX ERROR in {html_path}", file=sys.stderr)
        print(result.stderr, file=sys.stderr)
        print(f"(left at {tmp} for inspection)", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
