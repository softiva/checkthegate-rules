#!/usr/bin/env python3
"""Validate CheckTheGate default ruleset repository integrity.

Needs Python 3.11 or newer and nothing else. Errors fail the check; notices are only printed.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import tomllib
from pathlib import Path

from descriptors import check_descriptors
from extras import check_extras

ROOT = Path(__file__).resolve().parent.parent

MIN_GUIDELINES = 50
# CheckTheGate cuts longer descriptions. It counts UTF-16 units, as JavaScript does.
MAX_DESCRIPTION = 300
MAX_WORDS = 1300

LIST_FIELDS = {
    "languages", "levels", "architectures", "datasources", "frameworks", "triggers", "globs", "tags", "sources",
    "standards",
}
TEXT_FIELDS = {"path", "description", "category", "priority", "reviewed"}
BOOL_FIELDS = {"always"}
REQUIRED_FIELDS = ("path", "description", "category", "priority", "tags")

ALLOWED_PRIORITIES = {"essential", "recommended", "architecture"}
ALLOWED_LEVELS = {"basic", "standard", "full"}
ALLOWED_CATEGORIES = {
    "API Design", "Architecture", "Best Practices", "Code Style", "Database", "Design Patterns", "DevOps",
    "Error Handling", "Language", "Performance", "Security", "Testing",
}

SECRET_PATTERNS = [
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{24,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]

GUIDELINE_ID = re.compile(r"[a-z0-9][a-z0-9_-]*")
KEY_LINE = re.compile(r"  ([a-z_]+):(?: (.*))?")
FLOW_ITEM = re.compile(r"""\s*("(?:[^"\\]|\\.)*"|'(?:[^']|'')*'|[^,"'\[\]{}]+?)\s*(?:,|$)""")
ACTION_USE = re.compile(r"\buses:\s*[\"']?([\w.-]+/[\w./-]+)@([^\s\"'#]+)[\"']?(.*)")
COMMIT_SHA = re.compile(r"[0-9a-f]{40}")
LATEST_IMAGE = re.compile(r"^\s*(?:FROM|(?:- )?image:)\s+\S+:latest\b", re.IGNORECASE)
UNSAFE_CSP = re.compile(r"'unsafe-(?:inline|eval)'")
BAD_EXAMPLE = "❌"

Entry = dict[str, "str | bool | list[str]"]


def parse_scalar(raw: str, lineno: int) -> str:
    """One YAML scalar on one line. Anything YAML would read differently is refused."""
    text = raw.strip()
    if text.startswith('"'):
        try:
            value = json.loads(text)
        except json.JSONDecodeError as err:
            raise ValueError(f"Line {lineno}: bad double-quoted text: {err.msg}") from err
        return str(value)
    if text.startswith("'"):
        if len(text) < 2 or not text.endswith("'") or "'" in text[1:-1].replace("''", ""):
            raise ValueError(f"Line {lineno}: bad single-quoted text")
        return text[1:-1].replace("''", "'")
    if not text or text[0] in "[]{},&*!|>%@`#" or ": " in text or " #" in text or text.endswith(":"):
        raise ValueError(f"Line {lineno}: put this value in quotes: {text!r}")
    return text


def parse_flow_list(raw: str, lineno: int) -> list[str]:
    """A list written as `[a, "b"]` on one line."""
    if not raw.endswith("]"):
        raise ValueError(f"Line {lineno}: a [list] must end on the line it starts on")
    inner = raw[1:-1].strip()
    if not inner:
        return []
    items, position = [], 0
    while position < len(inner):
        match = FLOW_ITEM.match(inner, position)
        if match is None:
            raise ValueError(f"Line {lineno}: cannot read this list")
        items.append(parse_scalar(match.group(1), lineno))
        position = match.end()
    return items


def parse_mappings(text: str) -> dict[str, Entry]:
    """The subset of YAML that guideline-mappings.yml uses, read strictly."""
    entries: dict[str, Entry] = {}
    entry: Entry | None = None
    open_list: list[str] | None = None
    for lineno, line in enumerate(text.splitlines(), 1):
        line = line.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        if "\t" in line:
            raise ValueError(f"Line {lineno}: use spaces, not tabs")
        if not line.startswith(" "):
            if not line.endswith(":"):
                raise ValueError(f"Line {lineno}: expected a guideline id followed by a colon")
            gid = line[:-1]
            if gid in entries:
                raise ValueError(f"Line {lineno}: duplicate guideline id {gid!r}")
            entry = entries[gid] = {}
            open_list = None
            continue
        if entry is None:
            raise ValueError(f"Line {lineno}: a field stands before any guideline id")
        if re.match(r" {2,4}- ", line):
            if open_list is None:
                raise ValueError(f"Line {lineno}: a list item stands outside a list")
            open_list.append(parse_scalar(line.lstrip()[2:], lineno))
            continue
        match = KEY_LINE.fullmatch(line)
        if match is None:
            raise ValueError(f"Line {lineno}: cannot read {line.strip()!r}")
        key, raw = match.group(1), (match.group(2) or "").strip()
        if key in entry:
            raise ValueError(f"Line {lineno}: field {key!r} is given twice")
        open_list = None
        if not raw:
            open_list = entry[key] = []
        elif raw.startswith("["):
            entry[key] = parse_flow_list(raw, lineno)
        elif raw in ("true", "false"):
            entry[key] = raw == "true"
        else:
            entry[key] = parse_scalar(raw, lineno)
    return entries


def load_vocabulary(path: Path) -> dict[str, set[str]]:
    with path.open("rb") as file:
        return {name: set(values) for name, values in tomllib.load(file).items()}


def check_fields(gid: str, entry: Entry) -> list[str]:
    """That an entry has the right fields, each of the right kind."""
    errors = []
    for key, value in entry.items():
        if key in LIST_FIELDS:
            if not isinstance(value, list) or not value:
                errors.append(f"{gid}: {key} must be a list with something in it")
            elif len(set(value)) != len(value):
                errors.append(f"{gid}: {key} names something twice")
        elif key in BOOL_FIELDS:
            if not isinstance(value, bool):
                errors.append(f"{gid}: {key} must be true or false")
        elif key in TEXT_FIELDS:
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{gid}: {key} must be text")
        else:
            errors.append(f"{gid}: unknown field {key!r}")
    errors.extend(f"{gid}: missing {key}" for key in REQUIRED_FIELDS if key not in entry)
    return errors


def names(entry: Entry, key: str) -> list[str]:
    value = entry.get(key)
    return value if isinstance(value, list) else []


def text_of(entry: Entry, key: str) -> str:
    value = entry.get(key)
    return value if isinstance(value, str) else ""


def check_names(gid: str, entry: Entry, vocab: dict[str, set[str]]) -> list[str]:
    """That CheckTheGate knows every name an entry uses, so the guideline can reach a project."""
    errors = []
    for key in ("languages", "architectures", "datasources"):
        errors.extend(f"{gid}: unknown name in {key}: {n!r}" for n in names(entry, key) if n not in vocab[key])
    errors.extend(f"{gid}: unknown level {n!r}" for n in names(entry, "levels") if n not in ALLOWED_LEVELS)
    category, priority = text_of(entry, "category"), text_of(entry, "priority")
    if category and category not in ALLOWED_CATEGORIES:
        errors.append(f"{gid}: unknown category {category!r}")
    if priority and priority not in ALLOWED_PRIORITIES:
        errors.append(f"{gid}: unknown priority {priority!r}")

    frameworks = names(entry, "frameworks")
    for name in frameworks:
        if name in vocab["frameworks_not_matched"]:
            errors.append(f"{gid}: CheckTheGate detects {name!r} but does not match it through frameworks yet")
        elif name not in vocab["frameworks"] | vocab["frameworks_not_detected"]:
            errors.append(f"{gid}: unknown name in frameworks: {name!r}")
    if frameworks and not names(entry, "architectures") and not vocab["frameworks"].intersection(frameworks):
        errors.append(f"{gid}: no project can match its frameworks")

    raised = vocab["trigger_topics"].union(
        *(vocab[k] for k in ("architectures", "datasources", "frameworks", "frameworks_not_matched"))
    )
    triggers = names(entry, "triggers")
    errors.extend(
        f"{gid}: unknown trigger {n!r}" for n in triggers if n not in raised | vocab["triggers_not_raised"]
    )
    if triggers and not raised.intersection(triggers):
        errors.append(f"{gid}: nothing in a project can raise its triggers")
    return errors


def check_provenance(gid: str, entry: Entry, backlog: set[str], today: dt.date) -> list[str]:
    """That an entry says where its rules come from and when a person last checked them."""
    errors = [
        f"{gid}: a source must be an https:// address: {url!r}"
        for url in names(entry, "sources")
        if not re.fullmatch(r"https://[^\s/]+\.[^\s/]+(/\S*)?", url)
    ]
    reviewed = text_of(entry, "reviewed")
    if reviewed:
        try:
            # A day of leeway, for reviewers east of the machine that checks.
            if dt.date.fromisoformat(reviewed) > today + dt.timedelta(days=1):
                errors.append(f"{gid}: reviewed is in the future: {reviewed}")
        except ValueError:
            errors.append(f"{gid}: reviewed must be a date such as 2026-12-27, not {reviewed!r}")
    missing = [key for key in ("sources", "reviewed") if key not in entry]
    if gid in backlog and not missing:
        errors.append(f"{gid}: has sources and reviewed now, so take it out of scripts/provenance-backlog.txt")
    elif gid not in backlog:
        errors.extend(f"{gid}: missing {key}" for key in missing)
    return errors


def check_action_uses(where: str, text: str, *, placeholders: bool) -> list[str]:
    """That every GitHub action is pinned to a commit and says which version that is."""
    errors = []
    for lineno, line in enumerate(text.splitlines(), 1):
        match = ACTION_USE.search(line)
        if match is None or line.lstrip().startswith("#") or BAD_EXAMPLE in line:
            continue
        action, ref, rest = match.groups()
        if placeholders and ref.startswith("<"):
            continue
        if not COMMIT_SHA.fullmatch(ref):
            errors.append(f"{where}:{lineno}: pin {action} to a full commit SHA, not {ref!r}")
        elif not re.match(r"\s+#\s*v?\d", rest):
            errors.append(f"{where}:{lineno}: say which version of {action} this is, as in `# v1.2.3`")
    return errors


def check_workflow(where: str, text: str) -> list[str]:
    """That a workflow's actions are pinned, and that no line has slipped out of its block."""
    errors = check_action_uses(where, text, placeholders=False)
    for lineno, line in enumerate(text.splitlines(), 1):
        if line.strip() and not re.match(r"[a-z-]+:|\s|#", line):
            errors.append(f"{where}:{lineno}: this line is outside every block, so GitHub cannot read the file")
    return errors


def check_body(where: str, body: str) -> list[str]:
    """That a guideline's text is well formed and its examples do not break common rules."""
    errors = []
    lines = body.splitlines()
    if not body.strip():
        return [f"{where}: empty guideline file"]
    if lines[0] == "---":
        errors.append(f"{where}: guideline file must be plain Markdown without YAML frontmatter")
    elif not lines[0].startswith("# "):
        errors.append(f"{where}: the first line must be a `# ` heading")
    if "\ufffd" in body or "\ufeff" in body:
        errors.append(f"{where}: has a byte order mark or a replacement character")
    words = len(body.split())
    if words > MAX_WORDS:
        errors.append(f"{where}: {words} words, more than {MAX_WORDS}")
    for pattern in SECRET_PATTERNS:
        if pattern.search(body):
            errors.append(f"{where}: potential secret literal matched {pattern.pattern}")
    errors.extend(check_action_uses(where, body, placeholders=True))

    fence = ""
    previous = ""
    for lineno, line in enumerate(lines, 1):
        stripped = line.strip()
        marker = re.match(r"(`{3,}|~{3,})(.*)", stripped)
        if marker and not fence:
            fence = marker.group(1)
        elif marker and marker.group(1).startswith(fence) and not marker.group(2).strip():
            fence = ""
        elif fence and BAD_EXAMPLE not in line + previous and not stripped.startswith(("//", "#")):
            if UNSAFE_CSP.search(line):
                errors.append(f"{where}:{lineno}: an example uses a CSP keyword the rules forbid")
            if LATEST_IMAGE.search(line):
                errors.append(f"{where}:{lineno}: an example uses a `latest` image")
        previous = line
    if fence:
        errors.append(f"{where}: a code block is not closed")
    return errors


def check_release_files(root: Path) -> list[str]:
    errors = []
    version, release = root / "VERSION", root / "RELEASE"
    if not version.is_file():
        errors.append("Missing VERSION file")
    else:
        ver = version.read_text(encoding="utf-8").strip()
        if not re.match(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$", ver):
            errors.append(f"Invalid semver in VERSION: {ver!r}")
    if not release.is_file():
        errors.append("Missing RELEASE file")
    else:
        rel = release.read_text(encoding="utf-8").strip()
        if not rel.isdigit() or int(rel) < 1:
            errors.append(f"RELEASE must be a positive integer, got {rel!r}")
    return errors


def validate(root: Path, today: dt.date) -> tuple[list[str], list[str], dict[str, Entry]]:
    """Every error and notice about the repository at `root`, and its guidelines."""
    errors = check_release_files(root)
    notices: list[str] = []
    mappings = root / "guideline-mappings.yml"
    if not mappings.is_file():
        return [*errors, "Missing guideline-mappings.yml"], notices, {}
    try:
        entries = parse_mappings(mappings.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError) as err:
        return [*errors, f"guideline-mappings.yml: {err}"], notices, {}
    if len(entries) < MIN_GUIDELINES:
        errors.append(f"Expected >= {MIN_GUIDELINES} guidelines, found {len(entries)}")

    vocab = load_vocabulary(root / "scripts" / "vocabulary.toml")
    backlog_file = root / "scripts" / "provenance-backlog.txt"
    backlog = {
        line.strip()
        for line in (backlog_file.read_text(encoding="utf-8").splitlines() if backlog_file.is_file() else [])
        if line.strip() and not line.startswith("#")
    }
    errors.extend(f"provenance-backlog.txt: no guideline is called {gid!r}" for gid in sorted(backlog - set(entries)))

    owners: dict[str, str] = {}
    for gid, entry in entries.items():
        if not GUIDELINE_ID.fullmatch(gid):
            errors.append(f"{gid}: invalid guideline id")
        errors.extend(check_fields(gid, entry))
        errors.extend(check_names(gid, entry, vocab))
        errors.extend(check_provenance(gid, entry, backlog, today))
        length = len(text_of(entry, "description").encode("utf-16-le")) // 2
        if length > MAX_DESCRIPTION:
            errors.append(f"{gid}: description has {length} characters, more than {MAX_DESCRIPTION}")

        rel = text_of(entry, "path")
        if not re.fullmatch(r"guidelines/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.md", rel):
            errors.append(f"{gid}: invalid relative path {rel!r}")
            continue
        if rel in owners:
            errors.append(f"{gid}: {rel} already belongs to {owners[rel]}")
            continue
        owners[rel] = gid
        if not (root / rel).is_file():
            errors.append(f"{gid}: missing file {rel}")
            continue
        try:
            body = (root / rel).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"{gid}: {rel} is not UTF-8")
            continue
        errors.extend(check_body(rel, body))

    unmapped = {p.relative_to(root).as_posix() for p in (root / "guidelines").rglob("*") if p.is_file()} - set(owners)
    errors.extend(f"{rel}: not in guideline-mappings.yml, so no project gets it" for rel in sorted(unmapped))
    if backlog:
        notices.append(f"{len(backlog)} guidelines still need sources and a review date")

    errors.extend(check_descriptors(root)[0])
    errors.extend(check_extras(root)[0])
    for workflow in sorted((root / ".github" / "workflows").glob("*.y*ml")):
        where = workflow.relative_to(root).as_posix()
        errors.extend(check_workflow(where, workflow.read_text(encoding="utf-8")))
    return errors, notices, entries


def main(root: Path = ROOT) -> int:
    errors, notices, entries = validate(root, dt.date.today())
    for notice in notices:
        print(f"NOTICE: {notice}")
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    release = (root / "RELEASE").read_text(encoding="utf-8").strip()
    tools = check_descriptors(root)[1]
    _, steps, tips = check_extras(root)
    print(
        f"OK: validated {len(entries)} guidelines, {tools} AI tools, {steps} workflow steps and {tips} tips"
        f" at v{version} (release {release})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
