"""Contract/version and role-context regressions; never start a real AI process."""

import contextlib
import copy
import fcntl
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location("team_runner", Path(__file__).with_name("run.py"))
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)
WORKSPACE = Path(__file__).resolve().parents[2]


class TeamFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.feature = self.root / "specs" / "001-example"
        self.feature.mkdir(parents=True)
        (self.root / ".specify").mkdir()
        legacy = self.root / ".specify/team-gates/legacy-features.json"
        legacy.parent.mkdir(parents=True, exist_ok=True)
        legacy.write_text(json.dumps({"schema_version": "1.0", "feature_directories": ["specs/001-example"]}), encoding="utf-8")
        self.pointer = self.root / ".specify" / "feature.json"
        self.pointer.write_text('{"feature_directory":"specs/other"}')
        self.write("spec.md", "# Shared requirements")
        self.write("plan.md", "# Shared boundary")
        self.write("contracts/README.md", "# API contract")
        self.accept()
        for role in ("frontend", "backend"):
            runner.prepare_role(self.feature, role)
            self.write(f"{role}/plan.md", f"# {role} design")
            runner.record_baseline(self.feature, role, "plan")
            self.write(f"{role}/tasks.md", f"- [ ] T001 [US1] 负责人={role}；任务\n")
            runner.record_baseline(self.feature, role, "tasks")

    def write(self, relative, content):
        path = self.feature / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def accept(self):
        receipt = {"status": "accepted", "reviewers": {"frontend": "前端测试人员", "backend": "后端测试人员"},
                   "files": runner.shared_fingerprint(self.feature)}
        self.write(runner.RECEIPT, json.dumps(receipt))

    def check(self, stage="implement", role="backend", tasks=None):
        return runner.validate_scope(self.root, str(self.feature), stage, role, tasks or [])


class TeamScopeTests(TeamFixture):
    def test_same_task_id_is_resolved_in_own_role(self):
        for role in ("frontend", "backend"):
            self.assertEqual(self.check(role=role, tasks=["T001"]), self.feature)

    def test_plan_and_tasks_require_explicit_role(self):
        for stage in ("plan", "tasks", "implement", "converge"):
            with self.subTest(stage=stage), self.assertRaises(ValueError):
                self.check(stage, "team")

    def test_contract_stage_does_not_require_existing_contract(self):
        (self.feature / "contracts" / "README.md").unlink()
        self.assertEqual(self.check("contracts", "team"), self.feature)

    def test_unconfirmed_contract_blocks_role_plan(self):
        (self.feature / runner.RECEIPT).unlink()
        with self.assertRaises(ValueError):
            self.check("plan", "frontend")

    def test_contract_changes_invalidate_approval(self):
        for file in ("spec.md", "plan.md", "contracts/new-api.md"):
            with self.subTest(file=file):
                self.write(file, "changed")
                with self.assertRaises(ValueError):
                    self.check("plan", "frontend")
                self.accept()

    def test_reapproved_contract_requires_role_replan(self):
        self.write("contracts/README.md", "changed")
        self.accept()
        with self.assertRaises(ValueError):
            self.check("tasks", "backend")
        self.assertEqual(self.check("plan", "backend"), self.feature)

    def test_plan_change_requires_replan_and_task_reconciliation(self):
        self.write("backend/plan.md", "changed")
        with self.assertRaises(ValueError):
            self.check(tasks=["T001"])
        runner.record_baseline(self.feature, "backend", "plan")
        self.check("tasks", "backend")
        with self.assertRaises(ValueError):
            self.check(tasks=["T001"])
        runner.record_baseline(self.feature, "backend", "tasks")
        self.check(tasks=["T001"])

    def test_completed_marks_do_not_invalidate_plan_baseline(self):
        self.write("backend/tasks.md", "- [x] T001 负责人=backend；已测试\n")
        self.check("review", "backend")

    def test_legacy_empty_plan_is_rejected_even_with_matching_original_byte_hash(self):
        baseline = self.feature / "backend" / runner.BASELINE
        original = baseline.read_bytes()
        self.write("backend/plan.md", "")
        with self.assertRaisesRegex(ValueError, "backend 方案为空"):
            runner.record_baseline(self.feature, "backend", "plan")
        self.assertEqual(baseline.read_bytes(), original)

        record = runner.read_json(baseline)
        record["plan"] = runner.digest(self.feature / "backend/plan.md")
        self.write("backend/" + runner.BASELINE, json.dumps(record))
        with self.assertRaisesRegex(ValueError, "backend 方案为空"):
            self.check("tasks", "backend")

    def test_role_task_owner_and_duplicate_checks(self):
        for content in (
            "- [ ] T001 负责人=frontend；错误\n",
            "- [ ] T001 负责人=backend；负责人=frontend\n",
            "- [ ] T001 负责人=backend\n- [ ] T001 负责人=backend\n",
        ):
            with self.subTest(content=content):
                self.write("backend/tasks.md", content)
                with self.assertRaises(ValueError):
                    self.check(tasks=["T001"])

    def test_team_review_requires_both_roles(self):
        self.check("review", "team")
        (self.feature / "frontend/tasks.md").unlink()
        with self.assertRaises(ValueError):
            self.check("review", "team")

    def test_independent_spec_is_not_overwritten(self):
        self.write("backend/spec.md", "# Human-owned requirements")
        with self.assertRaises(ValueError):
            self.check("plan", "backend")
        self.assertEqual((self.feature / "backend/spec.md").read_text(), "# Human-owned requirements")

    def test_nested_role_symlink_is_rejected(self):
        (self.feature / "backend/research.md").symlink_to(self.feature / "spec.md")
        with self.assertRaises(ValueError):
            self.check("plan", "backend")

    def test_contract_symlink_is_rejected(self):
        (self.feature / "contracts/link.md").symlink_to(self.feature / "spec.md")
        with self.assertRaises(ValueError):
            self.check("contracts", "team")

    def test_missing_role_artifact_does_not_fall_back_to_root(self):
        self.write("tasks.md", "- [ ] T001 负责人=backend\n")
        (self.feature / "backend/tasks.md").unlink()
        with self.assertRaises(ValueError):
            self.check(tasks=["T001"])

    def test_invalid_feature_and_task_inputs(self):
        for feature in (str(self.root), "../other", ".specify/assessments/example"):
            with self.subTest(feature=feature), self.assertRaises(ValueError):
                runner.validate_scope(self.root, feature, "contracts", "team", [])
        for ids in ([], ["T001", "T001"], ["backend:T001"], ["T999"]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                self.check(tasks=ids)

    def test_preview_does_not_prepare_new_role_or_dispatch(self):
        fake_script = self.root / "tools/speckit-team/run.py"
        with patch.object(runner, "__file__", str(fake_script)), patch(
            "sys.argv", ["run.py", "plan", str(self.feature), "--project-root", str(self.root), "--role", "qa"]
        ), patch.object(runner, "dispatch_workflow") as dispatch, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(runner.main(), 0)
        dispatch.assert_not_called()
        self.assertFalse((self.feature / "qa").exists())

    def test_execution_uses_role_directory_and_preserves_other_artifacts(self):
        fake_script = self.root / "tools/speckit-team/run.py"
        before = {p: p.read_bytes() for p in self.feature.rglob("*") if p.is_file()}
        argv = ["run.py", "implement", str(self.feature), "--project-root", str(self.root), "--role", "backend", "--tasks", "T001", "--execute"]
        with patch.object(runner, "__file__", str(fake_script)), patch("sys.argv", argv), patch.object(
            runner.shutil, "which", return_value="/fake/bin"
        ), patch.object(runner.tempfile, "gettempdir", return_value=str(self.root)), patch.object(
            runner, "dispatch_workflow"
        ) as dispatch, contextlib.redirect_stdout(io.StringIO()):
            dispatch.return_value.returncode = 0
            self.assertEqual(runner.main(), 0)
        env = dispatch.call_args.kwargs["env"]
        self.assertEqual(env["SPECIFY_FEATURE_DIRECTORY"], str(self.feature / "backend"))
        self.assertEqual(env["SPECIFY_FEATURE_NO_PERSIST"], "1")
        self.assertIn(f"execution_dir={self.feature / 'backend'}", dispatch.call_args.args[0])
        self.assertEqual(before, {p: p.read_bytes() for p in self.feature.rglob("*") if p.is_file()})

    def test_native_prerequisite_script_reads_role_files_without_switching_pointer(self):
        original = self.pointer.read_bytes()
        script = WORKSPACE / ".specify/scripts/bash/check-prerequisites.sh"
        result = subprocess.run(
            ["bash", str(script), "--json", "--require-spec", "--require-tasks", "--include-tasks"],
            env=runner.build_environment(self.root, self.feature, "frontend"), cwd=self.root,
            text=True, capture_output=True, check=True,
        )
        self.assertEqual(json.loads(result.stdout)["FEATURE_DIR"], str(self.feature / "frontend"))
        self.assertEqual(self.pointer.read_bytes(), original)

    def test_environment_does_not_leak_old_feature(self):
        with patch.dict(os.environ, {"SPECIFY_FEATURE": "old", "SPECIFY_INIT_DIR": "/old"}):
            env = runner.build_environment(self.root, self.feature, "frontend")
            self.assertNotIn("SPECIFY_FEATURE", env)
            self.assertEqual(env["SPECIFY_INIT_DIR"], str(self.root))
            self.assertEqual(os.environ["SPECIFY_FEATURE"], "old")

    def test_reviewers_are_required_for_real_confirmation(self):
        for values in ([], ["frontend=甲"], ["frontend=", "backend=乙"], ["frontend=甲", "frontend=乙", "backend=丙"]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                runner.parse_reviewers(values)
        self.assertEqual(runner.parse_reviewers(["frontend=甲", "backend=乙"]), {"frontend": "甲", "backend": "乙"})

    def test_accept_command_records_current_version_without_ai(self):
        fake_script = self.root / "tools/speckit-team/run.py"
        self.write("contracts/README.md", "new agreed API")
        argv = ["run.py", "accept-contracts", str(self.feature), "--project-root", str(self.root), "--reviewer", "frontend=甲",
                "--reviewer", "backend=乙", "--execute"]
        with patch.object(runner, "__file__", str(fake_script)), patch("sys.argv", argv), patch.object(
            runner.tempfile, "gettempdir", return_value=str(self.root)
        ), patch.object(runner, "dispatch_workflow") as dispatch, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(runner.main(), 0)
        dispatch.assert_not_called()
        receipt = runner.read_json(self.feature / runner.RECEIPT)
        self.assertEqual(receipt["reviewers"], {"frontend": "甲", "backend": "乙"})
        self.assertEqual(receipt["files"], runner.shared_fingerprint(self.feature))
        with self.assertRaises(ValueError):
            self.check(tasks=["T001"])

    def test_successful_role_plan_creates_reference_and_invalidates_old_tasks(self):
        fake_script = self.root / "tools/speckit-team/run.py"
        argv = ["run.py", "plan", str(self.feature), "--project-root", str(self.root), "--role", "qa", "--execute"]

        def simulated_agent(*args, **kwargs):
            self.assertEqual(kwargs["env"]["SPECIFY_FEATURE_DIRECTORY"], str(self.feature / "qa"))
            self.assertEqual((self.feature / "qa/spec.md").read_text(), runner.ENTRY)
            self.write("qa/plan.md", "# QA design")
            return subprocess.CompletedProcess(args[0], 0)

        with patch.object(runner, "__file__", str(fake_script)), patch("sys.argv", argv), patch.object(
            runner.shutil, "which", return_value="/fake/bin"
        ), patch.object(runner.tempfile, "gettempdir", return_value=str(self.root)), patch.object(
            runner, "dispatch_workflow", side_effect=simulated_agent
        ), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(runner.main(), 0)
        self.check("tasks", "qa")
        with self.assertRaises(ValueError):
            self.check("implement", "qa", ["T001"])

    def test_malformed_approval_is_reported_as_scope_error(self):
        receipt = runner.read_json(self.feature / runner.RECEIPT)
        receipt["reviewers"] = ["frontend", "backend"]
        self.write(runner.RECEIPT, json.dumps(receipt))
        with self.assertRaises(ValueError):
            self.check("plan", "frontend")

    def test_failed_role_plan_does_not_create_a_success_baseline(self):
        fake_script = self.root / "tools/speckit-team/run.py"
        argv = ["run.py", "plan", str(self.feature), "--project-root", str(self.root), "--role", "qa", "--execute"]

        def failed_agent(*args, **kwargs):
            self.write("qa/plan.md", "# Partial QA design after failure")
            return subprocess.CompletedProcess(args[0], 1)

        with patch.object(runner, "__file__", str(fake_script)), patch("sys.argv", argv), patch.object(
            runner.shutil, "which", return_value="/fake/bin"
        ), patch.object(runner.tempfile, "gettempdir", return_value=str(self.root)), patch.object(
            runner, "dispatch_workflow", side_effect=failed_agent
        ), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(runner.main(), 1)
        self.assertFalse((self.feature / "qa" / runner.BASELINE).exists())
        with self.assertRaises(ValueError):
            self.check("tasks", "qa")

    def test_busy_feature_lock_prevents_dispatch_and_writes(self):
        fake_script = self.root / "tools/speckit-team/run.py"
        argv = ["run.py", "implement", str(self.feature), "--project-root", str(self.root), "--role", "backend", "--tasks", "T001", "--execute"]
        lock_dir = self.root / f"speckit-team-{os.getuid()}"
        lock_dir.mkdir(mode=0o700)
        lock_name = hashlib.sha256(str(self.feature).encode()).hexdigest()
        before = {p: p.read_bytes() for p in self.feature.rglob("*") if p.is_file()}
        with (lock_dir / f"{lock_name}.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with patch.object(runner, "__file__", str(fake_script)), patch("sys.argv", argv), patch.object(
                runner.shutil, "which", return_value="/fake/bin"
            ), patch.object(runner.tempfile, "gettempdir", return_value=str(self.root)), patch.object(
                runner, "dispatch_workflow"
            ) as dispatch, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    runner.main()
                self.assertEqual(error.exception.code, 2)
            dispatch.assert_not_called()
        self.assertEqual(before, {p: p.read_bytes() for p in self.feature.rglob("*") if p.is_file()})


def workflow_inputs(command):
    """Read the actual workflow arguments produced by the public entry point."""
    values = {}
    for index, argument in enumerate(command):
        if argument == "-i":
            name, separator, value = command[index + 1].partition("=")
            if separator:
                values[name] = value
    return values


class TemplateSelectionTests(unittest.TestCase):
    def test_composition_reads_public_and_role_specific_sources(self):
        identities = []
        for stage in ("plan", "tasks"):
            for role in ("frontend", "backend", "qa"):
                with self.subTest(stage=stage, role=role):
                    sources = runner.template_sources(stage, role)
                    composed = runner.compose_template(stage, role)
                    relative = [str(source.relative_to(runner.TEAM_DIR)) for source in sources]
                    self.assertTrue(any("/common/" in name for name in relative))
                    self.assertTrue(any(f"/{role}/" in name for name in relative))
                    self.assertFalse(any(f"/{other}/" in name for name in relative
                                         for other in ("frontend", "backend", "qa") if other != role))
                    for source in sources:
                        self.assertIn(source.read_text(encoding="utf-8").strip(), composed)
                    identity = runner.template_identity(stage, role)
                    self.assertEqual(identity["version"], "0.4.2" if stage == "plan" else "0.3.0")
                    self.assertEqual(identity["sources"], {str(source.relative_to(runner.TEAM_DIR)): runner.digest(source)
                                                           for source in sources})
                    self.assertEqual(identity["sha256"], hashlib.sha256(composed.encode("utf-8")).hexdigest())
                    identities.append(identity["sha256"])
        self.assertEqual(len(identities), len(set(identities)))

    def test_role_templates_keep_distinct_design_responsibilities(self):
        frontend = runner.compose_template("plan", "frontend")
        backend = runner.compose_template("plan", "backend")
        qa = runner.compose_template("plan", "qa")
        self.assertIn("组件", frontend)
        self.assertIn("幂等", backend)
        self.assertIn("复测", qa)
        self.assertIn("退出条件", qa)
        self.assertNotIn("@DubboConsumer", qa)
        self.assertNotIn("Mapper XML", qa)

    def test_workflow_uses_team_prompts_for_role_templates(self):
        content = (runner.TEAM_DIR / "workflow.yml").read_text(encoding="utf-8")
        self.assertNotIn("command: speckit.plan", content)
        self.assertNotIn("command: speckit.tasks", content)
        self.assertIn("template_content:", content)
        self.assertIn("inputs.template_content", content)


class DeliveryEvidenceTests(TeamFixture):
    """Validate declarations, versions and local evidence without external access."""

    def setUp(self):
        super().setUp()
        runner.prepare_role(self.feature, "qa")
        self.write("qa/plan.md", "# QA plan\nFR-001 -> CASE-001; mock and environment have different scopes")
        runner.record_baseline(self.feature, "qa", "plan")
        self.write("qa/tasks.md", "- [ ] T001 负责人=qa；验证 FR-001，证据=qa/verification/case.md\n")
        runner.record_baseline(self.feature, "qa", "tasks")
        for role in ("frontend", "backend"):
            self.write(f"{role}/verification/self-test.md", "Offline fixture: actual mocked class/entrypoint invocation passed")
            self.write(f"{role}/verification/code-review.md", "Offline fixture: review passed without blocking findings")
            self.write(f"{role}/verification/deployment.md", "SIMULATION ONLY: artifact v1 on rehearsal environment")
            self.write_json(f"{role}/verification/handoff.json", self.handoff_record(role))
        self.write("qa/verification/case.md", "SIMULATION ONLY: CASE-001 actual result matches expected")
        self.write("qa/verification/regression.md", "SIMULATION ONLY: related cases passed")
        self.write("qa/verification/retest.md", "SIMULATION ONLY: fixed issue reproduced and retested")
        self.write("qa/verification/acceptance.md", "SIMULATION ONLY: recorded risk acceptance declaration")
        self.write_json("qa/verification/test-results.json", self.report_record())

    def write_json(self, relative, value):
        self.write(relative, json.dumps(value, ensure_ascii=False, indent=2))

    def handoff_record(self, role, version="v1"):
        return {
            "schema_version": "1.0", "role": role, "version": version,
            "environment": "offline-rehearsal", "deployed": True, "scope": ["FR-001"],
            "self_test": {"unit_mock": "passed", "interface_mock": "passed",
                          "evidence": [f"{role}/verification/self-test.md"]},
            "code_review": {"status": "passed", "blocking_findings": 0,
                            "evidence": [f"{role}/verification/code-review.md"]},
            "deployment_evidence": [f"{role}/verification/deployment.md"],
            "known_issues": [], "not_verified": ["This fixture proves no real deployment"],
        }

    def report_record(self, layer="mock"):
        return {
            "schema_version": "1.0", "batch_id": "offline-batch-001", "environment": "offline-rehearsal",
            "validation_layer": layer, "versions": {"frontend": "v1", "backend": "v1"}, "scope": ["FR-001"],
            "cases": [{"id": "CASE-001", "requirement": "FR-001", "status": "passed",
                       "evidence": ["qa/verification/case.md"]}],
            "defects": [],
            "regression": {"status": "passed", "evidence": ["qa/verification/regression.md"]},
            "conclusion": "passed", "test_finished": True, "conditions": [],
        }

    def run_stage(self, stage, role, agent=None, execute=True, tasks=None):
        argv = ["run.py", stage, str(self.feature), "--project-root", str(self.root), "--role", role]
        if tasks:
            argv.extend(["--tasks", *tasks])
        if execute:
            argv.append("--execute")
        fake_script = self.root / "tools/speckit-team/run.py"
        output = io.StringIO()
        with patch.object(runner, "__file__", str(fake_script)), patch("sys.argv", argv), patch.object(
            runner.shutil, "which", return_value="/offline/fixture"
        ), patch.object(runner.tempfile, "gettempdir", return_value=str(self.root)), patch.object(
            runner, "dispatch_workflow", side_effect=agent
        ) as dispatch, contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            result = runner.main()
        return result, dispatch, output.getvalue()

    def deliver(self, stage, role):
        def write_output(*args, **kwargs):
            name = "handoff.md" if stage == "handoff" else "test-report.md"
            fingerprint = runner.handoff_fingerprint(self.feature, role) if stage == "handoff" else runner.report_fingerprint(self.feature)
            self.write(f"{role}/verification/{name}", "# SIMULATION ONLY\nEvidence declarations assembled by offline dispatcher.\n"
                       + json.dumps(fingerprint, ensure_ascii=False, sort_keys=True))
            return subprocess.CompletedProcess(args[0], 0)
        result, dispatch, output = self.run_stage(stage, role, write_output)
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        return output

    def test_main_passes_real_role_template_content_and_identity(self):
        for role in ("frontend", "backend", "qa"):
            with self.subTest(role=role):
                original = (self.feature / f"{role}/plan.md").read_bytes()

                def agent(*args, **kwargs):
                    inputs = workflow_inputs(args[0])
                    self.assertEqual(inputs["template_content"], runner.compose_template("plan", role))
                    self.assertEqual(json.loads(inputs["template_identity"]), runner.template_identity("plan", role))
                    self.assertEqual(kwargs["env"]["SPECIFY_FEATURE_DIRECTORY"], str(self.feature / role))
                    self.assertEqual((self.feature / f"{role}/plan.md").read_bytes(), original)
                    self.write(f"{role}/plan.md", original.decode("utf-8") + "\n\n" + inputs["template_content"])
                    return subprocess.CompletedProcess(args[0], 0)

                result, _, _ = self.run_stage("plan", role, agent)
                self.assertEqual(result, 0)
                self.assertIn(runner.compose_template("plan", role), (self.feature / f"{role}/plan.md").read_text(encoding="utf-8"))
                runner.record_baseline(self.feature, role, "tasks")

    def test_preview_loads_template_without_modifying_existing_artifacts(self):
        before = {p: p.read_bytes() for p in self.feature.rglob("*") if p.is_file()}
        result, dispatch, output = self.run_stage("plan", "qa", execute=False)
        self.assertEqual(result, 0)
        dispatch.assert_not_called()
        self.assertIn(runner.template_identity("plan", "qa")["version"], output)
        self.assertEqual(before, {p: p.read_bytes() for p in self.feature.rglob("*") if p.is_file()})

    def test_handoff_requires_deployment_self_test_and_review_evidence(self):
        original = self.handoff_record("backend")
        invalid = []
        record = copy.deepcopy(original)
        record["deployed"] = False
        invalid.append(record)
        record = copy.deepcopy(original)
        record["deployment_evidence"] = []
        invalid.append(record)
        record = copy.deepcopy(original)
        record["self_test"]["interface_mock"] = "failed"
        invalid.append(record)
        record = copy.deepcopy(original)
        record["self_test"]["unit_mock"] = "not_applicable"
        invalid.append(record)
        record = copy.deepcopy(original)
        record["code_review"]["blocking_findings"] = 1
        invalid.append(record)
        record = copy.deepcopy(original)
        record["code_review"]["blocking_findings"] = True
        invalid.append(record)
        record = copy.deepcopy(original)
        record["role"] = "frontend"
        invalid.append(record)
        for record in invalid:
            with self.subTest(record=record):
                self.write_json("backend/verification/handoff.json", record)
                with self.assertRaises(ValueError):
                    runner.validate_handoff(self.feature, "backend")

    def test_evidence_paths_reject_missing_empty_links_and_escape(self):
        outside = self.root / "outside.md"
        outside.write_text("outside feature")
        self.write("backend/verification/empty.md", " \n")
        (self.feature / "backend/verification/link.md").symlink_to(outside)
        for evidence in ("missing.md", "backend/verification/empty.md", "backend/verification/link.md", "../outside.md"):
            with self.subTest(evidence=evidence):
                record = self.handoff_record("backend")
                record["deployment_evidence"] = [evidence]
                self.write_json("backend/verification/handoff.json", record)
                with self.assertRaises(ValueError):
                    runner.validate_handoff(self.feature, "backend")

    def test_handoff_preview_checks_inputs_but_writes_no_receipt(self):
        result, dispatch, output = self.run_stage("handoff", "backend", execute=False)
        self.assertEqual(result, 0)
        dispatch.assert_not_called()
        self.assertFalse((self.feature / "backend/verification/handoff-receipt.json").exists())
        self.assertIn("handoff", output)

    def test_zero_agent_exit_without_document_does_not_record_handoff(self):
        agent = lambda *args, **kwargs: subprocess.CompletedProcess(args[0], 0)
        with self.assertRaises(SystemExit) as error:
            self.run_stage("handoff", "backend", agent)
        self.assertEqual(error.exception.code, 2)
        self.assertFalse((self.feature / "backend/verification/handoff-receipt.json").exists())

    def test_post_dispatch_evidence_change_prevents_handoff_receipt(self):
        def changed_evidence(*args, **kwargs):
            self.write("backend/verification/handoff.md", "# Simulation")
            self.write("backend/verification/self-test.md", "Changed while summary was generated")
            return subprocess.CompletedProcess(args[0], 0)
        with self.assertRaises(SystemExit):
            self.run_stage("handoff", "backend", changed_evidence)
        self.assertFalse((self.feature / "backend/verification/handoff-receipt.json").exists())

    def test_environment_report_requires_current_handoff_for_each_role(self):
        self.write_json("qa/verification/test-results.json", self.report_record("environment"))
        with self.assertRaises(ValueError):
            runner.validate_report(self.feature)
        self.deliver("handoff", "backend")
        with self.assertRaises(ValueError):
            runner.validate_report(self.feature)
        self.deliver("handoff", "frontend")
        runner.validate_report(self.feature)

    def test_old_report_cannot_pass_for_a_new_handoff_version(self):
        self.deliver("handoff", "backend")
        self.deliver("handoff", "frontend")
        self.write_json("qa/verification/test-results.json", self.report_record("environment"))
        runner.validate_report(self.feature)
        self.write_json("backend/verification/handoff.json", self.handoff_record("backend", "v2"))
        self.deliver("handoff", "backend")
        with self.assertRaises(ValueError):
            runner.validate_report(self.feature)

    def test_handoff_receipt_invalidated_by_evidence_or_role_baseline_change(self):
        self.deliver("handoff", "backend")
        self.deliver("handoff", "frontend")
        self.write_json("qa/verification/test-results.json", self.report_record("environment"))
        self.write("backend/verification/self-test.md", "Changed self-test evidence for same artifact label")
        with self.assertRaises(ValueError):
            runner.validate_report(self.feature)
        self.deliver("handoff", "backend")
        self.write("backend/plan.md", "# Revised design")
        runner.record_baseline(self.feature, "backend", "plan")
        runner.record_baseline(self.feature, "backend", "tasks")
        with self.assertRaises(ValueError):
            runner.validate_report(self.feature)

    def test_passed_report_rejects_incomplete_cases_unretested_defects_and_regression(self):
        original = self.report_record()
        invalid = []
        for status in ("failed", "blocked", "not_run"):
            record = copy.deepcopy(original)
            record["cases"][0].update(status=status, reason="SIMULATION ONLY: dependency unavailable")
            invalid.append(record)
        record = copy.deepcopy(original)
        record["test_finished"] = False
        invalid.append(record)
        record = copy.deepcopy(original)
        record["cases"][0]["evidence"] = []
        invalid.append(record)
        for status, retest in (("open", "not_run"), ("fixed", "not_run"), ("closed", "failed")):
            record = copy.deepcopy(original)
            record["defects"] = [{"id": "DEF-001", "status": status, "blocking": True,
                                  "retest": retest, "owner": "fixture developer", "evidence": ["qa/verification/retest.md"]}]
            invalid.append(record)
        record = copy.deepcopy(original)
        record["regression"]["status"] = "not_run"
        invalid.append(record)
        for record in invalid:
            with self.subTest(record=record):
                self.write_json("qa/verification/test-results.json", record)
                with self.assertRaises(ValueError):
                    runner.validate_report(self.feature)

    def test_failed_report_is_delivered_without_claiming_test_passed(self):
        record = self.report_record()
        record["conclusion"] = "failed"
        record["test_finished"] = False
        record["cases"][0]["status"] = "failed"
        self.write_json("qa/verification/test-results.json", record)
        runner.validate_report(self.feature)
        self.deliver("report", "qa")
        receipt = runner.read_json(self.feature / "qa/verification/test-report.json")
        self.assertTrue(receipt["report_delivered"])
        self.assertFalse(receipt["test_finished"])
        self.assertEqual(receipt["conclusion"], "failed")
        self.assertEqual(receipt["validation_layer"], "mock")

    def test_mock_report_does_not_require_or_imply_deployment(self):
        self.deliver("report", "qa")
        receipt = runner.read_json(self.feature / "qa/verification/test-report.json")
        self.assertEqual(receipt["validation_layer"], "mock")
        self.assertEqual(receipt["conclusion"], "passed")
        self.assertFalse((self.feature / "backend/verification/handoff-receipt.json").exists())

    def test_conditional_report_requires_named_acceptance_and_evidence(self):
        record = self.report_record()
        record["conclusion"] = "conditional"
        record["cases"].append({**record["cases"][0], "id": "CASE-002"})
        record["cases"][0].update(status="blocked", reason="SIMULATION ONLY: optional dependency unavailable")
        self.write_json("qa/verification/test-results.json", record)
        with self.assertRaises(ValueError):
            runner.validate_report(self.feature)
        record["conditions"] = [{"description": "SIMULATION ONLY: accept recorded gap", "accepted_by": "",
                                 "evidence": ["qa/verification/acceptance.md"]}]
        self.write_json("qa/verification/test-results.json", record)
        with self.assertRaises(ValueError):
            runner.validate_report(self.feature)
        record["conditions"][0]["accepted_by"] = "SIMULATION ONLY: fictional product reviewer"
        self.write_json("qa/verification/test-results.json", record)
        runner.validate_report(self.feature)
        record["defects"] = [{"id": "DEF-001", "status": "open", "blocking": True,
                              "retest": "not_run", "owner": "fixture developer", "evidence": ["qa/verification/retest.md"]}]
        self.write_json("qa/verification/test-results.json", record)
        with self.assertRaises(ValueError):
            runner.validate_report(self.feature)

    def test_legacy_handoff_remains_valid_and_limits_environment_delivery_claims(self):
        self.deliver("handoff", "backend")
        handoff_path = self.feature / "backend/verification/handoff-receipt.json"
        old_receipt = handoff_path.read_bytes()
        record = self.report_record("environment")
        record["versions"] = {"backend": "v1"}
        self.write_json("qa/verification/test-results.json", record)
        self.deliver("report", "qa")
        self.assertEqual(runner.current_report(self.feature)["conclusion"], "passed")
        record["scope"] = ["FR-002"]
        record["cases"][0]["requirement"] = "FR-002"
        self.write_json("qa/verification/test-results.json", record)
        with self.assertRaisesRegex(ValueError, "尚未提测.*FR-002"):
            runner.current_report(self.feature)
        self.assertEqual(handoff_path.read_bytes(), old_receipt)

    def test_role_and_stage_restrictions_do_not_dispatch(self):
        for stage, role in (("handoff", "qa"), ("handoff", "team"), ("report", "backend"), ("report", "team")):
            with self.subTest(stage=stage, role=role), self.assertRaises(ValueError):
                self.check(stage, role)

    def test_main_detects_other_role_or_feature_pointer_changes(self):
        for target in (self.feature / "frontend/plan.md", self.pointer):
            with self.subTest(target=target):
                original = target.read_bytes()

                def bad_agent(*args, **kwargs):
                    target.write_text("Unauthorized mutation by simulated dispatcher")
                    return subprocess.CompletedProcess(args[0], 0)

                with self.assertRaises(SystemExit):
                    self.run_stage("plan", "qa", bad_agent)
                target.write_bytes(original)

    def test_template_upgrade_preview_preserves_old_documents_tasks_and_evidence(self):
        bundle = self.root / "new-team-bundle"
        runner.shutil.copytree(runner.TEAM_DIR / "templates", bundle / "templates")
        (bundle / "workflow.yml").write_bytes((runner.TEAM_DIR / "workflow.yml").read_bytes())
        self.write("qa/tasks.md", "- [x] T123 [US1] 负责人=qa；人工维护任务；证据=qa/verification/case.md\n")
        before = {p: p.read_bytes() for p in self.feature.rglob("*") if p.is_file()}
        old_identity = runner.template_identity("plan", "qa")
        source = bundle / "templates/qa/plan.md"
        source.write_text(source.read_text(encoding="utf-8") + "\n新模板字段：升级时列差异，保护人工内容。\n", encoding="utf-8")
        with patch.object(runner, "TEAM_DIR", bundle):
            self.assertNotEqual(runner.template_identity("plan", "qa")["sha256"], old_identity["sha256"])
            result, dispatch, _ = self.run_stage("plan", "qa", execute=False)
            self.assertEqual(result, 0)
            dispatch.assert_not_called()
        self.assertEqual(before, {p: p.read_bytes() for p in self.feature.rglob("*") if p.is_file()})

    def test_environment_report_rejects_different_environment_and_modified_summary(self):
        self.deliver("handoff", "backend")
        self.deliver("handoff", "frontend")
        record = self.report_record("environment")
        record["environment"] = "another-environment"
        self.write_json("qa/verification/test-results.json", record)
        with self.assertRaises(ValueError):
            runner.validate_report(self.feature)
        record["environment"] = "offline-rehearsal"
        self.write_json("qa/verification/test-results.json", record)
        self.write("backend/verification/handoff.md", "Changed handoff summary after its receipt")
        with self.assertRaises(ValueError):
            runner.validate_report(self.feature)

    def test_report_schema_rejects_uncovered_scope_duplicate_cases_and_non_boolean_status(self):
        original = self.report_record()
        invalid = []
        record = copy.deepcopy(original)
        record["scope"].append("FR-002")
        invalid.append(record)
        record = copy.deepcopy(original)
        record["cases"][0]["requirement"] = "FR-999"
        invalid.append(record)
        record = copy.deepcopy(original)
        record["cases"].append(copy.deepcopy(record["cases"][0]))
        invalid.append(record)
        record = copy.deepcopy(original)
        record["test_finished"] = 1
        invalid.append(record)
        record = copy.deepcopy(original)
        record["regression"] = {"status": "not_applicable", "evidence": []}
        invalid.append(record)
        for record in invalid:
            with self.subTest(record=record):
                self.write_json("qa/verification/test-results.json", record)
                with self.assertRaises(ValueError):
                    runner.validate_report(self.feature)

    def test_report_zero_exit_without_output_or_with_changed_input_is_not_delivered(self):
        def no_output(*args, **kwargs):
            return subprocess.CompletedProcess(args[0], 0)
        with self.assertRaises(SystemExit):
            self.run_stage("report", "qa", no_output)
        self.assertFalse((self.feature / "qa/verification/test-report.json").exists())

        def changed_input(*args, **kwargs):
            record = self.report_record()
            record["batch_id"] = "changed-during-generation"
            self.write_json("qa/verification/test-results.json", record)
            self.write("qa/verification/test-report.md", "# Simulation output with changed input")
            return subprocess.CompletedProcess(args[0], 0)
        with self.assertRaises(SystemExit):
            self.run_stage("report", "qa", changed_input)
        self.assertFalse((self.feature / "qa/verification/test-report.json").exists())

    def test_shared_contract_change_during_dispatch_does_not_record_qa_plan(self):
        old_baseline = (self.feature / "qa" / runner.BASELINE).read_bytes()

        def changed_contract(*args, **kwargs):
            self.write("contracts/README.md", "Simulated unauthorized shared contract update")
            self.write("qa/plan.md", "# Updated QA design against unknown shared version")
            return subprocess.CompletedProcess(args[0], 0)
        with self.assertRaises(SystemExit):
            self.run_stage("plan", "qa", changed_contract)
        self.assertEqual((self.feature / "qa" / runner.BASELINE).read_bytes(), old_baseline)

    def test_unchanged_old_summary_cannot_be_reissued_for_a_new_version(self):
        for stage, role, input_name, output_name, receipt_name in (
            ("handoff", "backend", "handoff.json", "handoff.md", "handoff-receipt.json"),
            ("report", "qa", "test-results.json", "test-report.md", "test-report.json"),
        ):
            with self.subTest(stage=stage):
                self.deliver(stage, role)
                directory = self.feature / role / "verification"
                old_output = (directory / output_name).read_bytes()
                old_receipt = (directory / receipt_name).read_bytes()
                record = runner.read_json(directory / input_name)
                if stage == "handoff":
                    record["version"] = "v2"
                else:
                    record["versions"]["backend"] = "v2"
                self.write_json(f"{role}/verification/{input_name}", record)
                no_new_output = lambda *args, **kwargs: subprocess.CompletedProcess(args[0], 0)
                with self.assertRaises(SystemExit):
                    self.run_stage(stage, role, no_new_output)
                self.assertEqual((directory / output_name).read_bytes(), old_output)
                self.assertEqual((directory / receipt_name).read_bytes(), old_receipt)

    def test_contracts_stage_cannot_modify_shared_spec_confirmation_or_role_plan(self):
        for target in (self.feature / "spec.md", self.feature / runner.RECEIPT, self.feature / "qa/plan.md"):
            with self.subTest(target=target):
                original = target.read_bytes()

                def bad_contract_agent(*args, **kwargs):
                    target.write_text("SIMULATION ONLY: unauthorized contract-stage mutation")
                    return subprocess.CompletedProcess(args[0], 0)

                with self.assertRaises(SystemExit):
                    self.run_stage("contracts", "team", bad_contract_agent)
                target.write_bytes(original)

    def test_new_version_keeps_previous_handoff_and_report_artifacts(self):
        for stage, role, input_name, output_name, receipt_name in (
            ("handoff", "backend", "handoff.json", "handoff.md", "handoff-receipt.json"),
            ("report", "qa", "test-results.json", "test-report.md", "test-report.json"),
        ):
            with self.subTest(stage=stage):
                self.deliver(stage, role)
                directory = self.feature / role / "verification"
                first_receipt = runner.read_json(directory / receipt_name)
                first_archive = self.feature / first_receipt["archive"]
                self.assertEqual((first_archive / "input.json").read_bytes(), (directory / input_name).read_bytes())
                self.assertEqual((first_archive / output_name).read_bytes(), (directory / output_name).read_bytes())
                old_files = {p: p.read_bytes() for p in first_archive.rglob("*") if p.is_file()}
                record = runner.read_json(directory / input_name)
                if stage == "handoff":
                    record["version"] = "v2"
                else:
                    record["versions"]["backend"] = "v2"
                    record["batch_id"] = "offline-batch-002"
                self.write_json(f"{role}/verification/{input_name}", record)
                self.deliver(stage, role)
                second_receipt = runner.read_json(directory / receipt_name)
                self.assertNotEqual(first_receipt["archive"], second_receipt["archive"])
                self.assertEqual(old_files, {p: p.read_bytes() for p in first_archive.rglob("*") if p.is_file()})

    def test_repeated_generation_refuses_to_overwrite_changed_historical_artifact(self):
        self.deliver("handoff", "backend")
        receipt_path = self.feature / "backend/verification/handoff-receipt.json"
        old_receipt = receipt_path.read_bytes()
        receipt = runner.read_json(receipt_path)
        archived_output = self.feature / receipt["archive"] / "handoff.md"
        archived_output.write_text("Human-owned changed historical document", encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.deliver("handoff", "backend")
        self.assertEqual(archived_output.read_text(encoding="utf-8"), "Human-owned changed historical document")
        self.assertEqual(receipt_path.read_bytes(), old_receipt)

    def test_contracts_stage_rejects_mutation_of_unrelated_root_document(self):
        self.write("delivery.md", "# Human-owned product acceptance notes")

        def mutate_delivery(*args, **kwargs):
            self.write("delivery.md", "Fictional agent incorrectly changed product acceptance")
            return subprocess.CompletedProcess(args[0], 0)

        with self.assertRaises(SystemExit):
            self.run_stage("contracts", "team", mutate_delivery)

    def test_role_review_is_read_only_for_own_role_and_new_documents(self):
        for relative in ("qa/plan.md", "qa/verification/review-added.md"):
            with self.subTest(relative=relative):
                path = self.feature / relative
                original = path.read_bytes() if path.exists() else None

                def mutate_review(*args, **kwargs):
                    self.write(relative, "SIMULATION ONLY: unauthorized role-review write")
                    return subprocess.CompletedProcess(args[0], 0)

                with self.assertRaises(SystemExit):
                    self.run_stage("review", "qa", mutate_review)
                if original is None:
                    path.unlink()
                else:
                    path.write_bytes(original)

    def test_handoff_and_report_reject_non_summary_writes_in_own_role(self):
        for stage, role, output_name in (("handoff", "backend", "handoff.md"), ("report", "qa", "test-report.md")):
            with self.subTest(stage=stage):
                for relative in (f"{role}/tasks.md", f"{role}/verification/unrelated-new-evidence.md"):
                    path = self.feature / relative
                    original = path.read_bytes() if path.exists() else None

                    def unauthorized_write(*args, **kwargs):
                        self.write(f"{role}/verification/{output_name}", "# Allowed fictional summary")
                        self.write(relative, "Unauthorized edit while only summary output is allowed")
                        return subprocess.CompletedProcess(args[0], 0)

                    with self.assertRaises(SystemExit):
                        self.run_stage(stage, role, unauthorized_write)
                    if original is None:
                        path.unlink()
                    else:
                        path.write_bytes(original)

    def test_plan_cannot_overwrite_existing_tasks_or_record_new_baseline(self):
        previous_baseline = (self.feature / "qa" / runner.BASELINE).read_bytes()

        def mutate_tasks(*args, **kwargs):
            self.write("qa/plan.md", "# New QA plan")
            self.write("qa/tasks.md", "- [ ] T999 负责人=qa；plan stage removed previous tasks\n")
            return subprocess.CompletedProcess(args[0], 0)

        with self.assertRaises(SystemExit):
            self.run_stage("plan", "qa", mutate_tasks)
        self.assertEqual((self.feature / "qa" / runner.BASELINE).read_bytes(), previous_baseline)

    def test_tasks_generation_preserves_ids_and_completed_rows(self):
        original = ("- [ ] T001 负责人=qa；unfinished item\n"
                    "- [x] T002 负责人=qa；completed item；证据=qa/verification/case.md\n")
        self.write("qa/tasks.md", original)
        old_baseline = (self.feature / "qa" / runner.BASELINE).read_bytes()
        for generated in (
            "- [x] T002 负责人=qa；completed item；证据=qa/verification/case.md\n",
            "- [ ] T001 负责人=qa；unfinished item\n- [x] T002 负责人=qa；rewritten completed item\n",
            "- [ ] T001 负责人=qa；unfinished item\n- [ ] T002 负责人=qa；completed item；证据=qa/verification/case.md\n",
        ):
            with self.subTest(generated=generated):
                self.write("qa/tasks.md", original)

                def rewrite_tasks(*args, **kwargs):
                    self.write("qa/tasks.md", generated)
                    return subprocess.CompletedProcess(args[0], 0)

                with self.assertRaises(SystemExit):
                    self.run_stage("tasks", "qa", rewrite_tasks)
                self.assertEqual((self.feature / "qa" / runner.BASELINE).read_bytes(), old_baseline)

    def test_tasks_generation_can_refine_unfinished_rows_and_append_new_ids(self):
        completed = "- [x] T002 负责人=qa；completed item；证据=qa/verification/case.md\n"
        self.write("qa/tasks.md", "- [ ] T001 负责人=qa；unfinished item\n" + completed)
        generated = "- [ ] T001 负责人=qa；refined unfinished item\n" + completed + "- [ ] T003 负责人=qa；new item\n"

        def refine_tasks(*args, **kwargs):
            self.write("qa/tasks.md", generated)
            return subprocess.CompletedProcess(args[0], 0)

        result, dispatch, _ = self.run_stage("tasks", "qa", refine_tasks)
        self.assertEqual(result, 0)
        self.assertEqual(dispatch.call_count, 1)
        self.assertEqual((self.feature / "qa/tasks.md").read_text(encoding="utf-8"), generated)
        self.check("implement", "qa", ["T001", "T003"])

    def test_cross_role_dependencies_must_exist_be_unique_match_owner_and_be_completed(self):
        self.write("backend/tasks.md", "- [ ] T001 负责人=backend；依赖=frontend:T002\n")
        original = (self.feature / "frontend/tasks.md").read_bytes()
        for dependency_tasks in (
            "- [ ] T002 负责人=frontend；unfinished dependency\n",
            "- [x] T003 负责人=frontend；wrong dependency ID\n",
            "- [x] T002 负责人=backend；wrong owner\n",
            "- [x] T002 负责人=frontend；duplicate\n- [x] T002 负责人=frontend；duplicate\n",
            None,
        ):
            with self.subTest(dependency_tasks=dependency_tasks):
                if dependency_tasks is None:
                    (self.feature / "frontend/tasks.md").unlink()
                else:
                    self.write("frontend/tasks.md", dependency_tasks)
                with self.assertRaises(ValueError):
                    self.check("implement", "backend", ["T001"])

                def no_dispatch_allowed(*args, **kwargs):
                    raise AssertionError("Unresolved dependency was dispatched")

                with self.assertRaises(SystemExit):
                    self.run_stage("implement", "backend", no_dispatch_allowed, tasks=["T001"])
        self.write("frontend/tasks.md", original.decode("utf-8"))

    def test_completed_cross_role_dependency_allows_only_assigned_role_dispatch(self):
        self.write("backend/tasks.md", "- [ ] T001 负责人=backend；依赖=frontend:T002\n")
        self.write("frontend/tasks.md", "- [X] T002 负责人=frontend；completed dependency\n")
        self.check("implement", "backend", ["T001"])

        def assigned_backend(*args, **kwargs):
            inputs = workflow_inputs(args[0])
            self.assertEqual(inputs["role"], "backend")
            self.assertEqual(inputs["task_ids"], "T001")
            self.assertEqual(kwargs["env"]["SPECIFY_FEATURE_DIRECTORY"], str(self.feature / "backend"))
            return subprocess.CompletedProcess(args[0], 0)

        result, dispatch, _ = self.run_stage("implement", "backend", assigned_backend, tasks=["T001"])
        self.assertEqual(result, 0)
        self.assertEqual(dispatch.call_count, 1)

    def test_delivered_report_cannot_be_reused_after_test_version_changes(self):
        self.deliver("report", "qa")
        receipt = runner.current_report(self.feature)
        self.assertEqual(receipt["conclusion"], "passed")
        self.assertEqual(receipt["versions"]["backend"], "v1")
        record = self.report_record()
        record["versions"]["backend"] = "v2"
        self.write_json("qa/verification/test-results.json", record)
        # The declarations remain valid at the mock layer; the old delivered
        # receipt must nevertheless no longer certify this changed version.
        runner.validate_report(self.feature)
        with self.assertRaises(ValueError):
            runner.current_report(self.feature)
        self.deliver("report", "qa")
        self.assertEqual(runner.current_report(self.feature)["versions"]["backend"], "v2")

    def test_delivered_report_reuse_rejects_changed_local_evidence_and_summary(self):
        self.deliver("report", "qa")
        for relative in ("qa/verification/case.md", "qa/verification/test-report.md"):
            with self.subTest(relative=relative):
                path = self.feature / relative
                original = path.read_bytes()
                self.write(relative, "Modified after report delivery")
                with self.assertRaises(ValueError):
                    runner.current_report(self.feature)
                path.write_bytes(original)
        self.assertEqual(runner.current_report(self.feature)["conclusion"], "passed")

    def test_completed_dependency_is_rejected_when_its_role_plan_baseline_is_stale(self):
        self.write("backend/tasks.md", "- [ ] T001 负责人=backend；依赖=frontend:T002\n")
        self.write("frontend/tasks.md", "- [x] T002 负责人=frontend；old completed dependency\n")
        self.check("implement", "backend", ["T001"])
        self.write("frontend/plan.md", "# Changed frontend design without refreshed task baseline")
        with self.assertRaises(ValueError):
            self.check("implement", "backend", ["T001"])

        def no_dispatch_allowed(*args, **kwargs):
            raise AssertionError("Stale dependency baseline was dispatched")

        with self.assertRaises(SystemExit):
            self.run_stage("implement", "backend", no_dispatch_allowed, tasks=["T001"])

    def test_tasks_and_converge_cannot_mutate_own_plan_or_verification(self):
        for stage in ("tasks", "converge"):
            for relative in ("qa/plan.md", "qa/verification/case.md"):
                with self.subTest(stage=stage, relative=relative):
                    path = self.feature / relative
                    original = path.read_bytes()

                    def unauthorized_write(*args, **kwargs):
                        self.write(relative, "Unauthorized write while updating task scope")
                        return subprocess.CompletedProcess(args[0], 0)

                    with self.assertRaises(SystemExit):
                        self.run_stage(stage, "qa", unauthorized_write)
                    path.write_bytes(original)

    def test_plan_protects_cases_verification_and_independent_human_notes(self):
        self.write("qa/test-cases.md", "# Human-authored case expectations")
        self.write("qa/human-notes.md", "# Independent human notes")
        for relative in ("qa/test-cases.md", "qa/verification/case.md", "qa/human-notes.md"):
            with self.subTest(relative=relative):
                path = self.feature / relative
                original = path.read_bytes()
                old_baseline = (self.feature / "qa" / runner.BASELINE).read_bytes()

                def unauthorized_write(*args, **kwargs):
                    self.write(relative, "Plan generator overwrote independent content")
                    return subprocess.CompletedProcess(args[0], 0)

                with self.assertRaises(SystemExit):
                    self.run_stage("plan", "qa", unauthorized_write)
                self.assertEqual((self.feature / "qa" / runner.BASELINE).read_bytes(), old_baseline)
                path.write_bytes(original)

    def test_converge_rejects_rewriting_existing_unfinished_task_or_human_text(self):
        original = ("# Human task introduction\n\n"
                    "- [ ] T001 负责人=qa；unfinished item\n"
                    "- [x] T002 负责人=qa；completed item；证据=qa/verification/case.md\n")
        for generated in (original.replace("unfinished item", "rewritten unfinished item"),
                          original.replace("Human task introduction", "Changed task introduction")):
            with self.subTest(generated=generated):
                self.write("qa/tasks.md", original)
                old_baseline = (self.feature / "qa" / runner.BASELINE).read_bytes()

                def rewrite_old_content(*args, **kwargs):
                    self.write("qa/tasks.md", generated)
                    return subprocess.CompletedProcess(args[0], 0)

                with self.assertRaises(SystemExit):
                    self.run_stage("converge", "qa", rewrite_old_content)
                self.assertEqual((self.feature / "qa" / runner.BASELINE).read_bytes(), old_baseline)

    def test_converge_can_append_without_changing_existing_task_text(self):
        original = ("# Human task introduction\n\n"
                    "- [ ] T001 负责人=qa；unfinished item\n"
                    "- [x] T002 负责人=qa；completed item；证据=qa/verification/case.md\n")
        self.write("qa/tasks.md", original)
        appended = original + "\n- [ ] T003 负责人=qa；newly identified gap；证据=qa/verification/case.md\n"

        def append_gap(*args, **kwargs):
            self.write("qa/tasks.md", appended)
            return subprocess.CompletedProcess(args[0], 0)

        result, dispatch, _ = self.run_stage("converge", "qa", append_gap)
        self.assertEqual(result, 0)
        self.assertEqual(dispatch.call_count, 1)
        self.assertEqual((self.feature / "qa/tasks.md").read_text(encoding="utf-8"), appended)
        self.check("implement", "qa", ["T003"])

    def test_converge_preserves_existing_bytes_and_adds_only_pending_role_tasks(self):
        original = "# 既有说明\r\n\r\n- [ ] T001 负责人=qa；待办"
        new_task = "\n- [ ] T002 负责人=qa；验证缺口\n"
        path = self.feature / "qa/tasks.md"
        for replacement in (original.replace("\r\n", "\n") + new_task,
                            original + "延长旧任务" + new_task,
                            original + "\n## 空章节\n",
                            original + new_task.replace("[ ]", "[x]"),
                            original + new_task.replace("负责人=qa", "负责人=backend")):
            with self.subTest(replacement=replacement):
                path.write_bytes(original.encode())

                def write_invalid(command, **kwargs):
                    path.write_bytes(replacement.encode())
                    return subprocess.CompletedProcess(command, 0)

                with self.assertRaises(SystemExit):
                    self.run_stage("converge", "qa", write_invalid)

    def test_failed_report_source_cannot_be_promoted_by_editing_receipt_fields(self):
        record = self.report_record()
        record["conclusion"] = "failed"
        record["test_finished"] = False
        record["cases"][0]["status"] = "failed"
        self.write_json("qa/verification/test-results.json", record)
        self.deliver("report", "qa")
        self.assertEqual(runner.current_report(self.feature)["conclusion"], "failed")
        receipt_path = self.feature / "qa/verification/test-report.json"
        original = receipt_path.read_bytes()
        for key, changed in (("conclusion", "passed"), ("test_finished", True),
                             ("validation_layer", "environment"), ("versions", {"frontend": "v1", "backend": "v2"})):
            with self.subTest(key=key):
                receipt = json.loads(original)
                receipt[key] = changed
                self.write_json("qa/verification/test-report.json", receipt)
                with self.assertRaises(ValueError):
                    runner.current_report(self.feature)
                receipt_path.write_bytes(original)
        self.assertEqual(runner.current_report(self.feature)["conclusion"], "failed")

    def test_delivered_handoff_and_report_receipts_reject_changed_template_identity(self):
        self.deliver("handoff", "backend")
        self.deliver("report", "qa")
        runner.current_handoff(self.feature, "backend")
        runner.current_report(self.feature)
        bundle = self.root / "changed-evidence-templates"
        runner.shutil.copytree(runner.TEAM_DIR / "templates", bundle / "templates")
        for stage, role, source_name in (("handoff", "backend", "common/handoff.md"), ("report", "qa", "qa/report.md")):
            with self.subTest(stage=stage):
                source = bundle / "templates" / source_name
                source.write_text(source.read_text(encoding="utf-8") + "\nUpdated evidence-summary requirement.\n", encoding="utf-8")
                with patch.object(runner, "TEAM_DIR", bundle):
                    with self.assertRaises(ValueError):
                        if stage == "handoff":
                            runner.current_handoff(self.feature, role)
                        else:
                            runner.current_report(self.feature)


if __name__ == "__main__":
    unittest.main()
