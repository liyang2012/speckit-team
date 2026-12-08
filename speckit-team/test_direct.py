"""Exercise current-session execution with no Codex/specify process or real data."""

import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_gates import StrictFixture, runner


class SessionFixture(StrictFixture):
    session_flags = ("--executor", "qoder")

    def setUp(self):
        super().setUp()
        self.sessions = tempfile.TemporaryDirectory(prefix="team-session-test-")
        self.addCleanup(self.sessions.cleanup)
        directory = Path(self.sessions.name)
        self.storage_patch = patch.object(runner.direct_tools, "storage", side_effect=lambda feature: (
            directory, hashlib.sha256(str(feature).encode()).hexdigest()))
        self.storage_patch.start()
        self.addCleanup(self.storage_patch.stop)

    def invoke_direct(self, stage="plan", role="backend", extra=(), execute=True):
        argv = ["run.py", stage, str(self.feature), "--project-root", str(self.root),
                "--role", role, *self.session_flags, *extra]
        if execute:
            argv.append("--execute")
        output = io.StringIO()
        with patch("sys.argv", argv), patch.object(runner.shutil, "which", return_value=None), \
                patch.object(runner, "dispatch_workflow") as dispatch, \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            try:
                result = runner.main()
            except SystemExit as error:
                result = error.code
        dispatch.assert_not_called()
        return result, output.getvalue()

    def pending(self):
        directory, key = runner.direct_tools.storage(self.feature)
        pending = runner.read_json(directory / f"{key}.pending.json")
        run_id = pending["run_id"]
        return runner.read_json(directory / f"{key}-{run_id}.json")

    def finish(self, record, **kwargs):
        return self.invoke_direct(record["stage"], record["role"],
                                  extra=(*(("--tasks", *record["tasks"]) if record["tasks"] else ()),
                                         "--finish", record["run_id"], *kwargs.get("extra", ())))


class SessionProtocolCases:
    def test_preview_has_no_writes_or_cli_dependency(self):
        before = runner.audit.workspace_manifest(self.root)
        code, output = self.invoke_direct(execute=False)
        self.assertEqual(code, 0, output)
        executor = "codex" if "--in-session" in self.session_flags else "qoder"
        self.assertIn(f"执行器={executor}", output.lower())
        self.assertNotIn("specify workflow run", output)
        self.assertEqual(before, runner.audit.workspace_manifest(self.root))
        self.assertEqual(list(Path(self.sessions.name).iterdir()), [])

    def test_plan_current_session_finishes_through_real_baseline_checks(self):
        code, output = self.invoke_direct()
        self.assertEqual(code, 0, output)
        record = self.pending()
        directory, key = runner.direct_tools.storage(self.feature)
        request = (directory / f"{key}-{record['run_id']}.md").read_text()
        self.assertIn(runner.compose_template("plan", "backend", "strict", self.feature), request)
        self.assertIn("SPECIFY_FEATURE_NO_PERSIST=1", request)
        self.assertNotIn("{{ inputs.", request)
        self.write("backend/plan.md", "# Current session plan\nSIMULATION ONLY")
        code, output = self.finish(record)
        self.assertEqual(code, 0, output)
        baseline = runner.read_json(self.feature / "backend/.team-baseline.json")
        self.assertEqual(baseline["plan"], runner.gates.input_digest(self.feature / "backend/plan.md"))
        self.assertNotIn("tasks_plan", baseline)
        code, _ = self.finish(record)
        self.assertNotEqual(code, 0)  # completion is single-use

    def test_pending_execution_blocks_other_stages_and_scope_mismatch(self):
        self.assertEqual(self.invoke_direct()[0], 0)
        record = self.pending()
        self.assertNotEqual(self.invoke_direct()[0], 0)
        self.assertNotEqual(self.invoke_direct(role="frontend", extra=("--finish", record["run_id"]))[0], 0)
        self.assertEqual(self.pending()["run_id"], record["run_id"])
        code, output = self.invoke_direct(extra=("--cancel", record["run_id"]))
        self.assertEqual(code, 0, output)
        self.assertEqual(self.invoke_direct()[0], 0)
        self.invoke_direct(extra=("--cancel", self.pending()["run_id"]))

    def test_shared_change_rejected_without_baseline_overwrite(self):
        before = (self.feature / "backend/.team-baseline.json").read_bytes()
        self.assertEqual(self.invoke_direct()[0], 0)
        record = self.pending()
        self.write("spec.md", "changed shared input")
        self.assertNotEqual(self.finish(record)[0], 0)
        self.assertEqual(before, (self.feature / "backend/.team-baseline.json").read_bytes())

    def test_blank_plan_fails_finish_and_older_blank_baseline_cannot_start_tasks(self):
        baseline = self.feature / "backend" / runner.BASELINE
        original = baseline.read_bytes()
        self.assertEqual(self.invoke_direct("plan")[0], 0)
        record = self.pending()
        self.write("backend/plan.md", "\ufeff\u3000\t\n")
        code, output = self.finish(record)
        self.assertNotEqual(code, 0)
        self.assertIn("backend 方案为空", output)
        self.assertEqual(baseline.read_bytes(), original)

        previous = runner.read_json(baseline)
        previous["plan"] = runner.gates.input_digest(self.feature / "backend/plan.md")
        self.write_json("backend/" + runner.BASELINE, previous)
        code, output = self.invoke_direct("tasks", execute=False)
        self.assertNotEqual(code, 0)
        self.assertIn("backend 方案为空", output)

        self.assertEqual(self.invoke_direct("plan")[0], 0)
        record = self.pending()
        self.write("backend/plan.md", "# 后端方案\n依据共享契约校验审批结果。\n")
        self.assertEqual(self.finish(record)[0], 0)
        self.assertEqual(self.invoke_direct("tasks", execute=False)[0], 0)

    def test_strict_review_generates_current_receipt(self):
        code, output = self.invoke_direct("review")
        self.assertEqual(code, 0, output)
        record = self.pending()
        context = record["state"]["context"]
        paths = self.review_paths("backend")
        paths["markdown"].write_text("# SIMULATION ONLY current session review")
        paths["result"].write_text(json.dumps(self.review_result(context, "backend")))
        code, output = self.finish(record)
        self.assertEqual(code, 0, output)
        self.assertTrue(runner.current_review(self.feature, "backend")["passed"])

    def test_review_rejects_outside_write(self):
        self.assertEqual(self.invoke_direct("review")[0], 0)
        record = self.pending()
        self.write_root("unexpected.py", "outside review scope")
        code, output = self.finish(record)
        self.assertNotEqual(code, 0)
        self.assertIn("范围外变化", output)
        self.assertFalse(self.review_paths("backend")["receipt"].exists())

    def test_finish_rejects_modified_session_state(self):
        self.assertEqual(self.invoke_direct()[0], 0)
        record = self.pending()
        directory, key = runner.direct_tools.storage(self.feature)
        path = directory / f"{key}-{record['run_id']}.json"
        original = path.read_bytes()
        record["state"]["protected_before"] = {}
        path.write_text(json.dumps(record))
        self.assertNotEqual(self.finish(record)[0], 0)
        path.write_bytes(original)
        self.assertEqual(self.invoke_direct(extra=("--cancel", record["run_id"]))[0], 0)

    def test_nested_workflow_rendering_uses_shared_skill_without_qoder_directory(self):
        native = self.root / ".agents/skills/speckit-converge/SKILL.md"
        native.parent.mkdir(parents=True)
        native.write_text("# SIMULATION ONLY native skill")
        self.assertFalse((self.root / ".qoder").exists())
        self.assertEqual(self.invoke_direct("converge")[0], 0)
        record = self.pending()
        text = (Path(self.sessions.name) / next(
            p.name for p in Path(self.sessions.name).glob("*.md"))).read_text()
        self.assertIn(str(native), text)
        self.assertNotIn(".qoder/skills", text)
        self.write("backend/tasks.md", (self.feature / "backend/tasks.md").read_text() +
                   "\n- [ ] T007 负责人=backend；SIMULATION ONLY appended gap\n")
        code, output = self.finish(record)
        self.assertEqual(code, 0, output)


    def install_native(self, name):
        path = self.root / f".agents/skills/speckit-{name}/SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# SIMULATION ONLY shared Spec Kit skill")

    def test_converge_finish_rejects_source_and_shared_delivery_writes(self):
        self.install_native("converge")
        self.write_root("fictional-backend/src/Item.java", "class Item {}")
        code, output = self.invoke_direct("converge")
        self.assertEqual(code, 0, output)
        record = self.pending()
        self.write_root("fictional-backend/src/Item.java", "class Item { int state; }")
        self.write("delivery.md", "SIMULATION ONLY shared output")
        code, output = self.finish(record)
        self.assertNotEqual(code, 0)
        self.assertIn("收敛执行期间检测到范围外变化", output)
        self.assertIn("fictional-backend/src/Item.java (modified)", output)
        self.assertIn("specs/001-strict/delivery.md (added)", output)
        directory, key = runner.direct_tools.storage(self.feature)
        result = runner.read_json(directory / f"{key}-{record['run_id']}.result.json")
        self.assertEqual(result["status"], "failed")

    def test_converge_cannot_change_task_file_permissions(self):
        self.install_native("converge")
        path = self.feature / "backend/tasks.md"
        path.chmod(0o644)
        code, output = self.invoke_direct("converge")
        self.assertEqual(code, 0, output)
        record = self.pending()
        path.chmod(0o755)
        code, output = self.finish(record)
        self.assertNotEqual(code, 0)
        self.assertIn("不能修改任务文件权限", output)

    def test_tasks_cannot_erase_existing_completed_history(self):
        self.mark("backend", "T001")
        self.assertEqual(self.invoke_direct("tasks")[0], 0)
        record = self.pending()
        before = (self.feature / "backend/tasks.md").read_text()
        self.write("backend/tasks.md", before.replace("- [x] T001", "- [ ] T001"))
        code, output = self.finish(record)
        self.assertNotEqual(code, 0)
        self.assertIn("完成记录被覆盖", output)

    def test_implementation_selected_task_only(self):
        self.install_native("implement")
        self.approve()
        code, output = self.invoke_direct("implement", extra=("--tasks", "T001"))
        self.assertEqual(code, 0, output)
        record = self.pending()
        self.mark("backend", "T001")
        code, output = self.finish(record)
        self.assertEqual(code, 0, output)
        self.assertIn("所选任务已全部标记完成", output)
        self.assertFalse(runner.implementation_tasks(self.feature, "backend")["states"][1][1])

    def test_implementation_rejects_unselected_checkbox(self):
        self.install_native("implement")
        self.approve()
        self.assertEqual(self.invoke_direct("implement", extra=("--tasks", "T001"))[0], 0)
        record = self.pending()
        self.mark("backend", "T002")
        code, output = self.finish(record)
        self.assertNotEqual(code, 0)
        self.assertIn("未选任务", output)

    def test_handoff_and_report_reuse_summary_checks_and_archive_history(self):
        self.approve()
        self.mark("backend", "T001", "T002", "T003")
        self.write_json("backend/verification/handoff.json", self.handoff_record())
        self.write("backend/verification/handoff.md", "# SIMULATION ONLY original human summary")
        code, output = self.invoke_direct("handoff")
        self.assertEqual(code, 0, output)
        record = self.pending()
        self.write("backend/verification/handoff.md", "# SIMULATION ONLY current handoff")
        code, output = self.finish(record)
        self.assertEqual(code, 0, output)
        runner.current_handoff(self.feature, "backend")
        self.assertTrue(runner.read_json(self.feature / "backend/verification/handoff-receipt.json")["handoff_completed"])
        self.assertTrue(list((self.feature / "backend/verification/history/summary-attempts").rglob("handoff.md")))
        self.write_json("qa/verification/test-results.json", self.report_record())
        code, output = self.invoke_direct("report", "qa")
        self.assertEqual(code, 0, output)
        record = self.pending()
        self.write("qa/verification/test-report.md", "# SIMULATION ONLY current mock report")
        code, output = self.finish(record)
        self.assertEqual(code, 0, output)
        self.assertTrue(runner.read_json(self.feature / "qa/verification/test-report.json")["report_delivered"])


class DirectTests(SessionProtocolCases, SessionFixture):
    def test_missing_shared_file_uses_current_qoder_directory(self):
        self.install_native("implement")
        self.write_root(".specify/init-options.json", '{"ai":"codex"}')
        self.write_root(".qoder/skills/speckit-converge/SKILL.md", "# SIMULATION ONLY Qoder fallback")
        code, output = self.invoke_direct("converge")
        self.assertEqual(code, 0, output)
        record = self.pending()
        directory, key = runner.direct_tools.storage(self.feature)
        request = (directory / f"{key}-{record['run_id']}.md").read_text()
        self.assertIn(str(self.root / ".qoder/skills/speckit-converge/SKILL.md"), request)
        self.assertNotIn(str(self.root / ".agents/skills/speckit-converge/SKILL.md"), request)

    def test_rendering_does_not_evaluate_nested_template_tokens_in_data(self):
        command = ["specify", "workflow", "run", "unused"]
        for name, value in {"stage": "plan", "feature_dir": str(self.feature), "role": "backend",
                            "execution_dir": str(self.feature / "backend"), "gate_mode": "strict",
                            "coordination_file": str(self.feature / "coordination.md"),
                            "project_context": "literal {{ inputs.role }}", "template_identity": "{}",
                            "template_content": "literal {{ inputs.feature_dir }}"}.items():
            command += ["-i", name + "=" + value]
        request = runner.direct_tools.render_request(command, self.root)
        self.assertIn("literal {{ inputs.role }}", request)
        self.assertIn("literal {{ inputs.feature_dir }}", request)


    def test_symlinked_shared_skill_is_rejected(self):
        self.write_root("native.md", "# SIMULATION ONLY symlink target")
        self.write_root(".qoder/skills/speckit-converge/SKILL.md", "# SIMULATION ONLY valid fallback")
        native = self.root / ".agents/skills/speckit-converge/SKILL.md"
        native.parent.mkdir(parents=True)
        native.symlink_to(self.root / "native.md")
        code, output = self.invoke_direct("converge")
        self.assertNotEqual(code, 0)
        self.assertIn("Spec Kit Skill 路径不安全", output)

    def test_legacy_review_resolves_shared_analyze_skill(self):
        self.install_native("analyze")
        values = {
            "stage": "review", "gate_mode": "legacy", "role": "backend",
            "project_context": "SIMULATION ONLY governance",
            "feature_dir": str(self.feature), "execution_dir": str(self.feature / "backend"),
            "coordination_file": "coordination.md",
        }
        command = [argument for key, value in values.items() for argument in ("-i", f"{key}={value}")]
        for executor in ("codex", "qoder"):
            with self.subTest(executor=executor):
                request = runner.direct_tools.render_request(command, self.root, executor=executor)
                self.assertIn(str(self.root / ".agents/skills/speckit-analyze/SKILL.md"), request)
                self.assertNotIn(".qoder/skills", request)

    def test_shared_skill_wins_when_current_agent_also_has_a_copy(self):
        self.install_native("implement")
        self.write_root(".qoder/skills/speckit-implement/SKILL.md", "# SIMULATION ONLY agent copy")
        selected = runner.direct_tools.resolve_native_skill(self.root, "speckit.implement", "qoder")
        self.assertEqual(selected, self.root / ".agents/skills/speckit-implement/SKILL.md")

    def test_missing_skill_reports_both_current_agent_candidates(self):
        with self.assertRaises(ValueError) as error:
            runner.direct_tools.resolve_native_skill(self.root, "speckit.converge", "qoder")
        message = str(error.exception)
        self.assertIn("Spec Kit Skill 缺失", message)
        self.assertIn(".agents/skills/speckit-converge/SKILL.md", message)
        self.assertIn(".qoder/skills/speckit-converge/SKILL.md", message)

    def test_codex_does_not_fall_back_to_qoder_directory(self):
        self.write_root(".qoder/skills/speckit-converge/SKILL.md", "# SIMULATION ONLY other agent")
        with self.assertRaises(ValueError) as error:
            runner.direct_tools.resolve_native_skill(self.root, "speckit.converge", "codex")
        self.assertNotIn(".qoder/skills", str(error.exception))

    def test_symlinked_agent_fallback_is_rejected(self):
        self.write_root("native.md", "# SIMULATION ONLY symlink target")
        fallback = self.root / ".qoder/skills/speckit-converge/SKILL.md"
        fallback.parent.mkdir(parents=True)
        fallback.symlink_to(self.root / "native.md")
        with self.assertRaisesRegex(ValueError, "路径不安全"):
            runner.direct_tools.resolve_native_skill(self.root, "speckit.converge", "qoder")

    def test_shared_directory_is_an_error_instead_of_a_missing_file(self):
        (self.root / ".agents/skills/speckit-converge/SKILL.md").mkdir(parents=True)
        self.write_root(".qoder/skills/speckit-converge/SKILL.md", "# SIMULATION ONLY valid fallback")
        with self.assertRaisesRegex(ValueError, "不是普通文件"):
            runner.direct_tools.resolve_native_skill(self.root, "speckit.converge", "qoder")

    def test_shared_stat_error_does_not_fall_back(self):
        self.install_native("converge")
        self.write_root(".qoder/skills/speckit-converge/SKILL.md", "# SIMULATION ONLY valid fallback")
        shared = self.root / ".agents/skills/speckit-converge/SKILL.md"
        original_stat = Path.stat

        def denied_stat(path, *args, **kwargs):
            if path == shared and kwargs.get("follow_symlinks", True):
                raise PermissionError("SIMULATION ONLY denied")
            return original_stat(path, *args, **kwargs)

        with patch.object(Path, "stat", denied_stat), self.assertRaises(PermissionError):
            runner.direct_tools.resolve_native_skill(self.root, "speckit.converge", "qoder")


class CodexSessionTests(SessionProtocolCases, SessionFixture):
    session_flags = ("--in-session",)

    def test_qoder_cannot_finish_or_cancel_a_codex_run(self):
        before = (self.feature / "backend" / runner.BASELINE).read_bytes()
        code, output = self.invoke_direct()
        self.assertEqual(code, 0, output)
        record = self.pending()
        with patch.object(self, "session_flags", ("--executor", "qoder")):
            for action in ("--finish", "--cancel"):
                with self.subTest(action=action):
                    code, _ = self.invoke_direct(extra=(action, record["run_id"]))
                    self.assertNotEqual(code, 0)
                    self.assertEqual(self.pending()["run_id"], record["run_id"])
        code, output = self.invoke_direct(extra=("--cancel", record["run_id"]))
        self.assertEqual(code, 0, output)
        self.assertEqual(before, (self.feature / "backend" / runner.BASELINE).read_bytes())
        directory, key = runner.direct_tools.storage(self.feature)
        result = runner.read_json(directory / f"{key}-{record['run_id']}.result.json")
        self.assertEqual(result["status"], "cancelled")

    def test_contracts_and_local_registration_with_no_cli(self):
        (self.feature / runner.RECEIPT).unlink()
        code, output = self.invoke_direct("configure-gates", "team", extra=("--contracts", "required"))
        self.assertEqual(code, 0, output)
        self.assertEqual(runner.gate_config(self.feature)["contracts"]["status"], "required")
        code, output = self.invoke_direct("contracts", "team")
        self.assertEqual(code, 0, output)
        record = self.pending()
        self.write("contracts/README.md", "# SIMULATION ONLY current contract")
        code, output = self.finish(record)
        self.assertEqual(code, 0, output)
        self.assertFalse((self.feature / runner.RECEIPT).exists())
        code, output = self.invoke_direct("accept-contracts", "team", extra=(
            "--reviewer", "frontend=Fixture frontend", "--reviewer", "backend=Fixture backend"))
        self.assertEqual(code, 0, output)
        receipt = runner.read_json(self.feature / runner.RECEIPT)
        self.assertEqual(receipt["files"], runner.shared_fingerprint(self.feature))
        self.assertEqual(receipt["reviewers"], {"frontend": "Fixture frontend", "backend": "Fixture backend"})
        self.assertFalse(list(Path(self.sessions.name).glob("*.pending.json")))

    def test_converge_rejects_qoder_only_skill_before_preparing(self):
        self.write_root(".qoder/skills/speckit-converge/SKILL.md", "# Qoder only")
        before = runner.audit.workspace_manifest(self.root)
        code, output = self.invoke_direct("converge")
        self.assertNotEqual(code, 0)
        self.assertIn("Spec Kit Skill 缺失", output)
        self.assertNotIn(".qoder/skills", output)
        self.assertEqual(before, runner.audit.workspace_manifest(self.root))
        self.assertFalse(list(Path(self.sessions.name).glob("*.pending.json")))


class ContractApplicabilityTests(SessionFixture):
    def configure(self, *extra):
        return self.invoke_direct("configure-gates", "team", extra=extra)

    def not_applicable(self):
        code, output = self.configure("--contracts", "not_applicable", "--contracts-reason",
                                      "SIMULATION ONLY no interface or protocol changes",
                                      "--contracts-alternative", "SIMULATION ONLY unit and caller checks")
        self.assertEqual(code, 0, output)

    def test_no_contract_feature_plans_without_coordination_or_confirmation(self):
        self.not_applicable()
        for path in (self.feature / "contracts").iterdir():
            if path.name != "gates.json":
                path.unlink()
        (self.feature / "coordination.md").unlink()
        self.assertEqual(self.invoke_direct()[0], 0)
        record = self.pending()
        code, output = self.finish(record)
        self.assertEqual(code, 0, output)
        self.assertFalse((self.feature / runner.RECEIPT).exists())
        self.assertFalse((self.feature / "contracts/openapi.yaml").exists())
        with self.assertRaises(ValueError):
            runner.validate_scope(self.root, str(self.feature), "implement", "backend", ["T001"])

    def test_no_contract_feature_uses_role_review_without_team_review_before_implementation(self):
        self.not_applicable()
        for path in (self.feature / "contracts").iterdir():
            if path.name != "gates.json":
                path.unlink()
        (self.feature / "coordination.md").unlink()
        native = self.root / ".agents/skills/speckit-implement/SKILL.md"
        native.parent.mkdir(parents=True)
        native.write_text("# SIMULATION ONLY native Qoder skill")
        for role in ("frontend", "backend", "qa"):
            self.prepare(role)
        code, _ = self.invoke_direct("implement", extra=("--tasks", "T001"))
        self.assertNotEqual(code, 0)
        code, output = self.invoke_direct("review", "backend")
        self.assertEqual(code, 0, output)
        record = self.pending()
        context = record["state"]["context"]
        paths = self.review_paths("backend")
        paths["markdown"].write_text("# SIMULATION ONLY no-contract review")
        paths["result"].write_text(json.dumps(self.review_result(context, "backend")))
        code, output = self.finish(record)
        self.assertEqual(code, 0, output)
        code, output = self.invoke_direct("implement", extra=("--tasks", "T001"))
        self.assertEqual(code, 0, output)
        record = self.pending()
        self.mark("backend", "T001")
        code, output = self.finish(record)
        self.assertEqual(code, 0, output)
        self.assertFalse((self.feature / runner.RECEIPT).exists())
        self.assertFalse((self.feature / "coordination.md").exists())

    def test_no_contract_mode_requires_explicit_reason_and_alternative(self):
        self.assertNotEqual(self.configure("--contracts", "not_applicable")[0], 0)
        self.assertNotIn("contracts", runner.gate_config(self.feature))

    def test_qa_and_contract_updates_preserve_each_other(self):
        self.configure("--qa", "not_applicable", "--reason", "no QA responsibility",
                       "--alternative", "unit checks")
        self.not_applicable()
        self.assertEqual(runner.gate_config(self.feature)["qa"]["status"], "not_applicable")
        self.configure("--qa", "required")
        self.assertEqual(runner.gate_config(self.feature)["contracts"]["status"], "not_applicable")

    def test_restoring_contract_requirement_requires_real_confirmation(self):
        self.not_applicable()
        (self.feature / runner.RECEIPT).unlink()
        code, output = self.configure("--contracts", "required")
        self.assertEqual(code, 0, output)
        self.assertNotEqual(self.invoke_direct()[0], 0)

    def test_not_applicable_does_not_fabricate_or_accept_reviewers(self):
        self.not_applicable()
        before = (self.feature / runner.RECEIPT).read_bytes()
        code, _ = self.invoke_direct("accept-contracts", "team", extra=(
            "--reviewer", "frontend=Fixture", "--reviewer", "backend=Fixture"))
        self.assertNotEqual(code, 0)
        self.assertEqual(before, (self.feature / runner.RECEIPT).read_bytes())


if __name__ == "__main__":
    unittest.main()
