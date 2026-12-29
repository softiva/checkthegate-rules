# AI tool descriptors

One TOML file per AI coding tool, named after the tool's id (`claude-code.toml`). It tells CheckTheGate where the tool
keeps its files and how rules are written for it. Supporting a new tool, or following a tool's format change, means
editing a file here and publishing a release. Users need no app update.

CheckTheGate refuses unknown fields. `scripts/validate.py` checks the same rules, and CheckTheGate's own checks read
every file here with the app's parser.

| Section | Says |
| --- | --- |
| `schema`, `id`, `name`, `versions` | Format version (1), tool id, display name, the tool versions the file is right for (`"*"` for any) |
| `[[files]]` | Each of the tool's files: `kind`, `scope` (`project`, `local`, `user`, `system`), `format`, and `path` per system |
| `[[guidelines]]` | How a guideline file looks for each `delivery` (`always`, `scoped` or `on-demand`): path and frontmatter templates |
| `[[mcp]]` | Where MCP servers are configured: the file, a JSON pointer to the servers, field names |
| `also_reads` | Files of other tools that this one reads too, so that nothing is written for it twice |
| `[skills]` | How a skill is marked that only a person starts, and what they type |
| `[subagents]` | Where a subagent goes, its whole file as a template, and the tool names behind `read`, `search`, `edit`, `shell` and `web` |
| `[hooks]` | Only for tools whose hooks work as Claude Code's: the file, the events and fields that mean the same |
| `[permissions]` | Only for tools that keep rules about commands in a project: the file and its format |
| `[personal]` | Where the tool keeps a person's own instructions, skills and subagents |

`kind` is one of `instructions`, `rules`, `settings`, `mcp`, `hooks`, `skills`, `agents`, `commands` and `ignore`.
`format` is one of `markdown`, `json`, `toml` and `text`.

## Adding a tool

1. Copy the file of a similar tool to `<tool id>.toml`. Ids are lowercase letters, digits and single hyphens.
2. Name your sources in a comment at the top: the pages of the tool's documentation.
3. Run `python scripts/test_validate.py` and `python scripts/validate.py`.

A new tool is scanned with CheckTheGate's basic checks straight away: secrets, hooks, MCP servers, instructions. These
protections are part of the app and come with an app release:

- spotting risky permissions in the tool's settings,
- protecting the tool's settings files from other tools' hooks,
- reading the tool's version.

A new section or field needs an app release first. A descriptor that an app version cannot read is skipped there, and
the app says so.

## Paths

`path.all` applies to every system unless `path.linux`, `path.macos` or `path.windows` is given. A path starts with
`{project}`, `{home}` or `{config}` (`~/.config`, `~/Library/Application Support`, `%APPDATA%`) or is absolute.
Separate components with `/` on every system; `..` is not allowed. Project files must be under `{project}`, system
files absolute.

## Template variables

| Where | Variables |
| --- | --- |
| `guidelines.path` | `{project}`, `{slug}`, `{skill_name}` (and `{part}` in `part_path`) |
| `guidelines.frontmatter` | `{skill_name}`, `{description_json}`, `{globs_list}`, `{globs_json}` |
| `mcp.servers` | `{project}` (the project's path) |
| `skills.start` | `{skill_name}` |
| `subagents.path` | `{project}`, `{name}` |
| `subagents.template` | `{name}`, `{description_json}`, `{access}` (one line, or nothing), `{body}`, `{body_json}` |
| `subagents.tools_line` | `{tools}` (with commas), `{tools_json}` |

Names ending in `_json` are inserted already JSON-encoded, quotes included.
