#!/usr/bin/env python3
"""Refresh content-based CSS/JS versions used by GitHub Pages (no plugins needed)."""

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def versions(root):
    """Fingerprint the entry point and all the partials that Jekyll bundles."""
    css = hashlib.sha256()
    for path in [root / "assets/css/main.scss", *sorted((root / "_sass").rglob("*.scss"))]:
        css.update(path.relative_to(root).as_posix().encode())
        css.update(path.read_bytes())
    return {
        "css": css.hexdigest()[:16],
        "js": hashlib.sha256((root / "assets/js/site.js").read_bytes()).hexdigest()[:16],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail on stale versions without writing")
    args = parser.parse_args()
    output = ROOT / "_data/assets.json"
    content = json.dumps(versions(ROOT), indent=2) + "\n"
    if not output.exists() or output.read_text() != content:
        if args.check:
            raise SystemExit("Stale asset versions. Run python3 scripts/update_assets.py")
        output.write_text(content)
        print("Updated CSS/JS content versions in _data/assets.json")
    else:
        print("CSS/JS content versions are current")


if __name__ == "__main__":
    main()
