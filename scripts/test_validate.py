#!/usr/bin/env python3
"""Tests for validate.py. Run with `python scripts/test_validate.py`."""
from __future__ import annotations

import datetime as dt
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import validate
from check_release import check_release
from descriptors import is_version_range

TODAY = dt.date(2026, 12, 27)
SHA = "3d3c42e5aac5ba805825da76410c181273ba90b1"
BODY = "# Title\n\n## Rules\n\n- Do this.\n"
TOOL = """schema = 1
id = "some-tool"
name = "Some Tool"
versions = "*"

[[files]]
kind = "rules"
scope = "project"
format = "markdown"
path.all = "{project}/.some/rules/*.md"

[[files]]
kind = "settings"
scope = "system"
format = "json"
path.linux = "/etc/some/settings.json"
path.macos = "/Library/some/settings.json"
path.windows = "C:/ProgramData/some/settings.json"

[[guidelines]]
delivery = "scoped"
path = "{project}/.some/rules/{slug}.md"
frontmatter = "globs: {globs_json}"

[[mcp]]
scope = "user"
format = "json"
path.all = "{home}/.some/mcp.json"
servers = "/mcpServers"
"""

STEP = "---\nname: plan\ndescription: Plans.\ndisable-model-invocation: true\n---\n\n# Plan\n\nPlan it.\n"


class RepositoryCase(unittest.TestCase):
    """A small, valid repository that each test breaks in one way."""

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "scripts").mkdir()
        shutil.copy(validate.ROOT / "scripts" / "vocabulary.toml", self.root / "scripts")
        self.write("VERSION", "1.0.0\n")
        self.write("RELEASE", "1\n")
        self.write("descriptors/some-tool.toml", TOOL)
        self.write("NOTICE", "From elsewhere.\n")
        self.write("workflow/workflow.toml", 'steps = ["plan"]\nreviewers = ["reviewer"]\n')
        self.write("workflow/plan/SKILL.md", STEP)
        self.write("agents/reviewer.md", "---\ndescription: Reviews.\naccess: read-only\n---\n\n# Reviewer\n\nLook.\n")
        self.write("tips/a-tip.toml", 'title = "Tip"\ntext = "Do this."\ntools = ["some-tool"]\nopen = "rules"\n')
        self.entries = {f"rule-{n}": self.entry(f"rule-{n}") for n in range(validate.MIN_GUIDELINES)}
        for gid in self.entries:
            self.write(f"guidelines/{gid}.md", BODY)

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    @staticmethod
    def entry(gid: str) -> dict[str, str]:
        return {
            "path": f"guidelines/{gid}.md",
            "description": '"What it is. Use when testing."',
            "category": "Security",
            "priority": "essential",
            "tags": "[testing]",
            "sources": '["https://example.com/guide"]',
            "reviewed": "2026-12-27",
        }

    def errors(self) -> list[str]:
        text = "".join(
            f"{gid}:\n" + "".join(f"  {key}: {value}\n" for key, value in entry.items())
            for gid, entry in self.entries.items()
        )
        self.write("guideline-mappings.yml", text)
        return validate.validate(self.root, TODAY)[0]

    def assert_only_error(self, part: str) -> None:
        errors = self.errors()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn(part, errors[0])

    def test_a_valid_repository_has_no_errors(self) -> None:
        self.assertEqual(self.errors(), [])

    def test_wrong_fields_are_refused(self) -> None:
        cases = {
            "unknown language": ({"languages": "[cobol]"}, "unknown name in languages: 'cobol'"),
            "unknown framework": ({"frameworks": "[djangoo]"}, "unknown name in frameworks: 'djangoo'"),
            "framework the app cannot match": ({"frameworks": "[terraform]"}, "does not match it through frameworks"),
            "only undetected frameworks": ({"frameworks": "[vercel]"}, "no project can match its frameworks"),
            "unknown architecture": ({"architectures": "[blob]"}, "unknown name in architectures"),
            "unknown datasource": ({"datasources": "[tape]"}, "unknown name in datasources"),
            "unknown trigger": ({"triggers": "[sometimes]"}, "unknown trigger 'sometimes'"),
            "only triggers never raised": ({"triggers": "[web]"}, "nothing in a project can raise its triggers"),
            "unknown level": ({"levels": "[expert]"}, "unknown level 'expert'"),
            "unknown category": ({"category": "Misc"}, "unknown category 'Misc'"),
            "unknown priority": ({"priority": "urgent"}, "unknown priority 'urgent'"),
            "misspelt field": ({"framework": "[django]"}, "unknown field 'framework'"),
            "list given as text": ({"languages": "python"}, "languages must be a list"),
            "the same name twice": ({"languages": "[go, go]"}, "names something twice"),
            "long description": ({"description": f'"{"x" * 301}"'}, "301 characters"),
            "http source": ({"sources": '["http://example.com"]'}, "must be an https:// address"),
            "future review": ({"reviewed": "2027-02-01"}, "in the future"),
            "review that is no date": ({"reviewed": "today"}, "must be a date"),
            "path that leads out": ({"path": "guidelines/../rule-0.md"}, "invalid relative path"),
        }
        good = self.entry("rule-0")
        for name, (change, message) in cases.items():
            with self.subTest(name):
                self.entries["rule-0"] = good | change
                errors = self.errors()
                self.assertTrue(any(message in e for e in errors), errors)

    def test_an_undetected_name_may_stand_next_to_a_detected_one(self) -> None:
        self.entries["rule-0"] |= {"frameworks": "[aws-lambda, vercel]", "triggers": "[web, terraform]"}
        self.assertEqual(self.errors(), [])

    def test_bodies_are_checked(self) -> None:
        cases = {
            "action by tag": ("```yaml\n- uses: actions/checkout@v4\n```", "pin actions/checkout to a full commit"),
            "pin without version": (f"```yaml\n- uses: actions/checkout@{SHA}\n```", "say which version"),
            "forbidden CSP": ("```ts\nstyleSrc: [\"'unsafe-inline'\"]\n```", "CSP keyword"),
            "latest image": ("```dockerfile\nFROM node:latest\n```", "`latest` image"),
            "open code block": ("```ts\nconst a = 1;", "code block is not closed"),
            "too long": ("word " * validate.MAX_WORDS, "words, more than"),
            "secret": ("AKIA" + "A" * 16, "potential secret"),
        }
        for name, (extra, message) in cases.items():
            with self.subTest(name):
                self.write("guidelines/rule-0.md", f"{BODY}\n{extra}\n")
                self.assert_only_error(message)
        self.write("guidelines/rule-0.md", "---\nname: x\n---\n")
        self.assert_only_error("without YAML frontmatter")

    def test_good_and_marked_bad_examples_are_accepted(self) -> None:
        self.write(
            "guidelines/rule-0.md",
            f"{BODY}\nNever allow `'unsafe-inline'`.\n\n```yaml\n"
            f"- uses: actions/checkout@{SHA} # v7.0.1\n- uses: owner/tool@<full-commit-sha>\n"
            "- uses: owner/tool@v1 # ❌ a tag can be moved\n```\n\n"
            "```ts\n// ❌ allows injected scripts\nscriptSrc: [\"'unsafe-inline'\"]\n```\n",
        )
        self.assertEqual(self.errors(), [])

    def test_broken_descriptors_are_refused(self) -> None:
        cases = {
            "not TOML": ("schema = 1", "schema = ", "Invalid value"),
            "another format version": ("schema = 1", "schema = 2", "schema 2 is not supported"),
            "bad id": ('id = "some-tool"', 'id = "Some_Tool"', "invalid tool id"),
            "id of another file": ('id = "some-tool"', 'id = "other-tool"', "must be named after its id"),
            "missing name": ('name = "Some Tool"\n', "", "missing field 'name'"),
            "unknown field": ('versions = "*"', 'versions = "*"\ncolour = "red"', "unknown field 'colour'"),
            "versions that are no range": ('versions = "*"', 'versions = "banana"', "versions 'banana' is not a range"),
            "unknown kind": ('kind = "rules"', 'kind = "ruels"', "unknown kind 'ruels'"),
            "unknown scope": ('scope = "user"', 'scope = "team"', "unknown scope 'team'"),
            "unknown system": ("path.linux", "path.bsd", "unknown field 'bsd'"),
            "a system without a path": ('path.linux = "/etc/some/settings.json"\n', "", "no path for linux"),
            "relative path": ('"{home}/.some/mcp.json"', '".some/mcp.json"', "must start with"),
            "path that leads out": ("{home}/.some", "{home}/../some", "must not contain `..`"),
            "project file elsewhere": ("{project}/.some/rules/*.md", "{home}/.some/*.md", "must be under {project}"),
            "system file in the home folder": ("/etc/some", "{home}/some", "must have an absolute path"),
            "guideline written elsewhere": ("{project}/.some/rules/{slug}", "{home}/{slug}", "must be under {project}"),
            "unknown variable": ("{globs_json}", "{globs}", "{globs} is not allowed here"),
            "servers without a pointer": ('"/mcpServers"', '"mcpServers"', "JSON pointer"),
            "a size without parts": ('delivery = "scoped"', 'delivery = "scoped"\nmax_bytes = 9000', "need each other"),
        }
        for name, (old, new, message) in cases.items():
            with self.subTest(name):
                self.assertIn(old, TOOL)
                self.write("descriptors/some-tool.toml", TOOL.replace(old, new, 1))
                errors = self.errors()
                self.assertTrue(any(message in e for e in errors), errors)
        self.write("descriptors/some-tool.toml", TOOL)
        self.write("descriptors/notes.txt", "x")
        self.assert_only_error("only .toml files")

    def test_the_parts_of_a_setup_stay_where_they_belong(self) -> None:
        good = """
[skills]
start = "/{skill_name}"
user_only_file = { path = "agents/x.yaml", text = "a: b" }

[subagents]
path = "{project}/.some/agents/{name}.md"
template = "{access}{body}"
read_only = "readonly: true"

[hooks]
path = "{project}/.some/hooks.json"
events = ["Stop"]
fields = ["command"]

[permissions]
path = "{project}/.some/rules"
format = "codex-rules"

[personal]
skills = "{home}/.some/skills"
"""
        reads = TOOL.replace('versions = "*"', 'versions = "*"\nalso_reads = ["{project}/AGENTS.md"]')
        self.write("descriptors/some-tool.toml", reads + good)
        self.assertEqual(self.errors(), [])
        cases = {
            "reads outside the project": ("{project}/AGENTS.md", "{home}/AGENTS.md", "must be under {project}"),
            "unknown variable to start": ("/{skill_name}", "/{name}", "{name} is not allowed here"),
            "a file beside the skill's folder": ("agents/x.yaml", "../x.yaml", "must stay in the skill's folder"),
            "every subagent in one file": ("agents/{name}.md", "agents/one.md", "must hold {name}"),
            "a limit that is never written": ("{access}{body}", "{body}", "{access} is needed"),
            "events that are no list": ('events = ["Stop"]', 'events = "Stop"', "events has the wrong type"),
            "unknown format": ('"codex-rules"', '"yaml"', "unknown format 'yaml'"),
            "a personal place in the project": ("{home}/.some/skills", "{project}/.some/skills", "must be under {home}"),
        }
        for name, (old, new, message) in cases.items():
            with self.subTest(name):
                self.assertIn(old, reads + good)
                self.write("descriptors/some-tool.toml", (reads + good).replace(old, new, 1))
                errors = self.errors()
                self.assertTrue(any(message in e for e in errors), errors)

    def test_versions_are_read_as_the_app_reads_them(self) -> None:
        # Each was tried with the app's own parser (the Rust crate semver, VersionReq).
        good = [
            "*", " x ", "1", "1.2", "1.2.3", ">=1.2, <3", "^ 1.2", "~1.2.3", "=1", "1.*", "1.*.x", "1.2.X", ">1.*",
            "1.2.3-rc.1", "1.2.3-0a+007", "1 , 2 ", "18446744073709551615",
        ]
        bad = [
            "", " ", "banana", "*, 1", "1, *", "* 1", "01", "1.02", "1.*.2", "1.2.3.4", ">= 1 < 3", "1,", "==1", ">*", "v1",
            "1.2-rc", "1.2.3-", "1.2.3-01", "1.2.3-a..b", "1.2.3+", "1\t", "1 || 2", "18446744073709551616", ",".join("1" * 33),
        ]
        for text in good:
            with self.subTest(good=text):
                self.assertTrue(is_version_range(text))
        for text in bad:
            with self.subTest(bad=text):
                self.assertFalse(is_version_range(text))

    def test_a_broken_workflow_is_refused(self) -> None:
        cases = {
            "workflow/plan/SKILL.md": [
                (STEP.replace("name: plan", "name: other"), "name is 'other'"),
                (STEP.replace("disable-model-invocation: true\n", ""), "front matter needs exactly"),
                (STEP + "\n!`date`\n", "may not contain"),
                (STEP.replace("# Plan", "Plan"), "without a heading"),
                ("no front matter\n", "needs front matter"),
            ],
            "agents/reviewer.md": [
                ("---\ndescription: Reviews.\naccess: all\n---\n\n# Reviewer\n", "access is 'all'"),
            ],
            "workflow/workflow.toml": [
                ('steps = ["plan", "plan"]\nreviewers = ["reviewer"]\n', "lists of different names"),
            ],
            "tips/a-tip.toml": [
                ('title = "Tip"\n', "needs a text"),
                ('title = "Tip"\ntext = "Do."\nopen = "nowhere"\n', "open has to be one of"),
                ('title = "Tip"\ntext = "Do."\ntools = ["unknown"]\n', "name AI tools"),
                ('title = "Tip"\ntext = "Do."\nmore = 1\n', "unknown field"),
                ('title = "Tip"\ntext = "Do."\nneeds = ["luck"]\n', "needs has to be a list of"),
            ],
        }
        for path, texts in cases.items():
            good = (self.root / path).read_text(encoding="utf-8")
            for text, part in texts:
                with self.subTest(path=path, part=part):
                    self.write(path, text)
                    self.assert_only_error(part)
            self.write(path, good)
        self.assertEqual(self.errors(), [])

    def test_a_step_that_no_project_would_get_is_refused(self) -> None:
        self.write("workflow/forgotten/SKILL.md", STEP)
        self.assert_only_error("not in workflow/workflow.toml")

    def test_a_release_needs_a_tool(self) -> None:
        (self.root / "descriptors/some-tool.toml").unlink()
        self.write("tips/a-tip.toml", 'title = "Tip"\ntext = "Do."\n')
        self.assert_only_error("no AI tool is described")

    def test_files_and_entries_must_match(self) -> None:
        self.write("guidelines/lost.md", BODY)
        self.assert_only_error("guidelines/lost.md: not in guideline-mappings.yml")
        (self.root / "guidelines/lost.md").unlink()
        (self.root / "guidelines/rule-0.md").unlink()
        self.assert_only_error("missing file")

    def test_the_backlog_can_only_shrink(self) -> None:
        for key in ("sources", "reviewed"):
            del self.entries["rule-0"][key]
        self.assertEqual(len(self.errors()), 2)
        self.write("scripts/provenance-backlog.txt", "# Comment\nrule-0\n")
        self.assertEqual(self.errors(), [])
        self.write("scripts/provenance-backlog.txt", "rule-0\nrule-1\n")
        self.assert_only_error("rule-1: has sources and reviewed now")
        self.write("scripts/provenance-backlog.txt", "rule-0\ngone\n")
        self.assert_only_error("no guideline is called 'gone'")

    def test_workflows_need_pinned_actions(self) -> None:
        self.write(".github/workflows/ci.yml", "steps:\n  - uses: actions/checkout@v7\n")
        self.assert_only_error(".github/workflows/ci.yml:2: pin actions/checkout")

    def test_workflow_lines_must_stay_in_their_block(self) -> None:
        self.write(".github/workflows/ci.yml", "jobs:\n  a:\n    run: |\n      printf '%s\n' \"$KEY\"\n")
        self.assert_only_error(".github/workflows/ci.yml:5: this line is outside every block")


class ReleaseCase(unittest.TestCase):
    """A repository with a release `v1.0.0`, number 1."""

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.git("init", "-q")
        self.commit("1.0.0", 1)
        self.git("tag", "v1.0.0")

    def git(self, *args: str) -> None:
        identity = ["-c", "user.name=Dev", "-c", "user.email=dev@example.test", "-c", "commit.gpgsign=false"]
        hooks = ["-c", f"core.hooksPath={self.root / 'no-hooks'}", "-c", "tag.gpgsign=false"]
        subprocess.run(["git", "-C", str(self.root), *identity, *hooks, *args], check=True, capture_output=True)

    def commit(self, version: str, release: int) -> None:
        (self.root / "VERSION").write_text(f"{version}\n", encoding="utf-8")
        (self.root / "RELEASE").write_text(f"{release}\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-q", "-m", version)

    def test_a_raised_version_and_number_can_be_released(self) -> None:
        self.assertEqual(check_release(self.root, "v1.0.0"), [], "the first one, run again")
        self.commit("1.1.0", 2)
        self.assertEqual(check_release(self.root, "v1.1.0"), [])

    def test_a_number_that_was_not_raised_is_refused(self) -> None:
        self.commit("1.1.0", 1)
        self.assertEqual(
            check_release(self.root, "v1.1.0"), ["RELEASE is 1, but v1.0.0 has 1 already: raise it above that"]
        )

    def test_a_tag_that_is_not_the_version_is_refused(self) -> None:
        self.commit("1.1.0", 2)
        for tag in ("v1.2.0", "main", "1.1.0"):
            with self.subTest(tag):
                self.assertEqual(len(check_release(self.root, tag)), 1)


class ParserCase(unittest.TestCase):
    def test_reads_every_form_the_file_uses(self) -> None:
        text = (
            "# Comment\nfirst:\n  path: a.md\n  description: \"Says \\\"hi\\\": now\"\n  languages:\n    - go\n"
            "    - 'c''s'\n  globs: [\"a,b\", 'c', d]\n  always: true\n\nsecond:\n  path: b.md\n"
        )
        self.assertEqual(
            validate.parse_mappings(text),
            {
                "first": {
                    "path": "a.md", "description": 'Says "hi": now', "languages": ["go", "c's"],
                    "globs": ["a,b", "c", "d"], "always": True,
                },
                "second": {"path": "b.md"},
            },
        )

    def test_refuses_what_it_cannot_read_safely(self) -> None:
        for text in (
            "a:\n  path: x\na:\n  path: y\n", "a:\n  path: x\n  path: y\n", "a:\n   path: x\n", "a:\n\tpath: x\n",
            "  path: x\n", "a:\n    - x\n", "a:\n  path: x: y\n", "a:\n  path: x # note\n", "a:\n  tags: [x,\n",
            "a:\n  tags: [x y, \"z]\n", "a:\n  path: *.md\n", "a:\n  path: \"x\n", "just text\n",
        ):
            with self.subTest(text), self.assertRaises(ValueError):
                validate.parse_mappings(text)


if __name__ == "__main__":
    unittest.main()
