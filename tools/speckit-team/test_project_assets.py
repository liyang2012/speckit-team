"""Offline substitution and baseline regressions; no AI or product execution."""

import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from unittest.mock import patch

from test_gates import StrictFixture, runner, workflow_inputs


class ProjectAssetsTests(StrictFixture):
    def test_finder_metadata_does_not_change_skill_asset_identity(self):
        self.configure()
        before = runner.project_assets.identity(self.feature)
        self.write_root(".qoder/skills/own-qa/.DS_Store", "Finder data")
        self.assertEqual(runner.project_assets.identity(self.feature), before)
        self.write_root(".qoder/skills/own-qa/.policy.md", "real hidden skill guidance")
        self.assertNotEqual(runner.project_assets.identity(self.feature), before)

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

    def test_configured_roles_can_resume_from_an_identical_checkout(self):
        config = self.configure()
        config["skills"]["backend.plan"] = config["skills"]["qa.plan"]
        del config["templates"]["qa.cases"]  # Exercise the bundled fallback too.
        self.write_root(runner.project_assets.CONFIG, json.dumps(config))
        for role in ("backend", "qa"):
            runner.record_baseline(self.feature, role, "plan")
            runner.record_baseline(self.feature, role, "tasks")
        self.approve()
        identities = {stage: runner.feature_template_identity(self.feature, stage, "qa")
                      for stage in ("plan", "tasks", "review", "implement", "report")}

        with tempfile.TemporaryDirectory() as directory:
            checkout = Path(directory).resolve() / "second checkout"
            shutil.copytree(self.root, checkout)
            moved = checkout / self.feature.relative_to(self.root)
            extension = checkout / ".specify/extensions/team"
            for name in ("roles", "templates"):
                shutil.copytree(runner.TEAM_DIR / name, extension / name)
            with patch.object(runner, "TEAM_DIR", extension), patch.object(self, "root", checkout), patch.object(self, "feature", moved):
                for stage, identity in identities.items():
                    self.assertEqual(identity, runner.feature_template_identity(moved, stage, "qa"))
                def complete_qa_task(command, **kwargs):
                    self.mark("qa", "T001")
                    return subprocess.CompletedProcess(command, 0)
                result, _, output = self.invoke("implement", "qa", ("--tasks", "T001"), agent=complete_qa_task)
                self.assertEqual(result, 0, output)
                self.review("qa")
                prompt = runner.project_assets.context(moved, "implement", "qa", extension)
                self.assertIn(str(checkout / ".qoder/skills/own-qa/SKILL.md"), prompt)
                self.assertIn(str(extension / "templates/qa/test-cases.md"), prompt)
                (checkout / "docs/team-context.md").write_text("Changed team guidance")
                with self.assertRaisesRegex(ValueError, "方案模板已变化"):
                    runner.validate_scope(checkout, str(moved), "tasks", "qa", [])

    def test_old_absolute_identities_require_matching_source_paths_and_content(self):
        current_identity = runner.template_identity
        current_attempt = runner.gates._attempt_record

        def old_identity(stage, role, mode="legacy", feature=None, **unused):
            identity = current_identity(stage, role, mode, feature)
            if "project_assets" in identity:
                dispatched = runner.project_assets.context(feature, stage, role, runner.TEAM_DIR)
                identity.update(project_adapter_version="1.3.0",
                                project_context_sha256=hashlib.sha256(dispatched.encode()).hexdigest())
            return identity

        def old_attempt(feature, role, run_id, status):
            attempt = current_attempt(feature, role, run_id, status)
            paths = runner.gates.review_paths(feature, role)
            attempt["output_paths"] = {key: str(paths[key]) for key in ("markdown", "result")}
            return attempt

        with patch.object(runner, "template_identity", old_identity), patch.object(runner.gates, "_attempt_record", old_attempt):
            self.configure()
            old_receipt = self.review("qa")
        runner.validate_scope(self.root, str(self.feature), "review", "qa", [])
        self.assertEqual(old_receipt, runner.current_review(self.feature, "qa"))
        with tempfile.TemporaryDirectory() as directory:
            checkout = Path(directory).resolve() / "second checkout"
            shutil.copytree(self.root, checkout)
            moved = checkout / self.feature.relative_to(self.root)
            with self.assertRaisesRegex(ValueError, "方案模板已变化"):
                runner.validate_scope(checkout, str(moved), "tasks", "qa", [])
            # Once the new location has established its inputs, restart review
            # only if the legacy marker agrees with the original archived run.
            runner.record_baseline(moved, "qa", "plan")
            runner.record_baseline(moved, "qa", "tasks")
            with patch.object(self, "root", checkout), patch.object(self, "feature", moved):
                path = self.review_paths("qa")["attempt"]
                original = path.read_bytes()
                tampered = json.loads(original)
                tampered["output_paths"] = {key: "/different" + value for key, value in tampered["output_paths"].items()}
                runner.write_json(path, tampered)
                self.rejected("review", "qa", agent=lambda *a, **kw: self.fail("Unowned review dispatched"))
                path.write_bytes(original)
                archive = moved / old_receipt["archive"] / "review-receipt.json"
                archived = archive.read_bytes()
                archive.unlink()
                self.rejected("review", "qa", agent=lambda *a, **kw: self.fail("Unverified review dispatched"))
                archive.write_bytes(archived)
                self.review("qa")
        runner.record_baseline(self.feature, "qa", "plan")
        baseline = runner.read_json(self.feature / "qa" / runner.BASELINE)
        for stage in ("plan", "tasks"):
            self.assertEqual(baseline[stage + "_template"],
                             runner.feature_template_identity(self.feature, stage, "qa"))
        self.write_root("docs/team-context.md", "Changed source content at the original path")
        with self.assertRaisesRegex(ValueError, "方案模板已变化"):
            runner.current_review(self.feature, "qa")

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

    def test_four_project_skills_and_templates_are_bound_in_isolated_fixture(self):
        # Exercise the adapter contract, not an optional external QA Kit release.
        stages = ("plan", "tasks", "implement", "report")
        skills = {f".qoder/skills/fixture-qa-{stage}/SKILL.md" for stage in stages}
        for skill in skills:
            self.write_root(skill, "# Synthetic project skill\nUse only fictional offline evidence.\n")
            self.write_root(str(Path(skill).parent / "references/rules.md"), "# Fictional case rules\n")
        plan_templates = [f".specify/templates/fixture-qa-{name}.md" for name in ("plan", "research", "data-model")]
        task_template = ".specify/templates/fixture-qa-tasks.md"
        for template in [*plan_templates, task_template]:
            self.write_root(template, "# Synthetic project template\nNot product evidence.\n")
        helper = ".qoder/skills/fixture-qa-implement/scripts/helper.py"
        self.write_root(helper, "# Synthetic helper bound by full identity; never executed.\n")
        self.write_root(runner.project_assets.CONFIG, json.dumps({
            "schema_version": "1.0",
            "templates": {"qa.plan": plan_templates, "qa.tasks": [task_template]},
            "skills": {f"qa.{stage}": [f".qoder/skills/fixture-qa-{stage}/SKILL.md"] for stage in stages},
        }))
        loaded = runner.project_assets.load(self.feature)
        self.assertIsNotNone(loaded)
        _, config = loaded
        self.assertEqual(config["templates"]["qa.plan"], plan_templates)
        self.assertEqual(config["templates"]["qa.tasks"], [task_template])
        self.assertEqual({p for values in config["skills"].values() for p in values}, skills)
        identity = runner.project_assets.identity(self.feature)
        for skill in skills:
            self.assertIn(skill, identity)
            self.assertIn(str(Path(skill).parent / "references/rules.md"), identity)
        self.assertIn(helper, identity)
        for template in [*plan_templates, task_template]:
            self.assertIn(template, identity)
        self.assertNotIn("templates/qa/plan.md", identity)


class TaskContextTests(StrictFixture):
    def configure_modes(self):
        self.write_root(".qoder/skills/fixture/SKILL.md", "# ALL MODES FALLBACK")
        self.write_root(".specify/templates/design.md", "# DESIGN ONLY")
        self.write_root(".specify/templates/prepare.md", "# PREPARE ONLY")
        self.write_root(".specify/templates/run.md", "# RUN ONLY")
        config = {"schema_version":"1.0", "skills":{"qa.implement":[".qoder/skills/fixture/SKILL.md"]},
                  "contexts": {f"qa.implement.{mode}": {"resources":[f".specify/templates/{mode}.md"], "templates":[]}
                               for mode in ("design","prepare","run")}}
        self.write_root(runner.project_assets.CONFIG, json.dumps(config))
        return config

    def test_task_types_choose_only_requested_resources_and_mixed_union(self):
        self.configure_modes()
        def context(rows):
            return runner.project_assets.context(self.feature,"implement","qa",runner.TEAM_DIR,task_rows=rows)
        row = "- [ ] T001 [B1] 负责人=qa 类型=prepare 目标=准备"
        text = context([row])
        self.assertIn("PREPARE ONLY", text)
        self.assertNotIn("DESIGN ONLY", text)
        self.assertNotIn("ALL MODES FALLBACK", text)
        self.assertNotIn("test_finished", text)
        text = context([row, row.replace("prepare", "run")])
        self.assertIn("PREPARE ONLY", text)
        self.assertIn("RUN ONLY", text)
        for rows in ([], [row.replace("类型=prepare ", "")], [row.replace("prepare", "unknown")]):
            self.assertIn("ALL MODES FALLBACK", context(rows))
            self.assertIn("test_finished", context(rows))

    def test_mode_assets_are_fingerprinted_and_foreign_paths_rejected(self):
        config = self.configure_modes()
        before = runner.project_assets.identity(self.feature, stage="plan", role="qa")
        self.write_root(".specify/templates/prepare.md", "# changed preparation")
        self.assertNotEqual(before, runner.project_assets.identity(self.feature, stage="plan", role="qa"))
        config["contexts"]["qa.implement.prepare"]["resources"] = ["../outside.md"]
        self.write_root(runner.project_assets.CONFIG,json.dumps(config))
        with self.assertRaises(ValueError):
            runner.project_assets.load(self.feature)

    def test_context_only_configuration_is_not_ignored(self):
        config = self.configure_modes()
        del config["skills"]
        self.write_root(runner.project_assets.CONFIG, json.dumps(config))
        text = runner.project_assets.context(self.feature, "implement", "qa", runner.TEAM_DIR,
                                              task_rows=["类型=prepare"])
        self.assertIn("PREPARE ONLY", text)
        self.assertIsNotNone(runner.project_assets.identity(self.feature, stage="implement", role="qa"))


    def test_real_dispatch_uses_selected_task_mode(self):
        self.configure_modes()
        path = self.feature / "qa/tasks.md"
        path.write_text(path.read_text().replace("T001 负责人=qa；", "T001 负责人=qa；类型=prepare；"))
        runner.record_baseline(self.feature, "qa", "plan")
        runner.record_baseline(self.feature, "qa", "tasks")
        self.approve()
        def simulated(command, **kwargs):
            content = workflow_inputs(command)["project_context"]
            identity = json.loads(workflow_inputs(command)["template_identity"])
            self.assertEqual(identity["dispatched_project_context_sha256"], hashlib.sha256(content.encode()).hexdigest())
            self.assertIn("PREPARE ONLY", content)
            self.assertNotIn("ALL MODES FALLBACK", content)
            self.assertNotIn("test_finished", content)
            return subprocess.CompletedProcess(command, 0)
        result, dispatch, output = self.invoke("implement", "qa", ("--tasks", "T001"), agent=simulated)
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
