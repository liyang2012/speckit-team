"""Role applicability and deferred QA through actual gates with offline agents."""

import copy
import shutil
import subprocess

from test_direct import SessionFixture
from test_gates import StrictFixture, runner


class RoleGateTests(StrictFixture):
    def select_roles(self, *roles):
        result, dispatch, output = self.invoke("configure-gates", extra=("--dev-roles", *roles))
        self.assertEqual(result, 0, output)
        dispatch.assert_not_called()
        reviewers = tuple(argument for role in roles for argument in ("--reviewer", f"{role}=Actual fixture reviewer"))
        result, dispatch, output = self.invoke("accept-contracts", extra=reviewers)
        self.assertEqual(result, 0, output)
        dispatch.assert_not_called()
        for role in runner.gates.required_roles(runner.gate_config(self.feature)):
            runner.record_baseline(self.feature, role, "plan")
            runner.record_baseline(self.feature, role, "tasks")

    def approve_development(self):
        for role in runner.gates.development_roles(runner.gate_config(self.feature)):
            self.review(role)
        return self.review("team")

    def implement(self, role):
        def simulated(command, **kwargs):
            self.mark(role, "T001")
            return subprocess.CompletedProcess(command, 0)

        result, dispatch, output = self.invoke("implement", role, ("--tasks", "T001"), agent=simulated)
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        self.assertTrue(runner.gates.parse_tasks(self.feature, role)["T001"]["completed"])

    def test_default_configuration_keeps_development_roles_and_qa_required(self):
        config = runner.gate_config(self.feature)
        self.assertEqual(runner.gates.required_roles(config), ["frontend", "backend", "qa"])
        receipt = self.approve_development()
        self.assertEqual(receipt["context"]["review_scope"], ["frontend", "backend"])

    def test_backend_only_can_code_without_frontend_or_qa_material(self):
        self.select_roles("backend")
        shutil.rmtree(self.feature / "frontend")
        shutil.rmtree(self.feature / "qa")
        receipt = self.approve_development()
        self.assertEqual(receipt["context"]["review_scope"], ["backend"])
        self.assertEqual(runner.gate_config(self.feature)["qa"]["status"], "required")
        self.implement("backend")
        self.rejected("plan", "frontend")

    def test_frontend_only_can_code_without_backend_or_qa_material(self):
        self.select_roles("frontend")
        shutil.rmtree(self.feature / "backend")
        shutil.rmtree(self.feature / "qa")
        self.approve_development()
        self.implement("frontend")
        self.rejected("plan", "backend")

    def test_omitted_role_material_is_preserved_and_does_not_block(self):
        original = {path.relative_to(self.feature): path.read_bytes()
                    for path in (self.feature / "frontend").rglob("*") if path.is_file()}
        self.select_roles("backend")
        receipt = self.approve_development()
        self.assertFalse(any(name.startswith("frontend/") for name in receipt["fingerprint"]["inputs"]))
        for path, data in original.items():
            self.assertEqual((self.feature / path).read_bytes(), data)

    def test_role_selection_is_preserved_when_other_gates_change(self):
        self.select_roles("backend")
        self.invoke("configure-gates", extra=("--qa", "not_applicable", "--reason", "No QA work",
                                                "--alternative", "Development isolated tests"))
        self.invoke("configure-gates", extra=("--contracts", "not_applicable",
                                                "--contracts-reason", "No protocol change",
                                                "--contracts-alternative", "Caller checks"))
        config = runner.gate_config(self.feature)
        self.assertEqual(config["development_roles"], ["backend"])
        self.assertEqual(config["qa"]["status"], "not_applicable")
        self.assertEqual(config["contracts"]["status"], "not_applicable")
        self.invoke("configure-gates", extra=("--dev-roles", "backend", "frontend"))
        config = runner.gate_config(self.feature)
        self.assertEqual(config["development_roles"], ["frontend", "backend"])
        self.assertEqual(config["qa"]["status"], "not_applicable")
        self.assertEqual(config["contracts"]["status"], "not_applicable")

    def test_invalid_role_selection_rejected_without_writing_config(self):
        self.rejected("configure-gates", extra=("--dev-roles", "backend", "backend"))
        self.assertFalse((self.feature / "contracts/gates.json").exists())
        for roles in ([], ["qa"], ["backend", "backend"], "backend"):
            with self.subTest(roles=roles), self.assertRaises(ValueError):
                config = copy.deepcopy(runner.gate_config(self.feature))
                config["development_roles"] = roles
                runner.gates._validate_config(config)

    def test_role_configuration_only_accepted_by_configure_gates(self):
        self.rejected("plan", "backend", extra=("--dev-roles", "backend"))

    def test_active_role_reviewer_is_still_required(self):
        self.select_roles("backend")
        self.rejected("accept-contracts", extra=("--reviewer", "frontend=Someone else"))

    def test_explicit_backend_confirmation_keeps_both_development_roles(self):
        frontend = {path.relative_to(self.feature): path.read_bytes()
                    for path in (self.feature / "frontend").rglob("*") if path.is_file()}
        self.rejected("accept-contracts", extra=("--reviewer", "backend=Backend reviewer"))
        code, dispatch, output = self.invoke("configure-gates", extra=("--contract-confirmation-roles", "backend"))
        self.assertEqual(code, 0, output)
        dispatch.assert_not_called()
        config = runner.gate_config(self.feature)
        self.assertEqual(runner.gates.development_roles(config), ["frontend", "backend"])
        self.assertEqual(runner.gates.required_roles(config), ["frontend", "backend", "qa"])
        self.assertEqual(runner.gates.contract_confirmation_roles(config), ["backend"])
        self.assertEqual(runner.gates.review_roles(config, "team"), ["frontend", "backend"])
        with self.assertRaises(ValueError):
            runner.accepted_fingerprint(self.feature)
        code, dispatch, output = self.invoke("accept-contracts", extra=("--reviewer", "backend=Backend reviewer"))
        self.assertEqual(code, 0, output)
        dispatch.assert_not_called()
        self.assertEqual(runner.read_json(self.feature / runner.RECEIPT)["reviewers"], {"backend": "Backend reviewer"})
        runner.accepted_fingerprint(self.feature)
        runner.record_baseline(self.feature, "backend", "plan")
        runner.record_baseline(self.feature, "backend", "tasks")
        self.review("backend")
        self.implement("backend")
        for path, data in frontend.items():
            self.assertEqual((self.feature / path).read_bytes(), data)

    def test_confirmation_roles_preserved_across_other_configuration_changes(self):
        self.invoke("configure-gates", extra=("--contract-confirmation-roles", "backend"))
        for extra in (("--qa", "not_applicable", "--reason", "No QA work", "--alternative", "Isolated tests"),
                      ("--contracts", "not_applicable", "--contracts-reason", "No protocol change", "--contracts-alternative", "Caller checks"),
                      ("--contracts", "required")):
            code, _, output = self.invoke("configure-gates", extra=extra)
            self.assertEqual(code, 0, output)
            self.assertEqual(runner.gates.contract_confirmation_roles(runner.gate_config(self.feature)), ["backend"])

    def test_confirmation_roles_must_be_nonempty_unique_participating_developers(self):
        self.select_roles("backend")
        original = (self.feature / "contracts/gates.json").read_bytes()
        for roles in ([], ["qa"], ["backend", "backend"], ["frontend"], "backend"):
            with self.subTest(roles=roles), self.assertRaises(ValueError):
                runner.gates.configure_gates(self.root, self.feature, contract_confirmation_roles=roles)
            self.assertEqual((self.feature / "contracts/gates.json").read_bytes(), original)
        self.rejected("configure-gates", extra=("--contract-confirmation-roles", "backend", "backend"))

    def test_confirmation_configuration_is_not_an_acceptance_override(self):
        self.invoke("configure-gates", extra=("--contract-confirmation-roles", "backend"))
        self.rejected("accept-contracts", extra=("--reviewer", "frontend=Other reviewer"))
        self.rejected("accept-contracts", extra=("--contract-confirmation-roles", "backend", "--reviewer", "backend=Reviewer"))
        self.rejected("plan", "backend", extra=("--contract-confirmation-roles", "backend"))
        code, _, output = self.invoke("accept-contracts", extra=("--reviewer", "backend=Reviewer"))
        self.assertEqual(code, 0, output)
        self.invoke("configure-gates", extra=("--contract-confirmation-roles", "frontend", "backend"))
        with self.assertRaises(ValueError):
            runner.accepted_fingerprint(self.feature)
        self.rejected("accept-contracts", extra=("--reviewer", "backend=Reviewer"))

    def test_confirmation_selection_cannot_silently_follow_a_developer_removal(self):
        self.invoke("configure-gates", extra=("--contract-confirmation-roles", "frontend"))
        original = (self.feature / "contracts/gates.json").read_bytes()
        self.rejected("configure-gates", extra=("--dev-roles", "backend"))
        self.assertEqual((self.feature / "contracts/gates.json").read_bytes(), original)
        code, _, output = self.invoke("configure-gates", extra=("--dev-roles", "backend", "--contract-confirmation-roles", "backend"))
        self.assertEqual(code, 0, output)

    def test_role_change_invalidates_previous_confirmation_and_reviews(self):
        self.approve_development()
        self.invoke("configure-gates", extra=("--dev-roles", "backend"))
        with self.assertRaises(ValueError):
            runner.accepted_fingerprint(self.feature)
        self.rejected("implement", "backend", extra=("--tasks", "T001"))

    def test_delayed_qa_planning_and_review_do_not_invalidate_development(self):
        shutil.rmtree(self.feature / "qa")
        original = self.approve_development()
        self.implement("backend")
        self.rejected("implement", "qa", extra=("--tasks", "T001"))
        self.prepare("qa")
        self.rejected("implement", "qa", extra=("--tasks", "T001"))
        self.review("qa")
        self.assertEqual(runner.current_review(self.feature, "team"), original)
        self.implement("qa")
        self.write("qa/plan.md", "# Changed QA strategy\nNeeds separate review\n")
        self.assertEqual(runner.current_review(self.feature, "team"), original)
        self.rejected("implement", "qa", extra=("--tasks", "T001"))

    def test_qa_report_still_requires_own_review_and_environment_handoff(self):
        self.select_roles("backend")
        self.approve_development()
        self.write_json("qa/verification/test-results.json", self.report_record("environment"))
        self.rejected("report", "qa", agent=self.summary_agent("report", "qa"))
        self.review("qa")
        self.rejected("report", "qa", agent=self.summary_agent("report", "qa"))
        self.mark("backend", "T001", "T002", "T003")
        self.handoff()
        result, dispatch, output = self.invoke("report", "qa", agent=self.summary_agent("report", "qa"))
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)

    def test_report_rejects_versions_of_omitted_role(self):
        self.select_roles("backend")
        self.approve_development()
        self.review("qa")
        record = self.report_record()
        record["versions"] = {"frontend": "SIM-v1"}
        self.write_json("qa/verification/test-results.json", record)
        self.rejected("report", "qa", agent=self.summary_agent("report", "qa"))

    def test_explicit_dependency_on_omitted_role_is_rejected(self):
        self.select_roles("backend")
        path = self.feature / "backend/tasks.md"
        path.write_text(path.read_text().replace("实施 FR-001", "实施 FR-001；依赖=frontend:T001"))
        self.rejected("review", "backend", agent=self.review_agent("backend"))

    def test_explicit_qa_dependency_cannot_be_missing_or_unfinished(self):
        path = self.feature / "backend/tasks.md"
        path.write_text(path.read_text().replace("实施 FR-001", "实施 FR-001；依赖=qa:T001"))
        qa_path = self.feature / "qa/tasks.md"
        original = qa_path.read_bytes()
        qa_path.unlink()
        self.rejected("review", "backend", agent=self.review_agent("backend"))
        qa_path.write_bytes(original)
        self.approve_development()
        self.rejected("implement", "backend", extra=("--tasks", "T001"))
        self.mark("qa", "T001")
        self.implement("backend")
        qa_path.write_text(qa_path.read_text().replace("准备及执行", "改变业务预期并执行"))
        with self.assertRaises(ValueError):
            runner.current_review(self.feature, "backend")

    def test_codex_implementation_can_mark_crlf_tasks_and_keep_current_reviews(self):
        self.select_roles("backend")
        shutil.rmtree(self.feature / "frontend")
        shutil.rmtree(self.feature / "qa")
        receipt = self.approve_development()
        path = self.feature / "backend/tasks.md"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertIn(b"\r\n", path.read_bytes())
        self.assertEqual(runner.current_review(self.feature, "team"), receipt)
        self.implement("backend")
        self.assertNotIn(b"\r\n", path.read_bytes())
        self.assertEqual(runner.current_review(self.feature, "team"), receipt)


class RoleDirectTests(SessionFixture):
    def test_qoder_single_role_review_and_implementation_with_deferred_qa(self):
        code, output = self.invoke_direct("configure-gates", "team", extra=("--dev-roles", "backend"))
        self.assertEqual(code, 0, output)
        code, output = self.invoke_direct("accept-contracts", "team", extra=("--reviewer", "backend=Actual fixture reviewer"))
        self.assertEqual(code, 0, output)
        runner.record_baseline(self.feature, "backend", "plan")
        runner.record_baseline(self.feature, "backend", "tasks")
        shutil.rmtree(self.feature / "frontend")
        shutil.rmtree(self.feature / "qa")
        for role in ("backend", "team"):
            code, output = self.invoke_direct("review", role)
            self.assertEqual(code, 0, output)
            pending = self.pending()
            paths = self.review_paths(role)
            paths["markdown"].write_text("# SIMULATION ONLY role-scoped review")
            runner.write_json(paths["result"], self.review_result(pending["state"]["context"], role))
            code, output = self.finish(pending)
            self.assertEqual(code, 0, output)
        self.write_root(".agents/skills/speckit-implement/SKILL.md", "# SIMULATION ONLY implement")
        code, output = self.invoke_direct("implement", "backend", extra=("--tasks", "T001"))
        self.assertEqual(code, 0, output)
        pending = self.pending()
        self.mark("backend", "T001")
        code, output = self.finish(pending)
        self.assertEqual(code, 0, output)

    def test_qoder_implementation_can_finish_after_crlf_task_checkbox_write(self):
        shutil.rmtree(self.feature / "qa")
        for role in ("frontend", "backend", "team"):
            self.review(role)
        receipt = runner.current_review(self.feature, "team")
        self.write_root(".agents/skills/speckit-implement/SKILL.md", "# SIMULATION ONLY implement")
        path = self.feature / "backend/tasks.md"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertIn(b"\r\n", path.read_bytes())
        code, output = self.invoke_direct("implement", "backend", extra=("--tasks", "T001"))
        self.assertEqual(code, 0, output)
        pending = self.pending()
        self.mark("backend", "T001")
        self.assertNotIn(b"\r\n", path.read_bytes())
        code, output = self.finish(pending)
        self.assertEqual(code, 0, output)
        self.assertIn("所选任务已全部标记完成", output)
        self.assertTrue(runner.gates.parse_tasks(self.feature, "backend")["T001"]["completed"])
        self.assertEqual(runner.current_review(self.feature, "team"), receipt)
