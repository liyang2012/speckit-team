"""Task parsing and completion-history regressions through the offline entry point.

Every fixture is temporary and explicitly fictional. The real main() runs with
simulated dispatch; these checks do not prove AI execution or business delivery.
"""

import json
import subprocess
from unittest.mock import patch

from test_gates import LEGACY, StrictFixture, runner, workflow_inputs


class TaskParsingTests(StrictFixture):
    def tasks_path(self):
        return self.feature / "backend/tasks.md"

    def spaced_task(self, separator, completed=False):
        original = self.tasks_path().read_text(encoding="utf-8")
        row = next(line for line in original.splitlines() if "T001 " in line)
        replacement = row.replace("[ ] T001", f"[{'x' if completed else ' '}]{separator}T001")
        self.write("backend/tasks.md", original.replace(row, replacement))
        return self.tasks_path().read_text(encoding="utf-8"), replacement

    def unexpected_dispatch(self, *args, **kwargs):
        self.fail("Invalid selected tasks must be rejected before dispatch")

    def assert_tasks_rejected_without_new_baseline(self, replacement):
        baseline = self.feature / "backend" / runner.BASELINE
        original_baseline = baseline.read_bytes()
        dispatched = []

        def simulated(command, **kwargs):
            dispatched.append(command)
            self.write("backend/tasks.md", replacement)
            return subprocess.CompletedProcess(command, 0)

        with patch.object(runner, "record_baseline", wraps=runner.record_baseline) as record:
            self.rejected("tasks", "backend", agent=simulated)
        self.assertEqual(len(dispatched), 1)
        record.assert_not_called()
        self.assertEqual(baseline.read_bytes(), original_baseline)

    def assert_spaced_implementation(self, separator):
        self.spaced_task(separator)
        self.approve()
        self.assertTrue(runner.current_review(self.feature, "backend")["passed"])
        self.assertTrue(runner.current_review(self.feature, "team")["passed"])

        def simulated(command, **kwargs):
            inputs = workflow_inputs(command)
            self.assertEqual(inputs["role"], "backend")
            self.assertEqual(inputs["task_ids"], "T001")
            content = self.tasks_path().read_text(encoding="utf-8")
            self.write("backend/tasks.md", content.replace(f"[ ]{separator}T001", f"[x]{separator}T001"))
            return subprocess.CompletedProcess(command, 0)

        result, dispatch, _ = self.invoke("implement", "backend", ("--tasks", "T001"), agent=simulated)
        self.assertEqual(result, 0)
        self.assertEqual(dispatch.call_count, 1)
        self.assertTrue(runner.gates.parse_tasks(self.feature, "backend")["T001"]["completed"])
        self.assertTrue(runner.current_review(self.feature, "team")["passed"])

    def test_multiple_spaces_are_accepted_by_strict_implementation(self):
        self.assert_spaced_implementation("   ")

    def test_tab_is_accepted_by_strict_implementation(self):
        self.assert_spaced_implementation("\t")

    def test_task_span_recognized_across_lines_is_accepted_by_strict_implementation(self):
        self.assert_spaced_implementation("\n")

    def test_completed_spaced_task_cannot_be_reopened(self):
        initial = self.tasks_path().read_text(encoding="utf-8")
        for separator in ("   ", "\t"):
            with self.subTest(separator=repr(separator)):
                self.write("backend/tasks.md", initial)
                original, row = self.spaced_task(separator, completed=True)
                replacement = original.replace(row, row.replace("[x]", "[ ]"))
                self.assert_tasks_rejected_without_new_baseline(replacement)

    def test_completed_spaced_task_cannot_be_deleted(self):
        initial = self.tasks_path().read_text(encoding="utf-8")
        for separator in ("   ", "\t"):
            with self.subTest(separator=repr(separator)):
                self.write("backend/tasks.md", initial)
                original, row = self.spaced_task(separator, completed=True)
                self.assert_tasks_rejected_without_new_baseline(original.replace(row + "\n", ""))

    def test_completed_spaced_task_body_cannot_be_rewritten(self):
        initial = self.tasks_path().read_text(encoding="utf-8")
        for separator in ("   ", "\t"):
            with self.subTest(separator=repr(separator)):
                self.write("backend/tasks.md", initial)
                original, row = self.spaced_task(separator, completed=True)
                self.assert_tasks_rejected_without_new_baseline(original.replace(row, row + "；改写完成事实"))

    def test_completed_spaced_task_format_cannot_be_rewritten(self):
        original, row = self.spaced_task("\t", completed=True)
        replacement = original.replace(row, row.replace("[x]\tT001", "[x] T001"))
        self.assert_tasks_rejected_without_new_baseline(replacement)

    def test_completed_task_span_recognized_by_review_cannot_hide_across_lines(self):
        original, row = self.spaced_task("\n", completed=True)
        self.assertTrue(runner.gates.parse_tasks(self.feature, "backend")["T001"]["completed"])
        self.assert_tasks_rejected_without_new_baseline(original.replace(row, row.replace("[x]", "[ ]")))

    def test_completed_task_span_recognized_across_lines_cannot_be_deleted(self):
        original, row = self.spaced_task("\n", completed=True)
        self.assert_tasks_rejected_without_new_baseline(original.replace(row + "\n", ""))

    def test_blank_lines_before_unchanged_completed_task_do_not_block_coordination(self):
        original, row = self.spaced_task("\t", completed=True)

        def simulated(command, **kwargs):
            self.write("backend/tasks.md", original.replace(row, "\n\n" + row))
            return subprocess.CompletedProcess(command, 0)

        result, dispatch, _ = self.invoke("tasks", "backend", agent=simulated)
        self.assertEqual(result, 0)
        self.assertEqual(dispatch.call_count, 1)
        self.assertTrue(runner.gates.parse_tasks(self.feature, "backend")["T001"]["completed"])

    def test_completed_spaced_task_is_preserved_while_unfinished_task_is_coordinated(self):
        original, completed_row = self.spaced_task("   ", completed=True)
        unfinished = "- [ ] T006 负责人=backend；实施 FR-002"

        def simulated(command, **kwargs):
            self.write("backend/tasks.md", original.replace(unfinished, unfinished + "；协调验收细节"))
            return subprocess.CompletedProcess(command, 0)

        result, dispatch, _ = self.invoke("tasks", "backend", agent=simulated)
        self.assertEqual(result, 0)
        self.assertEqual(dispatch.call_count, 1)
        self.assertIn(completed_row, self.tasks_path().read_text(encoding="utf-8"))
        self.assertTrue(runner.gates.parse_tasks(self.feature, "backend")["T001"]["completed"])

    def test_unfinished_spaced_task_can_be_coordinated(self):
        original, row = self.spaced_task("\t")

        def simulated(command, **kwargs):
            self.write("backend/tasks.md", original.replace(row, row + "；补充未完成任务说明"))
            return subprocess.CompletedProcess(command, 0)

        result, dispatch, _ = self.invoke("tasks", "backend", agent=simulated)
        self.assertEqual(result, 0)
        self.assertEqual(dispatch.call_count, 1)
        self.assertFalse(runner.gates.parse_tasks(self.feature, "backend")["T001"]["completed"])

    def test_initial_strict_tasks_do_not_require_an_existing_task_file(self):
        content = self.tasks_path().read_text(encoding="utf-8").replace("[ ] T001", "[ ]\tT001")
        self.tasks_path().unlink()

        def simulated(command, **kwargs):
            self.write("backend/tasks.md", content)
            return subprocess.CompletedProcess(command, 0)

        result, dispatch, _ = self.invoke("tasks", "backend", agent=simulated)
        self.assertEqual(result, 0)
        self.assertEqual(dispatch.call_count, 1)
        self.assertIn("T001", runner.gates.parse_tasks(self.feature, "backend"))

    def test_tasks_can_repair_an_invalid_unfinished_owner(self):
        valid = self.tasks_path().read_text(encoding="utf-8")
        self.write("backend/tasks.md", valid.replace("T001 负责人=backend", "T001 负责人=incorrect"))

        def simulated(command, **kwargs):
            self.write("backend/tasks.md", valid)
            return subprocess.CompletedProcess(command, 0)

        result, dispatch, _ = self.invoke("tasks", "backend", agent=simulated)
        self.assertEqual(result, 0)
        self.assertEqual(dispatch.call_count, 1)
        self.assertEqual(runner.gates.parse_tasks(self.feature, "backend")["T001"]["owner"], "backend")

    def test_tasks_can_repair_malformed_unfinished_task_syntax(self):
        valid = self.tasks_path().read_text(encoding="utf-8")
        for malformed in (valid.replace("[ ] T001", "[?] T001"), valid.replace("[ ] T001", "[ ] T12")):
            with self.subTest(malformed=malformed):
                self.write("backend/tasks.md", malformed)

                def simulated(command, **kwargs):
                    self.write("backend/tasks.md", valid)
                    return subprocess.CompletedProcess(command, 0)

                result, dispatch, _ = self.invoke("tasks", "backend", agent=simulated)
                self.assertEqual(result, 0)
                self.assertEqual(dispatch.call_count, 1)
                self.assertIn("T001", runner.gates.parse_tasks(self.feature, "backend"))

    def test_tasks_output_duplicate_spaced_id_does_not_register_baseline(self):
        original = self.tasks_path().read_text(encoding="utf-8")
        self.assert_tasks_rejected_without_new_baseline(original + "- [ ]\tT001 负责人=backend；重复编号\n")

    def test_tasks_output_incorrect_owner_does_not_register_baseline(self):
        original = self.tasks_path().read_text(encoding="utf-8")
        replacement = original.replace("T001 负责人=backend", "T001 负责人=qa")
        self.assert_tasks_rejected_without_new_baseline(replacement)

    def test_duplicate_spaced_id_rejects_implementation_without_dispatch(self):
        self.approve()
        content = self.tasks_path().read_text(encoding="utf-8")
        self.write("backend/tasks.md", content + "- [ ]\tT001 负责人=backend；重复编号\n")
        self.rejected("implement", "backend", ("--tasks", "T001"), agent=self.unexpected_dispatch)

    def test_incorrect_selected_owner_rejects_implementation_without_dispatch(self):
        self.approve()
        content = self.tasks_path().read_text(encoding="utf-8")
        self.write("backend/tasks.md", content.replace("T001 负责人=backend", "T001 负责人=qa"))
        self.rejected("implement", "backend", ("--tasks", "T001"), agent=self.unexpected_dispatch)

    def legacy(self):
        self.write_root(LEGACY, json.dumps({"schema_version": "1.0", "feature_directories": ["specs/001-strict"]}))
        self.accept()
        runner.record_baseline(self.feature, "backend", "plan")
        runner.record_baseline(self.feature, "backend", "tasks")

    def test_legacy_implementation_does_not_gain_a_global_strict_parser_gate(self):
        self.legacy()
        (self.feature / "backend/governance.json").unlink()
        content = self.tasks_path().read_text(encoding="utf-8")
        self.write("backend/tasks.md", content.replace("T006 负责人=backend", "T006 负责人=historical"))
        result, dispatch, _ = self.invoke("implement", "backend", ("--tasks", "T001"),
                                          agent=lambda command, **kwargs: subprocess.CompletedProcess(command, 0))
        self.assertEqual(result, 0)
        self.assertEqual(dispatch.call_count, 1)

    def test_legacy_implementation_accepts_valid_spaces_and_tabs_without_review(self):
        initial = self.tasks_path().read_text(encoding="utf-8")
        self.legacy()
        for separator in ("   ", "\t", "\n"):
            with self.subTest(separator=repr(separator)):
                self.write("backend/tasks.md", initial)
                self.spaced_task(separator)
                result, dispatch, _ = self.invoke(
                    "implement", "backend", ("--tasks", "T001"),
                    agent=lambda command, **kwargs: subprocess.CompletedProcess(command, 0))
                self.assertEqual(result, 0)
                self.assertEqual(dispatch.call_count, 1)

    def test_legacy_completed_spaced_task_cannot_be_reopened(self):
        initial = self.tasks_path().read_text(encoding="utf-8")
        self.legacy()
        for separator in ("   ", "\t"):
            with self.subTest(separator=repr(separator)):
                self.write("backend/tasks.md", initial)
                original, row = self.spaced_task(separator, completed=True)
                self.assert_tasks_rejected_without_new_baseline(original.replace(row, row.replace("[x]", "[ ]")))

    def test_legacy_completed_task_span_across_lines_cannot_be_reopened_or_deleted(self):
        initial = self.tasks_path().read_text(encoding="utf-8")
        self.legacy()
        for delete in (False, True):
            with self.subTest(delete=delete):
                self.write("backend/tasks.md", initial)
                original, row = self.spaced_task("\n", completed=True)
                replacement = original.replace(row + "\n", "") if delete else original.replace(row, row.replace("[x]", "[ ]"))
                self.assert_tasks_rejected_without_new_baseline(replacement)

    def test_legacy_selected_spaced_duplicate_or_wrong_owner_rejects_implementation(self):
        initial = self.tasks_path().read_text(encoding="utf-8")
        self.legacy()
        invalid = (
            initial + "- [ ]\tT001 负责人=backend；重复编号\n",
            initial.replace("[ ] T001 负责人=backend", "[ ]\tT001 负责人=qa"),
        )
        for content in invalid:
            with self.subTest(content=content):
                self.write("backend/tasks.md", content)
                self.rejected("implement", "backend", ("--tasks", "T001"), agent=self.unexpected_dispatch)

    def test_legacy_completed_dependencies_accept_valid_spaces_and_tabs(self):
        self.legacy()
        runner.record_baseline(self.feature, "frontend", "plan")
        runner.record_baseline(self.feature, "frontend", "tasks")
        frontend = self.feature / "frontend/tasks.md"
        initial = frontend.read_text(encoding="utf-8")
        self.write("backend/tasks.md", self.tasks_path().read_text(encoding="utf-8").replace(
            "T001 负责人=backend；实施 FR-001", "T001 负责人=backend；实施 FR-001；依赖=frontend:T001"))
        for separator in ("   ", "\t", "\n"):
            with self.subTest(separator=repr(separator)):
                self.write("frontend/tasks.md", initial.replace("[ ] T001", f"[x]{separator}T001"))
                result, dispatch, _ = self.invoke(
                    "implement", "backend", ("--tasks", "T001"),
                    agent=lambda command, **kwargs: subprocess.CompletedProcess(command, 0))
                self.assertEqual(result, 0)
                self.assertEqual(dispatch.call_count, 1)

    def test_legacy_duplicate_or_unfinished_spaced_dependencies_remain_blocked(self):
        self.legacy()
        runner.record_baseline(self.feature, "frontend", "plan")
        runner.record_baseline(self.feature, "frontend", "tasks")
        initial = (self.feature / "frontend/tasks.md").read_text(encoding="utf-8")
        self.write("backend/tasks.md", self.tasks_path().read_text(encoding="utf-8").replace(
            "T001 负责人=backend；实施 FR-001", "T001 负责人=backend；实施 FR-001；依赖=frontend:T001"))
        invalid = (
            initial.replace("[ ] T001", "[ ]\tT001"),
            initial.replace("[ ] T001", "[x] T001") + "- [x]\tT001 负责人=frontend；重复依赖编号\n",
        )
        for content in invalid:
            with self.subTest(content=content):
                self.write("frontend/tasks.md", content)
                self.rejected("implement", "backend", ("--tasks", "T001"), agent=self.unexpected_dispatch)

    def test_legacy_tasks_do_not_gain_a_global_strict_output_gate(self):
        self.legacy()
        content = self.tasks_path().read_text(encoding="utf-8")

        def simulated(command, **kwargs):
            self.write("backend/tasks.md", content.replace("T006 负责人=backend", "T006 负责人=historical"))
            return subprocess.CompletedProcess(command, 0)

        result, dispatch, _ = self.invoke("tasks", "backend", agent=simulated)
        self.assertEqual(result, 0)
        self.assertEqual(dispatch.call_count, 1)
