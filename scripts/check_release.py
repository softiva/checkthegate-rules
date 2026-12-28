#!/usr/bin/env python3
"""Checks that a tag can be released: `python scripts/check_release.py v1.2.0`.

Apps tell releases apart by the number in RELEASE alone. A version that keeps the number of an earlier one reaches
nobody: every app says that it is up to date. So the tag must name VERSION, and RELEASE must be higher than at every
other version tag. That needs the repository's tags and their commits.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(root: Path, *args: str) -> str | None:
    """What git prints, or None when it fails."""
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", check=False)
    return done.stdout if done.returncode == 0 else None


def check_release(root: Path, tag: str) -> list[str]:
    """Every reason not to release `tag`."""
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    release = int((root / "RELEASE").read_text(encoding="utf-8").strip())
    errors = []
    if tag != f"v{version}":
        errors.append(f"the tag is {tag!r}, but VERSION is {version}: it must be 'v{version}'")
    tags = git(root, "tag", "--list", "v*")
    if tags is None:
        return [*errors, "the repository's tags cannot be read"]
    for other in tags.split():
        # A tag from before there was a RELEASE file says nothing about it.
        before = (git(root, "show", f"{other}:RELEASE") or "").strip()
        if other != tag and before.isdigit() and int(before) >= release:
            errors.append(f"RELEASE is {release}, but {other} has {before} already: raise it above that")
    return errors


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    errors = check_release(ROOT, sys.argv[1])
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if not errors:
        print(f"OK: {sys.argv[1]} can be released")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
