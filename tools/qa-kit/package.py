#!/usr/bin/env python3
"""Build a reproducible, independently installable QA Kit ZIP."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import stat
import zipfile

from install import KIT_DIR, manifest, source_assets, write_state


def build(output_dir, source=KIT_DIR):
    source = source.resolve()
    version = manifest(source)["version"]
    files = source_assets(source)
    for name in ("install.py", "README.md", "manifest.json"):
        path = source / name
        if path.is_symlink():
            raise ValueError(f"源包不接受符号链接：{name}")
        files[name] = path.read_bytes()
    output_dir = output_dir.expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    archive = output_dir / f"qa-kit-{version}.zip"
    checksum = archive.with_suffix(".zip.sha256")
    if archive.is_symlink() or checksum.is_symlink():
        raise ValueError("不能覆盖符号链接制品")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for name, content in sorted(files.items()):
            item = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | (0o755 if name.endswith(".py") else 0o644)) << 16
            bundle.writestr(item, content, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    data = buffer.getvalue()
    sha = hashlib.sha256(data).hexdigest()
    write_state(archive, ("file", data, 0o644))
    write_state(checksum, ("file", f"{sha}  {archive.name}\n".encode(), 0o644))
    return {"archive": str(archive), "sha256": sha, "sha256_file": str(checksum),
            "version": version, "files": len(files)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = build(args.output_dir)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
