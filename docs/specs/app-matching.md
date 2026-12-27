# Spec: app-matching

*Phase 1 of [comprehensive-ruleset](comprehensive-ruleset.md). Research finished 2026-12-27. No CheckTheGate code was changed. This file describes CheckTheGate's internals, so move it there before this repository is made public.*

## Goal

A project gets the guidelines that match it, and only those, in the format each AI tool loads most cheaply. This must hold when the catalogue grows from 119 to about 267 guidelines.

## Recommendation

1. **Use one matching rule everywhere.** A guideline fits when any one of its frameworks, architectures or triggers is present, or when it names none of them.
2. **Work out triggers from what `rules.toml` already stores.** No new settings field is needed.
3. **Save an empty framework list**, so "none found" differs from "never recorded".
4. **Set new projects up at `standard`**, with `full` as a choice.
5. **Write Copilot's on-demand guidelines as skills.**
6. **Ship default skills through the existing shared-skill path.** Leave subagents for a later step.

## Findings

### 1. The code is still in progress, which helps

The affected code is uncommitted work on `feat/workspaces-multistack-and-rulesets`, in a tree with 216 changed files. The `frameworks`, `languages`, `architectures` and `datasources` lists are in no commit on `HEAD` or `main`. Their file format can still change freely. Once released it cannot, because `rules.toml` refuses unknown fields.

### 2. Three pieces of code decide what fits, and they disagree

| Code | Used for | Triggers | Unknown frameworks |
| --- | --- | --- | --- |
| `Mapping::fits` in `ctg-generator/src/catalog.rs` | What a project receives | Ignored | Everything fits |
| `Project::calls_for` in `ctg-generator/src/audit.rs` | "Rules your project may be missing" | Used | Nothing fits |
| `candidates` in `ctg-core/src/model/rules.rs` | What the local model may suggest | Used only with frameworks | Nothing fits |

The audit already has the right rule. Selection should use the same one.

### 3. Measured effect

Ten sample projects, run through a scratch copy of the real analyzer and catalogue at level `full`. Each cell is guidelines / characters of on-demand descriptions.

| Project | Today, 119 | Recommended, 119 | Today's code, 267 | Recommended, 267 | Recommended, 267, `standard` |
| --- | --- | --- | --- | --- | --- |
| Python library | 48 / 4,156 | 27 / 2,080 | 134 / 12,196 | 37 / 2,906 | 26 / 2,030 |
| Rust CLI | 43 / 3,359 | 29 / 2,080 | 99 / 9,523 | 41 / 3,308 | 26 / 2,030 |
| FastAPI service | 47 / 4,064 | 48 / 4,176 | 110 / 10,764 | 93 / 8,598 | 52 / 4,623 |
| Django app | 39 / 3,206 | 40 / 3,472 | 98 / 9,370 | 77 / 6,822 | 42 / 3,524 |
| Next.js app | 48 / 3,474 | 43 / 2,917 | 108 / 9,638 | 75 / 5,463 | 49 / 3,505 |
| Go on Kubernetes | 38 / 3,206 | 39 / 3,472 | 98 / 9,504 | 80 / 7,224 | 43 / 3,658 |
| Terraform only | 43 / 4,156 | 23 / 2,080 | 122 / 12,062 | 34 / 3,174 | 21 / 2,030 |
| Spring Boot service | 38 / 3,359 | 33 / 3,203 | 97 / 9,523 | 63 / 6,151 | 36 / 3,255 |
| Flutter app | 41 / 3,579 | 28 / 2,300 | 99 / 9,743 | 53 / 5,002 | 32 / 2,652 |
| Polyglot monorepo | 56 / 3,320 | 57 / 3,586 | 115 / 9,618 | 103 / 8,008 | 57 / 3,906 |

- **Without the fixes, every project breaks the 6,000-character budget** at 267 guidelines.
- **With them, five of ten still break it at `full`, and none at `standard`.** That is why the default level matters.
- Telling "none" from "unknown" helps only projects with no framework. Triggers do most of the work.

The 267 columns use stand-ins for the 148 planned guidelines, with levels and triggers I assigned. They show the trend, not exact figures.

### 4. Triggers can be derived

The dependency table in `technologies.rs` already says what each technology stands for: `axum` means `api`, `redis` means `cache`. Deriving topics from the stored technologies gave the same result as storing them, except for signals that come only from files:

| Signal | Proposal |
| --- | --- |
| `testing`, from a `tests/` folder | Always on: every project should be tested |
| `ai-tools`, from AI tool files | Always on: a project that uses CheckTheGate uses AI tools |
| `monorepo` | Record it as a technology |
| `api`, from an OpenAPI file alone | Record `openapi` as a technology |

Deriving has a second benefit: when a new ruleset release adds triggers, existing projects match them without being set up again.

### 5. Metadata that must change at the same time

Making triggers count would wrongly drop some guidelines:

| Guideline | Problem | Fix |
| --- | --- | --- |
| `security-injection` | An `essential` guideline that also covers shell commands and paths, but triggers only on `sql`, `api`, `web` | Trigger on `any-project` |
| `typescript-async` | Triggers on `async`, which TypeScript projects never raise | Trigger on `any-project` |
| API guidelines in Next.js | Next.js raises `frontend` only, although it serves APIs | Let Next.js, Nuxt, SvelteKit and Astro raise `api` too |

### 6. Infrastructure tools

Terraform, Kubernetes, Helm, Pulumi, CDK and GitLab CI are detected, but filtered out of the framework list. Letting the `devops` kind through fixes it. This is one condition in `analyzer.rs`.

### 7. Copilot loads every on-demand guideline all the time

On-demand guidelines are written with `applyTo: "**"`. VS Code's documentation says that pattern means all files. The `description` lets the agent choose only in "Local" sessions, and that mode is to be removed in February 2027.

Today that is **8,800 to 16,400 words always loaded** in the ten sample projects. Written as skills, the figure is **0**.

Skills are supported in Copilot CLI, the cloud agent, code review, and agent mode in VS Code, Visual Studio and JetBrains. The change is data only, in `copilot.toml`, with one security consequence: CheckTheGate's guard covers `.github/instructions/` but not `.github/skills/`. Extend `ctg-agents/src/copilot.rs` in the same change.

**Built on 2026-12-27** (uncommitted in `checkthegate`). Three things came up while building it:

- **The watcher ignored Copilot's folders.** It compared only the first folder name, so a change under `.github/instructions/` never caused a rescan. Fixed in `ctg-watch/src/targets.rs`, for both folders.
- **Keeping an edited skill made it always-on.** `ctg resolve keep` on a `SKILL.md` saved the project rule with `always: true`, because the importer took "no file patterns" to mean "always". It affected Claude Code, Codex, Copilot and Gemini CLI. Fixed in `parse_tool_rule` (`ctg-generator/src/import.rs`), so importing and converting a skill are right too. `ctg-core/tests/keep_edits.rs` keeps an edit from each of the six tools.
- **Still open: file patterns are lost on Codex and Gemini CLI.** Those tools get file-specific guidelines as skills, which carry no patterns. Keeping such an edit makes the rule on-demand in every tool. The fix belongs in `kept_rule` (`ctg-core/src/rules.rs`), which would have to take the patterns from the guideline itself.
- **Copilot also reads `.claude/skills/` and `.agents/skills/`.** A project that targets Copilot together with Claude Code or Codex has each on-demand guideline twice under one name. GitHub's and VS Code's documentation do not say whether both are listed. Check this in Copilot itself.

### 8. Scoped rules are the larger hidden cost

Editing one Rust file loads 8,300 to 9,200 words of rules, and in the monorepo about 12,000. No budget covers this today. Most of it is guideline metadata: `rust-tooling`, for example, could load only for `Cargo.toml` and CI files. Fix it in this repository and add a second budget of 6,000 words per edited file.

### 9. Skills are nearly free to add

`Rulebook::plan_with` already copies shared skills into each tool's skill folder, with diff, approval and undo. Default skills can enter the same list. Two limits keep them safe:

- Markdown files only, no scripts. `load_ruleset_dir` already drops `scripts` folders, and a default skill must not bring executable code.
- Names must not start with `aicgen-`, which the app reserves.

### 10. Subagents need more care

| Tool | Can read-only be enforced? | How |
| --- | --- | --- |
| Claude Code | Yes | `tools: Read, Grep, Glob` |
| Copilot | Yes | `tools: ["read", "search"]` |
| Gemini CLI | Yes | `tools` with `read_file`, `grep_search`, `glob`, `list_directory` |
| Cursor | Yes | `readonly: true` |
| Codex | **No** | Its documentation says instructions "don't create a separate read-only sandbox"; the parent session's sandbox applies |
| Antigravity | Unclear | No full tool list is published, and a misspelt tool name can hang the subagent |

Codex also needs TOML instead of Markdown. A renderer needs a new descriptor section, and descriptors refuse unknown sections, so an older app would reject the whole signed pack. Ship it with an app release, not as a pack update.

### 11. The two packagers

`xtask build-ruleset` packs every Markdown file outside `scripts`, including this one. This repository's script packs only `guidelines/`. Both should pack the files that `guideline-mappings.yml` names, plus the mapping, `VERSION` and `LICENSE`.

### Infrastructure

No infrastructure is involved.

## Proposed Steps

| Step | Change | Files | Done when |
| --- | --- | --- | --- |
| 1 | One matching rule; derived topics; optional framework list | `catalog.rs`, `audit.rs`, `project.rs`, `technologies.rs`, `analyzer.rs`, `model/rules.rs`, `gate/diff.rs`, `rules.rs`, `wizard_rules.rs` | Selection and audit agree on all ten sample projects |
| 2 | Metadata fixes from finding 5 | `guideline-mappings.yml` and `scripts/vocabulary.toml` here, `technologies.rs` there | No `essential` guideline is lost by accident |
| 3 | `standard` for new projects | `rules.rs`, `wizard_rules.rs` | The wizard's count and the written file agree |
| 4 (built) | Copilot skills, with the guard | `copilot.toml`, `ctg-agents/src/copilot.rs`, `ctg-watch/src/targets.rs` | No on-demand file has `applyTo: "**"`; edits to `.github/skills/` are guarded |
| 5 | Same file list from both packagers | `ctg-set/src/ruleset.rs`, `scripts/package_release.py` | Both manifests are identical |
| 6 | Budgets as tests | `ctg-generator/tests` | A project over either budget fails the test |
| 7 | Default skills | `ctg-set`, `ctg-core/src/rules.rs` | A default skill appears in the plan for each tool |
| 8 | Remaining descriptor gaps, then subagents | `data/descriptors`, `ctg-descriptors`, `ctg-generator` | A reviewer subagent renders for each tool, marked where read-only is not enforced |

Steps 1 and 2 must ship together. Step 4 was independent and is built.

## Risks

- **Existing projects would lose guidelines.** Projects whose `rules.toml` has no framework list keep exactly what they have, because "unknown" still matches everything. Test this explicitly.
- **Model evaluations may shift.** Matching decides which guidelines the local model is offered, and the held-out audit cases expect specific ids. Re-run the evaluation after step 1.
- **Merge conflicts.** Most of these files are already changed in the working tree. Commit that work first.

## What Was and Was Not Tested

- **Step 4, as built:** the tests of the agent, descriptor, generator, engine, watcher, core, command-line and app crates pass. A Rust project generated with the old build was then updated with the new one. Files that apply to every file went from 25 (9,108 words) to none, apart from one edited by hand, which was kept as it was.
- **Tested:** steps 1 and 4 (without the guard) as a prototype on a scratch copy. All 75 existing generator and descriptor tests pass, with the `project.rs` and `catalog.rs` tests adjusted to the optional list.
- **Not tested:** for step 1, `ctg-core`, the app and its interface were not built with the change. No AI tool was run to confirm what it loads. Loading behaviour comes from each vendor's documentation.
- The ten sample projects were written for this research. The frozen held-out evaluation files were not used.

## Decisions Needed

1. Should new projects start at `standard`? It keeps all ten samples within budget, but new users see fewer rules at first.
2. Should default skills ship with the ruleset (recommended) or with the app?
3. Should Codex get subagents that are read-only by instruction only, or none? I recommend shipping them with a clear label.
