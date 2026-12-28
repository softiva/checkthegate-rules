"""Checks the AI tool descriptors in `descriptors/`.

The rules are those of CheckTheGate's own parser (ctg-descriptors: schema.rs, validate.rs, paths.rs), which has the
last word: its checks read every descriptor of this repository. Update this file when that format changes.
"""
from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import Any

SCHEMA = 1
TOOL_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MAX_ID = 64
MIN_SPLIT_BYTES = 1000
SYSTEMS = ("linux", "macos", "windows")
BASES = ("{project}", "{home}", "{config}")
PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")

# A version range as the app reads it (the Rust crate semver, VersionReq), such as `>=1.2, <3`.
_NUMBER = r"(0|[1-9][0-9]*)"
_PRE = r"(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
_BUILD = r"[0-9A-Za-z-]+"
_PATCH = rf"(?:[*xX]|{_NUMBER}(?:-{_PRE}(?:\.{_PRE})*)?(?:\+{_BUILD}(?:\.{_BUILD})*)?)"
_MINOR = rf"(?:[*xX](?:\.[*xX])?|{_NUMBER}(?:\.{_PATCH})?)"
COMPARATOR = re.compile(rf" *(?:[<>]=?|[=~^])? *{_NUMBER}(?:\.{_MINOR})? *")
ANY_VERSION = re.compile(r" *[*xX] *")
MAX_COMPARATORS = 32
MAX_VERSION_NUMBER = 2**64 - 1

KINDS = {"instructions", "rules", "settings", "mcp", "hooks", "skills", "agents", "commands", "ignore"}
SCOPES = {"project", "local", "user", "system"}
FORMATS = {"markdown", "json", "toml", "text"}
DELIVERIES = {"always", "scoped", "on-demand"}

Fields = dict[str, tuple[type, bool]]
TOP: Fields = {
    "schema": (int, True), "id": (str, True), "name": (str, True), "versions": (str, True),
    "files": (list, False), "guidelines": (list, False), "mcp": (list, False),
}
FILE: Fields = {"kind": (str, True), "scope": (str, True), "format": (str, True), "path": (dict, True)}
GUIDELINE: Fields = {
    "delivery": (str, True), "path": (str, True), "frontmatter": (str, True),
    "max_bytes": (int, False), "part_path": (str, False),
}
MCP: Fields = {
    "scope": (str, True), "format": (str, True), "path": (dict, True), "servers": (str, True), "fields": (dict, False),
}
OS_PATH: Fields = {"all": (str, False)} | {name: (str, False) for name in SYSTEMS}
MCP_FIELDS: Fields = {
    "command": (str, False), "args": (str, False), "env": (str, False), "url": (list, False),
    "auto_approve": (list, False), "trust": (str, False),
}


def check_table(at: str, table: Any, fields: Fields) -> list[str]:
    """Unknown, missing and wrongly typed fields of one table."""
    if not isinstance(table, dict):
        return [f"{at}: must be a table"]
    errors = [f"{at}: unknown field {name!r}" for name in table if name not in fields]
    for name, (kind, required) in fields.items():
        if name not in table:
            if required:
                errors.append(f"{at}: missing field {name!r}")
        # `true` is an int to Python, but not to the app.
        elif not isinstance(table[name], kind) or isinstance(table[name], bool):
            errors.append(f"{at}: {name} has the wrong type")
        elif kind is list and fields is MCP_FIELDS and not all(isinstance(v, str) for v in table[name]):
            errors.append(f"{at}: {name} must be a list of texts")
    return errors


def is_version_range(text: str) -> bool:
    if ANY_VERSION.fullmatch(text):
        return True
    comparators = [COMPARATOR.fullmatch(part) for part in text.split(",")]
    return len(comparators) <= MAX_COMPARATORS and all(
        found and all(int(number) <= MAX_VERSION_NUMBER for number in found.groups() if number) for found in comparators
    )


def check_choice(at: str, table: dict[str, Any], name: str, allowed: set[str]) -> list[str]:
    return [] if table[name] in allowed else [f"{at}: unknown {name} {table[name]!r}"]


def is_absolute(template: str, system: str) -> bool:
    if system == "windows":
        return re.match(r"[A-Za-z]:/", template) is not None
    return template.startswith("/")


def check_template(at: str, template: str, system: str, extra: tuple[str, ...] = ()) -> list[str]:
    """A path starts with a folder placeholder or is absolute, stays inside, and uses only known names."""
    errors = []
    first = template.split("/")[0]
    if first not in BASES and not is_absolute(template, system):
        errors.append(f"{at}: {template!r} must start with {', '.join(BASES)} or be absolute")
    if ".." in template.split("/"):
        errors.append(f"{at}: {template!r} must not contain `..`")
    for name in PLACEHOLDER.findall(template):
        is_base = f"{{{name}}}" in BASES and first == f"{{{name}}}"
        if not is_base and name not in extra:
            errors.append(f"{at}: {{{name}}} is not allowed here")
    return errors


def check_os_path(at: str, path: dict[str, Any], scope: str) -> list[str]:
    errors = check_table(f"{at}.path", path, OS_PATH)
    if errors:
        return errors
    for system in SYSTEMS:
        template = path.get(system, path.get("all"))
        if template is None:
            errors.append(f"{at}: no path for {system}")
            continue
        errors.extend(check_template(f"{at} ({system})", template, system))
        if scope == "project" and not template.startswith("{project}"):
            errors.append(f"{at}: a project file must be under {{project}}")
        if scope == "system" and not is_absolute(template, system):
            errors.append(f"{at}: a system file must have an absolute path")
    return errors


def check_file(at: str, entry: Any) -> list[str]:
    errors = check_table(at, entry, FILE)
    if errors:
        return errors
    errors += check_choice(at, entry, "kind", KINDS) + check_choice(at, entry, "scope", SCOPES)
    errors += check_choice(at, entry, "format", FORMATS)
    return errors + check_os_path(at, entry["path"], entry["scope"])


def check_guideline(at: str, entry: Any) -> list[str]:
    errors = check_table(at, entry, GUIDELINE)
    if errors:
        return errors
    errors += check_choice(at, entry, "delivery", DELIVERIES)
    if not entry["path"].startswith("{project}/"):
        errors.append(f"{at}: guideline files must be under {{project}}")
    errors += check_template(at, entry["path"], "linux", ("slug", "skill_name"))
    known = ("skill_name", "description_json", "globs_list", "globs_json")
    errors += [f"{at}: {{{n}}} is not allowed here" for n in PLACEHOLDER.findall(entry["frontmatter"]) if n not in known]
    size, part = entry.get("max_bytes"), entry.get("part_path")
    if (size is None) != (part is None):
        errors.append(f"{at}: max_bytes and part_path need each other")
    if size is not None and size < MIN_SPLIT_BYTES:
        errors.append(f"{at}: max_bytes must be at least {MIN_SPLIT_BYTES}")
    if part is not None:
        errors += check_template(f"{at}.part_path", part, "linux", ("slug", "skill_name", "part"))
    return errors


def check_mcp(at: str, entry: Any) -> list[str]:
    errors = check_table(at, entry, MCP)
    if errors:
        return errors
    errors += check_choice(at, entry, "scope", SCOPES) + check_choice(at, entry, "format", FORMATS)
    errors += check_table(f"{at}.fields", entry.get("fields", {}), MCP_FIELDS)
    if not entry["servers"].startswith("/"):
        errors.append(f"{at}: servers must be a JSON pointer starting with `/`")
    errors += [f"{at}: {{{n}}} is not allowed here" for n in PLACEHOLDER.findall(entry["servers"]) if n != "project"]
    return errors + check_os_path(at, entry["path"], entry["scope"])


def check_descriptor(where: str, stem: str, text: str) -> list[str]:
    """Every problem in one descriptor."""
    try:
        tool = tomllib.loads(text)
    except tomllib.TOMLDecodeError as err:
        return [f"{where}: {err}"]
    errors = check_table(where, tool, TOP)
    if errors:
        return errors
    if tool["schema"] != SCHEMA:
        errors.append(f"{where}: schema {tool['schema']} is not supported, only {SCHEMA}")
    if not TOOL_ID.fullmatch(tool["id"]) or len(tool["id"]) > MAX_ID:
        errors.append(f"{where}: invalid tool id {tool['id']!r}")
    if not is_version_range(tool["versions"]):
        errors.append(f"{where}: versions {tool['versions']!r} is not a range such as '*' or '>=1.2, <3'")
    if tool["id"] != stem:
        errors.append(f"{where}: the file must be named after its id, {tool['id']!r}")
    for section, check in (("files", check_file), ("guidelines", check_guideline), ("mcp", check_mcp)):
        for index, entry in enumerate(tool.get(section, [])):
            errors += check(f"{where}: {section}[{index}]", entry)
    deliveries = [g["delivery"] for g in tool.get("guidelines", []) if isinstance(g, dict) and "delivery" in g]
    errors += [f"{where}: {d!r} is described twice" for d in sorted(set(deliveries)) if deliveries.count(d) > 1]
    return errors


def check_descriptors(root: Path) -> tuple[list[str], int]:
    """Every problem in `descriptors/`, and how many tools it describes."""
    folder = root / "descriptors"
    files = sorted(folder.glob("*.toml"))
    if not files:
        return ["descriptors/: no AI tool is described"], 0
    errors = [
        f"descriptors/{p.name}: only .toml files and README.md belong here"
        for p in sorted(folder.iterdir())
        if p.suffix != ".toml" and p.name != "README.md"
    ]
    for path in files:
        where = f"descriptors/{path.name}"
        try:
            errors += check_descriptor(where, path.stem, path.read_text(encoding="utf-8"))
        except UnicodeDecodeError:
            errors.append(f"{where}: not UTF-8")
    return errors, len(files)
