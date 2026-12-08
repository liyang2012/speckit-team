#!/usr/bin/env python3
"""Run role-specific collaboration and version-bound evidence handoffs."""

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from urllib.parse import urlsplit
from uuid import uuid4

try:
    import fcntl
except ImportError:
    fcntl = None


sys.dont_write_bytecode = True
TEAM_DIR = Path(__file__).resolve().parent
STRICT_TEMPLATE_VERSION = "0.5.2"
VERSION = STRICT_TEMPLATE_VERSION  # Legacy API: strict template version, not extension version.
PROJECT_ADAPTER_VERSION = "1.4.0"
ABSOLUTE_CONTEXT_VERSION = "1.3.0"
TEMPLATE_VERSION = "0.3.0"
COORDINATION_TEMPLATE_VERSION = "0.4.2"
CONTRACT_TEMPLATE_VERSION = "0.4.4"
STAGES = ("configure-gates", "contracts", "accept-contracts", "plan", "tasks", "analyze", "implement", "review", "converge", "handoff", "report")
ROLES = ("team", "frontend", "backend", "qa")
RECEIPT = "contracts/approval.json"
BASELINE = ".team-baseline.json"
GATES_SPEC = importlib.util.spec_from_file_location("speckit_team_gates", TEAM_DIR / "gates.py")
gates = importlib.util.module_from_spec(GATES_SPEC)
GATES_SPEC.loader.exec_module(gates)
CONTRACTS_SPEC = importlib.util.spec_from_file_location("speckit_team_contracts", TEAM_DIR / "contracts.py")
contract_tools = importlib.util.module_from_spec(CONTRACTS_SPEC)
CONTRACTS_SPEC.loader.exec_module(contract_tools)
ASSETS_SPEC = importlib.util.spec_from_file_location("speckit_team_project_assets", TEAM_DIR / "project_assets.py")
project_assets = importlib.util.module_from_spec(ASSETS_SPEC)
ASSETS_SPEC.loader.exec_module(project_assets)
QA_RESULTS_SPEC = importlib.util.spec_from_file_location("speckit_team_qa_results", TEAM_DIR / "qa_results.py")
qa_results = importlib.util.module_from_spec(QA_RESULTS_SPEC)
QA_RESULTS_SPEC.loader.exec_module(qa_results)
AUDIT_SPEC = importlib.util.spec_from_file_location("speckit_team_audit", TEAM_DIR / "audit.py")
audit = importlib.util.module_from_spec(AUDIT_SPEC)
AUDIT_SPEC.loader.exec_module(audit)
DIRECT_SPEC = importlib.util.spec_from_file_location("speckit_team_direct", TEAM_DIR / "direct.py")
direct_tools = importlib.util.module_from_spec(DIRECT_SPEC)
DIRECT_SPEC.loader.exec_module(direct_tools)
ENTRY = "<!-- speckit-team:shared-spec -->\n# 共享需求入口\n\n业务需求唯一来源：[共享 spec.md](../spec.md)。\n必须读取完整共享需求及 ../contracts/ 接口约定；本目录只处理当前角色范围。\n不得复制或另行定义业务规则，不得修改共享来源。\n"


def resolve_project_root(explicit=None):
    """Resolve project context independently of source or installed bundle layout."""
    def checked(value):
        candidate = Path(value).expanduser().absolute()
        if candidate.is_symlink() or (candidate / ".specify").is_symlink():
            raise ValueError(f"项目根及 .specify 不接受符号链接：{candidate}")
        candidate = candidate.resolve()
        if not (candidate / ".specify").is_dir():
            raise ValueError(f"项目尚未初始化 Spec Kit，缺少 .specify：{candidate}")
        return candidate

    if explicit is not None:
        return checked(explicit)
    configured = os.environ.get("SPECIFY_INIT_DIR", "").strip()
    if configured:
        return checked(configured)
    current = Path.cwd()
    for candidate in (current, *current.parents):
        if (candidate / ".specify").exists() or (candidate / ".specify").is_symlink():
            return checked(candidate)
    source = Path(__file__).absolute().parent
    if source.name == "speckit-team" and source.parent.name == "tools":
        return checked(source.parent.parent)
    raise ValueError("无法定位项目根；请指定 --project-root，或从已初始化项目内运行")


def check_runtime():
    if sys.version_info < (3, 10):
        raise ValueError("speckit-team 扩展需要 Python >=3.10；请使用已安装依赖的解释器")
    if os.name != "posix" or fcntl is None:
        raise ValueError("speckit-team 首版仅支持 macOS/Linux（需要 POSIX 文件锁）")
    contract_tools._dependencies()


def safe_path(root, path):
    root = root.resolve()
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"路径超出需求范围：{path}")
    for component in (path, *path.parents):
        if component == root:
            break
        if component.is_symlink():
            raise ValueError(f"不接受符号链接：{component}")
    return path


def require_file(feature, relative):
    path = safe_path(feature, feature / relative)
    if not path.is_file():
        raise ValueError(f"缺少产物：{path}")
    return path


def require_role_plan(feature, role):
    plan = require_file(feature, f"{role}/plan.md")
    if not plan.read_text(encoding="utf-8-sig").strip():
        raise ValueError(f"{role} 方案为空，请补充 {role}/plan.md 并重新运行该角色 plan")
    return plan


def coordination_path(feature, required=True):
    """Select one shared coordination file without migrating existing features."""
    current = safe_path(feature, feature / "coordination.md")
    legacy = safe_path(feature, feature / "plan.md")
    if current.exists() and legacy.exists():
        raise ValueError("共享 coordination.md 与旧 plan.md 同时存在，请人工协调为唯一协作说明")
    selected = legacy if legacy.exists() else current
    if selected.exists() and not selected.is_file():
        raise ValueError(f"共享协作说明必须是文件：{selected}")
    if required and not selected.is_file():
        raise ValueError(f"缺少共享协作说明：{selected}")
    return selected


def validate_feature_paths(feature):
    """Check directories as well as files before accepting generated artifacts."""
    for path in feature.rglob("*"):
        safe_path(feature, path)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def template_sources(stage, role, mode="legacy", feature=None):
    if stage in ("plan", "tasks") and role in ("frontend", "backend", "qa"):
        names = [f"common/{stage}.md", f"{role}/{stage}.md"]
    elif stage == "contracts" and role == "team":
        names = ["common/coordination-plan.md", "common/contracts.md", "common/openapi.yaml"]
    elif stage == "handoff" and role in ("frontend", "backend"):
        names = ["common/handoff.md"]
    elif stage == "report" and role == "qa":
        names = ["qa/report.md"]
    elif stage == "implement" and role in ("frontend", "backend"):
        names = ["common/delivery.md"]
    elif stage == "analyze":
        names = ["common/analyze.md"]
    else:
        names = []
    # A project override replaces the document layout; host protocols remain.
    override = project_assets.templates(feature, f"{role}.{stage}")
    paths = override if override is not None else [TEAM_DIR / "templates" / name for name in names]
    if stage == "analyze" and override is not None:
        paths = paths + [TEAM_DIR / "templates/common/analyze.md"]
    if stage == "implement" and role in ("frontend", "backend") and override is not None:
        paths = paths + [TEAM_DIR / "templates/common/delivery.md"]
    if mode == "strict":
        if stage == "review":
            protocol = TEAM_DIR / "templates/common/review.md"
            paths = [protocol] if override is None else paths + [protocol]
        elif stage == "handoff":
            protocol = TEAM_DIR / "templates/common/strict-handoff.md"
            paths = [protocol] if override is None else paths + [protocol]
        elif stage in ("contracts", "plan", "tasks", "implement", "report"):
            paths.append(TEAM_DIR / "templates/common/strict-gates.md")
    if feature is not None and (stage in ("tasks", "analyze") or (stage == "review" and mode == "strict")):
        members = [role]
        if role == "team":
            members = (analysis_roles(feature, role) if stage == "analyze"
                       else gates.review_roles(gate_config(feature), role))
        if any(safe_path(feature, feature / member / "data-model.md").is_file() for member in members):
            paths.append(TEAM_DIR / "templates/common/field-constraints.md")
    for path in paths:
        if not path.is_file() or not path.read_text(encoding="utf-8").strip():
            raise ValueError(f"角色模板缺失或为空：{path}")
    return paths


def compose_template(stage, role, mode="legacy", feature=None):
    return "\n\n".join(path.read_text(encoding="utf-8").strip() for path in template_sources(stage, role, mode, feature))


def template_identity(stage, role, mode="legacy", feature=None, *, recorded=None):
    def source_name(path):
        if path.is_relative_to(TEAM_DIR):
            return str(path.relative_to(TEAM_DIR))
        return "project:" + path.relative_to(feature.parent.parent).as_posix()
    record = {
        "version": (CONTRACT_TEMPLATE_VERSION if stage == "contracts" else COORDINATION_TEMPLATE_VERSION
                    if stage == "plan" else VERSION if mode == "strict" else TEMPLATE_VERSION),
        "sources": {source_name(path): digest(path) for path in template_sources(stage, role, mode, feature)},
        "sha256": hashlib.sha256(compose_template(stage, role, mode, feature).encode()).hexdigest(),
    }
    assets = project_assets.identity(feature, stage=stage, role=role)
    if assets is not None:
        # Replay a historical hash only with today's real source paths and bytes.
        # A hash alone cannot establish the old checkout location after a move.
        legacy_context = isinstance(recorded, dict) and recorded.get("project_adapter_version") == ABSOLUTE_CONTEXT_VERSION
        context = project_assets.context(feature, stage, role, TEAM_DIR, portable=not legacy_context)
        record["project_adapter_version"] = ABSOLUTE_CONTEXT_VERSION if legacy_context else PROJECT_ADAPTER_VERSION
        record["project_assets"] = assets
        record["project_context_sha256"] = hashlib.sha256(context.encode()).hexdigest()
    return record


def legacy_plan_template_identity(role, mode="legacy"):
    """Recognize the exact old plan identity while checking other current sources."""
    original = require_file(TEAM_DIR, "compatibility/plan-template-0.3.0.md")
    compatibility = read_json(require_file(TEAM_DIR, "compatibility/plan-template-0.3.0.json"))
    replacement = require_file(TEAM_DIR, "templates/common/plan.md")
    if compatibility != {
        "schema_version": "1.0", "original_sha256": digest(original),
        "replacement_sha256": digest(replacement), "replacement_version": COORDINATION_TEMPLATE_VERSION,
    }:
        raise ValueError("旧方案模板兼容记录与当前模板不一致，请先审阅并重新 plan")
    sources, contents = {}, []
    for path in template_sources("plan", role, mode):
        source = original if path == TEAM_DIR / "templates/common/plan.md" else path
        sources[str(path.relative_to(TEAM_DIR))] = digest(source)
        contents.append(source.read_text(encoding="utf-8").strip())
    return {
        "version": STRICT_TEMPLATE_VERSION if mode == "strict" else TEMPLATE_VERSION,
        "sources": sources,
        "sha256": hashlib.sha256("\n\n".join(contents).encode()).hexdigest(),
    }


def gate_config(feature):
    return gates.gate_config(feature.parent.parent, feature)


def strict_gates(feature):
    return gate_config(feature)["mode"] == "strict"


def feature_template_identity(feature, stage, role, recorded=None):
    return template_identity(stage, role, gate_config(feature)["mode"], feature, recorded=recorded)


def template_matches(feature, stage, role, recorded):
    return recorded == feature_template_identity(feature, stage, role, recorded)


def task_definition_digest(feature, role):
    return gates.input_text_digest(gates.task_definitions(feature, role))


def review_fingerprint(feature, role, recorded_template=None):
    current = accepted_fingerprint(feature)
    config = gate_config(feature)
    role_receipts = None
    if role == "team":
        role_receipts = {}
        for member in gates.review_roles(config, role):
            role_receipts[member] = current_review(feature, member)
    else:
        check_role(feature, role, "review", current)
    return gates.review_fingerprint(feature.parent.parent, feature, role, current,
                                    feature_template_identity(feature, "review", role, recorded_template),
                                    role_receipts=role_receipts, team_dir=TEAM_DIR)


def current_review(feature, role):
    path = gates.review_paths(feature, role)["receipt"]
    receipt = gates.read_json(gates.require_file(feature, path.relative_to(feature)))
    fingerprint = review_fingerprint(feature, role, receipt.get("template"))
    return gates.current_review(feature, role, fingerprint, fingerprint["template"], receipt=receipt)


def review_context(feature, role):
    context = gates.new_review_context(review_fingerprint(feature, role), role)
    context["output_paths"] = {name: str(path) for name, path in gates.review_paths(feature, role).items()
                               if name in ("markdown", "result")}
    if role in gates.development_roles(gate_config(feature)):
        context["prior_team_review"] = prior_team_review(feature)
    return context


def record_review_result(feature, role, context):
    if "prior_team_review" in context and context["prior_team_review"] != prior_team_review(feature):
        raise ValueError("角色评审期间既有团队评审材料变化，未登记通过")
    return gates.record_review(feature, role, context, review_fingerprint(feature, role),
                               feature_template_identity(feature, "review", role))


def shared_fingerprint(feature, *, normalized=True):
    files = [require_file(feature, "spec.md")]
    skip = gate_config(feature).get("contracts", {}).get("status") == "not_applicable"
    coordination = coordination_path(feature, required=not skip)
    if coordination.is_file():
        files.append(coordination)
    contracts = safe_path(feature, feature / "contracts")
    if not skip:
        require_file(feature, "contracts/README.md")
        contract_tools.validate_contracts(feature, required=strict_gates(feature))
    for path in sorted(contracts.rglob("*")):
        safe_path(feature, path)
        if path.is_file() and path != feature / RECEIPT and not audit.is_ignored_metadata(path):
            files.append(path)
    fingerprint = gates.input_digest if normalized else digest
    return {str(path.relative_to(feature)): fingerprint(path) for path in files}


def read_json(path):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"无法读取记录：{path}") from error
    if not isinstance(value, dict):
        raise ValueError(f"记录必须为 JSON 对象：{path}")
    return value


def text_field(record, key):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"证据记录缺少非空文本：{key}")
    return value


def object_field(record, key):
    value = record.get(key)
    if not isinstance(value, dict):
        raise ValueError(f"证据记录缺少对象：{key}")
    return value


def list_field(record, key, nonempty=False):
    value = record.get(key)
    if not isinstance(value, list) or (nonempty and not value):
        raise ValueError(f"证据记录缺少列表：{key}")
    return value


def text_list(record, key, nonempty=False):
    values = list_field(record, key, nonempty)
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError(f"{key} 必须是非空文本列表")
    return values


def evidence_fingerprint(feature, references):
    if not isinstance(references, list) or not references:
        raise ValueError("必须提供实际证据引用")
    result = {}
    for reference in references:
        if not isinstance(reference, str) or not reference.strip():
            raise ValueError("证据引用必须为非空文本")
        url = urlsplit(reference)
        if url.scheme == "https" and url.netloc and not url.username and not url.password:
            # A remote URL is a reference only; no network read or semantic verification.
            result[reference] = "remote-reference-only"
        else:
            if url.scheme or Path(reference).is_absolute():
                raise ValueError("证据须使用需求目录内相对路径或 HTTPS 制品链接")
            path = require_file(feature, reference)
            if not path.read_bytes().strip():
                raise ValueError(f"证据文件为空：{reference}")
            result[reference] = digest(path)
    return result


def validate_handoff(feature, role):
    if role not in ("frontend", "backend"):
        raise ValueError("handoff 仅支持 frontend/backend")
    record = read_json(require_file(feature, f"{role}/verification/handoff.json"))
    expected_schema = "1.1" if strict_gates(feature) else "1.0"
    if record.get("schema_version") != expected_schema or record.get("role") != role:
        raise ValueError("提测记录的 schema_version/role 不匹配")
    for key in ("version", "environment"):
        text_field(record, key)
    text_list(record, "scope", True)
    text_list(record, "known_issues")
    text_list(record, "not_verified")
    if record.get("deployed") is not True:
        raise ValueError("指定版本尚未部署，不能标记提测完成")
    tests = object_field(record, "self_test")
    for key in ("unit_mock", "interface_mock"):
        if tests.get(key) not in ("passed", "not_applicable"):
            raise ValueError(f"自测层 {key} 未通过")
        if tests[key] == "not_applicable":
            text_field(tests, "reason")
    evidence_fingerprint(feature, tests.get("evidence"))
    review = object_field(record, "code_review")
    if review.get("status") != "passed" or type(review.get("blocking_findings")) is not int or review["blocking_findings"] != 0:
        raise ValueError("代码审查未通过或仍有阻塞问题")
    evidence_fingerprint(feature, review.get("evidence"))
    evidence_fingerprint(feature, record.get("deployment_evidence"))
    if strict_gates(feature):
        role_review = current_review(feature, role)
        current_development_review(feature, role)
        release = gates.handoff_scope(feature, role, record, role_review)
        validate_dependency_phases(feature, [(role, identifier) for identifier in release["task_ids"]],
                                   release["closure_completion"])
    return record


def handoff_fingerprint(feature, role):
    record = validate_handoff(feature, role)
    fingerprint = {
        "shared": accepted_fingerprint(feature),
        "record": digest(require_file(feature, f"{role}/verification/handoff.json")),
        "plan": gates.input_digest(require_file(feature, f"{role}/plan.md")),
        "tasks": digest(require_file(feature, f"{role}/tasks.md")),
        "evidence": evidence_fingerprint(feature, record["self_test"]["evidence"] + record["code_review"]["evidence"] + record["deployment_evidence"]),
        "version": record["version"],
        "environment": record["environment"],
    }
    if strict_gates(feature):
        fingerprint["tasks"] = task_definition_digest(feature, role)
        fingerprint["release"] = gates.handoff_scope(feature, role, record, current_review(feature, role))
        review = current_development_review(feature, role)
        fingerprint["development_review"] = {"role": review["role"], "fingerprint": review["fingerprint"],
                                              "receipt": gates.object_hash(review)}
    return fingerprint


def current_handoff(feature, role):
    current = handoff_fingerprint(feature, role)
    check_role(feature, role, "handoff", current["shared"])
    receipt = read_json(require_file(feature, f"{role}/verification/handoff-receipt.json"))
    if receipt.get("fingerprint") != current or receipt.get("handoff_completed") is not True:
        raise ValueError(f"{role} 提测版本或证据已变化，请重新 handoff")
    if not template_matches(feature, "handoff", role, receipt.get("template")):
        raise ValueError(f"{role} 提测模板已变化，请重新 handoff")
    if receipt.get("output") != digest(require_file(feature, f"{role}/verification/handoff.md")):
        raise ValueError(f"{role} 提测汇总已变化，请重新 handoff")
    return current


def validate_report(feature):
    if strict_gates(feature):
        if gate_config(feature)["qa"]["status"] != "required":
            raise ValueError("QA 已登记不适用，不能生成新的 QA 报告；请先 configure-gates")
        current_review(feature, "qa")
        current_development_review(feature)
    record = read_json(require_file(feature, "qa/verification/test-results.json"))
    if record.get("schema_version") != "1.0":
        raise ValueError("测试结果 schema_version 必须为 1.0")
    for key in ("batch_id", "environment"):
        text_field(record, key)
    scope = text_list(record, "scope", True)
    if record.get("validation_layer") not in ("mock", "environment"):
        raise ValueError("validation_layer 必须为 mock/environment")
    versions = object_field(record, "versions")
    applicable = gates.development_roles(gate_config(feature)) if strict_gates(feature) else ("frontend", "backend")
    if not versions or any(role not in applicable or not isinstance(version, str) or not version.strip() for role, version in versions.items()):
        raise ValueError("必须给出本轮测试的适用 frontend/backend 版本")
    if record["validation_layer"] == "environment":
        handed_off = set()
        for role, version in versions.items():
            handoff = current_handoff(feature, role)
            if handoff["version"] != version or handoff["environment"] != record["environment"]:
                raise ValueError("测试版本/环境与当前提测记录不一致")
            handoff_source = require_file(feature, f"{role}/verification/handoff.json")
            handed_off.update(read_json(handoff_source)["scope"])
        missing = set(scope) - handed_off
        if missing:
            raise ValueError("报告交付范围含本批版本尚未提测的需求：" + ", ".join(sorted(missing)))
    cases = list_field(record, "cases", True)
    ids = set()
    case_statuses = []
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("用例必须是对象")
        identifier = text_field(case, "id")
        if identifier in ids:
            raise ValueError("用例编号重复")
        ids.add(identifier)
        text_field(case, "requirement")
        status = case.get("status")
        if status not in ("passed", "failed", "blocked", "not_run"):
            raise ValueError("用例执行状态无效")
        case_statuses.append(status)
        if status in ("passed", "failed"):
            evidence_fingerprint(feature, case.get("evidence"))
        else:
            text_field(case, "reason")
    defects = list_field(record, "defects")
    defect_ids = set()
    for defect in defects:
        if not isinstance(defect, dict):
            raise ValueError("缺陷必须是对象")
        identifier = text_field(defect, "id")
        if identifier in defect_ids:
            raise ValueError("缺陷编号重复")
        defect_ids.add(identifier)
        text_field(defect, "owner")
        if defect.get("status") not in ("open", "fixed", "closed") or type(defect.get("blocking")) is not bool:
            raise ValueError("缺陷状态/阻塞标记无效")
        if defect.get("retest") not in ("passed", "failed", "not_run", "not_applicable"):
            raise ValueError("缺陷复测状态无效")
        evidence_fingerprint(feature, defect.get("evidence"))
    regression = object_field(record, "regression")
    if set(scope) != set(qa_results.delivery_requirements(cases, regression)):
        raise ValueError("报告交付范围与用例不一致，额外回归用例须单独列入 regression.scope")
    if regression.get("status") not in ("passed", "failed", "not_run", "not_applicable"):
        raise ValueError("回归状态无效")
    if regression["status"] in ("passed", "failed"):
        evidence_fingerprint(feature, regression.get("evidence"))
    else:
        text_field(regression, "reason")
    conclusion = record.get("conclusion")
    if conclusion not in ("passed", "failed", "conditional") or type(record.get("test_finished")) is not bool:
        raise ValueError("质量结论/测试结束标记无效")
    conditions = list_field(record, "conditions")
    for condition in conditions:
        if not isinstance(condition, dict):
            raise ValueError("风险接受条件必须是对象")
        text_field(condition, "description")
        text_field(condition, "accepted_by")
        evidence_fingerprint(feature, condition.get("evidence"))
    if conclusion in ("passed", "conditional"):
        if not record["test_finished"] or "failed" in case_statuses:
            raise ValueError("测试未结束或存在失败用例，不能给出通过结论")
        if not any(case["status"] == "passed" and case["requirement"] in scope for case in cases):
            raise ValueError("本批交付范围没有实际执行通过的用例，不能给出通过结论")
        if any((defect["blocking"] and defect["status"] != "closed") or
               (defect["status"] in ("fixed", "closed") and defect["retest"] != "passed") for defect in defects):
            raise ValueError("阻塞缺陷未关闭或修复缺陷未复测通过")
        if regression["status"] not in ("passed", "not_applicable"):
            raise ValueError("必要回归尚未通过")
        if conclusion == "passed" and (any(status != "passed" for status in case_statuses) or any(defect["status"] == "open" for defect in defects)):
            raise ValueError("有未执行用例或未修复缺陷，不能标记通过")
        if conclusion == "conditional" and not conditions:
            raise ValueError("有条件通过需要实际条件接受人与证据")
    qa_results.validate(feature, record, project_assets.load(feature), evidence_fingerprint)
    return record


def report_fingerprint(feature):
    record = validate_report(feature)
    references = []
    for item in record["cases"] + record["defects"] + record["conditions"] + [record["regression"]]:
        if item.get("evidence"):
            references.extend(item["evidence"])
    fingerprint = {
        "shared": accepted_fingerprint(feature),
        "record": digest(require_file(feature, "qa/verification/test-results.json")),
        "plan": gates.input_digest(require_file(feature, "qa/plan.md")),
        "tasks": digest(require_file(feature, "qa/tasks.md")),
        "evidence": evidence_fingerprint(feature, references) if references else {},
        "handoffs": {role: current_handoff(feature, role) for role in record["versions"]} if record["validation_layer"] == "environment" else {},
    }
    assertion_baseline = qa_results.validate(feature, record, project_assets.load(feature), evidence_fingerprint)
    if assertion_baseline is not None:
        fingerprint["assertion_baseline"] = assertion_baseline
    if strict_gates(feature):
        fingerprint["tasks"] = task_definition_digest(feature, "qa")
        fingerprint["role_review"] = current_review(feature, "qa")["fingerprint"]
        review = current_development_review(feature)
        fingerprint["development_review"] = {"role": review["role"], "fingerprint": review["fingerprint"],
                                              "receipt": gates.object_hash(review)}
    return fingerprint


def current_report(feature):
    """Revalidate a delivered report before reusing its conclusion."""
    current = report_fingerprint(feature)
    check_role(feature, "qa", "report", current["shared"])
    receipt = read_json(require_file(feature, "qa/verification/test-report.json"))
    if receipt.get("report_delivered") is not True or receipt.get("fingerprint") != current:
        raise ValueError("测试报告的版本、范围或证据已变化，请重新 report")
    if receipt.get("output") != digest(require_file(feature, "qa/verification/test-report.md")):
        raise ValueError("测试汇总已变化，请重新 report")
    record = validate_report(feature)
    for key in ("test_finished", "conclusion", "validation_layer", "versions"):
        if receipt.get(key) != record[key]:
            raise ValueError("报告回执与已验证的质量结论不一致，请重新 report")
    if not template_matches(feature, "report", "qa", receipt.get("template")):
        raise ValueError("报告模板已变化，请重新 report")
    return receipt


def write_json(path, record):
    path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def archive_existing_summary(feature, role, stage):
    """Preserve raw current documents before dispatch, without accepting them."""
    if stage not in ("handoff", "report"):
        raise ValueError("汇总备份仅支持 handoff/report")
    output_name = "handoff.md" if stage == "handoff" else "test-report.md"
    receipt_name = "handoff-receipt.json" if stage == "handoff" else "test-report.json"
    directory = safe_path(feature, feature / role / "verification")
    contents = {}
    for name in (output_name, receipt_name):
        path = safe_path(feature, directory / name)
        if path.exists():
            if not path.is_file():
                raise ValueError(f"汇总备份输入不是文件：{path}")
            contents[name] = path.read_bytes()
    if not contents:
        return None
    metadata = {
        "schema_version": "1.0", "kind": "pre-dispatch-summary-backup",
        "role": role, "stage": stage, "backup_only": True,
        "files": {name: hashlib.sha256(contents[name]).hexdigest() if name in contents else None
                  for name in (output_name, receipt_name)},
        "note": "执行前正文和已有回执原文，仅用于追溯或恢复；不证明当前版本已完成或通过。",
    }
    metadata_bytes = (json.dumps(metadata, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    archive_name = hashlib.sha256(metadata_bytes).hexdigest()
    contents["archive.json"] = metadata_bytes
    history = safe_path(feature, directory / "history" / "summary-attempts")
    archive = safe_path(feature, history / archive_name)

    def validate_archive():
        if not archive.is_dir():
            raise ValueError("汇总备份历史路径不是目录，拒绝覆盖")
        for name in (output_name, receipt_name):
            if name not in contents and safe_path(feature, archive / name).exists():
                raise ValueError("汇总备份历史的文件存在状态不一致，拒绝覆盖")
        for name, content in contents.items():
            destination = safe_path(feature, archive / name)
            if not destination.is_file() or destination.read_bytes() != content:
                raise ValueError("汇总备份历史缺失、损坏或已有不同内容，拒绝覆盖")

    try:
        if archive.exists():
            validate_archive()
            return archive
        history.mkdir(parents=True, exist_ok=True)
        # Publish only a complete snapshot. A failed write never dispatches AI.
        with tempfile.TemporaryDirectory(prefix=".summary-backup-", dir=history) as temporary:
            temporary_path = Path(temporary)
            for name, content in contents.items():
                (temporary_path / name).write_bytes(content)
            if archive.exists():
                validate_archive()
            else:
                os.rename(temporary_path, archive)
        return archive
    except OSError as error:
        raise ValueError(f"无法保存执行前汇总备份：{archive}；未调用 AI") from error


def summary_state(feature, role, stage, fingerprint):
    output_name = "handoff.md" if stage == "handoff" else "test-report.md"
    receipt_name = "handoff-receipt.json" if stage == "handoff" else "test-report.json"
    output = safe_path(feature, feature / role / "verification" / output_name)
    output_hash = digest(output) if output.is_file() else None
    receipt = safe_path(feature, feature / role / "verification" / receipt_name)
    current = False
    if receipt.is_file():
        try:
            record = read_json(receipt)
        except ValueError:
            # Its original bytes were backed up; malformed old receipts are not
            # a pass and do not prevent repairing the current summary.
            return output_hash, False
        completion = "handoff_completed" if stage == "handoff" else "report_delivered"
        current = (record.get("fingerprint") == fingerprint and record.get("output") == output_hash
                   and template_matches(feature, stage, role, record.get("template"))
                   and record.get(completion) is True)
    return output_hash, current


def record_evidence_result(feature, role, stage, expected):
    current = handoff_fingerprint(feature, role) if stage == "handoff" else report_fingerprint(feature)
    if current != expected:
        raise ValueError("汇总期间输入/版本/证据已变化，未记录完成，请重新核验")
    output_name = "handoff.md" if stage == "handoff" else "test-report.md"
    output = require_file(feature, f"{role}/verification/{output_name}")
    if not output.read_text(encoding="utf-8").strip():
        raise ValueError("阶段汇总为空，不能记录完成")
    receipt = {"at": datetime.now(timezone.utc).isoformat(), "fingerprint": current,
               "template": feature_template_identity(feature, stage, role), "output": digest(output)}
    if stage == "handoff":
        receipt["handoff_completed"] = True
        name = "handoff-receipt.json"
    else:
        record = validate_report(feature)
        receipt.update({"report_delivered": True, "test_finished": record["test_finished"],
                        "conclusion": record["conclusion"], "validation_layer": record["validation_layer"],
                        "versions": record["versions"], "business_acceptance": "not_recorded"})
        name = "test-report.json"
    archive_name = hashlib.sha256((json.dumps(current, sort_keys=True) + receipt["output"]
                                   + json.dumps(receipt["template"], sort_keys=True)).encode()).hexdigest()[:24]
    archive = safe_path(feature, feature / role / "verification" / "history" / stage / archive_name)
    archive.mkdir(parents=True, exist_ok=True)
    input_name = "handoff.json" if stage == "handoff" else "test-results.json"
    input_path = require_file(feature, f"{role}/verification/{input_name}")
    for filename, content in ((output_name, output.read_bytes()), ("input.json", input_path.read_bytes())):
        path = safe_path(feature, archive / filename)
        if path.exists() and path.read_bytes() != content:
            raise ValueError("历史归档已有不同内容，不覆盖人工文件")
        if not path.exists():
            path.write_bytes(content)
    archive_receipt = safe_path(feature, archive / name)
    if not archive_receipt.exists():
        write_json(archive_receipt, receipt)
    receipt["archive"] = str(archive.relative_to(feature))
    write_json(safe_path(feature, feature / role / "verification" / name), receipt)


def protected_fingerprint(root, feature, role, stage):
    paths = [root / ".specify/feature.json", root / ".specify/team-gates/legacy-features.json",
             feature / "contracts/gates.json"]
    assets = project_assets.identity(feature)
    if assets is not None:
        paths.extend(root / relative for relative in assets)
    if stage == "analyze":
        paths.extend(path for path in feature.rglob("*") if path.is_file())
        return {str(path): digest(safe_path(root, path)) if path.exists() else None
                for path in paths if not audit.is_ignored_metadata(path)}
    coordination = coordination_path(feature, required=False)
    paths.extend(feature / name for name in ("coordination.md", "plan.md")
                 if stage != "contracts" or feature / name != coordination)
    for directory in (feature / "checklists", feature / role / "checklists"):
        if directory.exists():
            paths.extend(path for path in directory.rglob("*") if path.is_file())
    if role != "team":
        paths.extend(feature / relative for relative in shared_fingerprint(feature))
        paths.append(feature / RECEIPT)
        paths.append(feature / role / "spec.md")
        for other in ("frontend", "backend", "qa"):
            if other != role and (feature / other).exists():
                paths.extend(path for path in (feature / other).rglob("*") if path.is_file())
    elif stage == "contracts":
        paths.append(feature / RECEIPT)
        paths.extend(path for path in feature.rglob("*") if path.is_file()
                     and path != coordination and not path.is_relative_to(feature / "contracts"))
    if stage == "review":
        allowed = set()
        if strict_gates(feature):
            review_outputs = gates.review_paths(feature, role)
            allowed = {review_outputs["markdown"], review_outputs["result"]}
        paths.extend(path for path in feature.rglob("*") if path.is_file() and path not in allowed)
    if stage in ("handoff", "report"):
        output_name = "handoff.md" if stage == "handoff" else "test-report.md"
        output = feature / role / "verification" / output_name
        paths.extend(path for path in (feature / role).rglob("*") if path.is_file() and path != output)
    if stage == "plan":
        design_names = ("plan.md", "research.md", "data-model.md", "quickstart.md")
        if strict_gates(feature):
            design_names += ("governance.json",)
        paths.extend(path for path in (feature / role).rglob("*") if path.is_file()
                     and not (path.parent == feature / role and path.name in design_names)
                     and not path.is_relative_to(feature / role / "contracts"))
        # Detect newly created tasks as well as edits to an existing task file.
        paths.append(feature / role / "tasks.md")
    if stage in ("tasks", "converge"):
        paths.extend(path for path in (feature / role).rglob("*") if path.is_file()
                     and path != feature / role / "tasks.md")
    if role != "team" and stage not in ("plan", "tasks"):
        paths.append(feature / role / BASELINE)
    if strict_gates(feature):
        if role != "team" and stage != "plan":
            paths.append(feature / role / "governance.json")
        for member in ("team", "frontend", "backend", "qa"):
            review_files = gates.review_paths(feature, member)
            paths.extend(path for name, path in review_files.items()
                         if stage != "review" or member != role or name == "receipt")
        for history in (feature / "verification/history", *(feature / member / "verification/history"
                                                           for member in ("frontend", "backend", "qa"))):
            if history.exists():
                paths.extend(path for path in history.rglob("*") if path.is_file())
    return {str(path): digest(safe_path(root, path)) if path.exists() else None
            for path in paths if not audit.is_ignored_metadata(path)}


def validate_task_dependencies(feature, row):
    if strict_gates(feature):
        task = gates.TASK_LINE.fullmatch(row)
        owners = re.findall(r"负责人=([A-Za-z0-9_-]+)", row)
        if task is None or len(owners) != 1 or owners[0] not in gates.ROLES:
            raise ValueError("严格依赖检查要求有效任务编号和唯一角色负责人")
        completion = gates.dependency_completion(
            feature, [(owners[0], task[4])], gates.required_roles(gate_config(feature))
        )
        current = accepted_fingerprint(feature)
        for member in sorted({identifier.split(":", 1)[0] for identifier in completion}):
            check_role(feature, member, "review", current)
        if owners[0] in ("frontend", "backend"):
            validate_dependency_phases(feature, [(owners[0], task[4])], completion)
        return
    for role, identifier in re.findall(r"\b(frontend|backend|qa):(T\d{3,})\b", row):
        check_role(feature, role, "review", accepted_fingerprint(feature))
        content = require_file(feature, f"{role}/tasks.md").read_text(encoding="utf-8")
        matches = [match for match in gates.TASK_LINE.finditer(content) if match[4] == identifier]
        if len(matches) != 1 or matches[0][2].lower() != "x" or re.findall(r"负责人=([A-Za-z0-9_-]+)", matches[0][5]) != [role]:
            raise ValueError(f"跨角色依赖 {role}:{identifier} 不存在、负责人错误或尚未完成")


def validate_dependency_phases(feature, roots, completion):
    """Use current stage mappings only for development roles on actual dependencies."""
    members = {role for role, _ in roots}
    members.update(identifier.split(":", 1)[0] for identifier in completion)
    config = gate_config(feature)
    receipts = {role: current_development_review(feature, role)
                for role in gates.development_roles(config) if role in members}
    gates.validate_development_dependencies(feature, receipts, gates.required_roles(config), roots=roots)


def task_history(feature, role):
    path = safe_path(feature, feature / role / "tasks.md")
    if not path.exists():
        return {}
    result = {}
    # Match the same task spans as review, without globally validating old
    # unfinished content that tasks may need to repair. The regex may consume
    # blank lines before the task; those are not part of its recorded row.
    for match in gates.TASK_LINE.finditer(path.read_text(encoding="utf-8")):
        if match[4] in result:
            raise ValueError("已有任务编号重复，请先处理实际重复项")
        row = match[0][match[1].rfind("\n") + 1:]
        result[match[4]] = (match[2], row)
    return result


def preserve_task_history(feature, role, previous):
    current = task_history(feature, role)
    for identifier, (mark, row) in previous.items():
        if identifier not in current or (mark.lower() == "x" and current[identifier][1] != row):
            raise ValueError(f"任务 {identifier} 的编号或已有完成记录被覆盖，未记录任务基线")


def check_convergence_tasks(path, role, before):
    after = path.read_bytes().decode("utf-8")
    if after == before:
        return
    if not after.startswith(before):
        raise ValueError("converge 不能重写既有任务或人工内容")
    addition = after[len(before):]
    if before and not before.endswith(("\n", "\r")) and not addition.startswith(("\n", "\r")):
        raise ValueError("converge 必须从新行追加缺口，不能修改已有末行")
    tasks = list(gates.TASK_LINE.finditer(addition))
    if not tasks:
        raise ValueError("converge 没有新增缺口任务时须保留原文件")
    for task in tasks:
        owners = re.findall(r"负责人=([A-Za-z0-9_-]+)", task[5])
        if task[2] != " " or owners != [role]:
            raise ValueError(f"converge 只能追加当前角色未完成的缺口任务：{task[4]}")


def implementation_tasks(feature, role):
    """Snapshot every row without imposing strict global parsing on legacy tasks."""
    content = require_file(feature, f"{role}/tasks.md").read_text(encoding="utf-8")
    return {
        "definitions": gates.task_definitions(feature, role),
        "states": [(match[4], match[2].lower() == "x") for match in gates.TASK_LINE.finditer(content)],
    }


def check_implementation_tasks(feature, role, selected, before):
    after = implementation_tasks(feature, role)
    if gates.input_text_digest(after["definitions"]) != gates.input_text_digest(before["definitions"]):
        raise ValueError("实施阶段改写了任务定义；未登记成功，请协调任务并重新评审")
    if len(after["states"]) != len(before["states"]):
        raise ValueError("实施阶段改变了任务集合；未登记成功")
    for (identifier, completed), (new_identifier, new_completed) in zip(before["states"], after["states"]):
        if identifier != new_identifier:
            raise ValueError("实施阶段改变了任务编号或顺序；未登记成功")
        if completed and not new_completed:
            raise ValueError(f"实施阶段重置了已完成任务 {role}:{identifier}；未登记成功")
        if identifier not in selected and completed != new_completed:
            raise ValueError(f"实施阶段改变了未选任务 {role}:{identifier} 的勾选状态；未登记成功")
    return [identifier for identifier, completed in after["states"] if identifier in selected and not completed]


def accepted_fingerprint(feature):
    current = shared_fingerprint(feature)
    if gate_config(feature).get("contracts", {}).get("status") == "not_applicable":
        return current
    receipt = read_json(require_file(feature, RECEIPT))
    reviewers = receipt.get("reviewers", {})
    if (
        receipt.get("status") != "accepted"
        or not isinstance(reviewers, dict)
        or not all(isinstance(reviewers.get(r), str) and reviewers[r].strip()
                   for r in gates.contract_confirmation_roles(gate_config(feature)))
    ):
        raise ValueError("接口尚未由指定契约确认角色确认，请使用 accept-contracts 记录实际评审")
    if receipt.get("files") != current:
        # Historical receipts have only byte hashes, not their old source text.
        # Preserve that identity while the original bytes still match; never
        # infer equivalence or rewrite a user's old confirmation after a change.
        if receipt.get("files") == shared_fingerprint(feature, normalized=False):
            return receipt["files"]
        raise ValueError("共享需求、协作说明或接口已变化，请重新评审并确认接口")
    return current


def check_role(feature, role, stage, current):
    execution = safe_path(feature, feature / role)
    if execution.exists():
        for path in execution.rglob("*"):
            safe_path(feature, path)
    entry = safe_path(feature, execution / "spec.md")
    if entry.exists() and entry.read_text(encoding="utf-8") != ENTRY:
        raise ValueError(f"存在独立需求内容，不自动覆盖：{entry}")
    if stage == "plan":
        return
    if strict_gates(feature):
        gates.project_governance(feature.parent.parent, feature, role)
    plan = require_role_plan(feature, role)
    baseline = read_json(require_file(feature, f"{role}/{BASELINE}"))
    if baseline.get("shared") != current or not gates.input_matches(plan, baseline.get("plan")):
        raise ValueError(f"{role} 方案基线已变化，请重新运行该角色 plan 并审阅")
    if strict_gates(feature) and not gates.input_matches(require_file(feature, f"{role}/governance.json"), baseline.get("governance")):
        raise ValueError(f"{role} 治理登记尚未基于当前 plan 记录，请重新运行该角色 plan")
    if "plan_template" in baseline and not template_matches(feature, "plan", role, baseline["plan_template"]):
        compatible = (project_assets.load(feature) is None and coordination_path(feature).name == "plan.md"
                      and baseline["plan_template"] == legacy_plan_template_identity(role, gate_config(feature)["mode"]))
        if not compatible:
            raise ValueError(f"{role} 方案模板已变化，请先审阅并重新 plan")
    if stage != "tasks":
        tasks = require_file(feature, f"{role}/tasks.md")
        if not gates.input_matches(plan, baseline.get("tasks_plan")):
            raise ValueError(f"{role} 任务尚未基于当前方案生成，请重新运行 tasks")
        if "tasks_template" in baseline and not template_matches(feature, "tasks", role, baseline["tasks_template"]):
            raise ValueError(f"{role} 任务模板已变化，请先审阅并重新 tasks")
        return tasks


def validate_scope(root, feature_arg, stage, role, task_ids):
    if stage not in STAGES or role not in ROLES:
        raise ValueError("未知阶段或角色")
    root = root.resolve()
    supplied = Path(feature_arg)
    path = supplied if supplied.is_absolute() else root / supplied
    safe_path(root, path)
    feature = path.resolve()
    if feature.parent != root / "specs" or not feature.is_dir():
        raise ValueError("必须明确指定当前工作区 specs 下已有的需求目录")
    validate_feature_paths(feature)
    require_file(feature, "spec.md")
    coordination_path(feature, required=False)
    if stage in ("configure-gates", "contracts", "accept-contracts") and role != "team":
        raise ValueError("接口阶段使用 team 角色")
    if stage in ("plan", "tasks", "implement", "converge", "handoff", "report") and role == "team":
        raise ValueError("请显式指定 --role frontend/backend/qa")
    if stage == "handoff" and role not in ("frontend", "backend"):
        raise ValueError("handoff 仅支持 frontend/backend")
    if stage == "report" and role != "qa":
        raise ValueError("report 仅支持 qa")
    if stage != "implement" and task_ids:
        raise ValueError("只有 implement 阶段接受任务编号")
    if stage == "configure-gates":
        safe_path(feature, feature / "contracts/gates.json")
        return feature
    config = gate_config(feature)
    strict = config["mode"] == "strict"
    if stage in ("contracts", "accept-contracts") and config.get("contracts", {}).get("status") == "not_applicable":
        raise ValueError("本需求已显式登记契约不适用，可直接角色 plan；涉及协议变化时先 configure-gates --contracts required")
    if strict and role == "qa" and config["qa"]["status"] != "required":
        raise ValueError("QA 已登记不适用，请先 configure-gates --qa required 再运行 QA 阶段")
    if strict and role in ("frontend", "backend") and role not in gates.development_roles(config):
        raise ValueError(f"{role} 未参与本需求，请先 configure-gates --dev-roles 登记实际研发角色")
    if stage == "analyze":
        for member in analysis_roles(feature, role):
            for name in ("plan.md", "tasks.md"):
                path = require_file(feature, f"{member}/{name}")
                if not path.read_text(encoding="utf-8").strip():
                    raise ValueError(f"分析产物为空：{path}")
        return feature
    if stage == "contracts":
        coordination_path(feature, required=False)
        contracts = safe_path(feature, feature / "contracts")
        if contracts.exists():
            for path in contracts.rglob("*"):
                safe_path(feature, path)
        return feature
    if stage == "accept-contracts":
        shared_fingerprint(feature)
        safe_path(feature, feature / RECEIPT)
        return feature
    current = accepted_fingerprint(feature)
    if role == "team":
        for member in ("frontend", "backend", "qa"):
            if (strict and member in gates.review_roles(config, role)) or (
                    not strict and (member != "qa" or (feature / member).exists())):
                check_role(feature, member, "review", current)
                if strict:
                    current_review(feature, member)
    else:
        check_role(feature, role, stage, current)
    if stage == "handoff":
        validate_handoff(feature, role)
    elif stage == "report":
        validate_report(feature)
    if stage == "implement":
        if strict:
            current_review(feature, role)
            current_development_review(feature, role)
        if not task_ids or len(set(task_ids)) != len(task_ids):
            raise ValueError("实施必须指定不重复的任务编号")
        if strict:
            tasks = gates.parse_tasks(feature, role)
        else:
            content = require_file(feature, f"{role}/tasks.md").read_text(encoding="utf-8")
            task_rows = list(gates.TASK_LINE.finditer(content))
        for task_id in task_ids:
            if not re.fullmatch(r"T\d{3,}", task_id):
                raise ValueError(f"无效任务编号：{task_id}")
            # Strict mode uses the same parsed task as review and handoff.
            # Legacy validates only the selected rows, retaining its scope.
            if strict:
                rows = [tasks[task_id]["row"]] if task_id in tasks else []
            else:
                rows = [match[0] for match in task_rows if match[4] == task_id]
            owners = re.findall(r"负责人=([A-Za-z0-9_-]+)", rows[0]) if len(rows) == 1 else []
            if owners != [role]:
                raise ValueError(f"{role}:{task_id} 不唯一、不存在或负责人不匹配")
            validate_task_dependencies(feature, rows[0])
    return feature


def execution_dir(feature, role):
    return feature if role == "team" else feature / role


def build_environment(root, feature, role="team"):
    env = os.environ.copy()
    env.pop("SPECIFY_FEATURE", None)
    env["SPECIFY_INIT_DIR"] = str(root)
    env["SPECIFY_FEATURE_DIRECTORY"] = str(execution_dir(feature, role))
    env["SPECIFY_FEATURE_NO_PERSIST"] = "1"
    return env


def dispatch_workflow(command, *, cwd, env):
    """Require native completion; Spec Kit also returns zero when paused.

    JSON mode keeps the outcome on stdout and streams agent progress to stderr.
    A failed or unreadable outcome still returns to the caller's protection checks.
    """
    result = subprocess.run(
        [*command, "--json"], cwd=cwd, env=env, stdout=subprocess.PIPE, text=True,
    )
    try:
        outcome = json.loads(result.stdout)
    except (TypeError, ValueError):
        outcome = None
    if isinstance(outcome, dict) and isinstance(outcome.get("run_id"), str) and outcome["run_id"]:
        status = outcome.get("status")
        print(f"原生工作流状态：{status}；运行编号：{outcome['run_id']}", flush=True)
        expected_run_id = env.get("SPECKIT_WORKFLOW_RUN_ID")
        run_matches = not expected_run_id or outcome["run_id"] == expected_run_id
        if not run_matches:
            print("原生运行编号与本轮入口不匹配，未登记阶段完成。", flush=True)
        if result.returncode == 0 and status == "completed" and run_matches:
            return result
        error = outcome.get("error")
        if isinstance(error, str) and error.strip():
            print(f"原生错误：{error}", flush=True)
        print("工作流未完成，未登记阶段完成；保留现场，核对后通过团队入口重跑。", flush=True)
    else:
        print("未取得有效的原生工作流结果，未登记阶段完成；请核对运行输出与已写文件。", flush=True)
    if result.returncode == 0:
        result.returncode = 1
    return result


def prepare_role(feature, role):
    directory = safe_path(feature, execution_dir(feature, role))
    directory.mkdir(exist_ok=True)
    entry = safe_path(feature, directory / "spec.md")
    if not entry.exists():
        entry.write_text(ENTRY, encoding="utf-8")


def record_baseline(feature, role, stage):
    if stage not in ("plan", "tasks"):
        return
    if strict_gates(feature):
        gates.project_governance(feature.parent.parent, feature, role)
    path = safe_path(feature, feature / role / BASELINE)
    plan = require_role_plan(feature, role)
    plan_hash = gates.input_digest(plan)
    record = read_json(path) if path.exists() else {}
    if stage == "plan":
        previous = record
        record = {"shared": accepted_fingerprint(feature), "plan": plan_hash,
                  "plan_template": feature_template_identity(feature, "plan", role)}
        if strict_gates(feature):
            record["governance"] = gates.input_digest(require_file(feature, f"{role}/governance.json"))
        unchanged = (previous.get("shared") == record["shared"]
                     and gates.input_matches(plan, previous.get("plan"))
                     and template_matches(feature, "plan", role, previous.get("plan_template"))
                     and (not strict_gates(feature) or gates.input_matches(
                         require_file(feature, f"{role}/governance.json"), previous.get("governance"))))
        if (unchanged and (feature / role / "tasks.md").is_file()
                and gates.input_matches(plan, previous.get("tasks_plan"))
                and template_matches(feature, "tasks", role, previous.get("tasks_template"))):
            record["tasks_plan"] = plan_hash
            record["tasks_template"] = feature_template_identity(feature, "tasks", role)
    else:
        require_file(feature, f"{role}/tasks.md")
        record["tasks_plan"] = plan_hash
        record["tasks_template"] = feature_template_identity(feature, "tasks", role)
    write_json(path, record)


def parse_reviewers(values, required_roles=("frontend", "backend")):
    reviewers = {}
    for value in values:
        role, separator, name = value.partition("=")
        if not separator or role not in ("frontend", "backend", "qa", "product") or not name.strip() or role in reviewers:
            raise ValueError("评审人格式为 frontend=姓名、backend=姓名；每角色一项")
        reviewers[role] = name.strip()
    if not all(reviewers.get(role) for role in required_roles):
        raise ValueError("接口确认必须提供实际指定契约确认角色的评审人：" + ", ".join(required_roles))
    return reviewers


def begin_stage(root, feature, args, mode, context, command, coordination, *, direct=False):
    if args.role != "team" and args.stage not in ("analyze", "converge"):
        prepare_role(feature, args.role)
    if context is not None:
        context = review_context(feature, args.role)
        command[-1] = f"review_context={json.dumps(context, ensure_ascii=False)}"
        gates.start_review(feature, args.role, context)
    shared_before = accepted_fingerprint(feature) if args.role != "team" and args.stage != "analyze" else None
    evidence_before = None
    summary_before = None
    tasks_before = task_history(feature, args.role) if args.stage in ("tasks", "converge") else None
    tasks_text_before = None
    if args.stage == "converge":
        tasks_text_before = require_file(feature, f"{args.role}/tasks.md").read_bytes().decode("utf-8")
    if args.stage in ("handoff", "report"):
        evidence_before = handoff_fingerprint(feature, args.role) if args.stage == "handoff" else report_fingerprint(feature)
        archive = archive_existing_summary(feature, args.role, args.stage)
        if archive is not None:
            print(f"已保存执行前汇总正文及已有回执原文：{archive.relative_to(feature)}；备份不代表当前版本通过。")
        summary_before = summary_state(feature, args.role, args.stage, evidence_before)
    protected_before = protected_fingerprint(root, feature, args.role, args.stage)
    implementation_before = review_fingerprint(feature, args.role) if args.stage == "implement" and mode == "strict" else None
    task_states_before = implementation_tasks(feature, args.role) if args.stage == "implement" else None
    remaining_tasks = None
    env = build_environment(root, feature, args.role)
    review_before = None
    review_outputs = ()
    native_run_id = None
    if args.stage in ("review", "analyze", "converge"):
        native_run_id = None if direct else uuid4().hex
        if native_run_id is not None:
            run_path = safe_path(root, root / ".specify/workflows/runs" / native_run_id)
            if run_path.exists() or run_path.is_symlink():
                raise ValueError("本轮原生运行目录已存在，拒绝覆盖历史")
            env["SPECKIT_WORKFLOW_RUN_ID"] = native_run_id
        if args.stage == "review" and mode == "strict":
            paths = gates.review_paths(feature, args.role)
            review_outputs = (paths["markdown"], paths["result"])
        elif args.stage == "converge":
            review_outputs = (feature / args.role / "tasks.md",)
        review_before = audit.workspace_manifest(root)
    return {
        "remaining_tasks": remaining_tasks,
        "shared_before": shared_before,
        "evidence_before": evidence_before,
        "summary_before": summary_before,
        "tasks_before": tasks_before,
        "tasks_text_before": tasks_text_before,
        "protected_before": protected_before,
        "implementation_before": implementation_before,
        "task_states_before": task_states_before,
        "review_before": review_before,
        "review_outputs": review_outputs,
        "native_run_id": native_run_id,
        "coordination": str(coordination), "context": context, "mode": mode,
    }, env


def check_execution(root, feature, args, state):
    if state["review_before"] is not None:
        before = state["review_before"]
        after = audit.workspace_manifest(root)
        changes = audit.compare(before, after,
                                allowed_paths=[Path(path) for path in state["review_outputs"]], native_run_id=state["native_run_id"])
        if changes:
            details = "; ".join(f"{item['path']} ({item['kind']})" for item in changes)
            label = {"analyze": "分析", "review": "评审", "converge": "收敛"}[args.stage]
            raise ValueError(f"{label}执行期间检测到范围外变化：{details}；未登记成功，请审阅现场")
        if args.stage == "converge":
            path = require_file(feature, f"{args.role}/tasks.md")
            name = path.relative_to(root).as_posix()
            if before["entries"][name]["mode"] != after["entries"][name]["mode"]:
                raise ValueError(f"converge 不能修改任务文件权限：{name}")
            check_convergence_tasks(path, args.role, state["tasks_text_before"])
    validate_feature_paths(feature)
    if coordination_path(feature, required=False) != Path(state["coordination"]):
        raise ValueError("执行期间共享协作说明路径被切换；未记录成功，请审阅实际变更")
    protected_after = protected_fingerprint(root, feature, args.role, args.stage)
    protected_before = state["protected_before"]
    if protected_after != protected_before:
        changes = []
        for path in sorted(protected_before.keys() | protected_after.keys()):
            if protected_before.get(path) != protected_after.get(path):
                kind = "added" if path not in protected_before else "deleted" if path not in protected_after else "modified"
                changes.append(f"{Path(path).relative_to(root)} ({kind})")
        raise ValueError("受保护的共享文件、其他角色产物或活动 feature 指针被改动；"
                         "未记录成功，请审阅实际变更：" + "; ".join(changes))
    if state["task_states_before"] is not None:
        state["remaining_tasks"] = check_implementation_tasks(feature, args.role, set(args.tasks), state["task_states_before"])


def finish_stage(root, feature, args, state, returncode):
    if args.stage == "analyze":
        if returncode == 0:
            print("一致性分析已完成；结论见本轮输出，未生成评审回执或修改产物，不自动进入下一阶段。")
        return returncode
    if returncode == 0 and args.stage == "contracts":
        contract_tools.validate_contracts(feature, required=True)
        shared_fingerprint(feature)
        print("共享契约已通过离线格式与引用校验；仍须实际人员审阅并 accept-contracts。")
    if returncode == 0 and state["context"] is not None:
        receipt = record_review_result(feature, args.role, state["context"])
        print("一致性评审通过，已记录当前版本回执。" if receipt["passed"] else "评审有阻塞，已保留报告；实施尚未放行。")
        return 0 if receipt["passed"] else 1
    if returncode == 0 and args.role != "team":
        if accepted_fingerprint(feature) != state["shared_before"]:
            raise ValueError("执行期间共享输入已变化，未更新角色基线；请重新核对并运行该阶段")
        if state["implementation_before"] is not None and review_fingerprint(feature, args.role) != state["implementation_before"]:
            raise ValueError("实施阶段改动了已评审任务定义或方案；未登记成功，请先协调并重新 review")
        if state["remaining_tasks"] is not None:
            if state["remaining_tasks"]:
                print(f"工作流已完成；所选任务尚未全部完成：{', '.join(state['remaining_tasks'])}。", flush=True)
            else:
                print("本轮所选任务已全部标记完成；实际验证与交付仍按对应证据判断。", flush=True)
        if state["tasks_before"] is not None:
            preserve_task_history(feature, args.role, state["tasks_before"])
            if state["mode"] == "strict":
                gates.parse_tasks(feature, args.role)
        record_baseline(feature, args.role, args.stage)
        if state["evidence_before"] is not None:
            output_after, _ = summary_state(feature, args.role, args.stage, state["evidence_before"])
            if output_after == state["summary_before"][0] and not state["summary_before"][1]:
                raise ValueError("旧汇总未按当前输入更新，不能为新版本记录完成")
            record_evidence_result(feature, args.role, args.stage, state["evidence_before"])
    return returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("feature")
    parser.add_argument("--project-root", type=Path, help="已初始化 Spec Kit 的项目根目录")
    parser.add_argument("--role", choices=ROLES, default="team")
    parser.add_argument("--tasks", nargs="+", default=[])
    parser.add_argument("--reviewer", action="append", default=[])
    parser.add_argument("--qa", choices=("required", "not_applicable"))
    parser.add_argument("--dev-roles", nargs="+", choices=("frontend", "backend"),
                        help="仅 configure-gates：选择本需求参与的研发角色，未指定时保留原配置")
    parser.add_argument("--contract-confirmation-roles", nargs="+", choices=("frontend", "backend"),
                        help="仅 configure-gates：单独指定契约确认角色，不改变参与研发角色；旧配置默认全部研发角色")
    parser.add_argument("--reason", default="")
    parser.add_argument("--alternative", default="")
    parser.add_argument("--contracts", choices=("required", "not_applicable"),
                        help="仅 configure-gates：无接口或跨边界协议变化时显式登记不适用")
    parser.add_argument("--contracts-reason", default="")
    parser.add_argument("--contracts-alternative", default="")
    parser.add_argument("--executor", choices=("codex", "qoder"), default="codex",
                        help="选择客户端。终端默认用 Codex CLI，Qoder 使用当前会话")
    parser.add_argument("--in-session", action="store_true",
                        help="由当前会话执行阶段，再按本轮指令交回校验")
    parser.add_argument("--finish", help="校验并完成本轮会话执行编号")
    parser.add_argument("--cancel", help="终止本轮会话执行编号，保留现场且不登记成功")
    parser.add_argument("--execute", action="store_true", help="实际执行；默认只预览")
    args = parser.parse_args()
    in_session = args.in_session or args.executor == "qoder"
    try:
        check_runtime()
        root = resolve_project_root(args.project_root)
        if args.finish or args.cancel:
            if not in_session or not args.execute or (args.finish and args.cancel):
                raise ValueError("--finish/--cancel 二选一，须在会话模式（--in-session 或 --executor qoder）配合 --execute 使用")
            return direct_tools.complete(root, args,
                                         check_execution=check_execution, finish_stage=finish_stage,
                                         validate_scope=validate_scope, template_identity=feature_template_identity)
        feature = validate_scope(root, args.feature, args.stage, args.role, args.tasks)
        if args.reviewer and args.stage != "accept-contracts":
            raise ValueError("只有 accept-contracts 接受评审人参数")
        if args.stage == "configure-gates":
            if not args.qa and not args.contracts and args.dev_roles is None and args.contract_confirmation_roles is None:
                raise ValueError("configure-gates 必须显式指定 --qa、--contracts、--dev-roles 或 --contract-confirmation-roles")
            if args.dev_roles is not None and len(set(args.dev_roles)) != len(args.dev_roles):
                raise ValueError("--dev-roles 不接受重复研发角色")
            if args.contract_confirmation_roles is not None and len(set(args.contract_confirmation_roles)) != len(args.contract_confirmation_roles):
                raise ValueError("--contract-confirmation-roles 不接受重复确认角色")
            if args.contracts == "not_applicable" and (not args.contracts_reason.strip() or not args.contracts_alternative.strip()):
                raise ValueError("契约不适用必须提供 --contracts-reason 和 --contracts-alternative")
            if args.contracts != "not_applicable" and (args.contracts_reason or args.contracts_alternative):
                raise ValueError("契约不适用理由和替代检查仅用于 --contracts not_applicable")
            if args.qa == "not_applicable" and (not args.reason.strip() or not args.alternative.strip()):
                raise ValueError("QA 不适用必须提供 --reason 和 --alternative")
            if args.qa == "required" and (args.reason or args.alternative):
                raise ValueError("QA required 不接受不适用理由或替代检查")
        elif args.qa or args.reason or args.alternative or args.contracts or args.contracts_reason or args.contracts_alternative or args.dev_roles is not None or args.contract_confirmation_roles is not None:
            raise ValueError("只有 configure-gates 接受 QA/契约适用性、研发角色及契约确认角色参数")
        reviewers = parse_reviewers(args.reviewer, gates.contract_confirmation_roles(gate_config(feature))) if args.stage == "accept-contracts" else {}
        mode = gate_config(feature)["mode"] if args.stage != "configure-gates" else "strict"
        context = review_context(feature, args.role) if args.stage == "review" and mode == "strict" else None
        coordination = coordination_path(feature, required=False)
        template = compose_template(args.stage, args.role, mode, feature)
        identity = template_identity(args.stage, args.role, mode, feature)
        selected_rows = []
        if args.stage == "implement":
            selected_rows = [m[0] for m in gates.TASK_LINE.finditer(require_file(feature, f"{args.role}/tasks.md").read_text(encoding="utf-8")) if m[4] in args.tasks]
        asset_context = project_assets.context(feature, args.stage, args.role, TEAM_DIR, task_rows=selected_rows)
        if args.stage == "analyze":
            config = gate_config(feature)
            members = analysis_roles(feature, args.role)
            asset_context += "\n本轮实际分析角色：" + ", ".join(members) + "。严格只读，按需执行，不登记评审通过，不是编码前置门禁。"
            if args.role == "team" and config["qa"]["status"] == "required" and "qa" not in members:
                asset_context += "\nQA plan/tasks 尚未齐备，本轮不判断 QA 完整覆盖；不得据此阻塞研发分析或虚构 QA 已覆盖。"
        contract_config = gate_config(feature).get("contracts", {})
        if contract_config.get("status") == "not_applicable":
            asset_context += ("\n本需求契约适用性已由用户显式登记为 not_applicable："
                              + json.dumps(contract_config, ensure_ascii=False)
                              + "。跳过契约设计及接口确认；无需创建 coordination.md、contracts/README 或占位协议。"
                              "不存在的共享协作说明/契约/确认无需读取；完整共享 spec、实际适用角色、治理、"
                              "任务依赖、评审、自测及结果校验继续执行。角色方案说明本角色边界和协作责任。"
                              "发现实际接口或跨边界协议变化时，先反馈并恢复契约 required，再继续依赖工作。")
        if mode == "strict":
            asset_context += ("\n本需求适用研发角色：" + ", ".join(gates.development_roles(gate_config(feature)))
                              + "。这些角色参与研发评审；未参与角色的既有资料保留。"
                              + "契约确认角色：" + ", ".join(gates.contract_confirmation_roles(gate_config(feature)))
                              + "。确认角色独立配置，不改变研发范围、任务依赖或角色评审要求。"
                              "研发角色各自完整评审通过即可推进本角色，不要求额外 team review；"
                              "实际跨角色任务依赖继续校验。既有团队发现的问题须由当前角色复核处理。"
                              "QA 适用性保持独立，QA plan/tasks/角色评审可以在研发开始编码后补齐，"
                              "研发角色评审不等待 QA 材料。显式任务依赖仍须存在且实施前已完成。"
                              "QA 开始实施及报告前须完成自己的方案、任务和评审，并核对上述当前有效研发评审；"
                              "真实环境测试报告继续绑定实际提测版本和证据。")
        # Keep baseline identity stable while recording the exact selected payload.
        dispatch_identity = dict(identity)
        if asset_context:
            dispatch_identity["dispatched_project_context_sha256"] = hashlib.sha256(asset_context.encode()).hexdigest()
    except (ValueError, OSError) as error:
        parser.error(str(error))
    workflow = TEAM_DIR / "workflow.yml"
    command = [
        "specify", "workflow", "run", str(workflow),
        "-i", f"stage={args.stage}", "-i", f"feature_dir={feature}",
        "-i", f"execution_dir={execution_dir(feature, args.role)}",
        "-i", f"coordination_file={coordination}",
        "-i", f"role={args.role}", "-i", f"task_ids={','.join(args.tasks)}",
        "-i", f"template_content={template}",
        "-i", f"template_identity={json.dumps(dispatch_identity, ensure_ascii=False)}",
        "-i", f"gate_mode={mode}",
        "-i", f"project_context={asset_context}",
        "-i", f"review_context={json.dumps(context, ensure_ascii=False) if context else ''}",
    ]
    print(f"共享需求：{feature}\n阶段：{args.stage}\n角色：{args.role}", flush=True)
    print(f"执行目录：{execution_dir(feature, args.role)}", flush=True)
    print(f"共享协作说明：{coordination}", flush=True)
    print(f"门禁模式：{mode}", flush=True)
    if identity["sources"]:
        print(f"模板：{', '.join(identity['sources'])}；版本：{identity['version']}；SHA256：{identity['sha256']}", flush=True)
    if project_assets.load(feature) is not None:
        print(f"项目技能/模板：{root / project_assets.CONFIG}；适配版本：{PROJECT_ADAPTER_VERSION}", flush=True)
    if not args.execute:
        print(f"仅预览，执行器={args.executor}，未写文件或调用 AI；追加 --execute 执行。")
        if args.stage == "accept-contracts":
            print(f"将记录接口确认：{reviewers}")
        elif args.stage == "configure-gates":
            print(f"将启用严格门禁，QA={args.qa or '保留当前配置'}，契约={args.contracts or '保留当前配置'}，研发角色={args.dev_roles or '保留当前配置'}，契约确认角色={args.contract_confirmation_roles or '保留当前配置'}；未修改旧产物。")
        elif in_session:
            print("实际执行时由入口生成完整阶段指令，当前会话执行后通过 --finish 校验。")
        else:
            # Keep previews readable; the actual argv contains the complete template.
            print(shlex.join(command[:16]))
            print("实际调度会传入上述角色模板的完整正文及身份。")
        return 0
    if not in_session and args.stage not in ("accept-contracts", "configure-gates") and (shutil.which("specify") is None or shutil.which("codex") is None):
        parser.error("独立 CLI 执行需要 PATH 中存在 specify 和 codex")
    lock_dir, lock_name = direct_tools.storage(feature)
    with (lock_dir / f"{lock_name}.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error("同一需求已有本机协作阶段运行")
        try:
            direct_tools.ensure_idle(root, feature)
            # Re-check after acquiring the lock to avoid stale preflight decisions.
            validate_scope(root, args.feature, args.stage, args.role, args.tasks)
            if coordination_path(feature, required=False) != coordination:
                raise ValueError("获取执行锁前共享协作说明路径发生变化，请重新预览并执行")
            if args.stage == "configure-gates":
                gates.configure_gates(root, feature, args.qa, args.reason, args.alternative,
                                      contracts=args.contracts, contracts_reason=args.contracts_reason,
                                      contracts_alternative=args.contracts_alternative, dev_roles=args.dev_roles,
                                      contract_confirmation_roles=args.contract_confirmation_roles)
                print("已登记严格门禁与适用性；契约 required 时须实际确认，后续角色方案及评审绑定当前配置。")
                return 0
            if gate_config(feature)["mode"] != mode or feature_template_identity(feature, args.stage, args.role) != identity:
                raise ValueError("获取执行锁前门禁配置或模板发生变化，请重新预览并执行")
            if args.stage == "accept-contracts":
                record = {"status": "accepted", "reviewers": reviewers,
                          "at": datetime.now(timezone.utc).isoformat(), "files": shared_fingerprint(feature)}
                write_json(feature / RECEIPT, record)
                print("已记录指定人员对当前需求、协作说明和接口版本的确认；未调用 AI。")
                return 0
            if in_session:
                direct_tools.render_request(command, root, executor=args.executor)
            state, env = begin_stage(root, feature, args, mode, context, command, coordination,
                                     direct=in_session)
            if in_session:
                direct_tools.prepare(root, feature, args, state, command, env, identity)
                return 0
            try:
                result = dispatch_workflow(command, cwd=root, env=env)
            finally:
                check_execution(root, feature, args, state)
            return finish_stage(root, feature, args, state, result.returncode)
        except (ValueError, OSError) as error:
            parser.error(str(error))


def prior_team_review(feature):
    """Snapshot existing team findings without a circular role/team fingerprint."""
    snapshots = {}
    for path in gates.review_paths(feature, "team").values():
        if path.exists():
            if not path.is_file():
                raise ValueError(f"既有团队评审材料不是文件：{path}")
            snapshots[path.relative_to(feature).as_posix()] = digest(path)
    return snapshots


def current_development_review(feature, role=None):
    """Reuse current role reviews without requiring another team review."""
    roles = gates.development_roles(gate_config(feature))
    if role in ("frontend", "backend"):
        if role not in roles:
            raise ValueError(f"{role} 未参与本需求")
        roles = [role]
    receipts = {}
    previous = prior_team_review(feature)
    for current_role in roles:
        receipt = current_review(feature, current_role)
        if receipt["context"].get("prior_team_review", {}) != previous:
            try:
                # Optional team findings remain binding until a current role
                # review addresses them, or the optional team review passes.
                current_review(feature, "team")
            except (ValueError, OSError) as error:
                raise ValueError(f"既有团队评审尚未有效通过或出现新材料，请重新 {current_role} review 核对已有问题；无需重跑 team review") from error
        receipts[current_role] = receipt
    if len(receipts) == 1:
        return receipts[roles[0]]
    gates.validate_development_dependencies(feature, receipts, gates.required_roles(gate_config(feature)))
    return {"role": "development", "fingerprint": {name: receipt["fingerprint"] for name, receipt in receipts.items()},
            "receipts": {name: gates.object_hash(receipt) for name, receipt in receipts.items()}}


def analysis_roles(feature, role):
    """Select real role artifacts without requiring approval or review receipts."""
    if role != "team":
        return [role]
    config = gate_config(feature)
    members = list(gates.development_roles(config))
    if config["qa"]["status"] == "required" and all(
        (feature / "qa" / name).is_file() and (feature / "qa" / name).read_text(encoding="utf-8").strip()
        for name in ("plan.md", "tasks.md")
    ):
        members.append("qa")
    return members


if __name__ == "__main__":
    raise SystemExit(main())
