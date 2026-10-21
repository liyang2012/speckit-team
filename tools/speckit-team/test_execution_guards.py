"""Exercise post-dispatch protections against fictional, isolated mutations."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from test_gates import LEGACY, StrictFixture, runner


class TaskGuardCases:
    def setUp(self):
        super().setUp()
        if self.mode == "legacy":
            self.write_root(LEGACY, json.dumps({"schema_version": "1.0",
                                               "feature_directories": ["specs/001-strict"]}))
            self.accept()
            for role in ("frontend", "backend", "qa"):
                runner.record_baseline(self.feature, role, "plan")
                runner.record_baseline(self.feature, role, "tasks")
        else:
            for role in ("frontend", "backend", "qa", "team"):
                self.review(role)

    def implement(self, mutate=None, code=0, error=None):
        def dispatched(command, **kwargs):
            if mutate:
                mutate()
            if error:
                raise error
            return subprocess.CompletedProcess(command, code)
        return self.invoke("implement", "backend", ("--tasks", "T001"), agent=dispatched)

    def test_only_selected_completion_is_allowed(self):
        result, dispatch, output = self.implement(lambda: self.mark("backend", "T001"))
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        self.assertIn("本轮所选任务已全部标记完成", output)
        self.assertIn("- [ ] T006", (self.feature / "backend/tasks.md").read_text())

    def test_unselected_completion_is_rejected_and_preserved(self):
        baseline = (self.feature / "backend/.team-baseline.json").read_bytes()
        with self.assertRaises(SystemExit) as error:
            self.implement(lambda: self.mark("backend", "T001", "T006"))
        self.assertEqual(error.exception.code, 2)
        self.assertIn("- [x] T006", (self.feature / "backend/tasks.md").read_text())
        self.assertEqual((self.feature / "backend/.team-baseline.json").read_bytes(), baseline)

    def test_selected_completed_task_cannot_be_reopened(self):
        self.mark("backend", "T001")
        with self.assertRaises(SystemExit):
            self.implement(lambda: self.mark("backend", "T001", complete=False))

    def test_task_definition_mutation_is_rejected(self):
        def change():
            path = self.feature / "backend/tasks.md"
            path.write_text(path.read_text().replace("实施 FR-001", "silently changed definition"))
        with self.assertRaises(SystemExit):
            self.implement(change)

    def test_unfinished_selection_is_reported_without_claiming_completion(self):
        result, _, output = self.implement()
        self.assertEqual(result, 0, output)
        self.assertIn("所选任务尚未全部完成：T001", output)
        self.assertNotIn("本轮所选任务已全部标记完成", output)

    def test_failed_process_still_checks_unselected_task_mutation(self):
        with self.assertRaises(SystemExit) as error:
            self.implement(lambda: self.mark("backend", "T006"), code=17)
        self.assertEqual(error.exception.code, 2)

    def test_exception_still_checks_task_state(self):
        with patch.object(runner, "check_implementation_tasks", wraps=runner.check_implementation_tasks) as guard:
            with self.assertRaises(SystemExit):
                self.implement(lambda: self.mark("backend", "T006"), error=RuntimeError("fixture failure"))
        self.assertEqual(guard.call_count, 1)

    def test_unmodified_failed_process_keeps_failure(self):
        result, _, _ = self.implement(code=17)
        self.assertEqual(result, 17)


class StrictTaskGuards(TaskGuardCases, StrictFixture):
    mode = "strict"


class LegacyTaskGuards(TaskGuardCases, StrictFixture):
    mode = "legacy"


class ReviewGuards(StrictFixture):
    def test_outside_feature_source_write_cannot_receive_passed_receipt(self):
        self.write_root("fictional-backend/src/App.java", "class App { int value = 1; }")
        agent = self.review_agent("backend", extra_write=lambda: self.write_root(
            "fictional-backend/src/App.java", "class App { int value = 999; }"))
        with self.assertRaises(SystemExit) as error:
            self.invoke("review", "backend", agent=agent)
        self.assertEqual(error.exception.code, 2)
        self.assertIn("999", (self.root / "fictional-backend/src/App.java").read_text())
        with self.assertRaises(ValueError):
            runner.current_review(self.feature, "backend")

    def test_existing_dirty_and_ignored_source_is_valid_baseline(self):
        self.write_root(".gitignore", "fictional-backend/local.py\n")
        self.write_root("fictional-backend/local.py", "# pre-existing uncommitted source")
        self.review("backend")

    def test_failed_dispatch_is_audited_before_returning(self):
        def bad(command, **kwargs):
            self.write_root("fictional-backend/ignored.py", "# unauthorized")
            return subprocess.CompletedProcess(command, 17)
        with self.assertRaises(SystemExit) as error:
            self.invoke("review", "backend", agent=bad)
        self.assertEqual(error.exception.code, 2)

    def test_exception_dispatch_is_audited(self):
        def bad(command, **kwargs):
            self.write_root("fictional-backend/other.py", "# unauthorized")
            raise RuntimeError("fixture failure")
        with patch.object(runner.audit, "compare", wraps=runner.audit.compare) as guard:
            with self.assertRaises(SystemExit):
                self.invoke("review", "backend", agent=bad)
        self.assertEqual(guard.call_count, 1)

    def test_exact_native_run_metadata_and_report_outputs_are_allowed(self):
        def good(command, **kwargs):
            identifier = kwargs["env"]["SPECKIT_WORKFLOW_RUN_ID"]
            for name in ("workflow.yml", "state.json", "inputs.json", "log.jsonl"):
                self.write_root(f".specify/workflows/runs/{identifier}/{name}", "fixture native metadata")
            return self.review_agent("backend")(command, **kwargs)
        result, _, output = self.invoke("review", "backend", agent=good)
        self.assertEqual(result, 0, output)
        self.assertTrue(runner.current_review(self.feature, "backend")["passed"])

    def test_older_native_run_is_protected(self):
        self.write_root(".specify/workflows/runs/old-run/state.json", "original")
        agent = self.review_agent("backend", extra_write=lambda: self.write_root(
            ".specify/workflows/runs/old-run/state.json", "changed"))
        with self.assertRaises(SystemExit):
            self.invoke("review", "backend", agent=agent)

    def test_legacy_review_does_not_allow_external_or_report_writes(self):
        self.write_root(LEGACY, json.dumps({"schema_version": "1.0", "feature_directories": ["specs/001-strict"]}))
        self.accept()
        runner.record_baseline(self.feature, "backend", "plan")
        runner.record_baseline(self.feature, "backend", "tasks")

        def bad(command, **kwargs):
            self.write_root("fictional-backend/extra.txt", "changed")
            return subprocess.CompletedProcess(command, 0)
        with self.assertRaises(SystemExit):
            self.invoke("review", "backend", agent=bad)

    def test_legacy_review_rejects_new_report(self):
        self.write_root(LEGACY, json.dumps({"schema_version": "1.0", "feature_directories": ["specs/001-strict"]}))
        self.accept()
        runner.record_baseline(self.feature, "backend", "plan")
        runner.record_baseline(self.feature, "backend", "tasks")

        def bad(command, **kwargs):
            self.write("backend/verification/review.md", "# Unexpected legacy report")
            return subprocess.CompletedProcess(command, 0)
        with self.assertRaises(SystemExit):
            self.invoke("review", "backend", agent=bad)

    def test_team_review_also_protects_project_sources(self):
        for role in ("frontend", "backend", "qa"):
            self.review(role)
        agent = self.review_agent("team", extra_write=lambda: self.write_root(
            "fictional-backend/source.py", "# unauthorized team change"))
        with self.assertRaises(SystemExit):
            self.invoke("review", "team", agent=agent)
        with self.assertRaises(ValueError):
            runner.current_review(self.feature, "team")


class ProjectRootTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="team-root-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.project = self.root / "中文 项目"
        (self.project / ".specify").mkdir(parents=True)
        self.other = self.root / "second"
        (self.other / ".specify").mkdir(parents=True)
        self.environment = patch.dict(os.environ, {}, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def test_explicit_root_wins_over_environment_and_cwd(self):
        with patch.dict(os.environ, {"SPECIFY_INIT_DIR": str(self.other)}):
            self.assertEqual(runner.resolve_project_root(self.project), self.project)

    def test_environment_wins_over_cwd(self):
        with patch.dict(os.environ, {"SPECIFY_INIT_DIR": str(self.project)}):
            self.assertEqual(runner.resolve_project_root(), self.project)

    def test_invalid_explicit_or_environment_does_not_fall_back(self):
        with self.assertRaises(ValueError):
            runner.resolve_project_root(self.root / "missing")
        with patch.dict(os.environ, {"SPECIFY_INIT_DIR": str(self.root / "missing")}):
            with self.assertRaises(ValueError):
                runner.resolve_project_root()

    def test_subdirectory_discovers_nearest_project(self):
        child = self.project / "src/deep"
        child.mkdir(parents=True)
        with patch.object(runner.Path, "cwd", return_value=child):
            self.assertEqual(runner.resolve_project_root(), self.project)

    def test_validated_source_layout_falls_back_from_outside(self):
        with patch.object(runner.Path, "cwd", return_value=self.root), patch.object(
            runner, "__file__", str(self.project / "tools/speckit-team/run.py")
        ):
            self.assertEqual(runner.resolve_project_root(), self.project)

    def test_installed_bundle_cannot_guess_project_from_feature(self):
        with patch.object(runner.Path, "cwd", return_value=self.root), patch.object(
            runner, "__file__", str(self.project / ".specify/extensions/team/run.py")
        ):
            with self.assertRaises(ValueError):
                runner.resolve_project_root()

    def test_unsupported_python_and_platform_have_explicit_errors(self):
        with patch.object(runner.sys, "version_info", (3, 9)):
            with self.assertRaisesRegex(ValueError, "Python >=3.10"):
                runner.check_runtime()
        with patch.object(runner, "fcntl", None):
            with self.assertRaisesRegex(ValueError, "macOS/Linux"):
                runner.check_runtime()


if __name__ == "__main__":
    unittest.main()
