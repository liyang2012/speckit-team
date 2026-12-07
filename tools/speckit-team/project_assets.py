"""Resolve project-owned templates and skills without changing team protocols."""

import hashlib
import importlib.util
import json
import re
from pathlib import Path

CONFIG = ".specify/team-assets.json"
STAGES = {"contracts", "plan", "tasks", "analyze", "implement", "review", "converge", "handoff", "report"}
ROLES = {"team", "frontend", "backend", "qa"}
SLOTS = {f"{role}.{stage}" for role in ROLES for stage in STAGES} | {"qa.cases", "qa.run"}
AUDIT_SPEC = importlib.util.spec_from_file_location("team_assets_audit", Path(__file__).with_name("audit.py"))
asset_audit = importlib.util.module_from_spec(AUDIT_SPEC)
AUDIT_SPEC.loader.exec_module(asset_audit)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def local_file(root, relative):
    """Configuration paths are real, nonempty files under this project."""
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute() or ".." in Path(relative).parts:
        raise ValueError(f"项目资产路径必须为工作区相对路径：{relative}")
    path = root / relative
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"项目资产超出工作区：{relative}")
    for part in (path, *path.parents):
        if part == root:
            break
        if part.is_symlink():
            raise ValueError(f"项目资产不接受符号链接：{relative}；请配置真实源路径")
    if not path.is_file() or not path.read_bytes().strip():
        raise ValueError(f"项目资产缺失或为空：{relative}")
    return path


def load(feature):
    if feature is None:
        return None
    root = Path(feature).resolve().parent.parent
    config_path = root / CONFIG
    if not config_path.exists() and not config_path.is_symlink():
        return None
    local_file(root, CONFIG)
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeError) as error:
        raise ValueError("无法读取项目资产配置 team-assets.json") from error
    if not isinstance(config, dict) or config.get("schema_version") != "1.0" or set(config) - {"schema_version", "templates", "skills", "context", "qa_results", "contexts"}:
        raise ValueError("不支持的项目资产配置格式")
    for key, allowed in (("templates", SLOTS), ("skills", {f"{r}.{s}" for r in ROLES for s in STAGES})):
        mapping = config.get(key, {})
        if not isinstance(mapping, dict) or set(mapping) - allowed:
            raise ValueError(f"未知项目资产配置项：{key}")
        for slot, values in mapping.items():
            if not isinstance(values, list) or not values or len(set(str(v) for v in values)) != len(values):
                raise ValueError(f"项目资产 {slot} 必须是非空且不重复的路径列表")
            for value in values:
                path = local_file(root, value)
                if key == "skills" and path.name != "SKILL.md":
                    raise ValueError("技能入口必须指向 SKILL.md")
    contexts = config.get("contexts", {})
    allowed_contexts = {"qa.implement." + m for m in ("design", "prepare", "run", "verify")} | {"qa.report"}
    if not isinstance(contexts, dict) or set(contexts) - allowed_contexts:
        raise ValueError("未知按任务加载配置")
    for name, profile in contexts.items():
        if not isinstance(profile, dict) or set(profile) != {"resources", "templates"}:
            raise ValueError("任务上下文须包含 resources/templates")
        for field in ("resources", "templates"):
            values = profile[field]
            if not isinstance(values, list) or (field == "resources" and not values) or any(not isinstance(v, str) for v in values) or len(values) != len(set(values)):
                raise ValueError("任务上下文路径列表无效")
            for value in values:
                local_file(root, value)
    if "context" in config:
        local_file(root, config["context"])
    if "qa_results" in config:
        policy = config["qa_results"]
        if not isinstance(policy, dict) or set(policy) != {"mode", "summarizer"} or policy["mode"] != "assertion_manifest":
            raise ValueError("qa_results 必须指定 assertion_manifest 模式与 summarizer 源路径")
        local_file(root, policy["summarizer"])
    return root, config


def templates(feature, slot):
    loaded = load(feature)
    if loaded is None or slot not in loaded[1].get("templates", {}):
        return None
    root, config = loaded
    return [local_file(root, p) for p in config["templates"][slot]]


def _role_configured(config, role):
    prefix = f"{role}."
    if any(k.startswith(prefix) for k in (*config.get("templates", {}), *config.get("skills", {}))):
        return True
    return role == "qa" and bool(config.get("qa_results") or config.get("contexts"))


def identity(feature, stage=None, role=None):
    """Bind configuration and supporting skill resources, not just their names.

    When stage/role are provided (for template_identity), roles without configured
    project assets (e.g. frontend/backend) return None so R&D baselines remain
    untouched, and helper scripts under scripts/ are decoupled from plan/tasks
    template baselines while remaining protected in full identity(feature) checks.
    """
    loaded = load(feature)
    if loaded is None:
        return None
    root, config = loaded
    if role is not None and not _role_configured(config, role):
        return None
    include_scripts = stage is None and role is None
    paths = {local_file(root, CONFIG)}
    if include_scripts and config.get("qa_results"):
        paths.add(local_file(root, config["qa_results"]["summarizer"]))
    for slot, values in config.get("templates", {}).items():
        if role is None or slot.startswith(f"{role}."):
            paths.update(local_file(root, p) for p in values)
    for slot, values in config.get("skills", {}).items():
        if role is None or slot.startswith(f"{role}."):
            for value in values:
                entry = local_file(root, value)
                paths.add(entry)
                for resource in entry.parent.rglob("*"):
                    if asset_audit.is_ignored_metadata(resource):
                        continue
                    if "__pycache__" in resource.parts or resource.name.startswith("test_") or resource.suffix == ".pyc":
                        continue
                    rel_parts = resource.relative_to(entry.parent).parts
                    if not include_scripts and "scripts" in rel_parts:
                        continue
                    if resource.is_file() or resource.is_symlink():
                        paths.add(local_file(root, resource.relative_to(root).as_posix()))
    if role in (None, "qa"):
        for profile in config.get("contexts", {}).values():
            for value in profile["resources"] + profile["templates"]:
                paths.add(local_file(root, value))
    if config.get("context"):
        paths.add(local_file(root, config["context"]))
    return {p.relative_to(root).as_posix(): digest(p) for p in sorted(paths)}


def selected_profiles(config, stage, role, task_rows):
    """Explicit task type only; legacy/unknown tasks keep the complete context."""
    if role != "qa":
        return None
    contexts = config.get("contexts", {})
    if stage == "report":
        return [contexts["qa.report"]] if "qa.report" in contexts else None
    if stage != "implement" or not task_rows:
        return None
    names = []
    for row in task_rows:
        modes = re.findall(r"(?:^|[ ;；])类型=([a-z]+)(?=[ ;；]|$)", row)
        if len(modes) != 1 or "qa.implement." + modes[0] not in contexts:
            return None
        names.append("qa.implement." + modes[0])
    return [contexts[name] for name in dict.fromkeys(names)]


def context(feature, stage, role, team_dir, task_rows=(), *, portable=False):
    loaded = load(feature)
    if loaded is None:
        return ""
    root, config = loaded
    if not _role_configured(config, role):
        return ""
    slot_skills = config.get("skills", {}).get(f"{role}.{stage}", [])
    if role == "team" and not slot_skills and f"team.{stage}" not in config.get("templates", {}):
        return ""
    # Only generated source labels depend on the checkout. User-authored text is
    # included verbatim in both the portable identity and the dispatched prompt.
    def label(path, *, bundled=False):
        if not portable:
            return str(path)
        if bundled:
            return "extension:" + path.relative_to(team_dir).as_posix()
        return "project:" + path.relative_to(root).as_posix()

    chunks = [f"项目资产配置：{label(root / CONFIG)}。本阶段={stage}，角色={role}；仅执行入口选定阶段和任务。"]
    profiles = selected_profiles(config, stage, role, task_rows)
    if profiles is not None:
        slot_skills = list(dict.fromkeys(p for profile in profiles for p in profile["resources"]))
    for relative in slot_skills:
        path = local_file(root, relative)
        chunks.append(f"技能源：{label(path)}\n{path.read_text(encoding='utf-8').strip()}")
    if config.get("context"):
        path = local_file(root, config["context"])
        chunks.append(f"团队模式适配（用于解释上述技能的阶段、路径和格式）：{label(path)}\n{path.read_text(encoding='utf-8').strip()}")
    if profiles is not None:
        for relative in dict.fromkeys(p for profile in profiles for p in profile["templates"]):
            path = local_file(root, relative)
            chunks.append(f"当前任务产物模板：{label(path)}\n{path.read_text(encoding='utf-8').strip()}")
    if role == "qa" and stage == "implement" and profiles is None:
        for slot, default in (("qa.cases", "qa/test-cases.md"), ("qa.run", None)):
            paths = templates(feature, slot)
            bundled = paths is None
            if bundled:
                paths = [team_dir / "templates" / default] if default else []
            for path in paths:
                chunks.append(f"执行产物模板：{label(path, bundled=bundled)}\n{path.read_text(encoding='utf-8').strip()}")
    needs_result_protocol = stage == "report" or profiles is None or any("类型=verify" in row for row in task_rows)
    if role == "qa" and stage in ("implement", "report") and needs_result_protocol:
        # This JSON interchange protocol is enforced by run.py, independently of
        # replaceable document layouts. Keep its schema in the dispatched input.
        protocol = (team_dir / "templates/qa/report.md").read_text(encoding="utf-8")
        protocol = protocol.split("## 固定输入协议", 1)[1].split("## 版本、输入与执行范围", 1)[0]
        chunks.append("团队 test-results.json 固定交换协议（不作为业务报告模板）：\n" + protocol.strip())
        if config.get("qa_results"):
            path = team_dir / "qa-results-protocol.md"
            chunks.append("项目断言清单校验协议（报告入口强制执行）：\n" + path.read_text(encoding="utf-8"))
    return "\n\n".join(chunks)
