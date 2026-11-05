"""Immutable historical page backups, never a fallback source of current facts."""

import hashlib
import json
import os
from pathlib import Path
import zipfile
from uuid import UUID
from client import KnowledgeError


def page_member(page):
    return "pages/" + str(UUID(page["id"])) + ".json"


def json_bytes(value):
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    ).encode()


def create_backup(path, pages):
    path = Path(path)
    values = {page_member(p): json_bytes(p) for p in pages}
    if len(values) != len(pages) or not pages:
        raise KnowledgeError("备份页面重复或为空")
    manifest = {k: hashlib.sha256(v).hexdigest() for k, v in values.items()}
    values["manifest.json"] = json_bytes(manifest)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for member, value in values.items():
            archive.writestr(member, value)
    with path.open("rb") as saved:
        os.fsync(saved.fileno())
    for page in pages:
        check_backup(path, page)
    return {
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "pages": len(pages),
    }


def check_backup(path, page):
    path = Path(path)
    member = page_member(page)
    try:
        with zipfile.ZipFile(path) as archive:
            if len(archive.namelist()) != len(set(archive.namelist())):
                raise ValueError("duplicate members")
            manifest = json.loads(archive.read("manifest.json"))
            info = archive.getinfo(member)
            if info.file_size > 16 * 1024 * 1024:
                raise ValueError("oversized page")
            raw = archive.read(member)
            if (
                hashlib.sha256(raw).hexdigest() != manifest[member]
                or json.loads(raw) != page
            ):
                raise ValueError("different page")
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        raise KnowledgeError(
            "撤回备份不存在、损坏或不属于当前精确版本；未提交"
        ) from None
    return {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "member": member}


def ensure_backup(path, page):
    if not path:
        raise KnowledgeError(
            "撤回须提供 --backup；先保存精确版本，当前页将改为撤回说明"
        )
    path = Path(path)
    if not path.exists():
        create_backup(path, [page])
    return check_backup(path, page)
