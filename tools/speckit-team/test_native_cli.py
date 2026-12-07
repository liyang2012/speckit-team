"""Exercise the installed Spec Kit CLI with a local Codex process substitute.

The workflow engine, CLI result protocol and team entry point execute normally.
Only Codex is replaced. All inputs, outputs and run records are temporary fixtures;
no model, middleware, deployment or real feature is involved.
"""

import contextlib
import io
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

import yaml

from test_gates import StrictFixture, runner


SPECIFY = shutil.which("specify")
STUB = '''import json
import os
from pathlib import Path
import sys

root = Path(os.environ["SPECKIT_TEAM_STUB_ROOT"]).resolve()
config = json.loads((root / "stub-config.json").read_text())
capture = root / ".cache/stub-calls.jsonl"
capture.parent.mkdir(parents=True, exist_ok=True)
with capture.open("a", encoding="utf-8") as output:
    output.write(json.dumps({"argv": sys.argv[1:], "cwd": str(Path.cwd()),
        "environment": {key: os.environ.get(key) for key in
            ("SPECIFY_INIT_DIR", "SPECIFY_FEATURE_DIRECTORY", "SPECIFY_FEATURE_NO_PERSIST",
             "SPECKIT_WORKFLOW_RUN_ID")}},
        ensure_ascii=False) + "\\n")
if config.get("review_record"):
    native_id = os.environ["SPECKIT_WORKFLOW_RUN_ID"]
    inputs_path = root / ".specify/workflows/runs" / native_id / "inputs.json"
    inputs = json.loads(inputs_path.read_text())["inputs"]
    context = json.loads(inputs["review_context"])
    record = config["review_record"]
    record.update({"role": context["role"], "run_id": context["run_id"],
                   "review_scope": context["review_scope"],
                   "input_fingerprint": context["input_fingerprint"]})
    feature = Path(inputs["feature_dir"]).resolve()
    assert feature.is_relative_to(root), "Review fixture outside its temporary workspace"
    for key, content in (("markdown", "# SIMULATION ONLY native review\\nrun_id=" + context["run_id"] + "\\n"),
                         ("result", json.dumps(record, ensure_ascii=False, indent=2) + "\\n")):
        path = feature / context["output_paths"][key]
        assert path.resolve().is_relative_to(feature), "Review output outside its fictional feature"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
for relative, content in config.get("writes", {}).items():
    path = (root / relative).resolve()
    assert path.is_relative_to(root), "Stub write outside its temporary workspace"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
print("SIMULATION ONLY: local Codex process substitute")
raise SystemExit(config.get("exit_code", 0))
'''


class WorkflowOutcomeTests(unittest.TestCase):
    def dispatch(self, status="completed", code=0, stdout=None):
        payload = json.dumps({"run_id": "1234abcd", "status": status}) if stdout is None else stdout
        result = subprocess.CompletedProcess([], code, stdout=payload)
        with patch.object(runner.subprocess, "run", return_value=result) as native, contextlib.redirect_stdout(io.StringIO()):
            actual = runner.dispatch_workflow(["specify", "workflow", "run", "fixture.yml"], cwd=Path("/fixture"), env={})
        return actual, native

    def test_only_completed_zero_exit_is_success(self):
        result, native = self.dispatch()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(native.call_args.args[0][-1], "--json")
        self.assertEqual(native.call_args.kwargs["stdout"], subprocess.PIPE)
        self.assertNotIn("stderr", native.call_args.kwargs)
        self.assertNotIn("capture_output", native.call_args.kwargs)

    def test_paused_or_other_noncompleted_zero_exit_is_not_success(self):
        for status in ("paused", "failed", "aborted", "running", "unknown", None):
            with self.subTest(status=status):
                self.assertNotEqual(self.dispatch(status=status)[0].returncode, 0)

    def test_invalid_or_missing_outcome_is_not_success(self):
        for output in ("", "not json", "[]", "null", "{}", '{"status":"completed"}',
                       '{"run_id":"","status":"completed"}'):
            with self.subTest(output=output):
                self.assertNotEqual(self.dispatch(stdout=output)[0].returncode, 0)

    def test_nonzero_exit_is_preserved_even_if_payload_claims_completed(self):
        self.assertEqual(self.dispatch(code=7)[0].returncode, 7)
        self.assertEqual(self.dispatch(code=2, stdout="")[0].returncode, 2)


@unittest.skipUnless(SPECIFY, "Installed Spec Kit CLI required; no automatic installation")
class NativeCliTests(StrictFixture):
    def setUp(self):
        super().setUp()
        self.team = self.root / "tools/speckit-team"
        self.team.mkdir(parents=True)
        source = Path(__file__).parent
        for name in ("run.py", "gates.py", "contracts.py", "audit.py", "direct.py", "project_assets.py",
                     "qa_results.py", "qa-results-protocol.md", "workflow.yml"):
            shutil.copy2(source / name, self.team / name)
        for name in ("roles", "templates", "compatibility"):
            shutil.copytree(source / name, self.team / name)
        self.workflow = self.team / "workflow.yml"
        self.pointer = self.root / ".specify/feature.json"
        self.pointer_before = self.pointer.read_bytes()
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith(("SPECIFY_", "SPECKIT_"))}
        self.env["SPECIFY_INIT_DIR"] = str(self.root)
        self.process([
            SPECIFY, "init", "--here", "--integration", "codex", "--integration-options=--skills",
            "--script", "sh", "--ignore-agent-tools", "--force", "--non-interactive",
        ], expected=0)
        self.assertEqual(self.pointer.read_bytes(), self.pointer_before)
        stub_dir = self.root / "替身 bin"
        stub_dir.mkdir()
        script = stub_dir / "codex.py"
        script.write_text(STUB, encoding="utf-8")
        self.stub = stub_dir / "codex"
        self.stub.write_text(f'#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(script))} "$@"\n')
        self.stub.chmod(0o700)
        self.env.update({
            "PATH": str(stub_dir) + os.pathsep + self.env.get("PATH", ""),
            "SPECKIT_INTEGRATION_CODEX_EXECUTABLE": str(self.stub),
            "SPECKIT_TEAM_STUB_ROOT": str(self.root),
            "SPECIFY_FEATURE_NO_PERSIST": "1",
        })
        self.configure_stub()

    def process(self, command, expected=None, env=None):
        result = subprocess.run(command, cwd=self.root, env=env or self.env, input="", text=True,
                                capture_output=True, timeout=30)
        if expected is not None:
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def configure_stub(self, exit_code=0, writes=None, review=False):
        config = {"exit_code": exit_code, "writes": writes or {}}
        if review:
            config["review_record"] = self.review_result(runner.review_context(self.feature, "backend"), "backend")
        (self.root / "stub-config.json").write_text(json.dumps(config))
        (self.root / ".cache").mkdir(exist_ok=True)
        (self.root / ".cache/stub-calls.jsonl").unlink(missing_ok=True)

    def calls(self):
        path = self.root / ".cache/stub-calls.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def native(self, stage, role, mode="strict", coordination="coordination.md"):
        inputs = {
            "stage": stage, "role": role, "gate_mode": mode,
            "feature_dir": str(self.feature), "execution_dir": str(runner.execution_dir(self.feature, role)),
            "coordination_file": str(self.feature / coordination), "task_ids": "T001",
            "template_content": runner.compose_template(stage, role, mode, self.feature),
            "template_identity": json.dumps(runner.template_identity(stage, role, mode, self.feature)),
            "project_context": "",
            "review_context": "SIMULATION ONLY review context",
        }
        command = [SPECIFY, "workflow", "run", str(self.workflow), "--json"]
        for name, value in inputs.items():
            command.extend(["-i", name + "=" + value])
        env = dict(self.env, SPECIFY_FEATURE_DIRECTORY=inputs["execution_dir"])
        result = self.process(command, env=env)
        payload = json.loads(result.stdout)
        state_path = self.root / ".specify/workflows/runs" / payload["run_id"] / "state.json"
        return result, payload, json.loads(state_path.read_text()), inputs

    def entry(self, stage, role="backend", expected=0):
        return self.process([sys.executable, "-B", str(self.team / "run.py"), stage, str(self.feature),
                             "--role", role, "--execute"], expected=expected)

    def route_prompts(self, stage, role, mode="strict"):
        self.configure_stub()
        result, _, _, inputs = self.native(stage, role, mode)
        self.assertEqual(result.returncode, 0, result.stderr)
        command = []
        for key, value in inputs.items():
            command.extend(["-i", key + "=" + value])
        return self.calls()[0]["argv"][1], runner.direct_tools.render_request(command, self.root)

    def test_model_rules_reach_codex_and_qoder_with_project_templates(self):
        self.write_root(".specify/templates/custom.md", "# Project-specific layout")
        slots = ("backend.tasks", "backend.analyze", "team.analyze", "backend.review", "team.review")
        self.write_root(runner.project_assets.CONFIG, json.dumps({
            "schema_version": "1.0", "templates": {slot: [".specify/templates/custom.md"] for slot in slots},
        }))
        initial = {stage: runner.template_identity(stage, "backend", "strict", self.feature)
                   for stage in ("plan", "tasks", "review")}

        protocol = "## 角色数据模型中的字段约束"
        for prompt in self.route_prompts("tasks", "backend"):
            self.assertIn("Project-specific layout", prompt)
            self.assertNotIn(protocol, prompt)
        self.write("backend/data-model.md", "# 历史物理快照\nArchivedRequest.remark VARCHAR(200)；本次没有读写。")
        for prompt in self.route_prompts("analyze", "backend"):
            self.assertIn("仅作物理结构快照或历史证据", prompt)
            self.assertIn("没有模型或适用字段时，本项不适用", prompt)
        self.write("backend/data-model.md",
                   "# 本次消费\nRequest.remark VARCHAR(80)；处理既有空值。\n"
                   "# 仅物理快照\nArchivedRequest.remark VARCHAR(200)；本次没有读写。")
        for stage, role in (("tasks", "backend"), ("analyze", "backend"), ("analyze", "team"),
                            ("review", "backend"), ("review", "team")):
            with self.subTest(stage=stage, role=role):
                for prompt in self.route_prompts(stage, role):
                    for phrase in ("Project-specific layout", protocol, "Entity.field", "错实体或仅测试引用",
                                   "仅作物理结构快照或历史证据", "单角色只判断本方责任", "双方位置和取值"):
                        self.assertIn(phrase, prompt)
        for role in ("team", "backend"):
            for prompt in self.route_prompts("review", role, "legacy"):
                self.assertIn("templates/common/field-constraints.md", prompt)
        for prompt in self.route_prompts("analyze", "frontend"):
            self.assertNotIn(protocol, prompt)
        self.assertEqual(initial["plan"], runner.template_identity("plan", "backend", "strict", self.feature))
        for stage in ("tasks", "review"):
            self.assertNotEqual(initial[stage], runner.template_identity(stage, "backend", "strict", self.feature))
        (self.feature / "backend/data-model.md").unlink()
        for stage in ("tasks", "review"):
            self.assertEqual(initial[stage], runner.template_identity(stage, "backend", "strict", self.feature))

    def test_legacy_reviews_dispatch_only_the_selected_project_layout(self):
        layouts = {"team": "Custom cross-role review outline.", "backend": "Custom backend review outline."}
        for has_layout in (False, True):
            if has_layout:
                slots = {}
                for role, text in layouts.items():
                    path = f".specify/templates/{role}-review.md"
                    self.write_root(path, text)
                    slots[f"{role}.review"] = [path]
                self.write_root(runner.project_assets.CONFIG, json.dumps({"schema_version": "1.0", "templates": slots}))
            for has_model in (False, True):
                model = self.feature / "backend/data-model.md"
                if has_model:
                    self.write("backend/data-model.md", "Request.remark VARCHAR(80)")
                else:
                    model.unlink(missing_ok=True)
                for role in layouts:
                    with self.subTest(role=role, has_layout=has_layout, has_model=has_model):
                        for prompt in self.route_prompts("review", role, "legacy"):
                            for owner, layout in layouts.items():
                                self.assertEqual(prompt.count(layout), int(has_layout and owner == role))
                            self.assertEqual(prompt.count("templates/common/field-constraints.md"), 1)
                            self.assertNotIn("## 角色数据模型中的字段约束", prompt)

    def test_role_convergence_dispatches_project_layout_with_append_only_scope(self):
        layout = "Custom backend convergence outline."
        self.write_root(".specify/templates/backend-converge.md", layout)
        for has_layout in (False, True):
            if has_layout:
                self.write_root(runner.project_assets.CONFIG, json.dumps({
                    "schema_version": "1.0",
                    "templates": {"backend.converge": [".specify/templates/backend-converge.md"]},
                }))
            for role, mode in (("backend", "strict"), ("backend", "legacy"), ("frontend", "strict")):
                with self.subTest(has_layout=has_layout, role=role, mode=mode):
                    for prompt in self.route_prompts("converge", role, mode):
                        self.assertEqual(prompt.count(layout), int(has_layout and role == "backend"))
                        self.assertIn("只允许在本角色 tasks.md 追加缺口任务", prompt)
                        self.assertIn("不能改共享或另一角色文件", prompt)

    def test_all_routes_use_real_cli_and_exactly_one_codex_dispatch(self):
        cases = [
            ("contracts", "team", "shared-contracts"), ("plan", "frontend", "role-plan"),
            ("plan", "backend", "role-plan"), ("plan", "qa", "role-plan"),
            ("tasks", "backend", "role-tasks"), ("implement", "backend", "role-implementation"),
            ("implement", "frontend", "role-implementation"),
            ("review", "backend", None), ("review", "team", None),
            ("analyze", "team", "team-consistency-analysis"),
            ("analyze", "backend", "team-consistency-analysis"),
            ("converge", "backend", "role-convergence"), ("handoff", "backend", "development-handoff"),
            ("report", "qa", "qa-report"),
        ]
        for mode in ("strict", "legacy"):
            for stage, role, leaf in cases:
                with self.subTest(mode=mode, stage=stage, role=role):
                    self.configure_stub()
                    result, payload, state, inputs = self.native(stage, role, mode)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("local Codex process substitute", result.stderr)
                    self.assertEqual(payload["status"], "completed")
                    self.assertEqual(state["status"], "completed")
                    selected = leaf or ("strict-consistency-review" if mode == "strict"
                                        else "cross-role-review" if role == "team" else "role-analysis")
                    self.assertIn(selected, state["step_results"])
                    self.assertEqual(len(self.calls()), 1)
                    call = self.calls()[0]
                    self.assertEqual(call["argv"][0], "exec")
                    prompt = call["argv"][1]
                    self.assertIn(inputs["coordination_file"], prompt)
                    self.assertIn(inputs["execution_dir"], prompt)
                    if inputs["template_content"]:
                        self.assertIn(inputs["template_content"], prompt)
                    if stage == "implement" and role in ("frontend", "backend"):
                        self.assertIn("## 研发交付与影响范围", inputs["template_content"])
                        self.assertIn(str(self.team / "templates/common/delivery.md"), prompt)
                        self.assertIn(str(self.feature / role / "delivery.md"), prompt)
                    self.assertNotIn("{{", prompt)
                    for name in ("implement", "converge"):
                        if stage == name:
                            self.assertTrue(prompt.startswith("$speckit-" + name), prompt[:80])
                    self.assertEqual(call["cwd"], str(self.root))
                    self.assertEqual(call["environment"]["SPECIFY_FEATURE_DIRECTORY"], inputs["execution_dir"])
                    self.assertEqual(call["environment"]["SPECIFY_INIT_DIR"], str(self.root))
                    self.assertEqual(call["environment"]["SPECIFY_FEATURE_NO_PERSIST"], "1")
                    self.assertEqual(self.pointer.read_bytes(), self.pointer_before)

    def test_legacy_coordination_filename_reaches_native_command(self):
        result, payload, _, inputs = self.native("review", "backend", "legacy", "plan.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(payload["status"], "completed")
        self.assertTrue(self.calls()[0]["argv"][1].startswith("$speckit-analyze"))
        self.assertIn(inputs["coordination_file"], self.calls()[0]["argv"][1])

    def test_prompt_and_command_failures_remain_failed(self):
        for stage in ("plan", "implement"):
            with self.subTest(stage=stage):
                self.configure_stub(exit_code=17)
                result, payload, state, _ = self.native(stage, "backend")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(payload["status"], "failed")
                self.assertEqual(state["status"], "failed")
                self.assertEqual(len(self.calls()), 1)

    def test_raised_step_error_returns_failed_json_and_preserves_baseline(self):
        definition = yaml.safe_load(self.workflow.read_text())
        definition["steps"][0]["cases"]["plan"] = [{
            "id": "isolated-raised-error", "type": "shell",
            # A NUL raises ValueError before a shell process can start.
            "run": "invalid\0command",
        }]
        self.workflow.write_text(yaml.safe_dump(definition, allow_unicode=True, sort_keys=False))
        baseline = self.feature / "backend" / runner.BASELINE
        before = baseline.read_bytes()
        result, payload, state, _ = self.native("plan", "backend")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(payload["status"], "failed")
        self.assertEqual(state["status"], "failed")
        self.assertIn("null byte", payload["error"])
        self.assertEqual(payload["current_step_id"], "isolated-raised-error")
        output = self.entry("plan", expected=1)
        self.assertIn("failed", output.stdout)
        self.assertIn("null byte", output.stdout)
        self.assertEqual(baseline.read_bytes(), before)
        self.assertEqual(self.pointer.read_bytes(), self.pointer_before)
        self.assertEqual(self.calls(), [])

    def test_public_entry_records_completed_plan_and_preserves_pointer(self):
        content = "# SIMULATION ONLY native CLI plan\n"
        self.configure_stub(writes={"specs/001-strict/backend/plan.md": content})
        self.entry("plan")
        baseline = runner.read_json(self.feature / "backend" / runner.BASELINE)
        self.assertEqual(baseline["plan"], runner.gates.input_digest(self.feature / "backend/plan.md"))
        self.assertNotIn("tasks_plan", baseline)
        self.assertEqual(self.pointer.read_bytes(), self.pointer_before)
        self.assertEqual(len(self.calls()), 1)

    def test_public_converge_entry_allows_its_native_metadata_and_task_append_only(self):
        path = self.feature / "backend/tasks.md"
        original = path.read_text()
        self.entry("converge")
        self.assertEqual(path.read_text(), original)
        native_id = self.calls()[0]["environment"]["SPECKIT_WORKFLOW_RUN_ID"]
        state = runner.read_json(self.root / ".specify/workflows/runs" / native_id / "state.json")
        self.assertEqual(state["status"], "completed")
        content = original + "\n## Phase 2: Convergence\n\n- [ ] T007 负责人=backend；实际缺口\n"
        self.configure_stub(writes={path.relative_to(self.root).as_posix(): content})
        self.entry("converge")
        self.assertEqual(path.read_text(), content)
        self.configure_stub(writes={"fictional-backend/extra.md": "unexpected"})
        output = self.entry("converge", expected=2)
        self.assertIn("收敛执行期间检测到范围外变化", output.stderr)
        self.assertIn("fictional-backend/extra.md (added)", output.stderr)

    def test_public_entry_keeps_partial_file_without_recording_failed_plan(self):
        baseline = self.feature / "backend" / runner.BASELINE
        before = baseline.read_bytes()
        content = "# SIMULATION ONLY partial output\n"
        self.configure_stub(exit_code=17, writes={"specs/001-strict/backend/plan.md": content})
        output = self.entry("plan", expected=1)
        self.assertIn("17", output.stdout)
        self.assertEqual(baseline.read_bytes(), before)
        self.assertEqual((self.feature / "backend/plan.md").read_text(), content)
        self.assertEqual(self.pointer.read_bytes(), self.pointer_before)

    def test_public_review_entry_accepts_real_native_run_and_exact_report_outputs(self):
        self.configure_stub(review=True)
        output = self.entry("review")
        self.assertIn("一致性评审通过，已记录当前版本回执", output.stdout)
        receipt = runner.current_review(self.feature, "backend")
        self.assertTrue(receipt["passed"])
        self.assertEqual(self.pointer.read_bytes(), self.pointer_before)
        self.assertEqual(len(self.calls()), 1)
        native_id = self.calls()[0]["environment"]["SPECKIT_WORKFLOW_RUN_ID"]
        self.assertIsInstance(native_id, str)
        self.assertRegex(native_id, r"^[0-9a-f]{32}$")
        native = self.root / ".specify/workflows/runs" / native_id
        state = json.loads((native / "state.json").read_text())
        self.assertEqual(state["status"], "completed")
        self.assertEqual(state["run_id"], native_id)
        context = json.loads(json.loads((native / "inputs.json").read_text())["inputs"]["review_context"])
        self.assertEqual(receipt["context"]["run_id"], context["run_id"])
        report = runner.read_json(self.review_paths("backend")["result"])
        self.assertEqual(report["run_id"], context["run_id"])

    def test_public_review_entry_rejects_real_native_run_outside_report_write(self):
        self.configure_stub(review=True)
        self.entry("review")
        paths = self.review_paths("backend")
        previous = paths["receipt"].read_bytes()
        previous_run = json.loads(previous)["context"]["run_id"]
        unauthorized = "fictional-backend/src/extra.py"
        self.configure_stub(review=True, writes={unauthorized: "# SIMULATION ONLY unauthorized review output\\n"})
        output = self.entry("review", expected=2)
        self.assertIn("范围外变化", output.stderr)
        self.assertIn(unauthorized, output.stderr)
        self.assertTrue((self.root / unauthorized).is_file())
        self.assertEqual(paths["receipt"].read_bytes(), previous)
        attempt = runner.read_json(paths["attempt"])
        self.assertEqual(attempt["status"], "pending")
        self.assertNotEqual(attempt["run_id"], previous_run)
        with self.assertRaises(ValueError):
            runner.current_review(self.feature, "backend")
        self.assertEqual(self.pointer.read_bytes(), self.pointer_before)
        self.assertEqual(len(self.calls()), 1)
        native_id = self.calls()[0]["environment"]["SPECKIT_WORKFLOW_RUN_ID"]
        state = runner.read_json(self.root / ".specify/workflows/runs" / native_id / "state.json")
        self.assertEqual(state["status"], "completed")
        self.assertIn("completed", output.stdout)

    def test_public_entry_does_not_record_paused_zero_exit_as_completed(self):
        definition = yaml.safe_load(self.workflow.read_text())
        definition["steps"][0]["cases"]["plan"] = [{
            "id": "isolated-pause", "type": "gate", "message": "SIMULATION ONLY",
            "options": ["approve", "reject"], "on_reject": "abort",
        }]
        self.workflow.write_text(yaml.safe_dump(definition, allow_unicode=True, sort_keys=False))
        baseline = self.feature / "backend" / runner.BASELINE
        before = baseline.read_bytes()
        output = self.entry("plan", expected=1)
        self.assertIn("paused", output.stdout)
        self.assertEqual(baseline.read_bytes(), before)
        self.assertEqual(self.calls(), [])
        states = list((self.root / ".specify/workflows/runs").glob("*/state.json"))
        self.assertEqual(len(states), 1)
        self.assertEqual(json.loads(states[0].read_text())["status"], "paused")


if __name__ == "__main__":
    unittest.main()
