# Spec: comprehensive-ruleset

*Draft, 2026-12-27. Goal, stories and criteria were drafted from the maintainer's request and still need their confirmation. Research findings are included below, so the next step is the plan.*

## Goal

Make this repository the most complete, correct and current set of engineering rules for the AI coding tools CheckTheGate supports, covering languages, frameworks, security, DevOps, architecture, data, testing, skills and subagents.

"Comprehensive" is defined as three measurable things, not as a file count:

1. **Coverage of the catalogue.** Every technology CheckTheGate can detect has a guideline, or a recorded reason why not.
2. **Precision per project.** A project receives only the rules that match its stack, within a fixed context budget.
3. **Trust.** Every rule names its source and the date it was last reviewed, and CI rejects contradictions and stale versions.

## User Stories

- As a developer, I get rules for the frameworks, databases and infrastructure I actually use, not only for my language.
- As a developer, I do not get rules for technologies my project does not have.
- As a team lead, I can adopt ready-made reviewer subagents and procedural skills in whichever supported tool each teammate uses.
- As a security reviewer, I can see which OWASP and ASVS areas the rules cover and which they do not.
- As a maintainer, I am told by CI when a rule is stale, contradictory, unsourced or unreachable.

## Acceptance Criteria

### Phase 0: Fix what exists

- [x] Known defects listed under "Quality defects" are corrected.
- [x] Workflows pin every action to a full commit hash, and the signing step runs in a read-only job of its own.
- [x] The 29 unmapped `index.md` files are removed. Their one useful note, on Rust code blocks, is in the README.
- [x] `scripts/validate.py` parses lists and also checks: known languages, frameworks, triggers, architectures and datasources; description length (at most 300 characters); word limits; unmapped files; required `sources` and `reviewed` fields. *The 119 existing guidelines are on a backlog that can only shrink.*

### Phase 1: App prerequisites (in the CheckTheGate repository)

Researched in [app-matching](app-matching.md), which has the measurements and the steps.

- [ ] "No frameworks detected" is distinguished from "frameworks unknown", so framework rules stop reaching projects without that framework.
- [ ] Terraform, Kubernetes, Helm, Pulumi and CDK can be matched through `frameworks`.
- [ ] `triggers` limit which guidelines a project receives, not only which ones are suggested.
- [ ] Both packagers (this repository's script and CheckTheGate's `xtask build-ruleset`) produce the same file list.
- [ ] Descriptors declare subagent locations for all six tools, and the other descriptor gaps below are closed.
- [ ] New projects start at a level that stays within the context budget at 267 guidelines.
- [ ] The ruleset can carry skills and subagents, rendered per tool.

### Phase 2: Content packs

- [ ] Packs A to F below are written, in the order given under "Recommended order".
- [ ] Every detected technology id is named by a guideline or listed in a `coverage-exceptions` file with a reason.
- [ ] Every guideline has: a `Rules` section first, at least one explicit "do not" constraint, a way to check compliance, `sources`, and `reviewed`.

### Phase 3: Skills and subagents

- [ ] Pack G is written once in a neutral format and rendered for each tool.
- [ ] Reviewer subagents are read-only wherever the tool can enforce it, and labelled where it cannot (Codex, possibly Antigravity).

### Phase 4: Proof and upkeep

- [ ] A selection test covers representative projects and fails when a budget is exceeded.
- [ ] A with/without evaluation runs on a fixed task set before a pack is marked `essential`.
- [ ] A scheduled check reports dead source links, unsupported versions and guidelines not reviewed for six months.

## Constraints

- **Context budget per project:** at most 6,000 characters of on-demand descriptions. Claude Code's skill listing gets 1% of the context window, roughly 8,000 characters at 200K tokens (assuming 4 characters per token), and the user's own skills need room too.
- **Rules loaded by editing one file:** at most 6,000 words. Rust projects load up to 9,200 today.
- **Size per guideline:** target 300 to 700 words, hard limit 1,300. Today's longest is 1,289.
- **Archive limits enforced by the app:** 2,000 files, 20 MiB, UTF-8 text only.
- **Compatibility:** the app ignores unknown mapping fields and accepts any listed text file, so new fields and folders are safe for existing builds.
- **Tool-neutral content:** guideline files stay plain Markdown without frontmatter.
- **Licensing:** this repository is MIT. See "Sources and licences" for what may be adapted and what may only be linked.

## Out of Scope

- Mass-importing community rule collections.
- MCP servers and executable hooks in the default ruleset. They run code, so they need a separate security review.
- Supporting AI tools beyond the current six.
- Training or changing CheckTheGate's local models.

---

## Research Findings

### 1. Where things stand

| Measure | Today |
| --- | --- |
| Mapped guidelines | 119, about 64,000 words |
| Guidelines that name a framework | 16 |
| Technologies the app detects from dependencies | 104 ids |
| Of those, named by no guideline | 66 |
| Markdown files that cite no source URL | 138 of 148 |
| Skills or subagents in the ruleset | 0 |

The tool descriptors are **not** in this repository. They live in CheckTheGate under `data/descriptors/` and ship in a different signed pack. Tool-format work therefore happens there, and content work happens here.

No release tag exists in this clone and no public signing key is committed in CheckTheGate yet, so the format can still change without breaking users.

**Topics with no mention at all:** SSRF, passkeys, TLS configuration, webhooks, GraphQL, Kubernetes, SLOs, zero-downtime migrations, load testing, Playwright or Cypress, retrieval (RAG).

**Barely covered:** access control, which is OWASP's first-ranked risk, has one bullet in `security/auth-jwt.md`.

**Language depth is uneven:**

| Language | Present | Missing core topics |
| --- | --- | --- |
| Rust | 9 topics | security |
| TypeScript | 9 topics | security |
| Python | async, basics, testing, tooling, types | error handling, security |
| Swift | basics, concurrency, errors, SwiftUI, testing | tooling, security |
| Dart | async, basics, errors, testing | tooling, security |
| Kotlin | basics, coroutines, idioms, tooling | testing, errors, security |
| PHP | basics, modern, OOP, tooling | testing, errors, security |
| Go | basics, testing, tooling | concurrency, errors, security |
| Java | basics, testing, tooling | concurrency, errors, security |
| C# | basics, testing, tooling | async, errors, security |
| Ruby | basics, testing, tooling | concurrency, errors, security |
| JavaScript | basics, React, testing | async, errors, tooling, security |

### 2. App behaviour that blocks growth

These were read in the CheckTheGate source. The first two were reproduced with a script that copies the selection logic; the app itself was not run.

| Finding | Effect | Where |
| --- | --- | --- |
| An empty framework list is treated as "unknown", and unknown matches everything | A Python project with no frameworks already gets 8 framework-specific rules, including Docker and GitHub Actions. Every framework guide added makes this worse. | `ctg-generator/src/catalog.rs`, `project.rs` |
| `triggers` are used for suggestions but not for selection | A general guideline goes to every project at its level. Adding the 20 security guidelines of Pack A would bring the three projects below to between 6,000 and 6,836 characters, at or over the budget. | `ctg-generator/src/catalog.rs` |
| Infrastructure tools have kind `devops`, which is left out of the framework list except for Docker and GitHub Actions | A guideline with `frameworks: [terraform]` would never match a detected Terraform project | `ctg-generator/src/analyzer.rs` |
| Only 12 languages are detected | Guidelines for C++, shell, PowerShell or SQL would never be selected | `ctg-generator/src/analyzer.rs`, `units.rs` |
| The ruleset has no asset type for skills or subagents | They cannot be shipped or rendered yet | `ctg-generator`, `ctg-descriptors` |
| `load_ruleset_dir` skips any folder called `scripts` and packs every other Markdown file | Skill scripts would be dropped, and this spec would be packed by the `xtask` route but not by the Python route | `ctg-set/src/ruleset.rs` |

What typical projects receive today (simulated):

| Project | basic | standard | full | On-demand description text at full |
| --- | --- | --- | --- | --- |
| Rust CLI with clap | 11 | 34 | 43 | 3,359 characters |
| Python library, no framework | 10 | 39 | 48 | 4,156 characters |
| TypeScript, Next.js, PostgreSQL, Docker | 12 | 39 | 47 | 3,320 characters |

There is room to grow, but not to grow without precise matching.

### 3. Supported tools

Checked against each vendor's documentation on 2026-12-27.

| Tool | Path-scoped rules | Project skills | Project subagents | Required subagent fields |
| --- | --- | --- | --- | --- |
| Claude Code | `.claude/rules/*.md` (`paths`) | `.claude/skills/` | `.claude/agents/*.md` | `name`, `description` |
| Codex | none | `.agents/skills/` | `.codex/agents/*.toml` | `name`, `description`, `developer_instructions` |
| Cursor | `.cursor/rules/*.mdc` (`globs`) | `.cursor/skills/`, `.agents/skills/` | `.cursor/agents/*.md` | none |
| GitHub Copilot | `.github/instructions/*.instructions.md` (`applyTo`) | `.github/skills/`, `.agents/skills/`, `.claude/skills/` | `.github/agents/*.md` | `description` |
| Gemini CLI | none | `.gemini/skills/` | `.gemini/agents/*.md` | `name`, `description` |
| Antigravity | `.agents/rules/*.md` (`trigger: glob`) | `.agents/skills/` | `.agents/agents/<name>.md` | `name`, `description` |

All six tools support both skills and subagents. Skills share one open format; subagents do not, so subagents need a neutral source file and a renderer per tool.

**Descriptor gaps to close in CheckTheGate:**

1. Only Claude Code declares subagents. The other five need an `agents` entry.
2. Copilot writes on-demand guidelines as instruction files with `applyTo: "**"`, which matches every file. At level `full` that keeps 8,800 to 16,400 words loaded at all times in ten sample projects. Changed to skills on 2026-12-27; see [app matching](app-matching.md), finding 7.
3. Antigravity still points `commands` at `.agents/workflows/`. Its documentation says workflows are deprecated in favour of skills.
4. Antigravity has a 20,000-token total budget for global and always-on rules, which nothing checks.
5. Copilot lacks entries for hooks (`.github/hooks/*.json`), prompt files (`.github/prompts/*.prompt.md`) and `AGENTS.md`.
6. Cursor's documentation now redirects to `docs.grok.com` and calls the product Grok Build. The `.cursor/` folders are unchanged. Review the display name and source links.
7. Gemini CLI's site says it was replaced by Antigravity CLI for unpaid and Google One users on 2026-06-18. Status for paid users is not stated. Keep the descriptor, but treat it as the lowest priority.

**Published size limits:** `SKILL.md` under 500 lines and under 5,000 tokens recommended; skill description at most 1,024 characters; `CLAUDE.md` under 200 lines; Copilot agent prompt at most 30,000 characters; Antigravity rule file at most 24,000 bytes.

### 4. What the evidence says about rules

| Study | Result | Limits |
| --- | --- | --- |
| [Guardrails Beat Guidance](https://arxiv.org/abs/2604.11088) (v2, May 2026), over 5,000 runs | With rules 56.9 to 63.8% success, without 50.0%; no single comparison was significant. Success stayed flat from 1 to 50 rules. In an 18-rule test, all three helpful rules were "do not" rules. Only "do not refactor unrelated code" was significant on its own. | One agent, one model, one benchmark; low statistical power |
| [Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988) (v3, September 2026), 4 models | No significant change in success. Cost rose by over 20% on average. Files written by developers did better than files generated by a model. | Python only; success measured, not security or maintainability |
| Project CodeGuard's own benchmark | Reported as security findings falling from 415 to 264 with 22 rules | **Unverified.** Seen only in a search summary; the likely source page refused access |

Consequences for this ruleset:

- A large catalogue is fine. Loading more of it into each project adds cost, with no proven extra gain.
- Write constraints ("do not…") alongside advice.
- Neither study measured security or maintainability, so this ruleset needs its own evaluation (Phase 4).
- Do not bulk-generate files. Draft with a model if useful, but a person must verify each rule against its source.

### 5. Quality defects

All corrected on 2026-12-27.

| Defect | Where |
| --- | --- |
| The rule says to avoid `unsafe-inline`, and the examples use it | `security/headers.md:25`, `:26`, `:71` |
| Pseudo-code instead of usable examples (`FROM base-image`, `Resource S3Bucket`) | `devops/practices.md` |
| Actions referenced by tag, against this ruleset's own `github-actions-trust` guideline | `devops/ci-cd.md`, `language/rust/tooling.md`, and this repository's two workflows |
| The release job combined write access, the signing key and a third-party action referenced by tag | `.github/workflows/release.yml` |
| The release workflow was not valid YAML (a line outside its block), so no release could have run | `.github/workflows/release.yml` |
| Java guidance names 17 and 21 but not the current LTS, 25 | `language/java/basics.md` |
| PHP guidance accepts 8.2, whose support ends on 2026-12-31 | `language/php/basics.md` |

### 6. Version baseline

From [endoflife.date](https://endoflife.date) and the npm, Dart and Swift release feeds on 2026-12-27. Store this as data and check guidelines against it.

| Technology | Current | Supported range or LTS |
| --- | --- | --- |
| Java | 27 | LTS 17, 21, 25 |
| Node.js | 26 | LTS 22, 24, 26 |
| Python | 3.15 | 3.11 and later |
| Go | 1.27 | 1.26 and later |
| PHP | 8.6 | 8.3 and later from January 2027 |
| Ruby | 4.0 | 3.3 and later |
| Rust / TypeScript / Kotlin | 1.100 / 7.1 / 2.5 | Kotlin 2.4 and later |
| Swift / Dart | 6.4 / 3.14 | |
| Django / Rails / Laravel / Spring Boot | 6.1 / 8.1 / 13 / 4.2 | Django LTS 5.2 |
| React / Next.js / Angular / Vue | 19 / 16 / 22 / 3.5 | |
| PostgreSQL / Kubernetes / Terraform | 19 / 1.38 / 1.17 | PostgreSQL 15 and later; Kubernetes 1.35 and later |

.NET is not in this table: the feed gave no usable data. A web search indicated .NET 10 is the LTS line and .NET 11 is current. Confirm before writing the C# rules.

### 7. Sources and licences

| Source | Licence | Use |
| --- | --- | --- |
| [awesome-copilot](https://github.com/github/awesome-copilot), [Supabase](https://github.com/supabase/agent-skills), [Expo](https://github.com/expo/skills), [Stripe](https://github.com/stripe/ai) skills | MIT | May be adapted with the notice kept |
| [awesome-cursorrules](https://github.com/PatrickJS/awesome-cursorrules) | CC0 | May be adapted; quality varies |
| [Project CodeGuard](https://github.com/cosai-oasis/project-codeguard) | CC BY 4.0 | May be adapted with attribution |
| [OWASP ASVS](https://github.com/OWASP/ASVS), [Cheat Sheets](https://github.com/OWASP/CheatSheetSeries), [Trail of Bits skills](https://github.com/trailofbits/skills) | CC BY-SA 4.0 | Link and write in our own words; share-alike does not fit an MIT repository |
| [HashiCorp skills](https://github.com/hashicorp/agent-skills) | MPL 2.0 | Link only |
| [Vercel](https://github.com/vercel-labs/agent-skills), [Angular](https://github.com/angular/skills), [Anthropic](https://github.com/anthropics/skills) skills | No licence file found at the root; Anthropic's README says many of its skills are Apache 2.0 | Link only until confirmed |

Official language and framework documentation is the primary source for every rule. Collections are for finding gaps.

---

## Target Catalogue

148 new guidelines, taking the total from 119 to 267, plus 18 skills and subagents. The list is a proposal; the exception file records anything dropped.

### Pack A: Security (20)

Mapped to [OWASP Top 10:2025](https://top10.owasp.org/2025/0x00_2025-Introduction), ASVS 5.0 chapters, the [LLM Top 10](https://genai.owasp.org/llm-top-10/) and the [Agentic Top 10](https://genai.owasp.org/ai-security-initiative/top-10-for-agentic-applications/).

| Area | Guidelines |
| --- | --- |
| Access | access control (A01, V8), multi-tenancy, sessions (V7), OAuth and OIDC (V10), passwords and passkeys (A07, V6) |
| Input and output | SSRF and outbound requests (A01), browser security: XSS and CSRF (V3), file handling (V5), deserialization and parsers (A08), webhooks |
| Data | cryptography (A04, V11), transport security (V12), privacy and data protection (V14) |
| Operations | secure configuration (A02, V13), security logging and alerting (A09, V16), threat modelling (A06), business-logic abuse (V2) |
| AI systems | LLM applications (LLM01 to LLM10), agentic applications (ASI01 to ASI10), building MCP servers |

### Pack B: Frameworks and data stores (49)

| Area | Guidelines |
| --- | --- |
| Backend (15) | Express, Fastify, NestJS, Hono, FastAPI, Django, Flask, Go HTTP (Gin, Echo, Fiber), Spring Boot, Rails, Laravel, ASP.NET Core, gRPC, GraphQL, tRPC |
| Frontend (6) | Next.js, Vue, Nuxt, Svelte, Angular, Astro |
| Mobile and desktop (5) | React Native and Expo, Flutter, Compose, Tauri, Electron |
| Data (14) | PostgreSQL, MySQL, SQLite, MongoDB, DynamoDB, Firestore, Cassandra, Redis, Prisma, Drizzle, other Node ORMs, SQLAlchemy and Alembic, GORM, Rust SQL (SQLx, Diesel, SeaORM) |
| Messaging (5) | Kafka, RabbitMQ, SQS, NATS, job queues (BullMQ, Celery) |
| Testing and CLI (4) | browser end-to-end tests (Playwright, Cypress), Node CLIs, Python CLIs, Cobra |

Unit-test libraries such as pytest and JUnit stay in the language testing guides and go in the exception file.

### Pack C: Language depth (30)

The missing topics from the table in section 1. Rust, TypeScript, Python, Swift and Dart are nearly complete; JavaScript, Go, Java, C#, Ruby, Kotlin and PHP get most of the work.

### Pack D: DevOps and platform (13)

Terraform, Kubernetes, Helm, Pulumi and CDK, GitLab CI, releases and versioning, deployment strategies and rollback, SLOs and alerting, incident response, cloud IAM, build provenance, backup and recovery, OpenTelemetry.

### Pack E: Architecture, API, data, testing, frontend quality, practice (28)

| Area | Guidelines |
| --- | --- |
| Architecture (6) | decision records, monorepos, background jobs, CQRS and event sourcing, offline and sync, LLM application design |
| API (4) | idempotency, error format, OpenAPI contracts, rate limits |
| Data (4) | zero-downtime migrations, transactions and isolation, query review, vector search |
| Testing (6) | contract, property-based and fuzz, load, flaky tests, accessibility, LLM evaluations |
| Frontend quality (4) | accessibility, internationalization, web performance, design tokens |
| Practice (4) | working with AI agents, debugging, dependency upgrades, legacy code |

### Pack F: New languages (8, needs app support)

C and C++ (basics, memory safety, tooling, testing), shell (safety, testing), PowerShell, SQL.

### Pack G: Skills and subagents (18)

Skills are procedures and subagents are reviewers. Reference knowledge stays in guidelines.

| Type | Items |
| --- | --- |
| Skills (10) | write a spec, plan a change, debug a failure, add tests, review a diff, upgrade a dependency, write a migration, threat-model a feature, prepare a release, review an incident |
| Subagents (8) | security, architecture, tests, performance, dependencies, accessibility, database migrations, documentation |

## Proposed Mapping Fields

Existing builds ignore these, so they can be added at once.

```yaml
security-access-control:
  path: guidelines/security/access-control.md
  description: "..."
  category: Security
  priority: essential
  triggers: [api, auth]
  sources:
    - https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html
  standards: [OWASP-A01:2025, ASVS-V8]
  reviewed: 2026-12-27
```

## Recommended Order

1. **Phase 0**, because new content would otherwise copy the current defects and pass a validator that cannot see them.
2. **Phase 1**, because every pack makes the selection problems worse. Content can be written in parallel, but should not be released before these fixes.
3. **Pack A**, because the gaps are the most serious: OWASP's first-ranked risk has one bullet today.
4. **Pack B**, then **C**, **D** and **E**.
5. **Pack G** once the renderer exists, then **Pack F**.

## Open Questions

1. Should skills and subagents ship in this ruleset (recommended, one signed release for all content) or in the app's own default set?
2. Is a coverage exception acceptable for low-use technologies such as CouchDB, or must each have a guide?
3. This repository is described as public. Is it acceptable for this spec to name CheckTheGate source files, or should section 2 move to the CheckTheGate repository before committing?
