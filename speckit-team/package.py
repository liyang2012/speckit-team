#!/usr/bin/env python3
"""Build a deterministic runtime-only Spec Kit extension archive, without installing it."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import zipfile


SOURCE = Path(__file__).resolve().parent
FILES = (
    "extension.yml", ".extensionignore", "run.py", "gates.py", "contracts.py", "audit.py",
    "project_assets.py", "qa_results.py", "direct.py", "qa-results-protocol.md",
    "workflow.yml", "requirements.txt", "README.md", "TUTORIAL.md",
)
DIRECTORIES = ("commands", "roles", "templates", "compatibility")
IGNORED_NAMES = {"__pycache__", ".DS_Store"}


def package_version(source):
    manifest = (source / "extension.yml").read_text(encoding="utf-8")
    match = re.search(r'^  version: "([0-9]+\.[0-9]+\.[0-9]+)"$', manifest, re.MULTILINE)
    if not match:
        raise ValueError("extension.yml must declare a quoted release version")
    return match.group(1)


def package_files(source):
    """Use an explicit runtime allowlist; never include test evidence or local outputs."""
    source = source.resolve()
    files = []
    for relative in FILES:
        path = source / relative
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Missing or unsafe runtime file: {relative}")
        files.append(path)
    for relative in DIRECTORIES:
        directory = source / relative
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError(f"Missing or unsafe runtime directory: {relative}")
        for path in sorted(directory.rglob("*")):
            if path.is_symlink():
                raise ValueError(f"Symlinks are not packaged: {path.relative_to(source)}")
            if any(part in IGNORED_NAMES for part in path.relative_to(directory).parts):
                continue
            if path.is_file() and path.suffix not in (".pyc", ".pyo") and not path.name.startswith("test_"):
                files.append(path)
    return sorted(files, key=lambda path: path.relative_to(source).as_posix())


def atomic_write(path, content):
    descriptor, name = tempfile.mkstemp(prefix=".team-package-", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def build(output_dir, source=SOURCE):
    source = source.resolve()
    version = package_version(source)
    inputs = package_files(source)
    output_dir = output_dir.expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    archive = output_dir / f"speckit-team-{version}.zip"
    checksum = archive.with_suffix(".zip.sha256")
    if archive.is_symlink() or checksum.is_symlink():
        raise ValueError("Refusing to replace a symlinked package output")
    descriptor, name = tempfile.mkstemp(prefix=".team-package-", dir=output_dir)
    os.close(descriptor)
    temporary = Path(name)
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
            for path in inputs:
                relative = path.relative_to(source).as_posix()
                item = zipfile.ZipInfo(relative, date_time=(1980, 1, 1, 0, 0, 0))
                item.compress_type = zipfile.ZIP_DEFLATED
                item.create_system = 3
                mode = 0o755 if path.suffix == ".py" else 0o644
                item.external_attr = (stat.S_IFREG | mode) << 16
                bundle.writestr(item, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        digest = hashlib.sha256(temporary.read_bytes()).hexdigest()
        os.replace(temporary, archive)
        atomic_write(checksum, f"{digest}  {archive.name}\n".encode("ascii"))
    finally:
        temporary.unlink(missing_ok=True)
    return {"archive": str(archive), "sha256_file": str(checksum), "sha256": digest,
            "version": version, "files": len(inputs)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path,
                        help="Explicit directory for the ZIP and SHA256 sidecar; no installation is performed")
    args = parser.parse_args()
    try:
        result = build(args.output_dir)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
