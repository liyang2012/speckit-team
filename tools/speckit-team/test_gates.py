"""Strict 0.4 gate regressions through the real entry point; dispatch is offline.

Every generated artifact below is a SIMULATION ONLY fixture. These tests prove
local gate and evidence binding behavior, never AI review quality or deployment.
"""

import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location("strict_team_runner", Path(__file__).with_name("run.py"))
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)
SIMULATION = "SIMULATION ONLY / deterministic offline gate fixture"
LEGACY = ".specify/team-gates/legacy-features.json"
OPENAPI_FIXTURE = """openapi: 3.1.0
info:
  title: SIMULATION ONLY approval contract
  version: SIM-v1
paths:
  /approval:
    post:
      operationId: simulateApproval
      responses:
        '200':
          description: SIMULATION ONLY approval response
"""


def workflow_inputs(command):
    values = {}
    for index, argument in enumerate(command):
        if argument == "-i":
            name, separator, value = command[index + 1].partition("=")
            if separator:
                values[name] = value
    return values


class StrictFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="speckit-strict-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.feature = self.root / "specs/001-strict"
        self.feature.mkdir(parents=True)
        self.write_root(".specify/feature.json", '{"feature_directory":"specs/untouched"}')
        self.write_root(".specify/memory/constitution.md", "# Fictional applicable constitution\n" + SIMULATION)
        self.write_root("docs/java-review-standards.md", "# Fictional Java standards\n" + SIMULATION)
        self.write("spec.md", "# Fictional approval\nFR-001: approval\nFR-002: future approval\nAC-001: allowed approval\n" + SIMULATION)
        self.write("coordination.md", "# Shared collaboration\n" + SIMULATION)
        self.write("contracts/README.md", "# Shared approval API\n" + SIMULATION)
        self.write("contracts/openapi.yaml", OPENAPI_FIXTURE)
        self.accept()
        for role in ("frontend", "backend", "qa"):
            self.prepare(role)

    def write_root(self, relative, content):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def write(self, relative, content):
        path = self.feature / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def write_json(self, relative, content):
        self.write(relative, json.dumps(content, ensure_ascii=False, indent=2) + "\n")

    def accept(self):
        self.write_json(runner.RECEIPT, {
            "status": "accepted", "reviewers": {"frontend": "Fixture frontend", "backend": "Fixture backend"},
            "files": runner.shared_fingerprint(self.feature),
        })

    def prepare(self, role):
        runner.prepare_role(self.feature, role)
        self.write(f"{role}/plan.md", f"# {role} applicable design\n{SIMULATION}\nFR-001 and FR-002\n")
        self.write_root(f"fictional-{role}/AGENTS.md", "# Fictional project governance\n" + SIMULATION)
        self.write_json(f"{role}/governance.json", {
            "schema_version": "1.0", "repositories": [f"fictional-{role}"], "no_repository_reason": "",
        })
        runner.record_baseline(self.feature, role, "plan")
        if role == "qa":
            content = "- [ ] T001 负责人=qa；准备及执行 FR-001 用例\n- [ ] T002 负责人=qa；汇总 report\n"
        else:
            content = (f"- [ ] T001 负责人={role}；实施 FR-001\n"
                       f"- [ ] T002 负责人={role}；mock 自测\n"
                       f"- [ ] T003 负责人={role}；代码审查\n"
                       f"- [ ] T004 负责人={role}；汇总 handoff\n"
                       f"- [ ] T005 负责人={role}；未来跟进 future\n"
                       f"- [ ] T006 负责人={role}；实施 FR-002\n")
        self.write(f"{role}/tasks.md", content)
        runner.record_baseline(self.feature, role, "tasks")

    def invoke(self, stage, role="team", extra=(), agent=None, execute=True):
        argv = ["run.py", stage, str(self.feature), "--project-root", str(self.root), "--role", role, *extra]
        if execute:
            argv.append("--execute")
        output = io.StringIO()
        with patch.object(runner, "__file__", str(self.root / "tools/speckit-team/run.py")), patch(
            "sys.argv", argv
        ), patch.object(runner.shutil, "which", return_value="/offline/no-real-process"), patch.object(
            runner.tempfile, "gettempdir", return_value=str(self.root)
        ), patch.object(runner, "dispatch_workflow", side_effect=agent) as dispatch, contextlib.redirect_stdout(
            output
        ), contextlib.redirect_stderr(output):
            result = runner.main()
        return result, dispatch, output.getvalue()

    def rejected(self, stage, role="team", extra=(), agent=None):
        try:
            result, dispatch, output = self.invoke(stage, role, extra, agent)
        except SystemExit as error:
            self.assertEqual(error.code, 2)
            return
        self.assertNotEqual(result, 0, output)

    def review_paths(self, role):
        return runner.gates.review_paths(self.feature, role)

    def review_result(self, context, role):
        checks = {
            name: {"status": "passed", "evidence": ["spec.md", f"{role}/plan.md" if role != "team" else runner.coordination_path(self.feature).name]}
            for name in runner.gates.CHECKS
        }
        fingerprint = context["input_fingerprint"]
        checks["requirements_quality"]["evidence"] = fingerprint["checklists"] or ["spec.md"]
        checks["governance"]["evidence"] = ([f"workspace:{name}" for name in fingerprint["workspace_inputs"]]
                                             + [name for name in fingerprint["inputs"] if name.endswith("/governance.json")])
        if role in ("frontend", "backend"):
            checks["handoff_mapping"] = {"status": "passed", "evidence": [f"{role}/tasks.md"]}
        record = {
            "schema_version": "1.0", "role": role, "run_id": context["run_id"],
            "review_scope": context.get("review_scope", [role] if role != "team" else ["frontend", "backend", "qa"]),
            "input_fingerprint": context.get("input_fingerprint", context.get("fingerprint")),
            "completed": True, "checks": checks, "findings": [], "conclusion": "passed",
        }
        if role in ("frontend", "backend"):
            record.update({
                "task_phases": {"T001": "pre_handoff", "T002": "pre_handoff", "T003": "pre_handoff",
                                "T004": "handoff", "T005": "future", "T006": "pre_handoff"},
                "delivery_scope": {"FR-001": ["T001"], "FR-002": ["T006"]},
                "common_task_ids": ["T002", "T003"],
            })
        return record

    def review_agent(self, role, mutate=None, extra_write=None):
        def simulated(command, **kwargs):
            inputs = workflow_inputs(command)
            self.assertEqual(inputs["stage"], "review")
            self.assertEqual(inputs["gate_mode"], "strict")
            context = json.loads(inputs["review_context"])
            record = self.review_result(context, role)
            if mutate:
                mutate(record)
            paths = self.review_paths(role)
            paths["markdown"].parent.mkdir(parents=True, exist_ok=True)
            paths["markdown"].write_text(f"# Consistency review\n\n{SIMULATION}\n\nrun_id={context['run_id']}\n", encoding="utf-8")
            paths["result"].write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            if extra_write:
                extra_write()
            return subprocess.CompletedProcess(command, 0)
        return simulated

    def review(self, role, mutate=None):
        result, dispatch, output = self.invoke("review", role, agent=self.review_agent(role, mutate))
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        return runner.current_review(self.feature, role)

    def approve(self):
        for role in ("frontend", "backend", "qa"):
            self.review(role)
        self.review("team")

    def mark(self, role, *ids, complete=True):
        path = self.feature / role / "tasks.md"
        text = path.read_text(encoding="utf-8")
        for task in ids:
            if complete:
                text = text.replace(f"- [ ] {task}", f"- [x] {task}")
            else:
                text = text.replace(f"- [x] {task}", f"- [ ] {task}")
        path.write_text(text, encoding="utf-8")

    def handoff_record(self, role="backend"):
        for filename in ("self-test.md", "code-review.md", "deployment.md"):
            self.write(f"{role}/verification/{filename}", SIMULATION)
        return {
            "schema_version": "1.1", "role": role, "version": "SIM-v1", "environment": "offline-simulation",
            "deployed": True, "scope": ["FR-001"], "task_ids": ["T001", "T002", "T003"],
            "self_test": {"unit_mock": "passed", "interface_mock": "passed", "evidence": [f"{role}/verification/self-test.md"]},
            "code_review": {"status": "passed", "blocking_findings": 0, "evidence": [f"{role}/verification/code-review.md"]},
            "deployment_evidence": [f"{role}/verification/deployment.md"], "known_issues": [], "not_verified": [SIMULATION],
        }

    def summary_agent(self, stage, role):
        def simulated(command, **kwargs):
            name = "handoff.md" if stage == "handoff" else "test-report.md"
            inputs = workflow_inputs(command)
            self.assertEqual(inputs["stage"], stage)
            fingerprint = runner.handoff_fingerprint(self.feature, role) if stage == "handoff" else runner.report_fingerprint(self.feature)
            self.write(f"{role}/verification/{name}", "# Offline summary\n" + SIMULATION + "\n" + json.dumps(fingerprint, sort_keys=True))
            return subprocess.CompletedProcess(command, 0)
        return simulated

    def handoff(self, role="backend", record=None):
        self.write_json(f"{role}/verification/handoff.json", record or self.handoff_record(role))
        result, _, output = self.invoke("handoff", role, agent=self.summary_agent("handoff", role))
        self.assertEqual(result, 0, output)
        return runner.current_handoff(self.feature, role)

    def report_record(self, layer="mock"):
        self.write("qa/verification/case.md", SIMULATION)
        return {
            "schema_version": "1.0", "batch_id": "SIM-batch", "environment": "offline-simulation",
            "validation_layer": layer, "versions": {"backend": "SIM-v1"}, "scope": ["FR-001"],
            "cases": [{"id": "CASE-001", "requirement": "FR-001", "status": "passed", "evidence": ["qa/verification/case.md"]}],
            "defects": [], "regression": {"status": "not_applicable", "reason": SIMULATION, "evidence": []},
            "conclusion": "passed", "test_finished": True, "conditions": [],
        }


class StrictReviewTests(StrictFixture):
    def test_default_strict_implement_missing_receipts_rejected_without_dispatch(self):
        self.assertTrue(runner.strict_gates(self.feature))
        with patch.object(runner, "dispatch_workflow") as dispatch:
            self.rejected("implement", "backend", ("--tasks", "T001"))
        dispatch.assert_not_called()

    def test_role_review_allows_implementation_without_team_receipt(self):
        self.review("backend")
        def simulated(command, **kwargs):
            self.mark("backend", "T001")
            return subprocess.CompletedProcess(command, 0)
        result, dispatch, output = self.invoke("implement", "backend", ("--tasks", "T001"), simulated)
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        self.assertFalse(self.review_paths("team")["receipt"].exists())

    def test_complete_role_and_team_review_allows_main_implementation(self):
        self.approve()
        def simulated(command, **kwargs):
            self.mark("backend", "T001")
            self.write("backend/verification/execution.md", SIMULATION)
            return subprocess.CompletedProcess(command, 0)
        result, dispatch, output = self.invoke("implement", "backend", ("--tasks", "T001"), simulated)
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        runner.current_review(self.feature, "team")

    def test_critical_high_and_explicit_medium_blocker_cannot_claim_passed(self):
        for severity, blocking in (("CRITICAL", False), ("HIGH", False), ("MEDIUM", True)):
            with self.subTest(severity=severity):
                mutate = lambda record, severity=severity, blocking=blocking: record.update(findings=[{
                    "id": "F001", "severity": severity, "blocking": blocking, "summary": "Fixture real risk",
                    "evidence": ["backend/plan.md"],
                }])
                self.rejected("review", "backend", agent=self.review_agent("backend", mutate))
                self.assertFalse(self.review_paths("backend")["receipt"].exists())

    def test_blocked_review_preserves_report_and_returns_nonzero(self):
        def mutate(record):
            record["findings"] = [{"id": "F001", "severity": "HIGH", "blocking": True, "summary": "Fixture blocker", "evidence": ["backend/plan.md"]}]
            record["conclusion"] = "blocked"
        self.rejected("review", "backend", agent=self.review_agent("backend", mutate))
        self.assertTrue(self.review_paths("backend")["markdown"].is_file())
        self.rejected("implement", "backend", ("--tasks", "T001"))

    def test_missing_checks_incomplete_review_bad_run_id_and_bad_fingerprint_rejected(self):
        mutations = (
            lambda record: record["checks"].pop("governance"),
            lambda record: record.update(completed=False),
            lambda record: record.update(run_id="previous-run"),
            lambda record: record.update(input_fingerprint={"stale": True}),
            lambda record: record.update(review_scope=["frontend"]),
        )
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                self.rejected("review", "backend", agent=self.review_agent("backend", mutation))
                self.assertFalse(self.review_paths("backend")["receipt"].exists())

    def test_zero_exit_without_result_or_malformed_json_never_writes_receipt(self):
        def malformed(command, **kwargs):
            paths = self.review_paths("backend")
            paths["markdown"].parent.mkdir(parents=True, exist_ok=True)
            paths["markdown"].write_text(SIMULATION, encoding="utf-8")
            paths["result"].write_text("not JSON", encoding="utf-8")
            return subprocess.CompletedProcess(command, 0)
        self.rejected("review", "backend", agent=lambda command, **kwargs: subprocess.CompletedProcess(command, 0))
        self.rejected("review", "backend", agent=malformed)
        self.assertFalse(self.review_paths("backend")["receipt"].exists())

    def test_failed_or_empty_new_review_cannot_reuse_previous_passed_receipt(self):
        self.approve()
        old_receipt = self.review_paths("backend")["receipt"].read_bytes()
        self.rejected("review", "backend", agent=lambda command, **kwargs: subprocess.CompletedProcess(command, 1))
        self.assertEqual(self.review_paths("backend")["receipt"].read_bytes(), old_receipt)
        self.rejected("implement", "backend", ("--tasks", "T001"))
        self.review("backend")
        self.review("team")
        self.rejected("review", "backend", agent=lambda command, **kwargs: subprocess.CompletedProcess(command, 0))
        self.rejected("implement", "backend", ("--tasks", "T001"))

    def test_review_input_changes_or_other_writes_do_not_record_success(self):
        for path in ("backend/plan.md", "backend/verification/unapproved.md", "frontend/human-note.md", "spec.md"):
            with self.subTest(path=path):
                original = (self.feature / path).read_bytes() if (self.feature / path).exists() else None
                self.rejected("review", "backend", agent=self.review_agent("backend", extra_write=lambda path=path: self.write(path, "Unexpected source change")))
                self.assertFalse(self.review_paths("backend")["receipt"].exists())
                if original is None:
                    (self.feature / path).unlink()
                else:
                    (self.feature / path).write_bytes(original)

    def test_manual_host_receipt_write_during_review_is_rejected(self):
        self.rejected("review", "backend", agent=self.review_agent("backend", extra_write=lambda: self.review_paths("backend")["receipt"].write_text('{}', encoding="utf-8")))
        with self.assertRaises(ValueError):
            runner.current_review(self.feature, "backend")

    def test_checkbox_changes_preserve_reviews_but_task_definition_changes_invalidate(self):
        self.approve()
        self.mark("backend", "T001", "T002")
        runner.current_review(self.feature, "backend")
        runner.current_review(self.feature, "team")
        path = self.feature / "backend/tasks.md"
        original = path.read_text(encoding="utf-8")
        for change in (original.replace("实施 FR-001", "修改任务正文"), original + "- [ ] T007 负责人=backend；新增任务\n",
                       original.replace("T001 负责人", "T010 负责人"), original.replace("mock 自测", "mock 自测；依赖=frontend:T001")):
            with self.subTest(change=change):
                path.write_text(change, encoding="utf-8")
                with self.assertRaises(ValueError):
                    runner.current_review(self.feature, "backend")
                with self.assertRaises(ValueError):
                    runner.current_review(self.feature, "team")
                path.write_text(original, encoding="utf-8")

    def test_changed_design_and_governance_invalidate_review(self):
        self.write("backend/research.md", "# Initial supporting research\n" + SIMULATION)
        self.approve()
        for path in (self.feature / "backend/research.md", self.root / ".specify/memory/constitution.md", self.root / "docs/java-review-standards.md"):
            with self.subTest(path=path):
                original = path.read_bytes()
                path.write_text("Changed source", encoding="utf-8")
                with self.assertRaises(ValueError):
                    runner.current_review(self.feature, "backend")
                path.write_bytes(original)

    def test_changed_review_summary_or_structured_source_invalidates_receipt(self):
        self.review("backend")
        for kind in ("markdown", "result"):
            path = self.review_paths("backend")[kind]
            original = path.read_bytes()
            path.write_text("changed", encoding="utf-8")
            with self.assertRaises(ValueError):
                runner.current_review(self.feature, "backend")
            path.write_bytes(original)

    def test_successful_rerun_keeps_history_and_stales_old_team_receipt(self):
        self.approve()
        old = self.review("backend")
        with self.assertRaises(ValueError):
            runner.current_review(self.feature, "team")
        self.review("team")
        self.assertTrue(old["passed"])
        histories = list((self.feature / "backend/verification/history").rglob("*"))
        self.assertTrue(histories)

    def test_previews_do_not_write_or_dispatch_even_for_review(self):
        before = {str(path): path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
        result, dispatch, output = self.invoke("review", "backend", execute=False)
        self.assertEqual(result, 0, output)
        dispatch.assert_not_called()
        self.assertEqual(before, {str(path): path.read_bytes() for path in self.root.rglob("*") if path.is_file()})

    def test_remediation_plan_tasks_and_converge_have_no_passed_review_prerequisite(self):
        for stage in ("plan", "tasks", "review", "converge"):
            with self.subTest(stage=stage):
                result, dispatch, output = self.invoke(stage, "backend", execute=False)
                self.assertEqual(result, 0, output)
                dispatch.assert_not_called()

    def test_same_role_missing_dependency_and_completed_cycles_cannot_pass_review(self):
        path = self.feature / "backend/tasks.md"
        original = path.read_text(encoding="utf-8")
        changes = (
            original.replace("实施 FR-001", "实施 FR-001；依赖=backend:T999"),
            original.replace("实施 FR-001", "实施 FR-001；依赖=backend:T002").replace("mock 自测", "mock 自测；依赖=backend:T001"),
            original.replace("实施 FR-001", "实施 FR-001；依赖=backend:T001"),
        )
        for changed in changes:
            with self.subTest(changed=changed):
                path.write_text(changed.replace("- [ ]", "- [x]"), encoding="utf-8")
                self.rejected("review", "backend", agent=self.review_agent("backend"))
        path.write_text(original, encoding="utf-8")

    def test_pre_handoff_cannot_depend_on_same_role_excluded_delivery_phase(self):
        path = self.feature / "backend/tasks.md"
        original = path.read_text(encoding="utf-8")
        for identifier in ("T004", "T005"):
            with self.subTest(identifier=identifier):
                path.write_text(original.replace("实施 FR-001", f"实施 FR-001；依赖=backend:{identifier}").replace("- [ ]", "- [x]"), encoding="utf-8")
                self.rejected("review", "backend", agent=self.review_agent("backend"))
        path.write_text(original, encoding="utf-8")

    def test_cross_role_cycle_blocks_team_review_even_with_all_tasks_checked(self):
        for role, other in (("frontend", "backend"), ("backend", "frontend")):
            path = self.feature / role / "tasks.md"
            path.write_text(path.read_text(encoding="utf-8").replace("实施 FR-001", f"实施 FR-001；依赖={other}:T001").replace("- [ ]", "- [x]"), encoding="utf-8")
        for role in ("frontend", "backend"):
            self.rejected("review", role, agent=self.review_agent(role))
        self.rejected("review", "team", agent=self.review_agent("team"))
        self.rejected("implement", "backend", ("--tasks", "T001"))

    def test_team_rejects_pre_handoff_dependency_on_other_role_handoff_task(self):
        path = self.feature / "backend/tasks.md"
        path.write_text(path.read_text(encoding="utf-8").replace("实施 FR-001", "实施 FR-001；依赖=frontend:T004").replace("- [ ]", "- [x]"), encoding="utf-8")
        self.mark("frontend", "T004")
        for role in ("frontend", "backend", "qa"):
            self.review(role)
        self.rejected("review", "team", agent=self.review_agent("team"))

    def test_dependency_hard_check_only_parses_qualified_ids_on_the_task_row(self):
        path = self.feature / "backend/tasks.md"
        original = path.read_text(encoding="utf-8")
        changes = (
            original.replace("实施 FR-001", "实施 FR-001；依赖=T004"),
            original.replace("实施 FR-001\n", "实施 FR-001\n  依赖=backend:T004\n"),
        )
        for changed in changes:
            with self.subTest(changed=changed):
                path.write_text(changed, encoding="utf-8")
                self.assertEqual(runner.gates.parse_tasks(self.feature, "backend")["T001"]["dependencies"], [])
        # Bare IDs and continuation lines require semantic review; this parser
        # intentionally makes no claim that they are verified dependencies.
        path.write_text(original, encoding="utf-8")

    def test_existing_unmanaged_review_documents_are_preserved_without_dispatch(self):
        paths = self.review_paths("backend")
        for names in (("markdown",), ("result",), ("receipt",), ("markdown", "result")):
            with self.subTest(names=names):
                for name in names:
                    paths[name].parent.mkdir(parents=True, exist_ok=True)
                    paths[name].write_text("# Human-owned review\n" + SIMULATION, encoding="utf-8")
                before = {str(path): path.read_bytes() for path in self.feature.rglob("*") if path.is_file()}
                def unexpected(command, **kwargs):
                    raise AssertionError("Unmanaged human review was sent to AI for overwriting")
                self.rejected("review", "backend", agent=unexpected)
                self.assertEqual(before, {str(path): path.read_bytes() for path in self.feature.rglob("*") if path.is_file()})
                for name in names:
                    paths[name].unlink()

    def test_invalid_managed_attempt_cannot_overwrite_existing_review_documents(self):
        self.review("backend")
        paths = self.review_paths("backend")
        original = paths["attempt"].read_bytes()
        record = json.loads(original)
        mutations = (
            lambda marker: marker.update(schema_version="invalid"),
            lambda marker: marker.update(role="frontend"),
            lambda marker: marker.update(run_id="not-a-current-run-id"),
            lambda marker: marker.update(output_paths={"markdown": "../outside.md", "result": "../outside.json"}),
        )
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                marker = copy.deepcopy(record)
                mutation(marker)
                paths["attempt"].write_text(json.dumps(marker), encoding="utf-8")
                before = {str(path): path.read_bytes() for path in self.feature.rglob("*") if path.is_file()}
                self.rejected("review", "backend", agent=lambda command, **kwargs: (_ for _ in ()).throw(AssertionError("Invalid host marker allowed dispatch")))
                self.assertEqual(before, {str(path): path.read_bytes() for path in self.feature.rglob("*") if path.is_file()})
                paths["attempt"].write_bytes(original)

    def test_failed_managed_pending_review_can_retry_and_replace_its_partial_outputs(self):
        def interrupted(command, **kwargs):
            paths = self.review_paths("backend")
            paths["markdown"].write_text("# Managed incomplete review\n" + SIMULATION, encoding="utf-8")
            paths["result"].write_text("{incomplete-json", encoding="utf-8")
            return subprocess.CompletedProcess(command, 1)
        self.rejected("review", "backend", agent=interrupted)
        paths = self.review_paths("backend")
        self.assertFalse(paths["receipt"].exists())
        previous = {name: paths[key].read_bytes() for name, key in (("review.md", "markdown"), ("review.json", "result"), ("attempt.json", "attempt"))}
        run_id = json.loads(previous["attempt.json"])["run_id"]
        receipt = self.review("backend")
        self.assertTrue(receipt["passed"])
        self.assertNotIn("incomplete-json", paths["result"].read_text(encoding="utf-8"))
        archive = paths["attempt"].parent / "history/review-attempts" / run_id
        for name, content in previous.items():
            self.assertEqual((archive / name).read_bytes(), content)

    def test_conflicting_partial_review_archive_is_not_overwritten_or_dispatched(self):
        def interrupted(command, **kwargs):
            paths = self.review_paths("backend")
            paths["markdown"].write_text("# Managed partial review\n" + SIMULATION, encoding="utf-8")
            paths["result"].write_text("{partial-result", encoding="utf-8")
            return subprocess.CompletedProcess(command, 1)
        self.rejected("review", "backend", agent=interrupted)
        paths = self.review_paths("backend")
        marker = json.loads(paths["attempt"].read_bytes())
        archive = paths["attempt"].parent / "history/review-attempts" / marker["run_id"]
        archive.mkdir(parents=True, exist_ok=True)
        (archive / "review.md").write_text("Different pre-existing history must remain", encoding="utf-8")
        before = {str(path): path.read_bytes() for path in self.feature.rglob("*") if path.is_file()}
        def unexpected(command, **kwargs):
            raise AssertionError("Conflicting review archive allowed AI dispatch")
        self.rejected("review", "backend", agent=unexpected)
        self.assertEqual(before, {str(path): path.read_bytes() for path in self.feature.rglob("*") if path.is_file()})

    def test_plan_and_tasks_postflight_reject_new_empty_directory_symlink(self):
        outside = self.root / "outside-empty-directory"
        outside.mkdir()
        baseline = self.feature / "backend" / runner.BASELINE
        original_baseline = baseline.read_bytes()
        for stage in ("plan", "tasks"):
            with self.subTest(stage=stage):
                def escaped(command, **kwargs):
                    output = self.feature / "backend" / f"{stage}.md"
                    output.write_text(output.read_text(encoding="utf-8") + "\nOffline allowed output update\n", encoding="utf-8")
                    (self.feature / "backend/escaped-directory").symlink_to(outside, target_is_directory=True)
                    return subprocess.CompletedProcess(command, 0)
                source = self.feature / "backend" / f"{stage}.md"
                original_source = source.read_bytes()
                self.rejected(stage, "backend", agent=escaped)
                self.assertEqual(baseline.read_bytes(), original_baseline)
                (self.feature / "backend/escaped-directory").unlink()
                source.write_bytes(original_source)

    def test_explicit_unknown_role_or_short_task_dependency_is_rejected(self):
        path = self.feature / "backend/tasks.md"
        original = path.read_text(encoding="utf-8")
        for dependency in ("product:T001", "backend:T01", "backend:T1", "backend:T00"):
            with self.subTest(dependency=dependency):
                path.write_text(original.replace("实施 FR-001", f"实施 FR-001；依赖={dependency}"), encoding="utf-8")
                self.rejected("review", "backend", agent=self.review_agent("backend"))
        path.write_text(original, encoding="utf-8")

    def test_bare_ids_and_actual_code_paths_do_not_become_hard_dependencies(self):
        path = self.feature / "backend/tasks.md"
        original = path.read_text(encoding="utf-8")
        for text in ("依赖=T004", "文件=backend/src/T001.java:12", "路径=product/T001.md", "URL=https://example.invalid/T001"):
            with self.subTest(text=text):
                path.write_text(original.replace("实施 FR-001", f"实施 FR-001；{text}"), encoding="utf-8")
                self.assertEqual(runner.gates.parse_tasks(self.feature, "backend")["T001"]["dependencies"], [])
                self.review("backend")
        path.write_text(original, encoding="utf-8")


class ApplicabilityCompatibilityTests(StrictFixture):
    def test_qa_required_missing_plan_or_tasks_does_not_block_development_review(self):
        for role in ("frontend", "backend"):
            self.review(role)
        for relative in ("qa/plan.md", "qa/tasks.md"):
            path = self.feature / relative
            original = path.read_bytes()
            path.unlink()
            self.review("team")
            self.rejected("implement", "qa", extra=("--tasks", "T001"))
            path.write_bytes(original)

    def test_na_requires_reason_and_alternative_before_any_write(self):
        before = {str(path): path.read_bytes() for path in self.feature.rglob("*") if path.is_file()}
        for extra in (("--qa", "not_applicable"), ("--qa", "not_applicable", "--reason", "No QA scope"),
                      ("--qa", "not_applicable", "--alternative", "Document checks")):
            with self.subTest(extra=extra):
                self.rejected("configure-gates", extra=extra)
        self.assertEqual(before, {str(path): path.read_bytes() for path in self.feature.rglob("*") if path.is_file()})

    def test_configure_is_no_ai_and_idempotent_preserves_qa_content(self):
        original = (self.feature / "qa/plan.md").read_bytes()
        extra = ("--qa", "not_applicable", "--reason", "Fictional pure document requirement", "--alternative", "Link and format checks")
        result, dispatch, output = self.invoke("configure-gates", extra=extra)
        self.assertEqual(result, 0, output)
        dispatch.assert_not_called()
        config_path = self.feature / "contracts/gates.json"
        config = config_path.read_bytes()
        result, dispatch, output = self.invoke("configure-gates", extra=extra)
        self.assertEqual(result, 0, output)
        dispatch.assert_not_called()
        self.assertEqual(config_path.read_bytes(), config)
        self.assertEqual((self.feature / "qa/plan.md").read_bytes(), original)
        with self.assertRaises(ValueError):
            runner.accepted_fingerprint(self.feature)

    def test_na_allows_team_review_without_qa_after_explicit_reconfirmation(self):
        extra = ("--qa", "not_applicable", "--reason", "Fictional no test behavior", "--alternative", "Documentation inspection")
        self.invoke("configure-gates", extra=extra)
        self.accept()
        for role in ("frontend", "backend"):
            runner.record_baseline(self.feature, role, "plan")
            runner.record_baseline(self.feature, role, "tasks")
            self.review(role)
        def without_qa(record):
            record["review_scope"] = ["frontend", "backend"]
        self.review("team", without_qa)
        runner.current_review(self.feature, "team")

    def test_legacy_listing_preserves_skip_review_and_migration_enables_strict(self):
        self.write_root(LEGACY, json.dumps({"schema_version": "1.0", "feature_directories": ["specs/001-strict"]}))
        self.assertFalse(runner.strict_gates(self.feature))
        self.accept()
        for role in ("frontend", "backend", "qa"):
            runner.record_baseline(self.feature, role, "plan")
            runner.record_baseline(self.feature, role, "tasks")
        result, _, output = self.invoke("implement", "backend", ("--tasks", "T001"), execute=False)
        self.assertEqual(result, 0, output)
        self.invoke("configure-gates", extra=("--qa", "required"))
        self.assertTrue(runner.strict_gates(self.feature))
        self.rejected("implement", "backend", ("--tasks", "T001"))

    def test_missing_malformed_or_unlisted_compat_manifest_never_weakens_gate(self):
        self.assertTrue(runner.strict_gates(self.feature))
        for payload in ("not JSON", "[]", '{"schema_version":"invalid","feature_directories":["specs/001-strict"]}',
                        '{"schema_version":"1.0","feature_directories":["specs/other"]}'):
            with self.subTest(payload=payload):
                self.write_root(LEGACY, payload)
                try:
                    strict = runner.strict_gates(self.feature)
                except ValueError:
                    strict = True
                self.assertTrue(strict)
                self.rejected("implement", "backend", ("--tasks", "T001"))

    def test_configure_preview_creates_no_gate_record(self):
        before = {str(path): path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
        result, dispatch, output = self.invoke("configure-gates", extra=("--qa", "required"), execute=False)
        self.assertEqual(result, 0, output)
        dispatch.assert_not_called()
        self.assertEqual(before, {str(path): path.read_bytes() for path in self.root.rglob("*") if path.is_file()})

    def test_qa_not_applicable_cannot_keep_a_declared_dependency_on_qa(self):
        self.invoke("configure-gates", extra=("--qa", "not_applicable", "--reason", "Fictional no testing scope", "--alternative", "Documentation checks"))
        self.accept()
        for role in ("frontend", "backend"):
            runner.record_baseline(self.feature, role, "plan")
            runner.record_baseline(self.feature, role, "tasks")
        path = self.feature / "backend/tasks.md"
        path.write_text(path.read_text(encoding="utf-8").replace("实施 FR-001", "实施 FR-001；依赖=qa:T001"), encoding="utf-8")
        self.mark("qa", "T001")
        self.rejected("review", "backend", agent=self.review_agent("backend"))


class StrictDeliveryTests(StrictFixture):
    def setUp(self):
        super().setUp()
        self.approve()

    def test_missing_unfinished_extra_or_duplicate_handoff_tasks_rejected(self):
        original = self.handoff_record()
        self.write_json("backend/verification/handoff.json", original)
        self.rejected("handoff", "backend", agent=self.summary_agent("handoff", "backend"))
        self.mark("backend", "T001", "T002", "T003")
        for ids in (["T001", "T002"], ["T001", "T002", "T003", "T004"], ["T001", "T001", "T002", "T003"]):
            with self.subTest(ids=ids):
                record = copy.deepcopy(original)
                record["task_ids"] = ids
                self.write_json("backend/verification/handoff.json", record)
                self.rejected("handoff", "backend", agent=self.summary_agent("handoff", "backend"))
        self.assertFalse((self.feature / "backend/verification/handoff-receipt.json").exists())

    def test_schema10_or_unknown_scope_cannot_skip_strict_task_mapping(self):
        self.mark("backend", "T001", "T002", "T003")
        original = self.handoff_record()
        for mutation in (lambda record: record.update(schema_version="1.0"), lambda record: record.update(scope=["FR-999"])):
            record = copy.deepcopy(original)
            mutation(record)
            self.write_json("backend/verification/handoff.json", record)
            self.rejected("handoff", "backend", agent=self.summary_agent("handoff", "backend"))

    def test_outside_scope_and_handoff_task_incomplete_do_not_block(self):
        self.mark("backend", "T001", "T002", "T003")
        current = self.handoff()
        receipt = runner.read_json(self.feature / "backend/verification/handoff-receipt.json")
        self.assertTrue(receipt["handoff_completed"])
        self.assertEqual(current["version"], "SIM-v1")
        self.assertIn("- [ ] T004", (self.feature / "backend/tasks.md").read_text(encoding="utf-8"))
        self.assertIn("- [ ] T006", (self.feature / "backend/tasks.md").read_text(encoding="utf-8"))

    def test_handoff_summary_task_checkbox_keeps_receipt_but_reopen_prerequisite_invalidates(self):
        self.mark("backend", "T001", "T002", "T003")
        self.handoff()
        self.mark("backend", "T004")
        runner.current_handoff(self.feature, "backend")
        self.mark("backend", "T002", complete=False)
        with self.assertRaises(ValueError):
            runner.current_handoff(self.feature, "backend")

    def test_cross_role_dependency_must_be_done_for_handoff(self):
        task = self.feature / "backend/tasks.md"
        task.write_text(task.read_text(encoding="utf-8").replace("实施 FR-001", "实施 FR-001；依赖=frontend:T001"), encoding="utf-8")
        self.review("backend")
        self.review("team")
        self.mark("backend", "T001", "T002", "T003")
        self.write_json("backend/verification/handoff.json", self.handoff_record())
        self.rejected("handoff", "backend", agent=self.summary_agent("handoff", "backend"))
        self.mark("frontend", "T001")
        self.handoff()

    def test_incomplete_or_excluded_phase_mapping_review_cannot_pass(self):
        def excluded(record):
            record["delivery_scope"]["FR-001"] = ["T001", "T004"]
        def uncovered(record):
            record["delivery_scope"].pop("FR-002")
        for mutation in (excluded, uncovered, lambda record: record["task_phases"].pop("T005")):
            with self.subTest(mutation=mutation):
                self.rejected("review", "backend", agent=self.review_agent("backend", mutation))

    def test_mock_report_needs_current_reviews_and_own_checkbox_does_not_invalidate(self):
        self.write_json("qa/verification/test-results.json", self.report_record())
        result, _, output = self.invoke("report", "qa", agent=self.summary_agent("report", "qa"))
        self.assertEqual(result, 0, output)
        self.mark("qa", "T002")
        receipt = runner.current_report(self.feature)
        self.assertEqual(receipt["validation_layer"], "mock")
        self.write("backend/research.md", "Changed design affects team review")
        with self.assertRaises(ValueError):
            runner.current_report(self.feature)

    def test_environment_report_needs_same_current_handoff_version_and_environment(self):
        self.mark("backend", "T001", "T002", "T003")
        self.handoff()
        original = self.report_record("environment")
        self.write_json("qa/verification/test-results.json", original)
        result, _, output = self.invoke("report", "qa", agent=self.summary_agent("report", "qa"))
        self.assertEqual(result, 0, output)
        self.mark("qa", "T002")
        runner.current_report(self.feature)
        for mutation in (lambda record: record["versions"].update(backend="SIM-old"), lambda record: record.update(environment="other")):
            record = copy.deepcopy(original)
            mutation(record)
            self.write_json("qa/verification/test-results.json", record)
            self.rejected("report", "qa", agent=self.summary_agent("report", "qa"))

    def test_environment_report_uses_only_the_handoffs_in_its_version_combination(self):
        self.mark("backend", "T001", "T002", "T003")
        self.handoff()
        record = self.report_record("environment")
        record["scope"] = ["FR-002"]
        record["cases"][0]["requirement"] = "FR-002"
        self.write_json("qa/verification/test-results.json", record)
        self.rejected("report", "qa")
        self.assertFalse((self.feature / "qa/verification/test-report.json").exists())

        self.mark("frontend", "T002", "T003", "T006")
        frontend = self.handoff_record("frontend")
        frontend.update(scope=["FR-002"], task_ids=["T002", "T003", "T006"])
        self.handoff("frontend", frontend)
        self.rejected("report", "qa")
        record["versions"]["frontend"] = "SIM-v1"
        record["scope"].append("FR-001")
        record["cases"].append({**record["cases"][0], "id": "CASE-002", "requirement": "FR-001"})
        self.write_json("qa/verification/test-results.json", record)
        result, _, output = self.invoke("report", "qa", agent=self.summary_agent("report", "qa"))
        self.assertEqual(result, 0, output)
        self.assertEqual(runner.current_report(self.feature)["conclusion"], "passed")


class DependencyClosureTests(StrictFixture):
    """Dependency state is live evidence, including ancestors in other roles."""

    def depend(self, role, identifier, dependency_role, dependency_id):
        path = self.feature / role / "tasks.md"
        rows = path.read_text(encoding="utf-8").splitlines(keepends=True)
        for index, row in enumerate(rows):
            if row.startswith(f"- [ ] {identifier} ") or row.startswith(f"- [x] {identifier} "):
                rows[index] = row.rstrip("\n") + f"；依赖={dependency_role}:{dependency_id}\n"
                break
        else:
            self.fail(f"Fixture task missing: {role}:{identifier}")
        path.write_text("".join(rows), encoding="utf-8")

    def reject_without_dispatch(self, stage, role, extra=()):
        def unexpected(command, **kwargs):
            self.fail(f"Unfinished dependency allowed dispatch: {stage}/{role}")
        self.rejected(stage, role, extra, agent=unexpected)

    def implemented(self, role="backend", identifiers=("T001",)):
        def simulated(command, **kwargs):
            inputs = workflow_inputs(command)
            self.assertEqual(inputs["task_ids"].split(","), list(identifiers))
            self.mark(role, *identifiers)
            self.write(f"{role}/verification/execution.md", SIMULATION)
            return subprocess.CompletedProcess(command, 0)
        result, dispatch, output = self.invoke("implement", role, ("--tasks", *identifiers), simulated)
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)

    def delivered_report(self):
        self.handoff()
        self.write_json("qa/verification/test-results.json", self.report_record("environment"))
        result, dispatch, output = self.invoke("report", "qa", agent=self.summary_agent("report", "qa"))
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        runner.current_handoff(self.feature, "backend")
        runner.current_report(self.feature)

    def reopened_ancestor_invalidates_delivery(self, role, identifier):
        self.mark(role, identifier, complete=False)
        # Checkbox changes retain valid design reviews; only live delivery
        # dependency evidence becomes invalid.
        runner.current_review(self.feature, "backend")
        runner.current_review(self.feature, "team")
        with self.assertRaises(ValueError):
            runner.current_handoff(self.feature, "backend")
        with self.assertRaises(ValueError):
            runner.current_report(self.feature)
        self.reject_without_dispatch("report", "qa")
        self.mark(role, identifier)
        runner.current_handoff(self.feature, "backend")
        runner.current_report(self.feature)

    def test_same_role_implementation_checks_all_ancestors_without_requiring_root_done(self):
        self.depend("backend", "T001", "backend", "T002")
        self.depend("backend", "T002", "backend", "T006")
        self.approve()
        self.mark("backend", "T002")
        self.reject_without_dispatch("implement", "backend", ("--tasks", "T001"))
        self.mark("backend", "T006")
        self.assertFalse(runner.gates.parse_tasks(self.feature, "backend")["T001"]["completed"])
        self.implemented()

    def test_cross_role_implementation_checks_indirect_ancestor(self):
        self.depend("backend", "T001", "frontend", "T001")
        self.depend("frontend", "T001", "frontend", "T006")
        self.approve()
        self.mark("frontend", "T001")
        self.reject_without_dispatch("implement", "backend", ("--tasks", "T001"))
        self.mark("frontend", "T006")
        self.implemented()

    def test_three_role_implementation_checks_qa_preparation_ancestor(self):
        self.depend("backend", "T001", "frontend", "T001")
        self.depend("frontend", "T001", "qa", "T001")
        self.approve()
        self.mark("frontend", "T001")
        self.reject_without_dispatch("implement", "backend", ("--tasks", "T001"))
        self.mark("qa", "T001")
        self.implemented()

    def test_unfinished_dependency_selected_in_same_batch_still_blocks_implementation(self):
        self.depend("backend", "T001", "backend", "T002")
        self.approve()
        self.reject_without_dispatch("implement", "backend", ("--tasks", "T001", "T002"))
        self.implemented(identifiers=("T002",))
        self.implemented(identifiers=("T001", "T002"))

    def test_same_role_ancestor_outside_scope_must_finish_and_reopen_invalidates_delivery(self):
        self.depend("backend", "T001", "backend", "T002")
        self.depend("backend", "T002", "backend", "T006")
        self.approve()
        self.mark("backend", "T001", "T002", "T003")
        self.write_json("backend/verification/handoff.json", self.handoff_record())
        self.reject_without_dispatch("handoff", "backend")
        self.mark("backend", "T006")
        self.delivered_report()
        self.reopened_ancestor_invalidates_delivery("backend", "T006")

    def test_cross_role_ancestor_reopen_invalidates_existing_handoff_and_report(self):
        self.depend("backend", "T001", "frontend", "T001")
        self.depend("frontend", "T001", "frontend", "T006")
        self.approve()
        self.mark("backend", "T001", "T002", "T003")
        self.mark("frontend", "T001")
        self.write_json("backend/verification/handoff.json", self.handoff_record())
        self.reject_without_dispatch("handoff", "backend")
        self.mark("frontend", "T006")
        self.delivered_report()
        self.reopened_ancestor_invalidates_delivery("frontend", "T006")

    def test_three_role_qa_ancestor_reopen_invalidates_existing_handoff_and_report(self):
        self.depend("backend", "T001", "frontend", "T001")
        self.depend("frontend", "T001", "qa", "T001")
        self.approve()
        self.mark("backend", "T001", "T002", "T003")
        self.mark("frontend", "T001")
        self.write_json("backend/verification/handoff.json", self.handoff_record())
        self.reject_without_dispatch("handoff", "backend")
        self.mark("qa", "T001")
        self.delivered_report()
        self.reopened_ancestor_invalidates_delivery("qa", "T001")

    def test_unrelated_future_qa_and_report_tasks_are_excluded_from_dependency_completion(self):
        self.depend("backend", "T001", "frontend", "T001")
        self.approve()
        self.mark("backend", "T001", "T002", "T003")
        self.mark("frontend", "T001")
        self.delivered_report()
        for role, identifier in (("backend", "T004"), ("backend", "T005"), ("backend", "T006"),
                                 ("frontend", "T006"), ("qa", "T001"), ("qa", "T002")):
            self.assertFalse(runner.gates.parse_tasks(self.feature, role)[identifier]["completed"])
        self.mark("qa", "T002")
        runner.current_handoff(self.feature, "backend")
        runner.current_report(self.feature)

    def test_paths_and_urls_with_qualified_task_tokens_do_not_become_dependencies(self):
        task = self.feature / "backend/tasks.md"
        text = task.read_text(encoding="utf-8").replace(
            "实施 FR-001", "实施 FR-001；文件=docs/backend:T001.java；URL=https://example.invalid/backend:T001"
        )
        task.write_text(text, encoding="utf-8")
        self.approve()
        self.implemented()
        self.mark("backend", "T002", "T003")
        self.delivered_report()
        self.assertEqual(runner.gates.parse_tasks(self.feature, "backend")["T001"]["dependencies"], [])

    def test_real_dependency_with_adjacent_path_and_url_is_still_required(self):
        task = self.feature / "backend/tasks.md"
        text = task.read_text(encoding="utf-8").replace(
            "实施 FR-001", "实施 FR-001；文件=docs/backend:T001.java；URL=https://example.invalid/backend:T001；依赖=frontend:T001"
        )
        task.write_text(text, encoding="utf-8")
        self.approve()
        self.reject_without_dispatch("implement", "backend", ("--tasks", "T001"))
        self.mark("backend", "T001", "T002", "T003")
        self.write_json("backend/verification/handoff.json", self.handoff_record())
        self.reject_without_dispatch("handoff", "backend")
        self.mark("frontend", "T001")
        self.delivered_report()


if __name__ == "__main__":
    unittest.main()
