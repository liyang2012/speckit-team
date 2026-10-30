"""Shared coordination naming, compatibility and binding regressions.

Every feature and dispatch is fictional and isolated. Native Workflow checks
replace its dispatch hooks; they never start an AI, Git or an external client.
"""

import hashlib
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import unittest
from unittest.mock import patch

from test_gates import LEGACY, SIMULATION, StrictFixture, runner, workflow_inputs


class CoordinationTests(StrictFixture):
    def tree(self):
        return {str(path.relative_to(self.root)): path.read_bytes()
                for path in self.root.rglob("*") if path.is_file()}

    def choose(self, name="coordination.md", mode="strict"):
        selected = runner.coordination_path(self.feature)
        if selected.name != name:
            selected.rename(self.feature / name)
        if mode == "legacy":
            self.write_root(LEGACY, json.dumps({"schema_version": "1.0",
                                             "feature_directories": ["specs/001-strict"]}))
        else:
            legacy = self.root / LEGACY
            if legacy.exists():
                legacy.unlink()
        self.accept()
        for role in ("frontend", "backend", "qa"):
            runner.record_baseline(self.feature, role, "plan")
            runner.record_baseline(self.feature, role, "tasks")

    def contracts_agent(self, mutate=None):
        def simulated(command, **kwargs):
            inputs = workflow_inputs(command)
            path = Path(inputs["coordination_file"])
            self.assertEqual(path.parent, self.feature)
            path.write_text("# Fictional coordination\n" + SIMULATION, encoding="utf-8")
            if mutate:
                mutate()
            return subprocess.CompletedProcess(command, 0)
        return simulated

    def test_new_fixture_has_coordination_and_unchanged_role_plan_paths(self):
        self.assertEqual(runner.coordination_path(self.feature), self.feature / "coordination.md")
        self.assertFalse((self.feature / "plan.md").exists())
        for role in ("frontend", "backend", "qa"):
            self.assertTrue((self.feature / role / "plan.md").is_file())
            self.assertFalse((self.feature / role / "coordination.md").exists())

    def test_absent_shared_file_selects_new_path_only_for_optional_resolution(self):
        (self.feature / "coordination.md").unlink()
        self.assertEqual(runner.coordination_path(self.feature, required=False), self.feature / "coordination.md")
        with self.assertRaises(ValueError):
            runner.coordination_path(self.feature)

    def test_new_contract_generation_passes_actual_coordination_path(self):
        (self.feature / "coordination.md").unlink()
        roles_before = {role: (self.feature / role / "plan.md").read_bytes()
                        for role in ("frontend", "backend", "qa")}
        result, dispatch, output = self.invoke("contracts", agent=self.contracts_agent())
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        inputs = workflow_inputs(dispatch.call_args.args[0])
        self.assertEqual(inputs["coordination_file"], str(self.feature / "coordination.md"))
        self.assertFalse((self.feature / "plan.md").exists())
        for role, content in roles_before.items():
            self.assertEqual((self.feature / role / "plan.md").read_bytes(), content)

    def test_new_contract_preview_has_actual_path_and_no_writes(self):
        (self.feature / "coordination.md").unlink()
        before = self.tree()
        result, dispatch, output = self.invoke("contracts", execute=False)
        self.assertEqual(result, 0, output)
        self.assertIn(str(self.feature / "coordination.md"), output)
        self.assertEqual(dispatch.call_count, 0)
        self.assertEqual(self.tree(), before)

    def test_legacy_filename_fallback_is_independent_of_gate_mode(self):
        for mode in ("strict", "legacy"):
            with self.subTest(mode=mode):
                self.choose("plan.md", mode)
                before = self.tree()
                shared = runner.shared_fingerprint(self.feature)
                self.assertIn("plan.md", shared)
                self.assertNotIn("coordination.md", shared)
                self.assertEqual(runner.coordination_path(self.feature), self.feature / "plan.md")
                self.assertEqual(runner.accepted_fingerprint(self.feature), shared)
                runner.validate_scope(self.root, str(self.feature), "tasks", "backend", [])
                self.assertEqual(self.tree(), before)
                self.assertFalse((self.feature / "coordination.md").exists())

    def test_existing_legacy_approval_hashes_are_preserved_exactly(self):
        self.choose("plan.md", "legacy")
        expected = {name: runner.digest(self.feature / name)
                    for name in ("spec.md", "plan.md", "contracts/README.md", "contracts/openapi.yaml")}
        receipt = runner.read_json(self.feature / runner.RECEIPT)
        receipt["files"] = expected
        self.write_json(runner.RECEIPT, receipt)
        for role in ("frontend", "backend", "qa"):
            baseline = runner.read_json(self.feature / role / runner.BASELINE)
            baseline["shared"] = expected
            self.write_json(f"{role}/{runner.BASELINE}", baseline)
        original = (self.feature / runner.RECEIPT).read_bytes()
        self.assertEqual(runner.shared_fingerprint(self.feature, normalized=False), expected)
        self.assertEqual(runner.accepted_fingerprint(self.feature), expected)
        result, dispatch, output = self.invoke("implement", "backend", ("--tasks", "T001"), execute=False)
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 0)
        self.assertEqual((self.feature / runner.RECEIPT).read_bytes(), original)
        self.assertFalse((self.feature / "coordination.md").exists())

    def test_old_contract_generation_updates_selected_old_file_without_migration(self):
        for mode in ("strict", "legacy"):
            with self.subTest(mode=mode):
                self.choose("plan.md", mode)
                result, dispatch, output = self.invoke("contracts", agent=self.contracts_agent())
                self.assertEqual(result, 0, output)
                self.assertEqual(workflow_inputs(dispatch.call_args.args[0])["coordination_file"], str(self.feature / "plan.md"))
                self.assertFalse((self.feature / "coordination.md").exists())

    def test_two_shared_files_are_ambiguous_in_both_gate_modes(self):
        for mode in ("strict", "legacy"):
            self.choose("coordination.md", mode)
            self.write("plan.md", "# Independent human plan\n" + SIMULATION)
            for required in (True, False):
                with self.subTest(mode=mode, required=required), self.assertRaises(ValueError):
                    runner.coordination_path(self.feature, required=required)
            with self.assertRaises(ValueError):
                runner.shared_fingerprint(self.feature)
            (self.feature / "plan.md").unlink()

    def test_ambiguous_preview_and_execution_reject_before_any_write_or_dispatch(self):
        self.write("plan.md", "# Human-owned conflicting plan\n" + SIMULATION)
        for execute in (False, True):
            for stage, extra in (("contracts", ()), ("accept-contracts", ("--reviewer", "frontend=F", "--reviewer", "backend=B")),
                                 ("configure-gates", ("--qa", "required")), ("plan", ())):
                role = "backend" if stage == "plan" else "team"
                with self.subTest(execute=execute, stage=stage):
                    before = self.tree()
                    with self.assertRaises(SystemExit) as rejected:
                        self.invoke(stage, role, extra, execute=execute)
                    self.assertEqual(rejected.exception.code, 2)
                    self.assertEqual(self.tree(), before)

    def test_filename_and_body_are_both_bound_in_shared_fingerprint(self):
        original = runner.shared_fingerprint(self.feature)
        content = (self.feature / "coordination.md").read_bytes()
        (self.feature / "coordination.md").rename(self.feature / "plan.md")
        renamed = runner.shared_fingerprint(self.feature)
        self.assertEqual(renamed["plan.md"], runner.gates.input_digest(self.feature / "plan.md"))
        self.assertNotEqual(original, renamed)
        self.write("plan.md", content.decode("utf-8") + "\nChanged responsibility\n")
        self.assertNotEqual(runner.shared_fingerprint(self.feature), renamed)

    def test_shared_body_change_invalidates_approval_and_role_baseline(self):
        self.write("coordination.md", "# Changed handoff responsibility\n" + SIMULATION)
        with self.assertRaises(ValueError):
            runner.accepted_fingerprint(self.feature)
        self.accept()
        with self.assertRaises(ValueError):
            runner.validate_scope(self.root, str(self.feature), "tasks", "backend", [])

    def test_shared_rename_invalidates_approval_and_role_baseline(self):
        (self.feature / "coordination.md").rename(self.feature / "plan.md")
        with self.assertRaises(ValueError):
            runner.accepted_fingerprint(self.feature)
        self.accept()
        with self.assertRaises(ValueError):
            runner.validate_scope(self.root, str(self.feature), "tasks", "backend", [])

    def test_shared_change_and_rename_invalidate_role_and_team_reviews(self):
        self.approve()
        path = self.feature / "coordination.md"
        content = path.read_bytes()
        self.write("coordination.md", content.decode("utf-8") + "\nChanged responsibility\n")
        for role in ("backend", "team"):
            with self.subTest(mutation="body", role=role), self.assertRaises(ValueError):
                runner.current_review(self.feature, role)
        path.write_bytes(content)
        runner.current_review(self.feature, "team")
        path.rename(self.feature / "plan.md")
        for role in ("backend", "team"):
            with self.subTest(mutation="name", role=role), self.assertRaises(ValueError):
                runner.current_review(self.feature, role)

    def test_reconfirmed_rename_still_requires_new_role_and_team_review(self):
        self.approve()
        (self.feature / "coordination.md").rename(self.feature / "plan.md")
        self.accept()
        for role in ("frontend", "backend", "qa"):
            runner.record_baseline(self.feature, role, "plan")
            runner.record_baseline(self.feature, role, "tasks")
        self.rejected("implement", "backend", ("--tasks", "T001"))
        with self.assertRaises(ValueError):
            runner.current_review(self.feature, "backend")
        with self.assertRaises(ValueError):
            runner.current_review(self.feature, "team")

    def test_role_stages_cannot_modify_shared_body(self):
        before = (self.feature / "coordination.md").read_bytes()
        baseline = (self.feature / "backend" / runner.BASELINE).read_bytes()
        for stage in ("plan", "tasks", "converge"):
            def corrupt(command, **kwargs):
                self.write("coordination.md", before.decode("utf-8") + "\nUnauthorized role write\n")
                return subprocess.CompletedProcess(command, 0)
            with self.subTest(stage=stage):
                self.rejected(stage, "backend", agent=corrupt)
                self.assertEqual((self.feature / "backend" / runner.BASELINE).read_bytes(), baseline)
                (self.feature / "coordination.md").write_bytes(before)

    def test_review_cannot_modify_shared_body_or_create_old_alias(self):
        before = (self.feature / "coordination.md").read_bytes()
        for mutation in (lambda: self.write("coordination.md", "# Unauthorized review edit"),
                         lambda: self.write("plan.md", "# Unauthorized alias")):
            with self.subTest(mutation=mutation):
                self.rejected("review", "backend", agent=self.review_agent("backend", extra_write=mutation))
                self.assertFalse(self.review_paths("backend")["receipt"].exists())
                (self.feature / "coordination.md").write_bytes(before)
                if (self.feature / "plan.md").exists():
                    (self.feature / "plan.md").unlink()

    def test_implementation_cannot_modify_shared_input_or_register_success(self):
        self.approve()
        review_before = self.review_paths("backend")["receipt"].read_bytes()
        def corrupt(command, **kwargs):
            self.write("coordination.md", "# Unauthorized implementation edit" + SIMULATION)
            return subprocess.CompletedProcess(command, 0)
        self.rejected("implement", "backend", ("--tasks", "T001"), agent=corrupt)
        self.assertEqual(self.review_paths("backend")["receipt"].read_bytes(), review_before)

    def test_handoff_and_report_cannot_modify_shared_input_or_register_receipt(self):
        self.approve()
        self.mark("backend", "T001", "T002", "T003")
        self.write_json("backend/verification/handoff.json", self.handoff_record())
        self.write_json("qa/verification/test-results.json", self.report_record())
        original = (self.feature / "coordination.md").read_bytes()
        for stage, role, receipt in (("handoff", "backend", "handoff-receipt.json"),
                                     ("report", "qa", "test-report.json")):
            delegate = self.summary_agent(stage, role)
            def corrupt(command, delegate=delegate, **kwargs):
                result = delegate(command, **kwargs)
                self.write("coordination.md", "# Unauthorized summary-stage coordination change\n" + SIMULATION)
                return result
            with self.subTest(stage=stage):
                self.rejected(stage, role, agent=corrupt)
                self.assertFalse((self.feature / role / "verification" / receipt).exists())
                (self.feature / "coordination.md").write_bytes(original)

    def test_contracts_cannot_create_the_unselected_shared_alias(self):
        for name in ("coordination.md", "plan.md"):
            self.choose(name)
            alias = "plan.md" if name == "coordination.md" else "coordination.md"
            before = (self.feature / runner.RECEIPT).read_bytes()
            with self.subTest(name=name):
                self.rejected("contracts", agent=self.contracts_agent(lambda: self.write(alias, "# Unselected alias")))
                self.assertEqual((self.feature / runner.RECEIPT).read_bytes(), before)
            (self.feature / alias).unlink()

    def test_contracts_cannot_rename_the_selected_shared_file(self):
        for name in ("coordination.md", "plan.md"):
            self.choose(name)
            other = "plan.md" if name == "coordination.md" else "coordination.md"
            def rename(command, **kwargs):
                (self.feature / name).rename(self.feature / other)
                return subprocess.CompletedProcess(command, 0)
            with self.subTest(name=name):
                self.rejected("contracts", agent=rename)
            (self.feature / other).rename(self.feature / name)

    def test_missing_output_cannot_be_replaced_by_unselected_old_name(self):
        (self.feature / "coordination.md").unlink()
        def wrong(command, **kwargs):
            self.write("plan.md", "# Wrong old-name output\n" + SIMULATION)
            return subprocess.CompletedProcess(command, 0)
        self.rejected("contracts", agent=wrong)
        self.assertFalse((self.feature / "coordination.md").exists())

    def test_invalid_shared_directory_or_symlink_never_falls_back(self):
        content = (self.feature / "coordination.md").read_bytes()
        for kind in ("directory", "symlink"):
            (self.feature / "coordination.md").unlink()
            self.write("plan.md", content.decode("utf-8"))
            path = self.feature / "coordination.md"
            if kind == "directory":
                path.mkdir()
            else:
                path.symlink_to(self.feature / "plan.md")
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                runner.coordination_path(self.feature, required=False)
            if kind == "directory":
                path.rmdir()
            else:
                path.unlink()
            (self.feature / "plan.md").rename(path)

    def test_template_version_changes_only_changed_compositions(self):
        for mode in ("strict", "legacy"):
            for role in ("frontend", "backend", "qa"):
                self.assertEqual(runner.template_identity("plan", role, mode)["version"], "0.4.2")
                task_version = "0.5.1" if mode == "strict" else "0.3.0"
                self.assertEqual(runner.template_identity("tasks", role, mode)["version"], task_version)
            self.assertEqual(runner.template_identity("contracts", "team", mode)["version"], "0.4.4")
        self.assertEqual(runner.STRICT_TEMPLATE_VERSION, "0.5.1")

    def legacy_plan_baseline(self, role="backend", mode="legacy"):
        self.choose("plan.md", mode)
        path = self.feature / role / runner.BASELINE
        record = runner.read_json(path)
        record["plan_template"] = runner.legacy_plan_template_identity(role, mode)
        self.write_json(f"{role}/{runner.BASELINE}", record)
        return path, record

    def test_exact_old_plan_template_baseline_remains_usable_without_replan(self):
        for mode in ("strict", "legacy"):
            path, _ = self.legacy_plan_baseline(mode=mode)
            original = path.read_bytes()
            with self.subTest(mode=mode):
                runner.validate_scope(self.root, str(self.feature), "tasks", "backend", [])
                self.assertEqual(path.read_bytes(), original)
                self.assertFalse((self.feature / "coordination.md").exists())

    def test_new_filename_rejects_old_plan_template_identity(self):
        self.choose("coordination.md", "legacy")
        record = runner.read_json(self.feature / "backend" / runner.BASELINE)
        record["plan_template"] = runner.legacy_plan_template_identity("backend", "legacy")
        self.write_json(f"backend/{runner.BASELINE}", record)
        with self.assertRaises(ValueError):
            runner.validate_scope(self.root, str(self.feature), "tasks", "backend", [])

    def test_forged_old_plan_template_baseline_cannot_bypass_compatibility(self):
        _, original = self.legacy_plan_baseline()
        for field in ("version", "sha256", "sources"):
            record = json.loads(json.dumps(original))
            if field == "sources":
                record["plan_template"][field]["templates/backend/plan.md"] = "0" * 64
            else:
                record["plan_template"][field] = "forged"
            self.write_json(f"backend/{runner.BASELINE}", record)
            with self.subTest(field=field), self.assertRaises(ValueError):
                runner.validate_scope(self.root, str(self.feature), "tasks", "backend", [])

    def test_legacy_template_compatibility_requires_original_remaining_sources(self):
        _, record = self.legacy_plan_baseline()
        record["plan_template"]["sources"]["templates/frontend/plan.md"] = "0" * 64
        self.write_json(f"backend/{runner.BASELINE}", record)
        with self.assertRaises(ValueError):
            runner.validate_scope(self.root, str(self.feature), "tasks", "backend", [])

    def test_old_baseline_exception_rejects_further_common_template_changes(self):
        self.legacy_plan_baseline()
        bundle = self.root / "fictional-team-bundle"
        shutil.copytree(runner.TEAM_DIR, bundle)
        for relative in ("templates/common/plan.md", "compatibility/plan-template-0.3.0.md"):
            path = bundle / relative
            original = path.read_bytes()
            path.write_bytes(original + b"\nUnrelated future template change.\n")
            with self.subTest(relative=relative), patch.object(runner, "TEAM_DIR", bundle):
                with self.assertRaises(ValueError):
                    runner.validate_scope(self.root, str(self.feature), "tasks", "backend", [])
            path.write_bytes(original)

    def test_role_template_composition_remains_role_plan_specific(self):
        for role in ("frontend", "backend", "qa"):
            sources = runner.template_sources("plan", role, "strict")
            relative = [str(path.relative_to(runner.TEAM_DIR)) for path in sources]
            self.assertIn("templates/common/plan.md", relative)
            self.assertIn(f"templates/{role}/plan.md", relative)
            self.assertNotIn("templates/common/coordination-plan.md", relative)
            self.assertIn("coordination_file", runner.compose_template("plan", role, "strict"))
        contracts = [str(path.relative_to(runner.TEAM_DIR)) for path in runner.template_sources("contracts", "team", "strict")]
        self.assertIn("templates/common/coordination-plan.md", contracts)

    def test_actual_role_dispatch_passes_selected_path_for_all_stages(self):
        def capture(delegate=None):
            def simulated(command, **kwargs):
                inputs = workflow_inputs(command)
                self.assertEqual(inputs["coordination_file"], str(self.feature / "coordination.md"))
                self.assertEqual(inputs["execution_dir"], str(runner.execution_dir(self.feature, inputs["role"])))
                return delegate(command, **kwargs) if delegate else subprocess.CompletedProcess(command, 0)
            return simulated
        for stage in ("plan", "tasks", "converge"):
            result, dispatch, output = self.invoke(stage, "backend", agent=capture())
            self.assertEqual(result, 0, output)
            self.assertEqual(dispatch.call_count, 1)
        for role in ("frontend", "backend", "qa", "team"):
            result, _, output = self.invoke("review", role, agent=capture(self.review_agent(role)))
            self.assertEqual(result, 0, output)
        result, _, output = self.invoke("implement", "backend", ("--tasks", "T001"), agent=capture())
        self.assertEqual(result, 0, output)
        self.mark("backend", "T001", "T002", "T003")
        self.write_json("backend/verification/handoff.json", self.handoff_record())
        result, _, output = self.invoke("handoff", "backend", agent=capture(self.summary_agent("handoff", "backend")))
        self.assertEqual(result, 0, output)
        self.write_json("qa/verification/test-results.json", self.report_record())
        result, _, output = self.invoke("report", "qa", agent=capture(self.summary_agent("report", "qa")))
        self.assertEqual(result, 0, output)

    def test_native_workflow_resolves_selected_shared_path_in_every_branch(self):
        executable = shutil.which("specify")
        if executable is None:
            self.skipTest("Native Spec Kit CLI unavailable for actual parameter binding")
        interpreter = shlex.split(Path(executable).resolve().read_text(encoding="utf-8").splitlines()[0][2:])
        script = """
import json
from pathlib import Path
import sys
from unittest.mock import patch
from specify_cli.workflows.base import StepContext
from specify_cli.workflows.engine import WorkflowEngine, validate_workflow
from specify_cli.workflows.step.command import CommandStep
from specify_cli.workflows.step.prompt import PromptStep
record = json.load(sys.stdin)
engine = WorkflowEngine(Path(record['root']))
definition = engine.load_workflow(Path(record['workflow']))
assert not validate_workflow(definition), validate_workflow(definition)
results = []
for sample in record['samples']:
    inputs = engine._resolve_inputs(definition, sample)
    context = StepContext(inputs=inputs, project_root=record['root'],
                          workflow_dir=str(Path(record['workflow']).parent),
                          default_integration=definition.default_integration)
    step = definition.steps[0]['cases'][sample['stage']][0]
    if sample['stage'] == 'review':
        if sample['gate_mode'] == 'strict':
            step = step['cases']['strict'][0]
        else:
            step = step['default'][0]
            step = step['cases']['team'][0] if sample['role'] == 'team' else step['default'][0]
    handler = PromptStep if step.get('type') == 'prompt' else CommandStep
    with patch.object(handler, '_try_dispatch', return_value={'exit_code': 0, 'stdout': '', 'stderr': ''}) as dispatched:
        result = handler().execute(step, context)
    assert result.status.value == 'completed', result.error
    actual = dispatched.call_args.args[0] if handler is PromptStep else dispatched.call_args.args[3]
    results.append({'stage': sample['stage'], 'role': sample['role'], 'mode': sample['gate_mode'], 'actual': actual})
print(json.dumps(results, ensure_ascii=False))
"""
        for name in ("coordination.md", "plan.md"):
            samples = []
            for mode in ("strict", "legacy"):
                for stage in ("contracts", "plan", "tasks", "implement", "review", "converge", "handoff", "report"):
                    roles = ("backend", "team") if stage == "review" else ("team",) if stage == "contracts" else ("qa",) if stage == "report" else ("backend",)
                    for role in roles:
                        samples.append({"stage": stage, "feature_dir": str(self.feature),
                                        "coordination_file": str(self.feature / name),
                                        "execution_dir": str(runner.execution_dir(self.feature, role)),
                                        "role": role, "task_ids": "T001", "gate_mode": mode,
                                        "review_context": "SIMULATION ONLY", "template_content": runner.compose_template(stage, role, mode),
                                        "template_identity": json.dumps(runner.template_identity(stage, role, mode))})
            payload = {"root": str(self.root), "workflow": str(runner.TEAM_DIR / "workflow.yml"), "samples": samples}
            native = subprocess.run([*interpreter, "-B", "-c", script], input=json.dumps(payload), text=True,
                                    capture_output=True, timeout=30)
            self.assertEqual(native.returncode, 0, native.stderr)
            results = json.loads(native.stdout)
            self.assertEqual(len(results), 18)
            for result in results:
                with self.subTest(name=name, **{key: result[key] for key in ("stage", "role", "mode")}):
                    self.assertIn(str(self.feature / name), result["actual"])
                    self.assertNotIn("{{", result["actual"])


if __name__ == "__main__":
    unittest.main()
