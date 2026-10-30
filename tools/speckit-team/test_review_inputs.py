"""Offline regressions for strict review inputs and their lifecycle.

The real team entry point runs against temporary, fictional workspaces. Dispatch
is simulated; these tests never prove AI review semantics or real delivery.
"""

import json
from pathlib import Path
import shlex
import shutil
import subprocess

from test_gates import LEGACY, SIMULATION, StrictFixture, runner, workflow_inputs


class ProjectGovernanceTests(StrictFixture):
    def setUp(self):
        super().setUp()
        self.write_root("AGENTS.md", "# Fictional workspace governance\n" + SIMULATION)

    def governance(self, role="backend", repositories=None, reason=""):
        self.write_json(f"{role}/governance.json", {
            "schema_version": "1.0",
            "repositories": [f"fictional-{role}"] if repositories is None else repositories,
            "no_repository_reason": reason,
        })

    def unexpected_dispatch(self, *args, **kwargs):
        self.fail("Invalid review inputs must be rejected before dispatch")

    def reconcile(self, role="backend"):
        runner.record_baseline(self.feature, role, "plan")
        runner.record_baseline(self.feature, role, "tasks")

    def assert_stale(self, role="backend"):
        with self.assertRaises(ValueError):
            runner.current_review(self.feature, role)
        with self.assertRaises(ValueError):
            runner.current_review(self.feature, "team")
        self.rejected("implement", role, ("--tasks", "T001"), agent=self.unexpected_dispatch)

    def test_missing_governance_rejects_review_before_dispatch(self):
        (self.feature / "backend/governance.json").unlink()
        self.rejected("review", "backend", agent=self.unexpected_dispatch)

    def test_malformed_governance_records_reject_review_before_dispatch(self):
        records = [
            "{ malformed",
            "[]",
            json.dumps({"schema_version": "1.0", "repositories": ["fictional-backend"]}),
            json.dumps({"schema_version": "0.9", "repositories": ["fictional-backend"],
                        "no_repository_reason": ""}),
            json.dumps({"schema_version": "1.0", "repositories": "fictional-backend",
                        "no_repository_reason": ""}),
            json.dumps({"schema_version": "1.0", "repositories": ["fictional-backend"],
                        "no_repository_reason": "", "unexpected": True}),
        ]
        for content in records:
            with self.subTest(content=content):
                self.write("backend/governance.json", content)
                self.rejected("review", "backend", agent=self.unexpected_dispatch)

    def test_duplicate_target_directories_are_rejected(self):
        self.governance(repositories=["fictional-backend", "fictional-backend"])
        self.rejected("review", "backend", agent=self.unexpected_dispatch)

    def test_noncanonical_absolute_parent_and_missing_targets_are_rejected(self):
        targets = ["../outside", "fictional-backend/../fictional-qa", ".",
                   "fictional-backend/", "fictional-backend//module", "missing-project",
                   str(self.root / "fictional-backend"), "fictional-backend\\module",
                   "workspace:fictional-backend"]
        for target in targets:
            with self.subTest(target=target):
                self.governance(repositories=[target])
                self.rejected("review", "backend", agent=self.unexpected_dispatch)

    def test_file_target_is_rejected(self):
        self.governance(repositories=["fictional-backend/AGENTS.md"])
        self.rejected("review", "backend", agent=self.unexpected_dispatch)

    def test_target_directory_symlink_is_rejected(self):
        (self.root / "linked-project").symlink_to(self.root / "fictional-backend", target_is_directory=True)
        self.governance(repositories=["linked-project"])
        self.rejected("review", "backend", agent=self.unexpected_dispatch)

    def test_target_agents_symlink_is_rejected(self):
        target = self.root / "fictional-backend/AGENTS.md"
        target.unlink()
        target.symlink_to(self.root / "fictional-qa/AGENTS.md")
        self.rejected("review", "backend", agent=self.unexpected_dispatch)

    def test_empty_targets_require_a_real_reason(self):
        for reason in ("", "   "):
            with self.subTest(reason=reason):
                self.governance(repositories=[], reason=reason)
                self.rejected("review", "backend", agent=self.unexpected_dispatch)

    def test_empty_targets_with_reason_keep_workspace_governance_binding(self):
        self.governance(repositories=[], reason="Documentation only; no target project is changed. " + SIMULATION)
        self.reconcile()
        receipt = self.review("backend")
        fingerprint = receipt["fingerprint"]
        self.assertIn("AGENTS.md", fingerprint["workspace_inputs"])
        self.assertIn(".specify/memory/constitution.md", fingerprint["workspace_inputs"])
        self.assertIn("backend/governance.json", fingerprint["inputs"])
        self.assertNotIn("fictional-backend/AGENTS.md", fingerprint["workspace_inputs"])

    def test_nonempty_targets_do_not_accept_no_repository_reason(self):
        self.governance(reason="A contradictory exemption")
        self.rejected("review", "backend", agent=self.unexpected_dispatch)

    def test_project_agents_change_invalidates_role_and_team(self):
        self.approve()
        self.write_root("fictional-backend/AGENTS.md", "# A changed applicable project rule\n" + SIMULATION)
        self.assert_stale()
        runner.current_review(self.feature, "frontend")

    def test_project_agents_deletion_invalidates_role_and_team(self):
        self.approve()
        (self.root / "fictional-backend/AGENTS.md").unlink()
        self.assert_stale()

    def test_project_agents_addition_invalidates_role_and_team(self):
        (self.root / "fictional-backend/AGENTS.md").unlink()
        self.approve()
        self.write_root("fictional-backend/AGENTS.md", "# Newly introduced project rule\n" + SIMULATION)
        self.assert_stale()

    def test_module_ancestor_governance_change_addition_and_deletion_are_bound(self):
        self.write_root("fictional-backend/module/src/entry.txt", SIMULATION)
        self.governance(repositories=["fictional-backend/module/src"])
        self.reconcile()
        self.approve()
        self.write_root("fictional-backend/module/AGENTS.md", "# Newly introduced module rule\n" + SIMULATION)
        self.assert_stale()
        self.review("backend")
        self.review("team")
        self.write_root("fictional-backend/module/AGENTS.md", "# Modified module rule\n" + SIMULATION)
        self.assert_stale()
        self.review("backend")
        self.review("team")
        (self.root / "fictional-backend/module/AGENTS.md").unlink()
        self.assert_stale()

    def test_unrelated_project_rules_do_not_invalidate_current_reviews(self):
        self.approve()
        before = runner.current_review(self.feature, "team")
        self.write_root("unrelated-project/AGENTS.md", "# Unrelated rules\n" + SIMULATION)
        self.assertEqual(before, runner.current_review(self.feature, "team"))
        result, dispatch, _ = self.invoke("implement", "backend", ("--tasks", "T001"), execute=False)
        self.assertEqual(result, 0)
        dispatch.assert_not_called()

    def test_governance_check_requires_each_registered_input_evidence(self):
        def incomplete(record):
            record["checks"]["governance"]["evidence"].remove("workspace:fictional-backend/AGENTS.md")

        self.rejected("review", "backend", agent=self.review_agent("backend", incomplete))
        self.assertFalse(self.review_paths("backend")["receipt"].exists())

    def test_governance_check_requires_registration_evidence(self):
        def incomplete(record):
            record["checks"]["governance"]["evidence"].remove("backend/governance.json")

        self.rejected("review", "backend", agent=self.review_agent("backend", incomplete))
        self.assertFalse(self.review_paths("backend")["receipt"].exists())

    def test_governance_change_during_review_cannot_register_success(self):
        def alter_input():
            self.write_root("fictional-backend/AGENTS.md", "# Changed during review\n" + SIMULATION)

        self.rejected("review", "backend", agent=self.review_agent("backend", extra_write=alter_input))
        self.assertFalse(self.review_paths("backend")["receipt"].exists())

    def test_plan_restoring_same_governance_preserves_valid_task_association(self):
        (self.feature / "backend/governance.json").unlink()

        def planned(command, **kwargs):
            self.assertEqual(workflow_inputs(command)["stage"], "plan")
            self.governance()
            return subprocess.CompletedProcess(command, 0)

        result, dispatch, output = self.invoke("plan", "backend", agent=planned)
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        baseline = runner.read_json(self.feature / f"backend/{runner.BASELINE}")
        self.assertEqual(baseline["tasks_plan"], baseline["plan"])

    def test_plan_can_coordinate_existing_governance_registration(self):
        self.write_root("fictional-backend/module/AGENTS.md", "# Module rules\n" + SIMULATION)

        def planned(command, **kwargs):
            self.governance(repositories=["fictional-backend/module"])
            return subprocess.CompletedProcess(command, 0)

        result, dispatch, output = self.invoke("plan", "backend", agent=planned)
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        self.assertEqual(runner.gates.read_json(self.feature / "backend/governance.json")["repositories"],
                         ["fictional-backend/module"])

    def test_successful_plan_without_governance_cannot_record_baseline(self):
        path = self.feature / "backend/governance.json"
        path.unlink()
        before = (self.feature / f"backend/{runner.BASELINE}").read_bytes()
        self.rejected("plan", "backend", agent=lambda command, **kwargs: subprocess.CompletedProcess(command, 0))
        self.assertEqual(before, (self.feature / f"backend/{runner.BASELINE}").read_bytes())

    def test_changed_registration_requires_plan_then_tasks_before_new_review(self):
        self.approve()
        self.write_root("fictional-backend/module/AGENTS.md", "# Module rules\n" + SIMULATION)
        self.governance(repositories=["fictional-backend/module"])
        for stage in ("tasks", "review", "implement"):
            with self.subTest(stage=stage):
                arguments = ("--tasks", "T001") if stage == "implement" else ()
                self.rejected(stage, "backend", arguments, agent=self.unexpected_dispatch)

        def completed(command, **kwargs):
            return subprocess.CompletedProcess(command, 0)

        result, _, output = self.invoke("plan", "backend", agent=completed)
        self.assertEqual(result, 0, output)
        self.rejected("review", "backend", agent=self.unexpected_dispatch)
        result, _, output = self.invoke("tasks", "backend", agent=completed)
        self.assertEqual(result, 0, output)
        self.review("backend")
        self.review("team")
        result, dispatch, output = self.invoke("implement", "backend", ("--tasks", "T001"), execute=False)
        self.assertEqual(result, 0, output)
        dispatch.assert_not_called()

    def test_tasks_converge_and_implement_cannot_change_governance_registration(self):
        original = (self.feature / "backend/governance.json").read_bytes()
        for stage in ("tasks", "converge", "implement"):
            with self.subTest(stage=stage):
                (self.feature / "backend/governance.json").write_bytes(original)
                self.approve()

                def tamper(command, **kwargs):
                    self.governance(repositories=[], reason="Improper stage mutation. " + SIMULATION)
                    return subprocess.CompletedProcess(command, 0)

                arguments = ("--tasks", "T001") if stage == "implement" else ()
                self.rejected(stage, "backend", arguments, agent=tamper)

    def test_legacy_features_keep_no_registration_requirement(self):
        self.write_root(LEGACY, json.dumps({"schema_version": "1.0",
                                         "feature_directories": ["specs/001-strict"]}))
        for role in ("frontend", "backend", "qa"):
            (self.feature / role / "governance.json").unlink()
            runner.record_baseline(self.feature, role, "plan")
            runner.record_baseline(self.feature, role, "tasks")

        def legacy(command, **kwargs):
            self.assertEqual(workflow_inputs(command)["gate_mode"], "legacy")
            return subprocess.CompletedProcess(command, 0)

        result, dispatch, output = self.invoke("implement", "backend", ("--tasks", "T001"), agent=legacy)
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        self.assertFalse((self.feature / "backend/governance.json").exists())

    def test_valid_and_rejected_previews_never_write_inputs_or_receipts(self):
        self.approve()
        before = {path.relative_to(self.root).as_posix(): path.read_bytes()
                  for path in self.root.rglob("*") if path.is_file()}
        result, dispatch, output = self.invoke("implement", "backend", ("--tasks", "T001"), execute=False)
        self.assertEqual(result, 0, output)
        dispatch.assert_not_called()
        self.assertEqual(before, {path.relative_to(self.root).as_posix(): path.read_bytes()
                                  for path in self.root.rglob("*") if path.is_file()})
        (self.feature / "backend/governance.json").unlink()
        before = {path.relative_to(self.root).as_posix(): path.read_bytes()
                  for path in self.root.rglob("*") if path.is_file()}
        with self.assertRaises(SystemExit) as error:
            self.invoke("review", "backend", execute=False)
        self.assertEqual(error.exception.code, 2)
        self.assertEqual(before, {path.relative_to(self.root).as_posix(): path.read_bytes()
                                  for path in self.root.rglob("*") if path.is_file()})


class RequirementsQualityTests(StrictFixture):
    def create_checklists(self):
        self.write("checklists/requirements.md", "# Shared reviewer checklist\n- [ ] CHK001 Advisory wording follow-up.\n" + SIMULATION)
        self.write("backend/checklists/design.md", "# Backend reviewer checklist\n- [ ] CHK002 Unrelated future work.\n" + SIMULATION)

    def unexpected_dispatch(self, *args, **kwargs):
        self.fail("Stale checklist decisions must reject dependent work before dispatch")

    def assert_stale(self, roles):
        for role in roles:
            with self.subTest(role=role):
                with self.assertRaises(ValueError):
                    runner.current_review(self.feature, role)
        with self.assertRaises(ValueError):
            runner.current_review(self.feature, "team")
        self.rejected("implement", roles[0], ("--tasks", "T001"), agent=self.unexpected_dispatch)

    def test_shared_checklist_addition_invalidates_all_roles_and_team(self):
        self.approve()
        self.write("checklists/new-requirement.md", "- [ ] CHK003 明确阻塞 FR-001: acceptance meaning unresolved.\n" + SIMULATION)
        self.assert_stale(["frontend", "backend", "qa"])

    def test_shared_checklist_content_change_invalidates_all_roles_and_team(self):
        self.create_checklists()
        self.approve()
        self.write("checklists/requirements.md", "- [ ] CHK001 明确阻塞 FR-001: new requirement risk.\n" + SIMULATION)
        self.assert_stale(["frontend", "backend", "qa"])

    def test_shared_checklist_deletion_invalidates_all_roles_and_team(self):
        self.create_checklists()
        self.approve()
        (self.feature / "checklists/requirements.md").unlink()
        self.assert_stale(["frontend", "backend", "qa"])

    def test_checklist_checkbox_changes_are_review_judgments_and_invalidate_reviews(self):
        self.create_checklists()
        self.approve()
        path = self.feature / "checklists/requirements.md"
        path.write_text(path.read_text(encoding="utf-8").replace("[ ]", "[x]"), encoding="utf-8")
        self.assert_stale(["frontend", "backend", "qa"])

    def test_role_checklist_change_invalidates_its_role_and_team_only(self):
        self.create_checklists()
        self.approve()
        unaffected = {role: runner.current_review(self.feature, role) for role in ("frontend", "qa")}
        self.write("backend/checklists/design.md", "- [ ] CHK002 Changed backend requirement.\n" + SIMULATION)
        self.assert_stale(["backend"])
        for role, receipt in unaffected.items():
            self.assertEqual(receipt, runner.current_review(self.feature, role))

    def test_team_review_fingerprint_covers_shared_and_development_role_checklists(self):
        self.create_checklists()
        self.write("frontend/checklists/ui.md", "- [ ] CHK004 UI design review.\n" + SIMULATION)
        self.write("qa/checklists/test.md", "- [ ] CHK005 Test quality review.\n" + SIMULATION)
        self.approve()
        fingerprint = runner.current_review(self.feature, "team")["fingerprint"]
        expected = ["backend/checklists/design.md", "checklists/requirements.md",
                    "frontend/checklists/ui.md"]
        self.assertEqual(fingerprint["checklists"], expected)
        for relative in expected:
            self.assertEqual(fingerprint["inputs"][relative], runner.gates.input_digest(self.feature / relative))
        role_fingerprint = runner.current_review(self.feature, "backend")["fingerprint"]
        self.assertEqual(role_fingerprint["checklists"], expected[:2])

    def test_missing_requirements_quality_check_is_rejected(self):
        self.create_checklists()

        def incomplete(record):
            del record["checks"]["requirements_quality"]

        self.rejected("review", "backend", agent=self.review_agent("backend", incomplete))
        self.assertFalse(self.review_paths("backend")["receipt"].exists())

    def test_requirements_quality_evidence_must_cover_shared_and_role_checklists(self):
        self.create_checklists()
        for relative in ("checklists/requirements.md", "backend/checklists/design.md"):
            with self.subTest(relative=relative):
                def incomplete(record):
                    record["checks"]["requirements_quality"]["evidence"].remove(relative)

                self.rejected("review", "backend", agent=self.review_agent("backend", incomplete))
                self.assertFalse(self.review_paths("backend")["receipt"].exists())

    def test_team_quality_check_cannot_omit_another_required_role_checklist(self):
        self.create_checklists()
        self.write("frontend/checklists/ui.md", "- [ ] CHK005 UI exit conditions.\n" + SIMULATION)
        for role in ("frontend", "backend", "qa"):
            self.review(role)

        def incomplete(record):
            record["checks"]["requirements_quality"]["evidence"].remove("frontend/checklists/ui.md")

        self.rejected("review", "team", agent=self.review_agent("team", incomplete))
        self.assertFalse(self.review_paths("team")["receipt"].exists())

    def test_explicit_failed_quality_check_blocks_even_without_findings(self):
        self.create_checklists()

        def blocking(record):
            record["checks"]["requirements_quality"].update({"status": "failed", "reason": "Relevant explicit gate remains unresolved."})
            record["conclusion"] = "blocked"

        result, dispatch, output = self.invoke("review", "backend", agent=self.review_agent("backend", blocking))
        self.assertEqual(result, 1, output)
        self.assertEqual(dispatch.call_count, 1)
        self.assertFalse(runner.read_json(self.review_paths("backend")["receipt"])["passed"])

    def test_low_severity_explicit_blocking_checklist_finding_blocks(self):
        self.create_checklists()

        def blocking(record):
            record["findings"] = [{"id": "CHK-RISK-001", "severity": "LOW", "blocking": True,
                                   "summary": "Related explicit requirement blocker.",
                                   "evidence": ["checklists/requirements.md"]}]
            record["conclusion"] = "blocked"

        result, _, output = self.invoke("review", "backend", agent=self.review_agent("backend", blocking))
        self.assertEqual(result, 1, output)
        self.assertFalse(runner.read_json(self.review_paths("backend")["receipt"])["passed"])

    def test_ordinary_unchecked_advisory_items_do_not_automatically_block(self):
        self.create_checklists()
        self.approve()
        original = (self.feature / "checklists/requirements.md").read_bytes()
        result, _, output = self.invoke("implement", "backend", ("--tasks", "T001"),
                                      agent=lambda command, **kwargs: subprocess.CompletedProcess(command, 0))
        self.assertEqual(result, 0, output)
        self.assertEqual(original, (self.feature / "checklists/requirements.md").read_bytes())

    def test_unchanged_reviewer_exception_can_be_used_without_checking_the_item(self):
        content = "- [ ] CHK001 FR-001 explicit blocker; reviewer Alice approved an exception for offline documentation-only task T001.\n" + SIMULATION
        self.write("checklists/requirements.md", content)

        def reviewed_exception(record):
            record["checks"]["requirements_quality"]["reason"] = "Applicable documented reviewer exception is unchanged; the item remains unchecked."

        self.review("backend", reviewed_exception)
        self.review("frontend", reviewed_exception)
        self.review("qa", reviewed_exception)
        self.review("team", reviewed_exception)
        result, dispatch, output = self.invoke("implement", "backend", ("--tasks", "T001"), execute=False)
        self.assertEqual(result, 0, output)
        dispatch.assert_not_called()
        self.assertEqual(content, (self.feature / "checklists/requirements.md").read_text(encoding="utf-8"))

    def test_quality_check_without_checklists_can_record_not_applicable_with_reason(self):
        def inapplicable(record):
            record["checks"]["requirements_quality"].update({"status": "not_applicable",
                                                            "reason": "No reviewer checklist exists in this fictional feature."})

        receipt = self.review("backend", inapplicable)
        self.assertTrue(receipt["passed"])
        self.assertEqual(receipt["fingerprint"]["checklists"], [])

    def test_quality_not_applicable_does_not_waive_bound_evidence(self):
        self.create_checklists()

        def incomplete(record):
            record["checks"]["requirements_quality"] = {"status": "not_applicable", "reason": "Claimed exemption.",
                                                        "evidence": ["spec.md"]}

        self.rejected("review", "backend", agent=self.review_agent("backend", incomplete))

    def test_nested_checklists_are_bound_and_empty_or_invalid_paths_are_rejected(self):
        self.write("checklists/nested/acceptance.md", "- [ ] CHK006 Nested quality review.\n" + SIMULATION)
        receipt = self.review("backend")
        self.assertIn("checklists/nested/acceptance.md", receipt["fingerprint"]["checklists"])
        self.write("backend/checklists/empty.md", "")
        self.rejected("review", "backend", agent=self.unexpected_dispatch)

    def test_checklist_directory_as_file_and_symlinks_are_rejected(self):
        self.write("checklists", "Not a directory. " + SIMULATION)
        self.rejected("review", "backend", agent=self.unexpected_dispatch)
        (self.feature / "checklists").unlink()
        (self.feature / "checklists").symlink_to(self.feature / "contracts", target_is_directory=True)
        self.rejected("review", "backend", agent=self.unexpected_dispatch)

    def test_checklist_change_during_review_cannot_register_success(self):
        self.create_checklists()

        def alter_input():
            self.write("checklists/requirements.md", "- [ ] CHK001 Changed during review.\n" + SIMULATION)

        self.rejected("review", "backend", agent=self.review_agent("backend", extra_write=alter_input))
        self.assertFalse(self.review_paths("backend")["receipt"].exists())

    def test_implementation_cannot_rewrite_reviewer_checklist(self):
        self.create_checklists()
        self.approve()

        def improperly_check(command, **kwargs):
            self.write("checklists/requirements.md", "- [x] CHK001 Illegitimate implementation mark.\n" + SIMULATION)
            return subprocess.CompletedProcess(command, 0)

        self.rejected("implement", "backend", ("--tasks", "T001"), agent=improperly_check)
        self.assert_stale(["frontend", "backend", "qa"])

    def test_plan_tasks_converge_and_implement_cannot_rewrite_shared_or_role_checklists(self):
        self.create_checklists()
        self.approve()
        for relative in ("checklists/requirements.md", "backend/checklists/design.md"):
            original = (self.feature / relative).read_bytes()
            for stage in ("plan", "tasks", "converge", "implement"):
                with self.subTest(relative=relative, stage=stage):
                    (self.feature / relative).write_bytes(original)

                    def tamper(command, **kwargs):
                        self.write(relative, "- [x] CHK001 Improper stage-generated review marker.\n" + SIMULATION)
                        return subprocess.CompletedProcess(command, 0)

                    arguments = ("--tasks", "T001") if stage == "implement" else ()
                    self.rejected(stage, "backend", arguments, agent=tamper)
            (self.feature / relative).write_bytes(original)

    def test_qa_not_applicable_preserves_but_excludes_historical_qa_checklists(self):
        runner.gates.configure_gates(self.root, self.feature, "not_applicable", SIMULATION, "Offline alternative check.")
        self.accept()
        for role in ("frontend", "backend"):
            runner.record_baseline(self.feature, role, "plan")
            runner.record_baseline(self.feature, role, "tasks")
        self.write("qa/checklists/historical.md", "# Preserve independent historical QA content\n" + SIMULATION)
        self.review("frontend")
        self.review("backend")
        self.review("team")
        before = runner.current_review(self.feature, "team")
        self.write("qa/checklists/historical.md", "# Historical QA annotation\n" + SIMULATION)
        self.assertEqual(before, runner.current_review(self.feature, "team"))
        self.assertTrue((self.feature / "qa/checklists/historical.md").exists())

    def test_checklist_previews_are_read_only(self):
        self.create_checklists()
        self.approve()
        before = {path.relative_to(self.root).as_posix(): path.read_bytes()
                  for path in self.root.rglob("*") if path.is_file()}
        result, dispatch, output = self.invoke("implement", "backend", ("--tasks", "T001"), execute=False)
        self.assertEqual(result, 0, output)
        dispatch.assert_not_called()
        self.assertEqual(before, {path.relative_to(self.root).as_posix(): path.read_bytes()
                                  for path in self.root.rglob("*") if path.is_file()})

    def test_native_workflow_binds_shared_and_role_checklists_in_actual_implementation_args(self):
        executable = shutil.which("specify")
        if executable is None:
            self.skipTest("Native Spec Kit CLI is unavailable for parameter-binding verification")
        interpreter = shlex.split(Path(executable).resolve().read_text(encoding="utf-8").splitlines()[0][2:])
        self.assertTrue(interpreter)
        self.create_checklists()
        native_script = """
import json
from pathlib import Path
import sys
from unittest.mock import patch
from specify_cli.workflows.base import StepContext
from specify_cli.workflows.engine import WorkflowEngine, validate_workflow
from specify_cli.workflows.step.command import CommandStep

record = json.load(sys.stdin)
engine = WorkflowEngine(Path(record['root']))
definition = engine.load_workflow(Path(record['workflow']))
errors = validate_workflow(definition)
assert not errors, errors
inputs = engine._resolve_inputs(definition, record['inputs'])
context = StepContext(inputs=inputs, project_root=record['root'],
                      workflow_dir=str(Path(record['workflow']).parent),
                      default_integration=definition.default_integration)
step = definition.steps[0]['cases']['implement'][0]
with patch.object(CommandStep, '_try_dispatch', return_value={'exit_code': 0, 'stdout': '', 'stderr': ''}) as dispatch:
    result = CommandStep().execute(step, context)
    arguments = dispatch.call_args.args
assert result.status.value == 'completed', result.error
print(json.dumps({'command': arguments[0], 'args': arguments[3]}, ensure_ascii=False))
"""
        for mode in ("strict", "legacy"):
            if mode == "strict":
                self.approve()
            else:
                self.write_root(LEGACY, json.dumps({"schema_version": "1.0",
                                                 "feature_directories": ["specs/001-strict"]}))
                for role in ("frontend", "backend", "qa"):
                    runner.record_baseline(self.feature, role, "plan")
                    runner.record_baseline(self.feature, role, "tasks")
            for role in ("frontend", "backend", "qa"):
                with self.subTest(mode=mode, role=role):
                    captured = {}

                    def simulated(command, **kwargs):
                        captured.update(workflow_inputs(command))
                        return subprocess.CompletedProcess(command, 0)

                    result, _, output = self.invoke("implement", role, ("--tasks", "T001"), agent=simulated)
                    self.assertEqual(result, 0, output)
                    payload = {"root": str(self.root), "workflow": str(runner.TEAM_DIR / "workflow.yml"), "inputs": captured}
                    native = subprocess.run([*interpreter, "-B", "-c", native_script],
                                            input=json.dumps(payload), text=True, capture_output=True, timeout=30)
                    self.assertEqual(native.returncode, 0, native.stderr)
                    actual = json.loads(native.stdout)
                    self.assertEqual(actual["command"], "speckit.implement")
                    self.assertIn(str(self.feature / "checklists") + "/", actual["args"])
                    self.assertIn(str(self.feature / role / "checklists") + "/", actual["args"])
                    self.assertIn("未勾选本身不阻塞", actual["args"])
                    self.assertIn("有效人工例外", actual["args"])
                    self.assertIn("不替评审人勾选", actual["args"])
                    self.assertIn("编号=T001", actual["args"])
                    self.assertNotIn("{{", actual["args"])
