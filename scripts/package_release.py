#!/usr/bin/env python3
"""Build deterministic ruleset.toml and ruleset.tar.gz ready for minisign signing."""
from __future__ import annotations

import gzip
import hashlib
import io
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def collect_files() -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for fixed in ("guideline-mappings.yml", "VERSION", "LICENSE", "NOTICE"):
        p = ROOT / fixed
        if p.is_file():
            files[fixed] = p.read_bytes()
    for md in sorted((ROOT / "guidelines").rglob("*.md")):
        rel = md.relative_to(ROOT).as_posix()
        files[rel] = md.read_bytes()
    tools = sorted((ROOT / "descriptors").glob("*.toml"))
    if not tools:
        raise SystemExit("ERROR: no AI tool is described in descriptors/, and a release needs them")
    for tool in tools:
        files[tool.relative_to(ROOT).as_posix()] = tool.read_bytes()
    for pattern in ("workflow/workflow.toml", "workflow/*/SKILL.md", "agents/*.md", "tips/*.toml"):
        for path in sorted(ROOT.glob(pattern)):
            files[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    return dict(sorted(files.items()))


def main() -> int:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist"
    out_dir.mkdir(parents=True, exist_ok=True)
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    release = int((ROOT / "RELEASE").read_text(encoding="utf-8").strip())
    files = collect_files()

    # Build deterministic tar.gz
    tar_path = out_dir / "ruleset.tar.gz"
    with tar_path.open("wb") as archive:
        with gzip.GzipFile(fileobj=archive, mode="wb", filename="", mtime=0, compresslevel=9) as stream:
            with tarfile.open(fileobj=stream, mode="w", format=tarfile.GNU_FORMAT) as tf:
                for rel, data in files.items():
                    info = tarfile.TarInfo(name=rel)
                    info.size = len(data)
                    info.mode = 0o644
                    info.mtime = 0
                    info.uid = 0
                    info.gid = 0
                    info.uname = ""
                    info.gname = ""
                    tf.addfile(info, io.BytesIO(data))

    # Build ruleset.toml matching ctg-set::ruleset::RulesetManifest
    lines = [
        'kind = "default-ruleset"',
        f"release = {release}",
        f'ruleset_version = "{version}"',
        "",
        "[files]",
    ]
    for rel, data in files.items():
        digest = hashlib.sha256(data).hexdigest()
        escaped = rel.replace("\\", "\\\\").replace('"', '\\"')
        lines.append(f'"{escaped}" = "{digest}"')
    manifest_text = "\n".join(lines) + "\n"
    (out_dir / "ruleset.toml").write_text(manifest_text, encoding="utf-8", newline="\n")
    print(f"Packaged ruleset v{version} (release {release}, {len(files)} files) into {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
