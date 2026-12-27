#!/usr/bin/env python3
"""Tests for validate.py. Run with `python scripts/test_validate.py`."""
from __future__ import annotations

import datetime as dt
import shutil
import tempfile
import unittest
from pathlib import Path

import validate

TODAY = dt.date(2026, 12, 27)
SHA = "3d3c42e5aac5ba805825da76410c181273ba90b1"
BODY = "# Title\n\n## Rules\n\n- Do this.\n"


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
