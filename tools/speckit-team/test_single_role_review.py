"""Role-scoped readiness through real entry points and offline execution fixtures.

No team receipt is manufactured. Every plan, review, handoff and QA result is a
fictional test artifact; these checks do not claim model or deployment quality.
"""

import shutil
import subprocess

from test_direct import SessionFixture
from test_gates import StrictFixture, runner


def select_development(fixture, *roles):
    result, dispatch, output = fixture.invoke("configure-gates", extra=("--dev-roles", *roles))
    fixture.assertEqual(result, 0, output)
    dispatch.assert_not_called()
    reviewers = tuple(argument for role in roles
                      for argument in ("--reviewer", f"{role}=Actual fixture reviewer"))
    result, dispatch, output = fixture.invoke("accept-contracts", extra=reviewers)
    fixture.assertEqual(result, 0, output)
    dispatch.assert_not_called()
    for role in runner.gates.required_roles(runner.gate_config(fixture.feature)):
        runner.record_baseline(fixture.feature, role, "plan")
        runner.record_baseline(fixture.feature, role, "tasks")


class SingleRoleReviewTests(StrictFixture):
    def no_team_records(self):
        for path in self.review_paths("team").values():
            self.assertFalse(path.exists(), str(path))

    def reject_without_dispatch(self, stage, role, extra=()):
        def unexpected(command, **kwargs):
            self.fail(f"Invalid readiness allowed dispatch: {stage}/{role}")

        self.rejected(stage, role, extra, agent=unexpected)

    def implement(self, role="backend"):
        def simulated(command, **kwargs):
            self.mark(role, "T001")
            return subprocess.CompletedProcess(command, 0)

        result, dispatch, output = self.invoke("implement", role, ("--tasks", "T001"), agent=simulated)
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        self.assertTrue(runner.gates.parse_tasks(self.feature, role)["T001"]["completed"])

    def single_role_can_code(self, role):
        select_development(self, role)
        other = "frontend" if role == "backend" else "backend"
        shutil.rmtree(self.feature / other)
        shutil.rmtree(self.feature / "qa")
        receipt = self.review(role)
        self.assertEqual(runner.current_development_review(self.feature), receipt)
        self.assertTrue(set(runner.gates.CHECKS).issubset(receipt["result"]["checks"]))
        self.assertIn("handoff_mapping", receipt["result"]["checks"])
        self.implement(role)
        self.no_team_records()

    def test_backend_role_review_allows_coding_without_team_or_qa_material(self):
        self.single_role_can_code("backend")

    def test_frontend_role_review_allows_coding_without_team_or_qa_material(self):
        self.single_role_can_code("frontend")

    def single_role_environment_report(self, role):
        select_development(self, role)
        self.review(role)
        self.review("qa")
        self.mark(role, "T001", "T002", "T003")
        handoff = self.handoff(role)
        self.assertNotIn("team_review", handoff)
        self.assertEqual(handoff["development_review"]["role"], role)
        record = self.report_record("environment")
        record["versions"] = {role: "SIM-v1"}
        self.write_json("qa/verification/test-results.json", record)
        result, dispatch, output = self.invoke("report", "qa", agent=self.summary_agent("report", "qa"))
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        receipt = runner.current_report(self.feature)
        self.assertNotIn("team_review", receipt["fingerprint"])
        self.assertEqual(receipt["fingerprint"]["development_review"]["role"], role)
        self.assertEqual(receipt["versions"], {role: "SIM-v1"})
        runner.current_handoff(self.feature, role)
        self.no_team_records()

    def test_backend_handoff_and_environment_report_reuse_role_review(self):
        self.single_role_environment_report("backend")

    def test_frontend_handoff_and_environment_report_reuse_role_review(self):
        self.single_role_environment_report("frontend")

    def test_mock_qa_report_needs_qa_review_but_no_team_or_deployment(self):
        select_development(self, "backend")
        self.review("backend")
        self.write_json("qa/verification/test-results.json", self.report_record("mock"))
        self.rejected("report", "qa", agent=self.summary_agent("report", "qa"))
        self.review("qa")
        result, _, output = self.invoke("report", "qa", agent=self.summary_agent("report", "qa"))
        self.assertEqual(result, 0, output)
        receipt = runner.current_report(self.feature)
        self.assertEqual(receipt["validation_layer"], "mock")
        self.assertFalse((self.feature / "backend/verification/handoff-receipt.json").exists())
        self.no_team_records()

    def test_qa_can_follow_coding_but_needs_its_own_current_review(self):
        select_development(self, "backend")
        shutil.rmtree(self.feature / "qa")
        receipt = self.review("backend")
        self.implement()
        self.rejected("implement", "qa", ("--tasks", "T001"))
        self.prepare("qa")
        self.rejected("implement", "qa", ("--tasks", "T001"))
        self.review("qa")
        self.assertEqual(runner.current_development_review(self.feature), receipt)
        self.implement("qa")
        self.write("qa/plan.md", "# Changed QA strategy\nSIMULATION ONLY\n")
        self.rejected("implement", "qa", ("--tasks", "T001"))
        self.assertEqual(runner.current_development_review(self.feature), receipt)
        self.no_team_records()

    def test_single_role_without_review_is_rejected(self):
        select_development(self, "backend")
        self.rejected("implement", "backend", ("--tasks", "T001"))
        self.no_team_records()

    def test_failed_role_check_cannot_be_replaced_by_single_role_shortcut(self):
        select_development(self, "backend")

        def failed(record):
            record["checks"]["requirements_coverage"].update(status="failed", reason="Missing FR-002")
            record["conclusion"] = "blocked"

        self.rejected("review", "backend", agent=self.review_agent("backend", failed))
        self.rejected("implement", "backend", ("--tasks", "T001"))
        self.no_team_records()

    def test_pending_role_review_does_not_reuse_an_earlier_pass(self):
        select_development(self, "backend")
        self.review("backend")
        context = runner.review_context(self.feature, "backend")
        runner.gates.start_review(self.feature, "backend", context)
        self.rejected("implement", "backend", ("--tasks", "T001"))

    def test_changed_role_plan_requires_current_review(self):
        select_development(self, "backend")
        self.review("backend")
        self.write("backend/plan.md", "# Changed implementation strategy\nSIMULATION ONLY\n")
        self.rejected("implement", "backend", ("--tasks", "T001"))

    def test_contract_confirmation_is_still_required(self):
        select_development(self, "backend")
        self.review("backend")
        (self.feature / runner.RECEIPT).unlink()
        self.rejected("implement", "backend", ("--tasks", "T001"))

    def test_explicit_qa_dependency_cannot_be_missing_or_unfinished(self):
        select_development(self, "backend")
        path = self.feature / "backend/tasks.md"
        path.write_text(path.read_text().replace("实施 FR-001", "实施 FR-001；依赖=qa:T001"))
        qa_tasks = self.feature / "qa/tasks.md"
        original = qa_tasks.read_bytes()
        qa_tasks.unlink()
        self.rejected("review", "backend", agent=self.review_agent("backend"))
        qa_tasks.write_bytes(original)
        self.review("backend")
        self.rejected("implement", "backend", ("--tasks", "T001"))
        self.mark("qa", "T001")
        self.implement()
        self.no_team_records()

    def test_actual_deployment_and_environment_handoff_are_still_required(self):
        select_development(self, "backend")
        self.review("backend")
        self.review("qa")
        self.mark("backend", "T001", "T002", "T003")
        handoff = self.handoff_record()
        handoff["deployed"] = False
        self.write_json("backend/verification/handoff.json", handoff)
        self.rejected("handoff", "backend", agent=self.summary_agent("handoff", "backend"))
        self.write_json("qa/verification/test-results.json", self.report_record("environment"))
        self.rejected("report", "qa", agent=self.summary_agent("report", "qa"))
        self.no_team_records()

    def test_both_development_roles_use_their_own_review_without_team_review(self):
        self.review("frontend")
        self.review("backend")
        self.implement("frontend")
        self.implement()
        self.no_team_records()

    def test_restoring_both_roles_requires_current_role_review_without_team_review(self):
        select_development(self, "backend")
        self.review("backend")
        select_development(self, "frontend", "backend")
        self.rejected("implement", "backend", ("--tasks", "T001"))
        self.review("frontend")
        self.review("backend")
        self.implement()
        self.no_team_records()

    def test_switching_single_role_requires_that_roles_own_review(self):
        select_development(self, "backend")
        self.review("backend")
        select_development(self, "frontend")
        self.rejected("implement", "frontend", ("--tasks", "T001"))
        self.review("frontend")
        self.implement("frontend")
        self.no_team_records()

    def test_dual_role_handoff_binds_its_role_review_without_other_role_or_team_review(self):
        self.review("backend")
        self.mark("backend", "T001", "T002", "T003")
        fingerprint = self.handoff()
        self.assertNotIn("team_review", fingerprint)
        self.assertEqual(fingerprint["development_review"]["role"], "backend")
        self.no_team_records()

    def test_dual_role_coding_does_not_wait_for_unrelated_role_material(self):
        for role in ("frontend", "qa"):
            shutil.rmtree(self.feature / role)
        self.review("backend")
        self.implement()
        self.no_team_records()

    def test_dual_role_qa_report_requires_all_current_roles_without_team_review(self):
        self.review("backend")
        self.review("qa")
        self.write_json("qa/verification/test-results.json", self.report_record("mock"))
        self.reject_without_dispatch("report", "qa")
        self.review("frontend")
        result, _, output = self.invoke("report", "qa", agent=self.summary_agent("report", "qa"))
        self.assertEqual(result, 0, output)
        receipt = runner.current_report(self.feature)
        review = receipt["fingerprint"]["development_review"]
        self.assertEqual(review["role"], "development")
        self.assertEqual(set(review["fingerprint"]), {"frontend", "backend"})
        self.assertNotIn("team_review", receipt["fingerprint"])
        self.write("frontend/plan.md", "# Changed frontend strategy\nSIMULATION ONLY\n")
        with self.assertRaises(ValueError):
            runner.current_report(self.feature)
        self.implement()
        self.no_team_records()

    def test_dual_role_qa_implementation_requires_own_and_development_reviews(self):
        self.review("backend")
        self.review("qa")
        self.reject_without_dispatch("implement", "qa", ("--tasks", "T001"))
        self.review("frontend")
        self.implement("qa")
        self.no_team_records()

    def test_dual_role_explicit_dependency_must_exist_and_complete(self):
        path = self.feature / "backend/tasks.md"
        path.write_text(path.read_text().replace("实施 FR-001", "实施 FR-001；依赖=frontend:T001"))
        dependency_path = self.feature / "frontend/tasks.md"
        original = dependency_path.read_bytes()
        dependency_path.unlink()
        self.rejected("review", "backend", agent=self.review_agent("backend"))
        dependency_path.write_bytes(original)
        self.review("backend")
        self.reject_without_dispatch("implement", "backend", ("--tasks", "T001"))
        self.mark("frontend", "T001")
        self.reject_without_dispatch("implement", "backend", ("--tasks", "T001"))
        self.review("frontend")
        self.implement()
        self.no_team_records()

    def test_completed_cross_role_non_pre_handoff_dependency_cannot_allow_implementation(self):
        path = self.feature / "backend/tasks.md"
        path.write_text(path.read_text().replace("实施 FR-001", "实施 FR-001；依赖=frontend:T004"))
        self.mark("frontend", "T004")
        self.review("backend")
        for phase in ("handoff", "qa", "report", "release", "future"):
            with self.subTest(phase=phase):
                self.review("frontend", lambda record: record["task_phases"].update(T004=phase))
                self.reject_without_dispatch("implement", "backend", ("--tasks", "T001"))
        self.no_team_records()

    def test_completed_cross_role_non_pre_handoff_dependency_cannot_allow_handoff(self):
        path = self.feature / "backend/tasks.md"
        path.write_text(path.read_text().replace("实施 FR-001", "实施 FR-001；依赖=frontend:T004"))
        self.mark("frontend", "T004")
        self.review("frontend")
        self.review("backend")
        self.mark("backend", "T001", "T002", "T003")
        self.write_json("backend/verification/handoff.json", self.handoff_record())
        self.reject_without_dispatch("handoff", "backend")
        self.no_team_records()

    def test_unrelated_cross_role_phase_does_not_block_selected_independent_task(self):
        path = self.feature / "backend/tasks.md"
        path.write_text(path.read_text().replace("实施 FR-001", "实施 FR-001；依赖=frontend:T004"))
        self.review("backend")

        def simulated(command, **kwargs):
            self.mark("backend", "T006")
            return subprocess.CompletedProcess(command, 0)

        result, _, output = self.invoke("implement", "backend", ("--tasks", "T006"), agent=simulated)
        self.assertEqual(result, 0, output)
        self.no_team_records()

    def test_dual_role_qa_checks_cross_role_phase_without_team_review(self):
        path = self.feature / "backend/tasks.md"
        path.write_text(path.read_text().replace("实施 FR-001", "实施 FR-001；依赖=frontend:T004"))
        self.review("frontend")
        self.review("backend")
        self.review("qa")
        self.reject_without_dispatch("implement", "qa", ("--tasks", "T001"))
        self.no_team_records()

    def test_optional_team_review_pass_preserves_single_role_readiness(self):
        select_development(self, "backend")
        receipt = self.review("backend")
        self.review("team")
        self.assertEqual(runner.current_development_review(self.feature), receipt)
        self.implement()

    def test_new_blocked_team_review_requires_role_reassessment(self):
        select_development(self, "backend")
        self.review("backend")

        def failed(record):
            record["checks"]["requirements_coverage"].update(status="failed", reason="Missing FR-002")
            record["conclusion"] = "blocked"

        self.rejected("review", "team", agent=self.review_agent("team", failed))
        self.reject_without_dispatch("implement", "backend", ("--tasks", "T001"))
        before = {name: path.read_bytes() for name, path in self.review_paths("team").items() if path.exists()}
        self.review("backend")
        self.implement()
        after = {name: path.read_bytes() for name, path in self.review_paths("team").items() if path.exists()}
        self.assertEqual(before, after)

    def test_new_pending_team_review_requires_role_reassessment(self):
        select_development(self, "backend")
        self.review("backend")
        runner.gates.start_review(self.feature, "team", runner.review_context(self.feature, "team"))
        self.rejected("implement", "backend", ("--tasks", "T001"))
        before = {name: path.read_bytes() for name, path in self.review_paths("team").items() if path.exists()}
        self.review("backend")
        self.implement()
        after = {name: path.read_bytes() for name, path in self.review_paths("team").items() if path.exists()}
        self.assertEqual(before, after)

    def test_optional_team_pass_cannot_replace_missing_role_review(self):
        select_development(self, "backend")
        self.review("backend")
        self.review("team")
        self.review_paths("backend")["receipt"].unlink()
        self.rejected("implement", "backend", ("--tasks", "T001"))

    def test_dual_role_existing_team_blocker_requires_each_roles_reassessment(self):
        self.review("frontend")
        self.review("backend")
        self.review("qa")

        def failed(record):
            record["checks"]["requirements_coverage"].update(status="failed", reason="Missing FR-002")
            record["conclusion"] = "blocked"

        self.rejected("review", "team", agent=self.review_agent("team", failed))
        self.rejected("implement", "backend", ("--tasks", "T001"))
        before = {name: path.read_bytes() for name, path in self.review_paths("team").items() if path.exists()}
        self.review("backend")
        self.implement()
        self.reject_without_dispatch("implement", "qa", ("--tasks", "T001"))
        self.review("frontend")
        self.implement("qa")
        after = {name: path.read_bytes() for name, path in self.review_paths("team").items() if path.exists()}
        self.assertEqual(before, after)


class SingleRoleQoderTests(SessionFixture):
    def qoder_role_can_code(self, role, single_role=True):
        if single_role:
            select_development(self, role)
        other = "frontend" if role == "backend" else "backend"
        shutil.rmtree(self.feature / other)
        shutil.rmtree(self.feature / "qa")
        code, output = self.invoke_direct("review", role)
        self.assertEqual(code, 0, output)
        pending = self.pending()
        paths = self.review_paths(role)
        paths["markdown"].write_text(f"# SIMULATION ONLY single {role} review")
        runner.write_json(paths["result"], self.review_result(pending["state"]["context"], role))
        code, output = self.finish(pending)
        self.assertEqual(code, 0, output)
        self.write_root(".agents/skills/speckit-implement/SKILL.md", "# SIMULATION ONLY native implementation")
        code, output = self.invoke_direct("implement", role, extra=("--tasks", "T001"))
        self.assertEqual(code, 0, output)
        pending = self.pending()
        self.mark(role, "T001")
        code, output = self.finish(pending)
        self.assertEqual(code, 0, output)
        self.assertTrue(runner.gates.parse_tasks(self.feature, role)["T001"]["completed"])
        for path in self.review_paths("team").values():
            self.assertFalse(path.exists(), str(path))

    def test_qoder_backend_review_finish_allows_coding_without_team_review(self):
        self.qoder_role_can_code("backend")

    def test_qoder_frontend_review_finish_allows_coding_without_team_review(self):
        self.qoder_role_can_code("frontend")

    def test_qoder_dual_role_backend_codes_after_own_review_without_other_role_material(self):
        self.qoder_role_can_code("backend", single_role=False)

    def test_qoder_dual_role_frontend_codes_after_own_review_without_other_role_material(self):
        self.qoder_role_can_code("frontend", single_role=False)

    def test_qoder_single_role_handoff_and_environment_report_finish_without_team_review(self):
        select_development(self, "backend")
        self.review("backend")
        self.review("qa")
        self.mark("backend", "T001", "T002", "T003")
        self.write_json("backend/verification/handoff.json", self.handoff_record())
        code, output = self.invoke_direct("handoff", "backend")
        self.assertEqual(code, 0, output)
        pending = self.pending()
        self.write("backend/verification/handoff.md", "# SIMULATION ONLY single backend handoff")
        code, output = self.finish(pending)
        self.assertEqual(code, 0, output)
        fingerprint = runner.current_handoff(self.feature, "backend")
        self.assertEqual(fingerprint["development_review"]["role"], "backend")
        self.write_json("qa/verification/test-results.json", self.report_record("environment"))
        code, output = self.invoke_direct("report", "qa")
        self.assertEqual(code, 0, output)
        pending = self.pending()
        self.write("qa/verification/test-report.md", "# SIMULATION ONLY single backend environment report")
        code, output = self.finish(pending)
        self.assertEqual(code, 0, output)
        receipt = runner.current_report(self.feature)
        self.assertEqual(receipt["validation_layer"], "environment")
        self.assertEqual(receipt["fingerprint"]["development_review"]["role"], "backend")
        for path in self.review_paths("team").values():
            self.assertFalse(path.exists(), str(path))

    def test_qoder_finish_rejects_role_review_changed_after_preparation(self):
        select_development(self, "backend")
        self.review("backend")
        self.write_root(".agents/skills/speckit-implement/SKILL.md", "# SIMULATION ONLY native implementation")
        code, output = self.invoke_direct("implement", "backend", extra=("--tasks", "T001"))
        self.assertEqual(code, 0, output)
        pending = self.pending()
        self.mark("backend", "T001")
        runner.gates.start_review(self.feature, "backend", runner.review_context(self.feature, "backend"))
        code, _ = self.finish(pending)
        self.assertNotEqual(code, 0)
