"""Independent team analysis is optional and read-only in both executors.

All documents are temporary, fictional fixtures. These checks validate scope,
dispatch and final-state protection; they do not certify model analysis quality.
"""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

from test_direct import SessionFixture
from test_gates import StrictFixture, runner, workflow_inputs
import test_native_cli


def remove_review_prerequisites(feature):
    """Keep ordinary plan/tasks drafts without team-managed confirmations."""
    (feature / runner.RECEIPT).unlink(missing_ok=True)
    for role in ("frontend", "backend", "qa"):
        for relative in ("spec.md", runner.BASELINE, "governance.json"):
            (feature / role / relative).unlink(missing_ok=True)


class AnalyzeScopeTests(StrictFixture):
    def setUp(self):
        super().setUp()
        remove_review_prerequisites(self.feature)

    def check(self, role="team"):
        return runner.validate_scope(self.root, str(self.feature), "analyze", role, [])

    def test_role_drafts_do_not_require_confirmation_baselines_or_reviews(self):
        self.write("contracts/openapi.yaml", "# Draft protocol, not accepted\n")
        for role in ("frontend", "backend", "qa"):
            with self.subTest(role=role):
                self.assertEqual(self.check(role), self.feature)

    def test_team_scope_uses_all_development_roles_and_available_qa(self):
        self.assertEqual(runner.analysis_roles(self.feature, "team"), ["frontend", "backend", "qa"])
        self.assertEqual(runner.analysis_roles(self.feature, "backend"), ["backend"])
        self.assertEqual(self.check(), self.feature)

    def test_missing_qa_materials_do_not_block_development_analysis(self):
        for name in ("plan.md", "tasks.md"):
            with self.subTest(name=name):
                original = (self.feature / "qa" / name).read_bytes()
                (self.feature / "qa" / name).unlink()
                self.assertEqual(runner.analysis_roles(self.feature, "team"), ["frontend", "backend"])
                self.assertEqual(self.check(), self.feature)
                (self.feature / "qa" / name).write_bytes(original)

    def test_blank_qa_drafts_are_optional_for_team_but_not_explicit_qa(self):
        for content in ("", " \n\t\n"):
            for names in (("plan.md",), ("tasks.md",), ("plan.md", "tasks.md")):
                with self.subTest(content=content, names=names):
                    originals = {name: (self.feature / "qa" / name).read_bytes() for name in names}
                    for name in names:
                        self.write(f"qa/{name}", content)
                    self.assertEqual(runner.analysis_roles(self.feature, "team"), ["frontend", "backend"])
                    self.assertEqual(self.check(), self.feature)
                    with self.assertRaises(ValueError):
                        self.check("qa")
                    for name, original in originals.items():
                        (self.feature / "qa" / name).write_bytes(original)

    def test_missing_selected_plan_or_tasks_is_not_replaced_by_root_files(self):
        for name in ("plan.md", "tasks.md"):
            with self.subTest(name=name):
                original = (self.feature / "backend" / name).read_bytes()
                (self.feature / "backend" / name).unlink()
                if name == "tasks.md":
                    self.write(name, "- [ ] T001 负责人=backend；Unrelated root tasks\n")
                with self.assertRaises(ValueError):
                    self.check("backend")
                with self.assertRaises(ValueError):
                    self.check("team")
                (self.feature / "backend" / name).write_bytes(original)

    def test_trimmed_roles_and_qa_applicability_control_team_scope(self):
        self.write_json("contracts/gates.json", {
            "schema_version": "1.0", "mode": "strict", "development_roles": ["backend"],
            "qa": {"status": "not_applicable", "reason": "Fictional documentation change",
                   "alternative": "Offline document checks"},
        })
        (self.feature / "frontend/tasks.md").unlink()
        self.assertEqual(runner.analysis_roles(self.feature, "team"), ["backend"])
        self.assertEqual(self.check(), self.feature)
        with self.assertRaises(ValueError):
            self.check("frontend")
        with self.assertRaises(ValueError):
            self.check("qa")

    def test_analysis_accepts_missing_coordination_and_protocol_as_evidence_gaps(self):
        (self.feature / "coordination.md").unlink()
        shutil.rmtree(self.feature / "contracts")
        self.assertEqual(self.check("backend"), self.feature)

    def test_analysis_still_rejects_ambiguous_coordination_and_symlinks(self):
        self.write("plan.md", "# Independent root coordination copy\n")
        with self.assertRaises(ValueError):
            self.check("backend")
        (self.feature / "plan.md").unlink()
        (self.feature / "backend/tasks.md").unlink()
        (self.feature / "backend/tasks.md").symlink_to(self.feature / "frontend/tasks.md")
        with self.assertRaises(ValueError):
            self.check("backend")

    def test_analysis_does_not_accept_implementation_task_selection(self):
        with self.assertRaises(ValueError):
            runner.validate_scope(self.root, str(self.feature), "analyze", "backend", ["T001"])

    def test_project_override_keeps_mandatory_analysis_protocol_in_both_modes(self):
        custom = "# Fictional project-specific analysis layout\n"
        self.write_root("templates/project-analysis.md", custom)
        self.write_root(".specify/team-assets.json", json.dumps({
            "schema_version": "1.0",
            "templates": {role + ".analyze": ["templates/project-analysis.md"]
                          for role in ("team", "backend")},
        }))
        for mode in ("strict", "legacy"):
            for role in ("team", "backend"):
                with self.subTest(mode=mode, role=role):
                    required = runner.compose_template("analyze", role, mode)
                    selected = runner.compose_template("analyze", role, mode, self.feature)
                    self.assertIn(custom.strip(), selected)
                    self.assertIn(required, selected)
                    self.assertEqual(self.check(role), self.feature)

    def test_preview_is_independent_and_does_not_prepare_role_inputs(self):
        before = runner.audit.workspace_manifest(self.root)
        code, dispatch, output = self.invoke("analyze", "backend", execute=False)
        self.assertEqual(code, 0, output)
        dispatch.assert_not_called()
        self.assertEqual(before, runner.audit.workspace_manifest(self.root))

    def test_codex_analysis_dispatches_once_without_writing_artifacts(self):
        before = {path.relative_to(self.feature): path.read_bytes()
                  for path in self.feature.rglob("*") if path.is_file()}

        def simulated(command, **kwargs):
            inputs = workflow_inputs(command)
            self.assertEqual(inputs["stage"], "analyze")
            self.assertEqual(inputs["role"], "team")
            self.assertEqual(kwargs["env"]["SPECIFY_FEATURE_DIRECTORY"], str(self.feature))
            self.assertEqual(kwargs["env"]["SPECIFY_FEATURE_NO_PERSIST"], "1")
            self.assertTrue(inputs["template_content"])
            self.assertFalse(inputs["review_context"])
            return subprocess.CompletedProcess(command, 0)

        code, dispatch, output = self.invoke("analyze", "team", agent=simulated)
        self.assertEqual(code, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        self.assertEqual(before, {path.relative_to(self.feature): path.read_bytes()
                                 for path in self.feature.rglob("*") if path.is_file()})

    def test_codex_analysis_rejects_modified_or_new_outputs_without_success_receipts(self):
        for target in ("spec.md", "backend/tasks.md", "verification/analysis.md"):
            with self.subTest(target=target):
                path = self.feature / target
                original = path.read_bytes() if path.exists() else None

                def simulated(command, **kwargs):
                    self.write(target, "# Unauthorized analysis write\n")
                    return subprocess.CompletedProcess(command, 0)

                with self.assertRaises(SystemExit) as error:
                    self.invoke("analyze", "backend", agent=simulated)
                self.assertEqual(error.exception.code, 2)
                self.assertFalse((self.feature / "backend/verification/review-receipt.json").exists())
                if original is None:
                    path.unlink()
                    path.parent.rmdir()
                else:
                    path.write_bytes(original)

    def test_codex_analysis_rejects_source_and_feature_pointer_changes(self):
        targets = (self.root / "unexpected.py", self.root / ".specify/feature.json")
        for path in targets:
            with self.subTest(path=path):
                original = path.read_bytes() if path.exists() else None

                def simulated(command, **kwargs):
                    path.write_text("# Unauthorized analysis write\n", encoding="utf-8")
                    return subprocess.CompletedProcess(command, 0)

                with self.assertRaises(SystemExit):
                    self.invoke("analyze", "backend", agent=simulated)
                if original is None:
                    path.unlink()
                else:
                    path.write_bytes(original)


class AnalyzeSessionCases:
    def setUp(self):
        super().setUp()
        remove_review_prerequisites(self.feature)

    def test_session_analysis_uses_team_prompt_and_finishes_without_feature_writes(self):
        before = runner.audit.workspace_manifest(self.root)
        code, output = self.invoke_direct("analyze", "team")
        self.assertEqual(code, 0, output)
        record = self.pending()
        directory, key = runner.direct_tools.storage(self.feature)
        prompt = (directory / f"{key}-{record['run_id']}.md").read_text(encoding="utf-8")
        self.assertIn(runner.compose_template("analyze", "team", "strict", self.feature), prompt)
        self.assertNotIn("先读取并执行 Spec Kit Skill", prompt)
        self.assertNotIn("{{ inputs.", prompt)
        self.assertEqual(before, runner.audit.workspace_manifest(self.root))
        code, output = self.finish(record)
        self.assertEqual(code, 0, output)
        self.assertEqual(before, runner.audit.workspace_manifest(self.root))

    def test_session_analysis_preview_does_not_create_session(self):
        before = runner.audit.workspace_manifest(self.root)
        code, output = self.invoke_direct("analyze", "backend", execute=False)
        self.assertEqual(code, 0, output)
        self.assertEqual(before, runner.audit.workspace_manifest(self.root))
        self.assertEqual(list(Path(self.sessions.name).iterdir()), [])

    def test_session_analysis_cannot_save_report_or_modify_sources(self):
        self.assertEqual(self.invoke_direct("analyze", "backend")[0], 0)
        record = self.pending()
        self.write("backend/verification/analysis.md", "# Should stay in conversation\n")
        code, output = self.finish(record)
        self.assertNotEqual(code, 0)
        self.assertIn("范围外变化", output)
        self.assertFalse((self.feature / "backend/verification/review-receipt.json").exists())


class AnalyzeQoderTests(AnalyzeSessionCases, SessionFixture):
    pass


class AnalyzeCodexSessionTests(AnalyzeSessionCases, SessionFixture):
    session_flags = ("--in-session",)


@unittest.skipUnless(test_native_cli.SPECIFY, "Installed Spec Kit CLI required; no automatic installation")
class AnalyzeNativeTests(unittest.TestCase):
    def test_real_workflow_and_entry_keep_analysis_optional_and_read_only(self):
        fixture = test_native_cli.NativeCliTests("test_public_entry_records_completed_plan_and_preserves_pointer")
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        remove_review_prerequisites(fixture.feature)
        before = {path.relative_to(fixture.feature): path.read_bytes()
                  for path in fixture.feature.rglob("*") if path.is_file()}
        for role in ("team", "backend"):
            with self.subTest(role=role):
                fixture.configure_stub()
                result = fixture.process([
                    sys.executable, "-B", str(fixture.team / "run.py"), "analyze", str(fixture.feature),
                    "--project-root", str(fixture.root), "--role", role, "--execute",
                ])
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(len(fixture.calls()), 1)
                call = fixture.calls()[0]
                self.assertFalse(call["argv"][1].startswith("$speckit-analyze"))
                self.assertIn(str(fixture.feature), call["argv"][1])
                self.assertEqual(call["environment"]["SPECIFY_FEATURE_NO_PERSIST"], "1")
                self.assertEqual(fixture.pointer.read_bytes(), fixture.pointer_before)
                self.assertEqual(before, {path.relative_to(fixture.feature): path.read_bytes()
                                          for path in fixture.feature.rglob("*") if path.is_file()})


if __name__ == "__main__":
    unittest.main()
