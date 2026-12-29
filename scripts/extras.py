"""Checks the default workflow, the subagents and the daily tips.

CheckTheGate reads them with `ctg-core` (workflow.rs, tips.rs). A name that it does not know is refused here, so that
nothing reaches users that no app can show.
"""
from __future__ import annotations

import re
import tomllib
from pathlib import Path

NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MAX_NAME = 64
MAX_DESCRIPTION = 200
MAX_BODY_WORDS = 500
MAX_TIP_WORDS = 60
# What a project has to have for a tip, as the app says it (ctg-core/src/tips.rs).
NEEDS = {"project", "several-tools", "mcp"}
PLACES = {"overview", "queue", "rules", "settings", "help", "project"}
ACCESS = {"read-only"}
# What in a skill or subagent would run something or widen what an AI tool may do.
FORBIDDEN = ("allowed-tools", "hooks:", "!`")


def split(text: str) -> tuple[dict[str, str], str] | None:
    """The simple `key: value` lines of the front matter, and the body."""
    match = re.fullmatch(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not match:
        return None
    front: dict[str, str] = {}
    for line in match[1].splitlines():
        key, sep, value = line.partition(": ")
        if not sep or key in front:
            return None
        front[key] = value.strip().strip('"')
    return front, match[2]


def check_text(where: str, path: Path, fields: dict[str, set[str] | None]) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        return [f"{where}: {err}"]
    parts = split(text)
    if parts is None:
        return [f"{where}: needs front matter of simple `key: value` lines"]
    front, body = parts
    errors = []
    if set(front) != set(fields):
        errors.append(f"{where}: front matter needs exactly {', '.join(sorted(fields))}")
    for key, allowed in fields.items():
        if allowed is not None and key in front and front[key] not in allowed:
            errors.append(f"{where}: {key} is {front[key]!r}")
    if len(front.get("description", "")) > MAX_DESCRIPTION:
        errors.append(f"{where}: description is longer than {MAX_DESCRIPTION} characters")
    if not body.lstrip().startswith("# "):
        errors.append(f"{where}: starts without a heading")
    if len(body.split()) > MAX_BODY_WORDS:
        errors.append(f"{where}: more than {MAX_BODY_WORDS} words")
    errors.extend(f"{where}: may not contain {word!r}" for word in FORBIDDEN if word in text)
    return errors


def table(path: Path) -> dict | str:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as err:
        return str(err)


def is_names(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) and NAME.fullmatch(v) for v in value) and len(set(value)) == len(value)


def check_workflow_steps(root: Path) -> tuple[list[str], int]:
    folder = root / "workflow"
    if not folder.is_dir():
        return ["Missing workflow/"], 0
    listed = table(folder / "workflow.toml")
    if isinstance(listed, str):
        return [f"workflow/workflow.toml: {listed}"], 0
    steps, reviewers = listed.get("steps"), listed.get("reviewers")
    if set(listed) != {"steps", "reviewers"} or not is_names(steps) or not is_names(reviewers) or not steps:
        return ["workflow/workflow.toml: needs `steps` and `reviewers`, lists of different names"], 0
    errors = []
    for name in steps:
        where = f"workflow/{name}/SKILL.md"
        fields = {"name": {name}, "description": None, "disable-model-invocation": {"true"}}
        errors.extend(check_text(where, root / where, fields))
    for name in reviewers:
        errors.extend(check_text(f"agents/{name}.md", root / "agents" / f"{name}.md", {"description": None, "access": ACCESS}))
    known = {f"workflow/{name}/SKILL.md" for name in steps} | {"workflow/workflow.toml"} | {f"agents/{n}.md" for n in reviewers}
    there = {p.relative_to(root).as_posix() for part in ("workflow", "agents") for p in (root / part).rglob("*") if p.is_file()}
    errors.extend(f"{path}: not in workflow/workflow.toml, so no project gets it" for path in sorted(there - known))
    if any(len(name) > MAX_NAME for name in [*steps, *reviewers]):
        errors.append(f"workflow/workflow.toml: a name is longer than {MAX_NAME} characters")
    return errors, len(steps)


def check_tips(root: Path, tools: set[str]) -> tuple[list[str], int]:
    errors = []
    files = sorted((root / "tips").glob("*"))
    if not files:
        return ["tips/ holds no tip"], 0
    for path in files:
        where = f"tips/{path.name}"
        if path.suffix != ".toml" or not NAME.fullmatch(path.stem):
            errors.append(f"{where}: is not named like a tip")
            continue
        tip = table(path)
        if isinstance(tip, str):
            errors.append(f"{where}: {tip}")
            continue
        errors.extend(f"{where}: unknown field {key!r}" for key in sorted(set(tip) - {"title", "text", "tools", "needs", "open"}))
        for key in ("title", "text"):
            if not isinstance(tip.get(key), str) or not tip[key].strip():
                errors.append(f"{where}: needs a {key}")
        if len(str(tip.get("text", "")).split()) > MAX_TIP_WORDS:
            errors.append(f"{where}: more than {MAX_TIP_WORDS} words")
        named = tip.get("tools", [])
        if not is_names(named) or not set(named) <= tools:
            errors.append(f"{where}: tools has to name AI tools of descriptors/")
        needs = tip.get("needs", [])
        if not is_names(needs) or not set(needs) <= NEEDS:
            errors.append(f"{where}: needs has to be a list of {', '.join(sorted(NEEDS))}")
        if tip.get("open", "overview") not in PLACES:
            errors.append(f"{where}: open has to be one of {', '.join(sorted(PLACES))}")
    return errors, len(files)


def check_extras(root: Path) -> tuple[list[str], int, int]:
    """Every error, and how many steps and tips there are."""
    tools = {path.stem for path in (root / "descriptors").glob("*.toml")}
    steps, step_count = check_workflow_steps(root)
    tips, tip_count = check_tips(root, tools)
    notice = [] if (root / "NOTICE").is_file() else ["Missing NOTICE, which names where parts of the ruleset come from"]
    return [*notice, *steps, *tips], step_count, tip_count
