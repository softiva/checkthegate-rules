# CheckTheGate Default Ruleset (`softiva/checkthegate-rules`)

Official public default engineering ruleset for [CheckTheGate](https://github.com/softiva/checkthegate), seeded from [aicgen-data](https://github.com/aicgen/aicgen-data) (MIT).

## Distribution Model

CheckTheGate does **not** bundle a stale copy of these guidelines inside the application binary. Instead, every tagged release here publishes three signed assets on GitHub Releases:

- `ruleset.toml` — manifest containing `kind = "default-ruleset"`, monotonic `release`, semantic `ruleset_version`, and SHA-256 digests of every file in the ruleset.
- `ruleset.toml.minisig` — Ed25519 Minisign signature over `ruleset.toml`.
- `ruleset.tar.gz` — deterministic archive containing `guideline-mappings.yml`, `VERSION`, `LICENSE`, and `guidelines/**/*.md`.

CheckTheGate downloads the latest release from:
`https://github.com/softiva/checkthegate-rules/releases/latest/download/`

and verifies the Minisign signature and every file's SHA-256 digest before activating the ruleset locally.

## Layout

- `VERSION` — semantic version (e.g., `1.0.0`)
- `RELEASE` — strictly increasing integer release number (anti-rollback)
- `guideline-mappings.yml` — guideline index with `path`, `description`, `category`, `languages`, `levels`, `architectures`, `datasources`, `tags`, `priority`, `frameworks`, `triggers`, `globs`, and `always`
- `guidelines/` — plain Markdown engineering rules (no tool-specific frontmatter; rendered per AI tool by CheckTheGate)
- `scripts/validate.py` — validates mappings, file paths, UTF-8 cleanliness, and secret hygiene
- `scripts/package_release.py` — packages deterministic `ruleset.toml` and `ruleset.tar.gz`

## Cutting a Release

1. Update `VERSION` and increment `RELEASE`.
2. Ensure `python scripts/validate.py` passes cleanly.
3. Configure the `RULESET_MINISIGN_SECRET_KEY` secret in GitHub Actions (generated once via `cargo xtask keygen-ruleset <folder>` in CheckTheGate; commit the matching public key into `crates/ctg-set/src/ruleset.rs`).
4. Push tag `v<VERSION>` (e.g. `v1.0.0`). `.github/workflows/release.yml` validates, packages, signs, and publishes the GitHub Release automatically.
