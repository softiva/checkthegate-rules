#!/usr/bin/env python3
"""Validate CheckTheGate default ruleset repository integrity."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAPPINGS = ROOT / "guideline-mappings.yml"
VERSION_FILE = ROOT / "VERSION"
RELEASE_FILE = ROOT / "RELEASE"

ALLOWED_PRIORITIES = {"essential", "recommended", "architecture"}
SECRET_PATTERNS = [
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{24,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def parse_mappings(text: str) -> dict[str, dict[str, str]]:
    entries: dict[str, dict[str, str]] = {}
    current: str | None = None
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line.startswith(" ") and line.rstrip().endswith(":"):
            gid = line.rstrip()[:-1]
            if gid in entries:
                raise ValueError(f"Line {lineno}: duplicate guideline id {gid!r}")
            entries[gid] = {}
            current = gid
        elif current is not None and ":" in line:
            k, v = line.strip().split(":", 1)
            entries[current][k.strip()] = v.strip().strip('"').strip("'")
    return entries


def main() -> int:
    errors: list[str] = []
    if not VERSION_FILE.is_file():
        errors.append("Missing VERSION file")
    else:
        ver = VERSION_FILE.read_text(encoding="utf-8").strip()
        if not re.match(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$", ver):
            errors.append(f"Invalid semver in VERSION: {ver!r}")

    if not RELEASE_FILE.is_file():
        errors.append("Missing RELEASE file")
    else:
        rel = RELEASE_FILE.read_text(encoding="utf-8").strip()
        if not rel.isdigit() or int(rel) < 1:
            errors.append(f"RELEASE must be a positive integer, got {rel!r}")

    if not MAPPINGS.is_file():
        errors.append("Missing guideline-mappings.yml")
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1

    entries = parse_mappings(MAPPINGS.read_text(encoding="utf-8"))
    if len(entries) < 50:
        errors.append(f"Expected >= 50 guidelines, found {len(entries)}")

    seen_paths: set[str] = set()
    for gid, meta in entries.items():
        if not re.match(r"^[a-z0-9][a-z0-9_-]*$", gid):
            errors.append(f"{gid}: invalid guideline id")
        rel_path = meta.get("path", "")
        if not rel_path or "\\" in rel_path or ".." in rel_path or rel_path.startswith("/"):
            errors.append(f"{gid}: invalid relative path {rel_path!r}")
            continue
        full = ROOT / rel_path
        if not full.is_file():
            errors.append(f"{gid}: missing file {rel_path}")
            continue
        seen_paths.add(rel_path)
        body = full.read_text(encoding="utf-8")
        if not body.strip():
            errors.append(f"{gid}: empty guideline file {rel_path}")
        if body.startswith("---\n"):
            errors.append(f"{gid}: guideline file must be plain Markdown without YAML frontmatter ({rel_path})")
        for pat in SECRET_PATTERNS:
            if pat.search(body):
                errors.append(f"{gid}: potential secret literal matched {pat.pattern} in {rel_path}")
        priority = meta.get("priority", "")
        if priority and priority not in ALLOWED_PRIORITIES:
            errors.append(f"{gid}: unknown priority {priority!r}")

    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1

    print(f"OK: validated {len(entries)} guidelines ({len(seen_paths)} files) at v{VERSION_FILE.read_text(encoding='utf-8').strip()} (release {RELEASE_FILE.read_text(encoding='utf-8').strip()})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
