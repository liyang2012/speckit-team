"""Exercise post-dispatch protections against fictional, isolated mutations."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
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

    @unittest.skipUnless(shutil.which("git"), "Git executable required for a temporary repository")
    def test_review_registers_after_tag_churn_but_still_rejects_source_changes(self):
        self.write_root("fixture.txt", "tag target\n")
        environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        git_executable = shutil.which("git")

        def git(*arguments):
            result = subprocess.run(
                [git_executable, "-C", str(self.root), *arguments],
                env=environment, text=True, capture_output=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.strip()

        git("init", "-q")
        object_id = git("hash-object", "-w", "fixture.txt")

        def tag_update():
            git("update-ref", "refs/tags/jenkins_tag_121", object_id)
            git("pack-refs", "--all", "--prune")

        def tag_and_source_update():
            git("update-ref", "-d", "refs/tags/jenkins_tag_121")
            self.write_root("fixture.txt", "changed source\n")

        # The fixture stubs executable discovery for AI dispatch; the audit
        # still reads a real, isolated Git repository.
        discovery = SimpleNamespace(which=lambda name: git_executable if name == "git" else None)
        with patch.object(runner.audit, "shutil", discovery):
            result, _, output = self.invoke(
                "review", "backend", agent=self.review_agent("backend", extra_write=tag_update))
            self.assertEqual(result, 0, output)
            self.assertTrue(runner.current_review(self.feature, "backend")["passed"])
            with self.assertRaises(SystemExit):
                self.invoke("review", "backend", agent=self.review_agent("backend", extra_write=tag_and_source_update))
            with self.assertRaises(ValueError):
                runner.current_review(self.feature, "backend")


class FinderMetadataGuards(StrictFixture):
    def test_review_can_register_after_personal_ide_state_changes(self):
        self.write_root(".idea/workspace.xml", "old personal IDE state")
        self.write("frontend/.idea/workspace.xml", "old personal IDE state")

        def metadata_update():
            self.write_root(".idea/workspace.xml", "updated personal IDE state")
            (self.feature / "frontend/.idea/workspace.xml").unlink()

        result, _, output = self.invoke(
            "review", "backend", agent=self.review_agent("backend", extra_write=metadata_update))
        self.assertEqual(result, 0, output)
        self.assertTrue(runner.current_review(self.feature, "backend")["passed"])

    def test_plan_and_tasks_allow_only_finder_metadata_mutations(self):
        self.write("backend/verification/history/.DS_Store", "old Finder data")
        self.write("frontend/.DS_Store", "old Finder data")

        def metadata_update(command, **kwargs):
            self.write("backend/.DS_Store", "new Finder data")
            self.write("backend/verification/history/.DS_Store", "updated Finder data")
            (self.feature / "frontend/.DS_Store").unlink(missing_ok=True)
            return subprocess.CompletedProcess(command, 0)

        for stage in ("plan", "tasks"):
            with self.subTest(stage=stage):
                result, _, output = self.invoke(stage, "backend", agent=metadata_update)
                self.assertEqual(result, 0, output)
        self.assertIsNotNone(runner.check_role(
            self.feature, "backend", "review", runner.accepted_fingerprint(self.feature)))

    def test_review_can_register_after_finder_metadata_changes(self):
        self.write("backend/verification/.DS_Store", "old Finder data")

        def metadata_update():
            self.write("contracts/.DS_Store", "new Finder data")
            self.write("frontend/.DS_Store", "new Finder data")
            (self.feature / "backend/verification/.DS_Store").unlink()

        result, _, output = self.invoke(
            "review", "backend", agent=self.review_agent("backend", extra_write=metadata_update))
        self.assertEqual(result, 0, output)
        self.assertTrue(runner.current_review(self.feature, "backend")["passed"])

    def test_shared_and_review_inputs_ignore_only_regular_finder_metadata(self):
        self.write("checklists/quality.md", "# Human quality checklist\n")
        self.write("backend/contracts/README.md", "# Shared contract navigation\n")
        shared = runner.accepted_fingerprint(self.feature)
        review = runner.review_fingerprint(self.feature, "backend")
        for relative in ("contracts/.DS_Store", "checklists/.DS_Store",
                         "backend/contracts/.DS_Store"):
            self.write(relative, "Finder data")
        self.assertEqual(runner.accepted_fingerprint(self.feature), shared)
        self.assertEqual(runner.review_fingerprint(self.feature, "backend"), review)
        self.write("contracts/.policy.md", "# New hidden contract\n")
        with self.assertRaisesRegex(ValueError, "重新评审并确认"):
            runner.accepted_fingerprint(self.feature)

    def test_same_named_directory_contents_and_symlinks_stay_protected(self):
        self.write("backend/.DS_Store/human.md", "real source")
        before = runner.protected_fingerprint(self.root, self.feature, "backend", "plan")
        self.write("backend/.DS_Store/human.md", "changed source")
        self.assertNotEqual(before, runner.protected_fingerprint(
            self.root, self.feature, "backend", "plan"))
        (self.feature / "frontend/.DS_Store").symlink_to(self.feature / "spec.md")
        with self.assertRaisesRegex(ValueError, "符号链接"):
            runner.protected_fingerprint(self.root, self.feature, "backend", "plan")

    def test_protection_error_identifies_the_changed_file(self):
        state = {
            "review_before": None,
            "coordination": str(self.feature / "coordination.md"),
            "protected_before": runner.protected_fingerprint(
                self.root, self.feature, "backend", "plan"),
            "task_states_before": None,
        }
        self.write("frontend/plan.md", "unauthorized change")
        with self.assertRaisesRegex(ValueError, r"frontend/plan\.md \(modified\)"):
            runner.check_execution(self.root, self.feature,
                                   SimpleNamespace(role="backend", stage="plan"), state)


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
