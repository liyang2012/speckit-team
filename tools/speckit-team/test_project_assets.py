"""Offline substitution and baseline regressions; no AI or product execution."""

import copy
import json
from pathlib import Path
import subprocess

from test_gates import StrictFixture, runner, workflow_inputs


class ProjectAssetsTests(StrictFixture):
    def configure(self):
        self.write_root(".specify/templates/own-plan.md", "# PROJECT QA PLAN\nOwn batches, dependencies and data")
        self.write_root(".specify/templates/own-tasks.md", "# PROJECT QA TASKS\nT001 owner=qa")
        self.write_root(".specify/templates/own-cases.md", "# PROJECT CASES\nTC-001 A1")
        self.write_root(".qoder/skills/own-qa/SKILL.md", "---\nname: own-qa\ndescription: fixture QA\n---\n# PROJECT QA SKILL")
        self.write_root(".qoder/skills/own-qa/references/rules.md", "Fixture independent assertions")
        self.write_root("docs/team-context.md", "PROJECT TEAM ADAPTATION\nPreserve reviewed definitions")
        config = {"schema_version": "1.0", "context": "docs/team-context.md", "templates": {
            "qa.plan": [".specify/templates/own-plan.md"], "qa.tasks": [".specify/templates/own-tasks.md"],
            "qa.cases": [".specify/templates/own-cases.md"]}, "skills": {
            "qa.plan": [".qoder/skills/own-qa/SKILL.md"], "qa.implement": [".qoder/skills/own-qa/SKILL.md"]}}
        self.write_root(runner.project_assets.CONFIG, json.dumps(config))
        for role in ("frontend", "backend", "qa"):
            runner.record_baseline(self.feature, role, "plan")
            runner.record_baseline(self.feature, role, "tasks")
        return config

    def test_defaults_are_unchanged_without_project_configuration(self):
        for stage in ("plan", "tasks", "review", "implement", "report"):
            self.assertEqual(runner.template_identity(stage, "qa", "strict"),
                             runner.feature_template_identity(self.feature, stage, "qa"))
        self.assertEqual(runner.project_assets.context(self.feature, "plan", "qa", runner.TEAM_DIR), "")

    def test_custom_layout_replaces_bundled_layout_and_retains_strict_protocol(self):
        self.configure()
        paths = runner.template_sources("plan", "qa", "strict", self.feature)
        self.assertEqual(paths, [self.root / ".specify/templates/own-plan.md",
                                 runner.TEAM_DIR / "templates/common/strict-gates.md"])
        identity = runner.feature_template_identity(self.feature, "plan", "qa")
        self.assertIn("project:.specify/templates/own-plan.md", identity["sources"])
        self.assertNotIn("templates/qa/plan.md", identity["sources"])

    def test_actual_dispatch_receives_custom_template_and_skill_body(self):
        self.configure()
        def simulated(command, **kwargs):
            inputs = workflow_inputs(command)
            self.assertIn("PROJECT QA PLAN", inputs["template_content"])
            self.assertIn("PROJECT QA SKILL", inputs["project_context"])
            self.assertIn(str(self.root / ".qoder/skills/own-qa/SKILL.md"), inputs["project_context"])
            self.assertIn("PROJECT TEAM ADAPTATION", inputs["project_context"])
            return subprocess.CompletedProcess(command, 0)
        result, dispatch, output = self.invoke("plan", "qa", agent=simulated)
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)

    def test_implementation_receives_own_cases_and_fixed_json_protocol(self):
        self.configure()
        self.approve()
        def simulated(command, **kwargs):
            inputs = workflow_inputs(command)
            self.assertIn("PROJECT CASES", inputs["project_context"])
            self.assertIn("PROJECT QA SKILL", inputs["project_context"])
            self.assertIn("test-results.json", inputs["project_context"])
            self.assertIn("test_finished", inputs["project_context"])
            return subprocess.CompletedProcess(command, 0)
        result, _, output = self.invoke("implement", "qa", ("--tasks", "T001"), agent=simulated)
        self.assertEqual(result, 0, output)

    def test_template_skill_reference_or_config_change_invalidates_baseline(self):
        for relative in (".specify/templates/own-plan.md", ".qoder/skills/own-qa/SKILL.md",
                         ".qoder/skills/own-qa/references/rules.md", "docs/team-context.md",
                         runner.project_assets.CONFIG):
            with self.subTest(path=relative):
                self.configure()
                path = self.root / relative
                path.write_text(path.read_text() + "\n", encoding="utf-8")
                with self.assertRaises(ValueError):
                    runner.check_role(self.feature, "qa", "tasks", runner.accepted_fingerprint(self.feature))

    def test_qa_assets_do_not_pollute_frontend_or_backend_baselines_and_scripts_are_decoupled(self):
        self.write_root(".qoder/skills/own-qa/scripts/helper.py", "print('v1')\n")
        self.configure()
        for role in ("frontend", "backend"):
            for stage in ("plan", "tasks", "review", "implement", "handoff"):
                identity = runner.feature_template_identity(self.feature, stage, role)
                self.assertNotIn("project_assets", identity)
                self.assertEqual(identity, runner.template_identity(stage, role, "strict"))
                self.assertEqual(runner.project_assets.context(self.feature, stage, role, runner.TEAM_DIR), "")
        # Changing QA skill or template must never invalidate frontend or backend baselines.
        (self.root / ".specify/templates/own-plan.md").write_text("# Updated QA plan\n", encoding="utf-8")
        shared = runner.accepted_fingerprint(self.feature)
        self.assertIsNotNone(runner.check_role(self.feature, "frontend", "review", shared))
        self.assertIsNotNone(runner.check_role(self.feature, "backend", "review", shared))
        # Restoring template and editing helper script under scripts/ must not invalidate QA plan/tasks baseline.
        self.configure()
        (self.root / ".qoder/skills/own-qa/scripts/helper.py").write_text("print('v2')\n", encoding="utf-8")
        self.assertIsNotNone(runner.check_role(self.feature, "qa", "review", shared))
        self.assertIn(".qoder/skills/own-qa/scripts/helper.py", runner.project_assets.identity(self.feature))

    def test_asset_changes_during_dispatch_are_rejected_without_success_baseline(self):
        self.configure()
        before = (self.feature / "qa" / runner.BASELINE).read_bytes()
        def simulated(command, **kwargs):
            self.write_root(".specify/templates/own-plan.md", "# Unauthorized runtime template change")
            return subprocess.CompletedProcess(command, 0)
        self.rejected("plan", "qa", agent=simulated)
        self.assertEqual((self.feature / "qa" / runner.BASELINE).read_bytes(), before)

    def test_path_escape_missing_file_and_symlink_do_not_fall_back(self):
        config = self.configure()
        target = self.root / ".specify/templates/link.md"
        target.symlink_to(self.root / ".specify/templates/own-plan.md")
        for bad in ("../outside.md", "/tmp/outside.md", ".specify/templates/missing.md", ".specify/templates/link.md"):
            with self.subTest(path=bad):
                changed = copy.deepcopy(config)
                changed["templates"]["qa.plan"] = [bad]
                self.write_root(runner.project_assets.CONFIG, json.dumps(changed))
                with self.assertRaises(ValueError):
                    runner.feature_template_identity(self.feature, "plan", "qa")

    def test_unknown_slots_and_duplicate_paths_fail_early(self):
        config = self.configure()
        for overrides in ({"qa.plna": [".specify/templates/own-plan.md"]},
                          {"qa.plan": [".specify/templates/own-plan.md"] * 2}):
            changed = copy.deepcopy(config)
            changed["templates"] = overrides
            self.write_root(runner.project_assets.CONFIG, json.dumps(changed))
            with self.assertRaises(ValueError):
                runner.project_assets.load(self.feature)

    def test_project_config_uses_the_actual_four_skills_and_original_templates(self):
        project = Path(__file__).resolve().parents[2]
        if not (project / ".specify/team-assets.json").exists():
            for candidate in (project / "tools/qa-kit", Path(__file__).resolve().parent.parent / "qa-kit"):
                if (candidate / ".specify/team-assets.json").exists():
                    project = candidate
                    break
        feature = project / "specs/001-medical-code-display"
        loaded = runner.project_assets.load(feature)
        self.assertIsNotNone(loaded)
        _, config = loaded
        self.assertEqual(config["templates"]["qa.plan"], [
            ".specify/templates/qa-plan-template.md",
            ".specify/templates/qa-research-template.md",
            ".specify/templates/qa-data-model-template.md",
        ])
        self.assertEqual(config["templates"]["qa.tasks"], [".specify/templates/qa-tasks-template.md"])
        skills = {p for values in config["skills"].values() for p in values}
        self.assertEqual(len(skills), 4)
        identity = runner.project_assets.identity(feature)
        for skill in skills:
            self.assertIn(skill, identity)
        self.assertIn(".qoder/skills/qa-scenario-automation/scripts/summarize_results.py", identity)
        self.assertNotIn("templates/qa/plan.md", identity)
