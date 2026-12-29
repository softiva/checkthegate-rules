# CheckTheGate Default Ruleset (`softiva/checkthegate-rules`)

Official public default engineering ruleset and AI tool descriptors for [CheckTheGate](https://github.com/softiva/checkthegate), seeded from [aicgen-data](https://github.com/aicgen/aicgen-data) (MIT).

## Distribution Model

CheckTheGate does **not** bundle a copy of these guidelines and descriptors inside the application. Instead, every tagged release here publishes three signed assets on GitHub Releases:

- `ruleset.toml` — manifest containing `kind = "default-ruleset"`, monotonic `release`, semantic `ruleset_version`, and SHA-256 digests of every file in the ruleset.
- `ruleset.toml.minisig` — Ed25519 Minisign signature over `ruleset.toml`.
- `ruleset.tar.gz` — deterministic archive containing `guideline-mappings.yml`, `VERSION`, `LICENSE`, `NOTICE`, `guidelines/**/*.md`, `descriptors/*.toml`, `workflow/`, `agents/*.md`, and `tips/*.toml`.

CheckTheGate downloads the latest release from:
`https://github.com/softiva/checkthegate-rules/releases/latest/download/`

and verifies the Minisign signature and every file's SHA-256 digest before activating the ruleset locally.

## Layout

- `VERSION` — semantic version (e.g., `1.0.0-beta.1`)
- `RELEASE` — strictly increasing integer release number (anti-rollback)
- `guideline-mappings.yml` — guideline index with `path`, `description`, `category`, `languages`, `levels`, `architectures`, `datasources`, `tags`, `priority`, `frameworks`, `triggers`, `globs`, `always`, `sources`, `reviewed`, and `standards`
- `guidelines/` — plain Markdown engineering rules (no tool-specific frontmatter; rendered per AI tool by CheckTheGate)
- `descriptors/` — one file per AI tool: where it keeps its files and how rules are written for it. See [descriptors/README.md](descriptors/README.md) to add or change one
- `workflow/` — the default workflow: one skill per step, and `workflow.toml` with their order and the reviewers that go with them. Projects get it only when they choose it
- `agents/` — the reviewers, as subagents that may only read
- `tips/` — one file per daily tip, with `title`, `text`, and optionally `tools` (only for users of these AI tools), `needs` (only when a project has it) and `open` (a place in the app)
- `NOTICE` — where parts of the ruleset come from, with their licence
- `scripts/validate.py` — validates mappings, names, file paths, sizes, examples, action pins, UTF-8 cleanliness, and secret hygiene
- `scripts/descriptors.py` — the checks of the AI tool descriptors, used by `validate.py`
- `scripts/extras.py` — the checks of the workflow, the reviewers, and the tips, used by `validate.py`
- `scripts/test_validate.py` — tests for the validator
- `scripts/vocabulary.toml` — the languages, frameworks, architectures, datasources, and triggers CheckTheGate knows
- `scripts/provenance-backlog.txt` — guidelines that still need sources and a review date
- `scripts/check_release.py` — refuses a tag that does not match `VERSION`, or a `RELEASE` that was not raised
- `scripts/package_release.py` — packages deterministic `ruleset.toml` and `ruleset.tar.gz`

## Adding or Changing a Guideline

1. Write plain Markdown that starts with a `# ` heading: 300 to 700 words, never more than 1,300.
2. Add or update its entry in `guideline-mappings.yml`. Use only names from `scripts/vocabulary.toml`; any other name would never match a project.
3. Give `sources` (`https://` addresses) and `reviewed` (the date a person checked every rule against them). Older guidelines without these are listed in `scripts/provenance-backlog.txt`; that list may only get shorter.
4. Pin GitHub actions in examples to a full commit SHA with the version in a comment. Mark deliberately bad examples with ❌ on the same line or the line above.
5. Run `python scripts/test_validate.py` and `python scripts/validate.py` (Python 3.11 or newer).

### Rust Examples

- Code blocks tagged `rust` compile on their own with the standard library only.
- Blocks tagged `rust,ignore` are fragments or need third-party crates.
- Crate names are recommendations, not requirements. Check a crate's current release before copying a version.

## Cutting a Release

1. Update `VERSION` and increment `RELEASE`.
2. Ensure `python scripts/validate.py` passes cleanly.
3. Configure the `RULESET_MINISIGN_SECRET_KEY` secret in GitHub Actions (generated once via `cargo xtask keygen-ruleset <folder outside the repository>` in CheckTheGate, which also adds the matching public key to `crates/ctg-set/keys/ruleset.pub`; commit that file).
4. Push tag `v<VERSION>` (e.g. `v1.0.0-beta.1`). `.github/workflows/release.yml` validates the files, checks that the tag matches `VERSION` and that `RELEASE` is higher than at every earlier tag, then packages, signs, and publishes the GitHub Release automatically.

A published release is never changed. To correct one, raise `VERSION` and `RELEASE` and push a new tag. Turn on immutable releases in the repository's settings, so that GitHub enforces this too.
