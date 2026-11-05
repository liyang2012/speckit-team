#!/usr/bin/env python3
"""Exercise the team entry point in a temporary workspace using offline fixtures.

The dispatcher creates explicitly fictional artifacts. It never starts specify,
Codex, Git, deployment tools or external clients. This proves entry-point and
evidence protocol behavior, not generated content quality or business acceptance.
"""

import argparse
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import subprocess
import tempfile
from unittest.mock import patch

import yaml


RUNNER_SPEC = importlib.util.spec_from_file_location("team_rehearsal_runner", Path(__file__).with_name("run.py"))
runner = importlib.util.module_from_spec(RUNNER_SPEC)
RUNNER_SPEC.loader.exec_module(runner)
SIMULATION = "SIMULATION ONLY / 纯离线虚构演练"


def extension_version():
    manifest = yaml.safe_load((runner.TEAM_DIR / "extension.yml").read_text(encoding="utf-8"))
    return manifest["extension"]["version"]


def write(root, relative, content):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_json(root, relative, content):
    write(root, relative, json.dumps(content, ensure_ascii=False, indent=2) + "\n")


def command_inputs(command):
    values = {}
    for index, argument in enumerate(command):
        if argument == "-i":
            name, separator, value = command[index + 1].partition("=")
            if separator:
                values[name] = value
    return values


def nested_reference_contract(location, reference):
    """Build fictional standard reference locations for rejection rehearsal."""
    media_type = {"schema": {"type": "object", "properties": {"file": {"type": "string"}}}}
    if location == "encoding_header":
        media_type["encoding"] = {"file": {"headers": {"X-Upload": {"$ref": reference}}}}
    else:
        media_type["schema"]["properties"]["payload"] = {
            "type": "string", "contentMediaType": "application/json", "contentSchema": {"$ref": reference},
        }
    return json.dumps({
        "openapi": "3.1.0", "info": {"title": SIMULATION, "version": "SIM-v1"},
        "paths": {"/upload": {"post": {
            "requestBody": {"content": {"multipart/form-data": media_type}},
            "responses": {"200": {"description": SIMULATION}},
        }}},
    }, ensure_ascii=False)


def mark_rehearsal_tasks(feature, role, *identifiers, complete=True):
    """Change only fictional checkboxes, preserving the original task spacing."""
    path = feature / role / "tasks.md"
    selected = set(identifiers)

    def mark(match):
        if match[4] not in selected:
            return match[0]
        return match[1] + ("x" if complete else " ") + match[3] + match[4] + match[5]

    path.write_text(runner.gates.TASK_LINE.sub(mark, path.read_text(encoding="utf-8")), encoding="utf-8")


def plan_artifact(role, template, identity, coordination_name="coordination.md"):
    """Keep actual selected template headings and fill a deterministic specimen."""
    headings = re.findall(r"^## .+$", template, re.MULTILINE)
    details = {
        "frontend": "页面审批按钮依据权限显示；请求 /approval；处理中禁重复点击；成功显示 approved，403 保留原状态。组件与模拟接口验证覆盖成功、禁止和重复操作。",
        "backend": "POST /approval 接收 request_id；检查操作权限和 eligible 状态；相同 request_id 幂等返回原结果。演练不连接 DB、Redis 或 MQ，真实投影不适用；单元和接口 mock 自测分别记录。",
        "qa": "CASE-001 对应 FR-001/AC-001：授权且可审批返回 approved；CASE-002 对应 AC-002：无权限返回403且状态不变。检查重复操作、版本与提测准入，缺陷修复后复测并回归。质量结论与产品接受分别记录。",
    }
    sections = []
    for heading in headings:
        sections.append(f"{heading}\n\n{details[role]}\n\n"
                        f"输入：../spec.md、../{coordination_name}、../contracts/README.md；范围：FR-001；角色：{role}；"
                        "制品：SIM-v1；环境：offline-simulation；证据：verification/。\n"
                        "进入条件：共享确认和本角色基线有效；退出条件：适用验证和交接记录齐全；"
                        "审查时点：实施后交接前；审查执行者：虚构演练代理；结果：verification/code-review.md。\n"
                        "所有责任人和部署情况都是演练声明；真实测试、真人接受、发布尚未发生。\n")
    return f"# 虚构审批功能 — {role}计划\n\n{SIMULATION}\n\n模板身份：{json.dumps(identity, ensure_ascii=False)}\n\n" + "\n".join(sections)


def run_legacy_rehearsal():
    steps = []
    expected_failures = []
    with tempfile.TemporaryDirectory(prefix="speckit-team-offline-") as temporary:
        root = Path(temporary).resolve()
        feature = root / "specs/001-fictional-approval"
        feature.mkdir(parents=True)
        write_json(root, ".specify/team-gates/legacy-features.json", {
            "schema_version": "1.0", "feature_directories": ["specs/001-fictional-approval"],
        })
        write(root, ".specify/feature.json", '{"feature_directory":"specs/untouched-active-feature"}\n')
        pointer_before = (root / ".specify/feature.json").read_bytes()
        write(feature, "spec.md", f"# 虚构审批功能\n\n{SIMULATION}\n\nFR-001：授权人员提交可审批条目。\nAC-001：返回 approved。\nAC-002：无权限返回403且原状态不变。\n")

        def dispatcher(command, **kwargs):
            if command[:3] != ["specify", "workflow", "run"]:
                raise AssertionError("Offline dispatcher received an unexpected process")
            inputs = command_inputs(command)
            stage, role = inputs["stage"], inputs["role"]
            if inputs["coordination_file"] != str(runner.coordination_path(feature, required=False)):
                raise AssertionError("Selected coordination path was not passed to the legacy dispatcher")
            if kwargs["env"]["SPECIFY_FEATURE_NO_PERSIST"] != "1":
                raise AssertionError("Feature-pointer isolation was not enabled")
            if inputs["execution_dir"] != str(runner.execution_dir(feature, role)):
                raise AssertionError("Role execution directory does not match")
            if stage in ("plan", "tasks"):
                if inputs["template_content"] != runner.compose_template(stage, role):
                    raise AssertionError("Actual role template composition was not dispatched")
                identity = json.loads(inputs["template_identity"])
                if identity != runner.template_identity(stage, role):
                    raise AssertionError("Template identity differs from its actual sources")
            if stage == "contracts":
                write(feature, Path(inputs["coordination_file"]).name, f"# 协作安排\n\n{SIMULATION}\n\n产品维护共享FR/AC；frontend/backend确认接口后分别设计；qa准备并核对版本。\n研发自测→模拟提测→QA模拟验证→报告；产品业务接受与发布待真人决定。\n")
                write(feature, "contracts/README.md", f"# 共享接口\n\n{SIMULATION}\n\nFR-001/AC-001/AC-002 对应 [OpenAPI](openapi.yaml) 的 simulateApproval。\n前端、后端、QA使用同一接口基线；幂等约定见 spec。\n")
                write_json(feature, "contracts/openapi.yaml", {
                    "openapi": "3.1.0", "info": {"title": SIMULATION, "version": "SIM-v1"},
                    "paths": {"/approval": {"post": {
                        "operationId": "simulateApproval",
                        "requestBody": {"required": True, "content": {"application/json": {"schema": {
                            "type": "object", "required": ["request_id"],
                            "properties": {"request_id": {"type": "string"}},
                        }}}},
                        "responses": {"200": {"description": "SIMULATION ONLY approved"},
                                      "403": {"description": "SIMULATION ONLY forbidden"}},
                    }}},
                })
            elif stage == "plan":
                write(feature, f"{role}/plan.md", plan_artifact(role, inputs["template_content"], identity, Path(inputs["coordination_file"]).name))
            elif stage == "tasks":
                separator = "\t" if role == "frontend" else "   " if role == "backend" else " "
                write(feature, f"{role}/tasks.md", f"# {role}任务\n\n{SIMULATION}\n\n模板身份：{json.dumps(identity, ensure_ascii=False)}\n\n"
                      f"- [ ]{separator}T001 [US1] 负责人={role} 目标=完成FR-001角色范围；文件={role}/verification/；依赖=已确认接口；验证=离线协议演练；证据={role}/verification/execution.md；完成条件=实际执行本角色模拟调度\n")
            elif stage == "implement":
                mark_rehearsal_tasks(feature, role, "T001")
                write(feature, f"{role}/verification/execution.md", f"# 执行记录\n\n{SIMULATION}\n\n当前主入口已调度本角色T001；这不代表业务类、页面或接口真实执行。\n")
                if role == "qa":
                    write(feature, "qa/test-cases.md", f"# 用例\n\n{SIMULATION}\n\n| ID | 需求 | 输入 | 步骤 | 预期 |\n| --- | --- | --- | --- | --- |\n| CASE-001 | FR-001/AC-001 | 授权且eligible | 提交审批 | approved |\n| CASE-002 | FR-001/AC-002 | 无权限 | 提交审批 | 403且状态不变 |\n")
            elif stage == "handoff":
                write(feature, f"{role}/verification/handoff.md", f"# 模拟提测\n\n{SIMULATION}\n\nSIM-v1 / offline-simulation；自测、审查、部署均为本地演练声明；真实部署和环境测试未执行。\n")
            elif stage == "report":
                write(feature, "qa/verification/test-report.md", f"# 模拟QA报告\n\n{SIMULATION}\n\nSIM-batch-001 / SIM-v1；质量结论为离线声明的 passed。\n仅证明证据协议允许的模拟路径；真实环境结果、生成式AI质量、业务接受、发布决定未验证。\n")
            elif stage != "review":
                raise AssertionError(f"Unexpected rehearsal stage: {stage}")
            return subprocess.CompletedProcess(command, 0)

        def invoke(stage, role="team", extra=(), expect_rejection=False):
            argv = ["run.py", stage, str(feature), "--project-root", str(root), "--role", role, *extra, "--execute"]
            output = io.StringIO()
            with patch.object(runner, "__file__", str(root / "tools/speckit-team/run.py")), patch("sys.argv", argv), patch.object(
                runner.shutil, "which", return_value="/offline/no-process-started"
            ), patch.object(runner.tempfile, "gettempdir", return_value=str(root)), patch.object(
                runner, "dispatch_workflow", side_effect=dispatcher
            ) as dispatch, contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                try:
                    code = runner.main()
                except SystemExit as error:
                    if not expect_rejection or error.code != 2:
                        raise AssertionError(output.getvalue()) from error
                    return output.getvalue()
            if expect_rejection or code != 0:
                raise AssertionError(f"Unexpected result for {stage}/{role}: {code}\n{output.getvalue()}")
            steps.append({"stage": stage, "role": role, "result": "simulated_dispatch_completed" if dispatch.call_count else "local_record_completed"})
            return output.getvalue()

        invoke("contracts")
        if not (feature / "coordination.md").is_file() or (feature / "plan.md").exists():
            raise AssertionError("New legacy-mode generation did not use coordination.md")
        write(feature, "plan.md", f"# Conflicting human note\n{SIMULATION}\n")
        invoke("contracts", expect_rejection=True)
        expected_failures.append("both_shared_names_block_contracts")
        invoke("accept-contracts", extra=("--reviewer", "frontend=Fictional frontend", "--reviewer", "backend=Fictional backend"), expect_rejection=True)
        expected_failures.append("both_shared_names_block_confirmation")
        (feature / "plan.md").unlink()
        (feature / "coordination.md").rename(feature / "plan.md")
        invoke("contracts")
        invoke("accept-contracts", extra=("--reviewer", "frontend=Fictional frontend", "--reviewer", "backend=Fictional backend"))
        invoke("plan", "frontend")
        invoke("tasks", "frontend")
        if (feature / "coordination.md").exists() or "plan.md" not in runner.accepted_fingerprint(feature):
            raise AssertionError("Old shared file was migrated or excluded from its original approval")
        (feature / "plan.md").rename(feature / "coordination.md")
        invoke("plan", "frontend", expect_rejection=True)
        expected_failures.append("shared_rename_invalidates_confirmation")
        valid_yaml = (feature / "contracts/openapi.yaml").read_bytes()
        for name, invalid in (
            ("malformed_yaml_cannot_be_confirmed", "openapi: ["),
            ("missing_local_reference_cannot_be_confirmed", "openapi: 3.1.0\ninfo:\n  title: SIMULATION ONLY\n  version: SIM-v1\npaths: {}\ncomponents:\n  schemas:\n    Missing:\n      $ref: missing.yaml\n"),
            ("remote_reference_cannot_be_confirmed", "openapi: 3.1.0\ninfo:\n  title: SIMULATION ONLY\n  version: SIM-v1\npaths: {}\ncomponents:\n  schemas:\n    Remote:\n      $ref: https://example.invalid/schema.yaml\n"),
            ("missing_encoding_header_cannot_be_confirmed", nested_reference_contract("encoding_header", "missing-header.yaml")),
            ("remote_encoding_header_cannot_be_confirmed", nested_reference_contract("encoding_header", "https://example.invalid/header.yaml")),
            ("missing_content_schema_cannot_be_confirmed", nested_reference_contract("content_schema", "missing-schema.yaml")),
            ("remote_content_schema_cannot_be_confirmed", nested_reference_contract("content_schema", "https://example.invalid/schema.yaml")),
        ):
            write(feature, "contracts/openapi.yaml", invalid)
            invoke("accept-contracts", extra=("--reviewer", "frontend=虚构演练前端", "--reviewer", "backend=虚构演练后端"), expect_rejection=True)
            expected_failures.append(name)
        (feature / "contracts/openapi.yaml").write_bytes(valid_yaml)
        invoke("accept-contracts", extra=("--reviewer", "frontend=虚构演练前端", "--reviewer", "backend=虚构演练后端"))
        for role in ("frontend", "backend", "qa"):
            invoke("plan", role)
            invoke("tasks", role)
            invoke("review", role)
        for role in ("frontend", "backend", "qa"):
            invoke("implement", role, ("--tasks", "T001"))
        for role in ("frontend", "backend"):
            task_path = feature / role / "tasks.md"
            completed_tasks = task_path.read_bytes()
            baseline_before = (feature / role / runner.BASELINE).read_bytes()
            invoke("tasks", role, expect_rejection=True)
            expected_failures.append(f"completed_{role}_whitespace_task_reset_rejected")
            if (feature / role / runner.BASELINE).read_bytes() != baseline_before:
                raise AssertionError("Rejected legacy task reset registered a new baseline")
            task_path.write_bytes(completed_tasks)
        for role in ("frontend", "backend"):
            for filename in ("self-test-results.md", "code-review.md", "deployment.md"):
                write(feature, f"{role}/verification/{filename}", f"{SIMULATION}\n本地模拟证据；真实业务测试或部署未发生。\n")
            write_json(feature, f"{role}/verification/handoff.json", {
                "schema_version": "1.0", "role": role, "version": "SIM-v1", "environment": "offline-simulation",
                "deployed": True, "scope": ["FR-001"], "simulation": True,
                "self_test": {"unit_mock": "passed", "interface_mock": "passed", "evidence": [f"{role}/verification/self-test-results.md"]},
                "code_review": {"status": "passed", "blocking_findings": 0, "evidence": [f"{role}/verification/code-review.md"]},
                "deployment_evidence": [f"{role}/verification/deployment.md"], "known_issues": [],
                "not_verified": ["真实业务mock测试、实际部署、外部系统和业务接受均未执行"],
            })
            invoke("handoff", role)
        write(feature, "qa/verification/results.md", f"{SIMULATION}\nCASE-001和CASE-002结果是确定性模拟声明，不是应用执行结果。\n")
        report = {
            "schema_version": "1.0", "batch_id": "SIM-batch-001", "environment": "offline-simulation", "simulation": True,
            "validation_layer": "environment", "versions": {"frontend": "SIM-v1", "backend": "SIM-v1"}, "scope": ["FR-001"],
            "cases": [{"id": name, "requirement": "FR-001", "status": "passed", "evidence": ["qa/verification/results.md"]}
                      for name in ("CASE-001", "CASE-002")],
            "defects": [], "regression": {"status": "not_applicable", "reason": "虚构首次需求，没有已发布关联业务；仅离线协议演练", "evidence": []},
            "conclusion": "passed", "test_finished": True, "conditions": [],
        }
        write_json(feature, "qa/verification/test-results.json", report)
        invoke("report", "qa")
        report_receipt = runner.current_report(feature)
        report["versions"]["backend"] = "SIM-v0"
        write_json(feature, "qa/verification/test-results.json", report)
        invoke("report", "qa", expect_rejection=True)
        expected_failures.append("old_version_report_rejected")
        try:
            runner.current_report(feature)
        except ValueError:
            expected_failures.append("delivered_report_cannot_be_reused_for_changed_version")
        else:
            raise AssertionError("An old delivered report was reused for changed versions")
        report["versions"]["backend"] = "SIM-v1"
        report["cases"][0].update(status="blocked", reason="模拟依赖不可用")
        write_json(feature, "qa/verification/test-results.json", report)
        invoke("report", "qa", expect_rejection=True)
        expected_failures.append("blocked_case_cannot_be_claimed_passed")
        report["cases"][0]["status"] = "passed"
        report["cases"][0].pop("reason")
        write_json(feature, "qa/verification/test-results.json", report)
        invoke("report", "qa")
        report_receipt = runner.current_report(feature)
        write(feature, "delivery.md", f"# 交付记录\n\n{SIMULATION}\n\n研发与QA模拟产物已交接；业务接受=待真人决定；发布=未执行。\n")
        if (root / ".specify/feature.json").read_bytes() != pointer_before:
            raise AssertionError("Active feature pointer was changed")
        artifact_manifest = {str(path.relative_to(feature)): hashlib.sha256(path.read_bytes()).hexdigest()
                             for path in sorted(feature.rglob("*")) if path.is_file()}
        return {
            "mode": "legacy_offline_simulation", "extension_version": extension_version(), "result": "passed", "steps": steps,
            "expected_rejections": expected_failures, "feature_pointer_preserved": True,
            "temporary_feature_removed_after_run": True, "artifact_manifest": artifact_manifest,
            "simulated_report": {key: report_receipt[key] for key in ("report_delivered", "test_finished", "conclusion", "validation_layer", "versions")},
            "limits": ["No AI process, external system, deployment or Git operation was started.",
                       "Fixture artifacts and evidence are fictional declarations.",
                       "This does not verify generative content quality, application mock tests, real environment behavior or business acceptance."],
        }


def run_strict_rehearsal():
    """Use the shared fictional evidence fixture, still exercising actual main()."""
    fixture_spec = importlib.util.spec_from_file_location("strict_rehearsal_fixture", Path(__file__).with_name("test_gates.py"))
    fixture_module = importlib.util.module_from_spec(fixture_spec)
    fixture_spec.loader.exec_module(fixture_module)
    fixture = fixture_module.StrictFixture()
    fixture.setUp()
    strict_runner = fixture_module.runner
    steps, expected_failures = [], []
    pointer_before = (fixture.root / ".specify/feature.json").read_bytes()
    task_texts = {role: (fixture.feature / role / "tasks.md").read_text(encoding="utf-8") for role in ("frontend", "backend", "qa")}
    task_texts["backend"] = task_texts["backend"].replace("- [ ] T001", "- [ ]   T001", 1).replace("- [ ] T002", "- [ ]\tT002", 1)

    def dispatcher(command, **kwargs):
        inputs = command_inputs(command)
        stage, role = inputs["stage"], inputs["role"]
        if inputs["coordination_file"] != str(strict_runner.coordination_path(fixture.feature, required=False)):
            raise AssertionError("Selected coordination path was not passed to the strict dispatcher")
        if command[:3] != ["specify", "workflow", "run"] or kwargs["env"]["SPECIFY_FEATURE_NO_PERSIST"] != "1":
            raise AssertionError("Strict rehearsal tried to start an unexpected process or persist the feature")
        if inputs["gate_mode"] != "strict":
            raise AssertionError("New fictional feature did not select strict mode")
        if stage == "contracts":
            fixture.write(Path(inputs["coordination_file"]).name, f"# Fictional shared collaboration\n{SIMULATION}\nFrontend, backend and QA plan, review and deliver evidence.\n")
            fixture.write("contracts/README.md", f"# Fictional API index\n{SIMULATION}\n[OpenAPI](openapi.yaml): simulateApproval; FR-001 and FR-002.\n")
            fixture.write("contracts/openapi.yaml", fixture_module.OPENAPI_FIXTURE)
        elif stage == "plan":
            expected = strict_runner.compose_template(stage, role, "strict")
            if inputs["template_content"] != expected:
                raise AssertionError("Strict role template content was not passed")
            fixture.write(f"{role}/plan.md", plan_artifact(role, expected, json.loads(inputs["template_identity"]), Path(inputs["coordination_file"]).name))
            fixture.write_json(f"{role}/governance.json", {
                "schema_version": "1.0", "repositories": [f"fictional-{role}"], "no_repository_reason": "",
            })
        elif stage == "tasks":
            fixture.write(f"{role}/tasks.md", task_texts[role])
        elif stage == "review":
            return fixture.review_agent(role)(command, **kwargs)
        elif stage == "implement":
            mark_rehearsal_tasks(fixture.feature, role, *inputs["task_ids"].split(","))
            fixture.write(f"{role}/verification/execution.md", f"# Fictional role execution\n{SIMULATION}\nActual application tests and deployments were not run.\n")
        elif stage in ("handoff", "report"):
            return fixture.summary_agent(stage, role)(command, **kwargs)
        else:
            raise AssertionError(f"Unexpected strict rehearsal stage: {stage}")
        return subprocess.CompletedProcess(command, 0)

    def invoke(stage, role="team", extra=(), rejection=None, agent=dispatcher):
        if rejection:
            fixture.rejected(stage, role, extra, agent)
            expected_failures.append(rejection)
            return
        result, dispatch, output = fixture.invoke(stage, role, extra, agent)
        if result != 0:
            raise AssertionError(output)
        steps.append({"stage": stage, "role": role, "result": "simulated_dispatch_completed" if dispatch.call_count else "local_record_completed"})

    try:
        invoke("configure-gates", extra=("--qa", "not_applicable"), rejection="qa_na_without_basis_rejected")
        invoke("contracts")
        fixture.write("plan.md", f"# Conflicting human note\n{SIMULATION}\n")
        invoke("contracts", rejection="both_shared_names_block_contracts")
        invoke("accept-contracts", extra=("--reviewer", "frontend=Fictional frontend", "--reviewer", "backend=Fictional backend"), rejection="both_shared_names_block_confirmation")
        (fixture.feature / "plan.md").unlink()
        (fixture.feature / "coordination.md").rename(fixture.feature / "plan.md")
        invoke("contracts")
        invoke("accept-contracts", extra=("--reviewer", "frontend=Fictional frontend", "--reviewer", "backend=Fictional backend"))
        invoke("plan", "backend")
        invoke("tasks", "backend")
        if (fixture.feature / "coordination.md").exists() or "plan.md" not in strict_runner.accepted_fingerprint(fixture.feature):
            raise AssertionError("Strict old-name feature was migrated or lost its original shared hash name")
        (fixture.feature / "plan.md").rename(fixture.feature / "coordination.md")
        invoke("plan", "backend", rejection="shared_rename_invalidates_confirmation")
        valid_yaml = (fixture.feature / "contracts/openapi.yaml").read_bytes()
        approval_before = (fixture.feature / strict_runner.RECEIPT).read_bytes()
        for location in ("encoding_header", "content_schema"):
            for kind, reference in (("missing", "missing-component.yaml"),
                                    ("remote", "https://example.invalid/component.yaml")):
                fixture.write("contracts/openapi.yaml", nested_reference_contract(location, reference))
                invoke("accept-contracts", extra=("--reviewer", "frontend=Fictional frontend", "--reviewer", "backend=Fictional backend"),
                       rejection=f"{kind}_{location}_cannot_be_confirmed")
                if (fixture.feature / strict_runner.RECEIPT).read_bytes() != approval_before:
                    raise AssertionError("Rejected nested reference overwrote the previous interface confirmation")
        (fixture.feature / "contracts/openapi.yaml").write_bytes(valid_yaml)
        (fixture.feature / "contracts/openapi.yaml").unlink()
        invoke("accept-contracts", extra=("--reviewer", "frontend=Fictional frontend", "--reviewer", "backend=Fictional backend"), rejection="strict_missing_openapi_cannot_be_confirmed")
        if (fixture.feature / strict_runner.RECEIPT).read_bytes() != approval_before:
            raise AssertionError("Rejected OpenAPI confirmation overwrote a previous receipt")
        fixture.write("contracts/dubbo.md", f"# Fictional Dubbo-only contract\n{SIMULATION}\nMethod, payload and errors are a simulated alternative.\n")
        fixture.write_json("contracts/http-not-applicable.json", {
            "schema_version": "1.0", "reason": "SIMULATION ONLY Dubbo-only scope.",
            "alternative_contracts": ["dubbo.md"],
        })
        invoke("accept-contracts", extra=("--reviewer", "frontend=Fictional frontend", "--reviewer", "backend=Fictional backend"))
        (fixture.feature / "contracts/openapi.yaml").write_bytes(valid_yaml)
        invoke("accept-contracts", extra=("--reviewer", "frontend=Fictional frontend", "--reviewer", "backend=Fictional backend"), rejection="coexisting_http_and_not_applicable_cannot_be_confirmed")
        (fixture.feature / "contracts/http-not-applicable.json").unlink()
        (fixture.feature / "contracts/dubbo.md").unlink()
        invoke("accept-contracts", extra=("--reviewer", "frontend=Fictional frontend", "--reviewer", "backend=Fictional backend"))
        for role in ("frontend", "backend", "qa"):
            invoke("plan", role)
            invoke("tasks", role)
        invoke("implement", "backend", ("--tasks", "T001"), rejection="implement_without_review_rejected")
        backend_tasks = fixture.feature / "backend/tasks.md"
        original_tasks = backend_tasks.read_text(encoding="utf-8")
        backend_tasks.write_text(original_tasks.replace("实施 FR-001", "实施 FR-001；依赖=backend:T004").replace("- [ ]", "- [x]"), encoding="utf-8")
        invoke("review", "backend", rejection="pre_handoff_depends_on_handoff_phase_rejected")
        backend_tasks.write_text(original_tasks.replace("实施 FR-001", "实施 FR-001；依赖=backend:T002").replace("mock 自测", "mock 自测；依赖=backend:T001").replace("- [ ]", "- [x]"), encoding="utf-8")
        invoke("review", "backend", rejection="all_checked_circular_dependencies_rejected")
        backend_tasks.write_text(original_tasks, encoding="utf-8")
        invoke("review", "backend")
        invoke("implement", "backend", ("--tasks", "T001"))
        if any(strict_runner.gates.review_paths(fixture.feature, "team")[name].exists()
               for name in ("attempt", "result", "markdown", "receipt")):
            raise AssertionError("Independent backend implementation manufactured a team review")
        if strict_runner.gates.review_paths(fixture.feature, "frontend")["receipt"].exists():
            raise AssertionError("Independent backend implementation waited for frontend review")

        def spoof(record):
            record["findings"] = [{"id": "F001", "severity": "CRITICAL", "blocking": False,
                                   "summary": "Fictional blocker incorrectly declared passed", "evidence": ["backend/plan.md"]}]
        invoke("review", "backend", rejection="spoofed_critical_passed_rejected", agent=fixture.review_agent("backend", spoof))
        invoke("review", "backend")
        for role in ("frontend", "qa"):
            invoke("review", role)
        project_rules = fixture.root / "fictional-backend/AGENTS.md"
        original_rules = project_rules.read_bytes()
        project_rules.write_text("# Changed fictional project rule\n" + SIMULATION, encoding="utf-8")
        invoke("implement", "backend", ("--tasks", "T001"), rejection="changed_project_governance_blocks_old_review")
        project_rules.write_bytes(original_rules)
        fixture.write("checklists/requirements.md", f"# Fictional requirements gate\n{SIMULATION}\n- [ ] CHK001 FR-001 unresolved; explicitly blocks backend:T001; no exception.\n")
        invoke("implement", "backend", ("--tasks", "T001"), rejection="changed_shared_checklist_blocks_old_review")

        def quality_blocked(record):
            record["checks"]["requirements_quality"].update(status="failed", reason="Fictional relevant explicit blocker has no exception")
            record["conclusion"] = "blocked"

        invoke("review", "backend", rejection="explicit_quality_blocker_records_blocked_review",
               agent=fixture.review_agent("backend", quality_blocked))
        (fixture.feature / "checklists/requirements.md").unlink()
        invoke("review", "backend")
        fixture.write("qa/checklists/advisory.md", f"# Fictional advisory checklist\n{SIMULATION}\n- [ ] CHK002 Optional observation, no blocking condition.\n")
        invoke("implement", "qa", ("--tasks", "T001"), rejection="changed_role_checklist_requires_current_review")
        invoke("implement", "backend", ("--tasks", "T002"))
        invoke("review", "qa")
        for role in ("frontend", "backend"):
            invoke("implement", role, ("--tasks", "T001", "T002", "T003"))
        invoke("implement", "qa", ("--tasks", "T001"))
        completed_tasks = backend_tasks.read_bytes()
        baseline_before = (fixture.feature / "backend" / strict_runner.BASELINE).read_bytes()
        for mutation in ("reset", "delete"):
            def corrupt_completed_task(command, mutation=mutation, **kwargs):
                text = completed_tasks.decode("utf-8")
                if mutation == "reset":
                    text = text.replace("- [x]   T001", "- [ ] T001", 1)
                else:
                    text = "\n".join(row for row in text.splitlines() if "T001 负责人=backend" not in row) + "\n"
                fixture.write("backend/tasks.md", text)
                return subprocess.CompletedProcess(command, 0)

            invoke("tasks", "backend", rejection=f"completed_whitespace_task_{mutation}_rejected", agent=corrupt_completed_task)
            if (fixture.feature / "backend" / strict_runner.BASELINE).read_bytes() != baseline_before:
                raise AssertionError("Failed task preservation registered a new baseline")
            backend_tasks.write_bytes(completed_tasks)
        for role in ("frontend", "backend"):
            record = fixture.handoff_record(role)
            if role == "backend":
                missing = dict(record, task_ids=["T001", "T002"])
                fixture.write_json(f"{role}/verification/handoff.json", missing)
                invoke("handoff", role, rejection="handoff_missing_scope_task_rejected")
            fixture.write_json(f"{role}/verification/handoff.json", record)
            fixture.write(f"{role}/verification/handoff.md", f"Human-owned fictional receiving note for {role}.\n{SIMULATION}\n")
            previous_summary = (fixture.feature / role / "verification/handoff.md").read_bytes()
            invoke("handoff", role)
            backups = fixture.feature / role / "verification/history/summary-attempts"
            if not any(path.read_bytes() == previous_summary for path in backups.rglob("handoff.md")):
                raise AssertionError("First human handoff note was not preserved before dispatch")
            mark_rehearsal_tasks(fixture.feature, role, "T004")
            strict_runner.current_handoff(fixture.feature, role)

        report = fixture.report_record("environment")
        fixture.write_json("qa/verification/test-results.json", report)
        fixture.write("qa/verification/test-report.md", f"Human-owned fictional QA note.\n{SIMULATION}\n")
        previous_report = (fixture.feature / "qa/verification/test-report.md").read_bytes()
        invoke("report", "qa")
        backups = fixture.feature / "qa/verification/history/summary-attempts"
        if not any(path.read_bytes() == previous_report for path in backups.rglob("test-report.md")):
            raise AssertionError("First human QA report was not preserved before dispatch")
        mark_rehearsal_tasks(fixture.feature, "qa", "T002")
        report_receipt = strict_runner.current_report(fixture.feature)
        old_report = copy.deepcopy(report)
        old_report["versions"]["backend"] = "SIM-old"
        fixture.write_json("qa/verification/test-results.json", old_report)
        invoke("report", "qa", rejection="report_old_handoff_version_rejected")
        fixture.write_json("qa/verification/test-results.json", report)
        strict_runner.current_report(fixture.feature)
        mark_rehearsal_tasks(fixture.feature, "backend", "T002", complete=False)
        try:
            strict_runner.current_handoff(fixture.feature, "backend")
        except ValueError:
            expected_failures.append("reopened_prerequisite_invalidates_handoff")
        else:
            raise AssertionError("Reopened prerequisite reused a handoff receipt")
        mark_rehearsal_tasks(fixture.feature, "backend", "T002")
        strict_runner.current_report(fixture.feature)
        handoff_summary = fixture.feature / "backend/verification/handoff.md"
        handoff_summary.write_bytes(handoff_summary.read_bytes() + b"\nHuman-added fictional receiving note.\n")
        annotated_summary = handoff_summary.read_bytes()
        invoke("handoff", "backend")
        backups = fixture.feature / "backend/verification/history/summary-attempts"
        if not any(path.read_bytes() == annotated_summary for path in backups.rglob("handoff.md")):
            raise AssertionError("Added human handoff note was not preserved before regeneration")

        # Bind a new reviewed chain across all three roles. Its QA preparation
        # task is an ancestor of backend delivery, so reopening it must affect
        # both dispatch and already delivered environment evidence.
        for role, dependency in (("backend", "frontend:T001"), ("frontend", "qa:T001")):
            path = fixture.feature / role / "tasks.md"
            path.write_text(path.read_text(encoding="utf-8").replace(
                "实施 FR-001", f"实施 FR-001；依赖={dependency}"
            ), encoding="utf-8")
        for role in ("frontend", "backend", "qa"):
            invoke("review", role)
        invoke("handoff", "backend")
        invoke("report", "qa")
        report_receipt = strict_runner.current_report(fixture.feature)
        mark_rehearsal_tasks(fixture.feature, "qa", "T001", complete=False)
        invoke("implement", "backend", ("--tasks", "T001"), rejection="indirect_qa_dependency_blocks_implementation")
        invoke("handoff", "backend", rejection="indirect_qa_dependency_blocks_handoff")
        for operation, label in ((lambda: strict_runner.current_handoff(fixture.feature, "backend"), "reopened_indirect_qa_task_invalidates_handoff"),
                                 (lambda: strict_runner.current_report(fixture.feature), "reopened_indirect_qa_task_invalidates_report")):
            try:
                operation()
            except ValueError:
                expected_failures.append(label)
            else:
                raise AssertionError(f"An indirect dependency did not invalidate delivery: {label}")
        invoke("report", "qa", rejection="reopened_indirect_qa_task_blocks_environment_report")
        mark_rehearsal_tasks(fixture.feature, "qa", "T001")
        strict_runner.current_handoff(fixture.feature, "backend")
        strict_runner.current_report(fixture.feature)
        if any(path.exists() for path in strict_runner.gates.review_paths(fixture.feature, "team").values()):
            raise AssertionError("The standard role review and delivery path required or generated a team review")
        invoke("review", "team")
        steps[-1]["purpose"] = "optional_team_review_compatibility"
        strict_runner.current_handoff(fixture.feature, "backend")
        strict_runner.current_report(fixture.feature)
        if (fixture.root / ".specify/feature.json").read_bytes() != pointer_before:
            raise AssertionError("Strict rehearsal changed the active feature pointer")
        manifest = {str(path.relative_to(fixture.feature)): hashlib.sha256(path.read_bytes()).hexdigest()
                    for path in sorted(fixture.feature.rglob("*")) if path.is_file()}
        return {"mode": "strict_offline_simulation", "extension_version": extension_version(), "result": "passed",
                "steps": steps, "expected_rejections": expected_failures, "feature_pointer_preserved": True,
                "temporary_feature_removed_after_run": True, "artifact_manifest": manifest,
                "simulated_report": {key: report_receipt[key] for key in ("report_delivered", "test_finished", "conclusion", "validation_layer", "versions")},
                "limits": ["SIMULATION ONLY: shared deterministic fixture, real main entry point, mocked workflow dispatcher.",
                           "No AI process, real application mock test, external environment, deployment or Git operation.",
                           "Passing protocol checks does not prove AI review semantic quality or business acceptance."]}
    finally:
        fixture.doCleanups()


def run_rehearsal():
    legacy, strict = run_legacy_rehearsal(), run_strict_rehearsal()
    return {"mode": "offline_simulation", "extension_version": extension_version(), "result": "passed",
            "legacy": legacy, "strict": strict,
            "feature_pointer_preserved": legacy["feature_pointer_preserved"] and strict["feature_pointer_preserved"],
            "limits": ["All artifacts and evidence are fictional; no AI, external system, deployment or Git process ran."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Optional path for the simulation summary JSON")
    args = parser.parse_args()
    result = run_rehearsal()
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
