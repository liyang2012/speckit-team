#!/usr/bin/env python3
"""Install only QA assets. Preview by default; never install or update team."""

import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import uuid

KIT_DIR = Path(__file__).resolve().parent
SKILLS = ("qa-spec-review", "qa-plan", "qa-design", "qa-scenario-automation")
TEMPLATES = tuple(f"qa-{name}-template.md" for name in (
    "plan", "research", "data-model", "tasks", "cases", "data-preparation", "run", "report"))
CONFIG = ".specify/team-assets.json"
LOCK = ".specify/qa-kit.lock.json"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def manifest(source):
    data = json.loads((source / "manifest.json").read_text())
    if data.get("name") != "qa-kit" or data.get("schema_version") != "1.0" or not re.fullmatch(
            r"\d+\.\d+\.\d+", data.get("version", "")):
        raise ValueError("无效的 QA Kit manifest.json")
    return data


def local(root, relative, allow_link=False):
    rel = Path(relative)
    if rel.is_absolute() or ".." in rel.parts or not relative:
        raise ValueError(f"资产必须使用项目内相对路径：{relative}")
    path = root / rel
    for parent in path.parents:
        if parent == root:
            break
        if parent.is_symlink():
            raise ValueError(f"资产父目录不接受符号链接：{relative}")
    if path.is_symlink() and not allow_link:
        raise ValueError(f"资产源文件/安装文件不接受符号链接：{relative}")
    return path


def owned(relative):
    return (relative == CONFIG or relative in {f".specify/templates/{n}" for n in TEMPLATES}
            or any(relative.startswith(f".qoder/skills/{name}/") for name in SKILLS))


def source_assets(source):
    files = {CONFIG: local(source, CONFIG).read_bytes()}
    for name in TEMPLATES:
        relative = f".specify/templates/{name}"
        files[relative] = local(source, relative).read_bytes()
    for skill in SKILLS:
        directory = local(source, f".qoder/skills/{skill}")
        if not (directory / "SKILL.md").is_file():
            raise ValueError(f"缺少技能入口：{skill}")
        for path in sorted(directory.rglob("*")):
            if any(p in ("__pycache__", ".DS_Store") for p in path.parts):
                continue
            if path.suffix in (".pyc", ".pyo") or path.name.startswith("test_"):
                continue
            relative = path.relative_to(source).as_posix()
            if path.is_symlink():
                raise ValueError(f"源包不接受符号链接：{relative}")
            if path.is_file():
                files[relative] = local(source, relative).read_bytes()
    return files


def merge_config(current, incoming, previous, conflicts):
    """Replace owned QA slots; append review hooks; preserve other project slots."""
    if current.get("schema_version", "1.0") != "1.0":
        raise ValueError("不支持的 team-assets.json schema_version")
    result = copy.deepcopy(current)
    result["schema_version"] = "1.0"

    def assign(destination, key, value, old, label):
        if key in destination and destination[key] != value and destination[key] != old.get(key):
            conflicts.append(label)
        destination[key] = copy.deepcopy(value)

    for section in ("templates", "skills", "contexts"):
        mapping = result.setdefault(section, {})
        if not isinstance(mapping, dict):
            raise ValueError(f"team-assets.json 的 {section} 必须为对象")
        for slot, values in incoming.get(section, {}).items():
            if section == "skills" and slot in ("team.contracts", "team.review"):
                existing = mapping.get(slot, [])
                if not isinstance(existing, list):
                    raise ValueError(f"技能挂载必须为列表：{slot}")
                old_values = previous.get(section, {}).get(slot, [])
                mapping[slot] = list(dict.fromkeys([v for v in existing if v not in old_values] + values))
            else:
                assign(mapping, slot, values, previous.get(section, {}), f"{CONFIG}:{section}.{slot}")
    for key in ("context", "qa_results"):
        assign(result, key, incoming[key], previous, f"{CONFIG}:{key}")
    return result


def snapshot(path):
    if path.is_symlink():
        return ("link", os.readlink(path), None)
    if path.exists():
        if not path.is_file():
            raise ValueError(f"不会覆盖或删除已有目录：{path}")
        return ("file", path.read_bytes(), stat.S_IMODE(path.stat().st_mode))
    return ("absent", None, None)


def write_state(path, state):
    kind, value, mode = state
    if kind == "absent":
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".qa-kit-", dir=path.parent)
    os.close(fd)
    temporary = Path(name)
    try:
        if kind == "link":
            temporary.unlink()
            temporary.symlink_to(value)
        else:
            temporary.write_bytes(value)
            temporary.chmod(mode if mode is not None else 0o644)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def prepare(target, source=KIT_DIR):
    target, source = target.expanduser().resolve(), source.resolve()
    if target == source or not local(target, ".specify").is_dir():
        raise ValueError("目标须是含 .specify/ 的项目，不能是 QA Kit 源目录")
    meta = manifest(source)
    team_manifest = target / ".specify/extensions/team/extension.yml"
    if (source / CONFIG).is_file() and json.loads((source / CONFIG).read_text()).get("contexts") and team_manifest.is_file():
        text = local(target, ".specify/extensions/team/extension.yml").read_text()
        version = re.search(r'^  version: "([0-9]+)\.([0-9]+)\.([0-9]+)"$', text, re.M)
        if not version or tuple(map(int, version.groups())) < (0, 2, 0):
            raise ValueError("按任务加载需要 team >=0.2.0；请先更新已安装 team，QA 资产未写入")
    assets = source_assets(source)
    source_hash = digest(json_bytes({p: digest(b) for p, b in sorted(assets.items())}))
    lock_path = local(target, LOCK)
    previous = json.loads(lock_path.read_text()) if lock_path.is_file() else {}
    if previous and (previous.get("schema_version") != "1.0" or previous.get("name") != "qa-kit"):
        raise ValueError("无法识别已有 qa-kit.lock.json")
    current_path = local(target, CONFIG)
    current = json.loads(current_path.read_text()) if current_path.is_file() else {}
    incoming = json.loads(assets[CONFIG])
    conflicts = []
    merged = merge_config(current, incoming, previous.get("team_config", {}), conflicts)
    assets[CONFIG] = current_path.read_bytes() if current_path.is_file() and merged == current else json_bytes(merged)
    changes = {}
    for relative, content in assets.items():
        path = local(target, relative)
        state = snapshot(path)
        if state[0] == "file" and state[1] == content:
            continue
        if (relative != CONFIG and state[0] == "file"
                and digest(state[1]) != previous.get("files", {}).get(relative)):
            conflicts.append(relative)
        changes[relative] = ("file", content, state[2])
    # Remove only formerly managed files, never an entire skill directory.
    for relative, old_hash in previous.get("files", {}).items():
        if not owned(relative):
            raise ValueError(f"安装记录包含非 QA 资产：{relative}")
        if relative in assets:
            continue
        state = snapshot(local(target, relative))
        if state[0] != "absent":
            if state[0] != "file" or digest(state[1]) != old_hash:
                conflicts.append(relative)
            changes[relative] = ("absent", None, None)
    aliases = {f".agents/skills/{s}": f"../../.qoder/skills/{s}" for s in SKILLS}
    for relative, value in aliases.items():
        state = snapshot(local(target, relative, allow_link=True))
        if state[:2] == ("link", value):
            continue
        if state[0] != "absent":
            conflicts.append(relative)
        changes[relative] = ("link", value, None)
    record = {"schema_version": "1.0", "name": "qa-kit", "version": meta["version"],
              "source_digest": source_hash, "files": {p: digest(b) for p, b in sorted(assets.items())},
              "links": aliases, "team_config": incoming}
    lock_matches = all(previous.get(k) == v for k, v in record.items())
    return target, changes, sorted(set(conflicts)), record, lock_matches


def install(target, source=KIT_DIR, *, execute=False, force=False, check=False):
    target, changes, conflicts, record, lock_matches = prepare(target, source)
    result = {"target": str(target), "version": record["version"], "execute": execute,
              "team_extension_changed": False, "changes": sorted(changes), "conflicts": conflicts,
              "status": "current" if not changes and lock_matches else "pending"}
    if check:
        result["status"] = "current" if not changes and lock_matches else "drift"
        return result
    if not execute:
        return result
    if conflicts and not force:
        raise ValueError("检测到已有定制；未写入。使用 --force 时会先备份：\n" + "\n".join(conflicts))
    if not changes and lock_matches:
        return result
    record["installed_at"] = datetime.now(timezone.utc).isoformat()
    changes[LOCK] = ("file", json_bytes(record), 0o644)
    before = {p: snapshot(local(target, p, allow_link=p.startswith(".agents/skills/"))) for p in changes}
    backup = None
    if any(state[0] != "absent" for state in before.values()):
        suffix = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
        backup = local(target, f".specify/backups/qa-kit/{suffix}")
        backup.mkdir(parents=True, exist_ok=False)
        for relative, state in before.items():
            if state[0] != "absent":
                write_state(backup / relative, state)
    applied = []
    try:
        for relative, state in changes.items():
            path = local(target, relative, allow_link=relative.startswith(".agents/skills/"))
            if snapshot(path) != before[relative]:
                raise ValueError(f"安装期间文件发生变化：{relative}")
            write_state(path, state)
            applied.append(relative)
    except Exception:
        for relative in reversed(applied):
            write_state(target / relative, before[relative])
        raise
    result.update(status="installed", backup=str(backup) if backup else None)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, default=Path.cwd())
    parser.add_argument("--force", action="store_true", help="备份后替换冲突的 QA 资产；保留其他文件")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--execute", action="store_true", help="实际安装；默认仅预览")
    mode.add_argument("--check", action="store_true", help="只读核对安装版本、文件与技能入口")
    args = parser.parse_args()
    try:
        result = install(args.target, execute=args.execute, force=args.force, check=args.check)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] == "drift" or (bool(result["conflicts"]) and not args.force))


if __name__ == "__main__":
    raise SystemExit(main())
