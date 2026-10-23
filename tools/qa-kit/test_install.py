"""Exercise real isolated installs, updates and package interoperability."""

import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import install
import package

SOURCE = Path(__file__).resolve().parent
TEAM = SOURCE.parent / "speckit-team"


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.target = self.root / "target project"
        (self.target / ".specify").mkdir(parents=True)

    def put(self, relative, text):
        path = self.target / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def test_preview_then_install_without_team_or_cli_and_idempotent_reinstall(self):
        result = install.install(self.target)
        self.assertEqual(result["status"], "pending")
        self.assertEqual(list(self.target.iterdir()), [self.target / ".specify"])
        self.assertEqual(install.install(self.target, execute=True)["status"], "installed")
        self.assertFalse((self.target / ".specify/extensions").exists())
        for name in install.SKILLS:
            entry = self.target / ".agents/skills" / name
            self.assertTrue(entry.is_symlink())
            self.assertTrue((entry / "SKILL.md").is_file())
        lock = self.target / install.LOCK
        before = lock.read_bytes()
        self.assertEqual(install.install(self.target, check=True)["status"], "current")
        self.assertEqual(install.install(self.target, execute=True)["status"], "current")
        self.assertEqual(lock.read_bytes(), before)
        self.assertFalse((self.target / ".specify/backups").exists())
        script = self.target / ".qoder/skills/qa-design/scripts/coverage.py"
        subprocess.run([sys.executable, str(script), "--help"], check=True, capture_output=True)

    def test_custom_asset_is_preserved_until_force_and_backed_up(self):
        template = self.put(".specify/templates/qa-plan-template.md", "TEAM CUSTOM PLAN\n")
        extra = self.put(".qoder/skills/qa-plan/references/company-policy.md", "Keep me\n")
        extension = self.put(".specify/extensions/team/sentinel", "Existing team\n")
        with self.assertRaisesRegex(ValueError, "已有定制"):
            install.install(self.target, execute=True)
        self.assertEqual(template.read_text(), "TEAM CUSTOM PLAN\n")
        self.assertFalse((self.target / install.LOCK).exists())
        result = install.install(self.target, execute=True, force=True)
        backup = Path(result["backup"])
        self.assertEqual((backup / template.relative_to(self.target)).read_text(), "TEAM CUSTOM PLAN\n")
        self.assertEqual(extra.read_text(), "Keep me\n")
        self.assertEqual(extension.read_text(), "Existing team\n")

    def test_config_merges_other_roles_and_team_review_hooks(self):
        config = {"schema_version": "1.0", "templates": {"frontend.plan": ["custom/frontend.md"]},
                  "skills": {"team.review": ["custom/review/SKILL.md"],
                             "backend.plan": ["custom/backend/SKILL.md"]}}
        self.put(install.CONFIG, json.dumps(config))
        install.install(self.target, execute=True)
        actual = json.loads((self.target / install.CONFIG).read_text())
        self.assertEqual(actual["templates"]["frontend.plan"], config["templates"]["frontend.plan"])
        self.assertEqual(actual["skills"]["backend.plan"], config["skills"]["backend.plan"])
        self.assertIn("custom/review/SKILL.md", actual["skills"]["team.review"])
        self.assertIn(".qoder/skills/qa-spec-review/SKILL.md", actual["skills"]["team.review"])

    def test_project_qa_config_conflict_does_not_silently_replace_it(self):
        config = {"schema_version": "1.0", "context": "docs/custom-context.md"}
        self.put(install.CONFIG, json.dumps(config))
        with self.assertRaisesRegex(ValueError, "context"):
            install.install(self.target, execute=True)
        self.assertEqual(json.loads((self.target / install.CONFIG).read_text()), config)

    def test_old_installed_team_rejected_before_writing_assets(self):
        self.put(".specify/extensions/team/extension.yml", 'extension:\n  version: "0.1.0"\n')
        with self.assertRaisesRegex(ValueError, "team >=0.2.0"):
            install.install(self.target, execute=True)
        self.assertFalse((self.target / install.CONFIG).exists())
        self.assertFalse((self.target / ".qoder").exists())

    def test_custom_task_context_is_preserved_until_force(self):
        config = {"schema_version":"1.0", "contexts":{"qa.implement.prepare":{"resources":["custom.md"],"templates":[]}}}
        self.put(install.CONFIG, json.dumps(config))
        with self.assertRaisesRegex(ValueError, "contexts.qa.implement.prepare"):
            install.install(self.target, execute=True)
        self.assertEqual(json.loads((self.target / install.CONFIG).read_text()), config)

    def test_matching_configuration_preserves_original_bytes(self):
        config = json.loads((SOURCE / install.CONFIG).read_text())
        raw = json.dumps(config, ensure_ascii=False, separators=(",", ":")) + "\n"
        self.put(install.CONFIG, raw)
        install.install(self.target, execute=True)
        self.assertEqual((self.target / install.CONFIG).read_text(), raw)
        self.assertEqual(install.install(self.target, check=True)["status"], "current")

    def test_upgrade_and_retirement_only_touch_managed_files(self):
        source = self.root / "release"
        shutil.copytree(SOURCE, source)
        asset = ".qoder/skills/qa-plan/references/temporary-rule.md"
        (source / asset).write_text("Rule v1\n")
        install.install(self.target, source, execute=True)
        extra = self.put(".qoder/skills/qa-plan/references/custom.md", "Unmanaged\n")
        (source / asset).write_text("Rule v2\n")
        install.install(self.target, source, execute=True)
        self.assertEqual((self.target / asset).read_text(), "Rule v2\n")
        (self.target / asset).write_text("Local edit\n")
        self.assertEqual(install.install(self.target, source, check=True)["status"], "drift")
        (source / asset).unlink()
        with self.assertRaisesRegex(ValueError, "已有定制"):
            install.install(self.target, source, execute=True)
        result = install.install(self.target, source, execute=True, force=True)
        self.assertFalse((self.target / asset).exists())
        self.assertEqual((Path(result["backup"]) / asset).read_text(), "Local edit\n")
        self.assertEqual(extra.read_text(), "Unmanaged\n")

    def test_symlinked_asset_parent_cannot_write_outside_target(self):
        outside = self.root / "outside"
        outside.mkdir()
        (self.target / ".qoder").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "符号链接"):
            install.install(self.target, execute=True, force=True)
        self.assertEqual(list(outside.iterdir()), [])
        self.assertFalse((self.target / install.CONFIG).exists())

    def test_write_failure_restores_already_modified_files(self):
        template = self.put(".specify/templates/qa-plan-template.md", "Before failure\n")
        original = install.write_state
        failed = False

        def fail_once(path, state):
            nonlocal failed
            if path == self.target / ".agents/skills/qa-plan" and not failed:
                failed = True
                raise OSError("simulated disk failure")
            original(path, state)

        with patch.object(install, "write_state", side_effect=fail_once):
            with self.assertRaisesRegex(OSError, "simulated"):
                install.install(self.target, execute=True, force=True)
        self.assertEqual(template.read_text(), "Before failure\n")
        self.assertFalse((self.target / install.CONFIG).exists())
        self.assertFalse((self.target / install.LOCK).exists())
        self.assertFalse((self.target / ".qoder/skills/qa-plan/SKILL.md").exists())

    def test_installed_assets_are_loadable_by_team_and_do_not_change_other_roles(self):
        install.install(self.target, execute=True)
        assets = module("test_separate_project_assets", TEAM / "project_assets.py")
        feature = self.target / "specs/001-standalone-install"
        self.assertEqual(assets.load(feature)[0], self.target)
        context = assets.context(feature, "plan", "qa", TEAM)
        self.assertIn(str(self.target / ".qoder/skills/qa-plan/SKILL.md"), context)
        self.assertEqual(assets.templates(feature, "qa.plan")[0],
                         self.target / ".specify/templates/qa-plan-template.md")
        self.assertIsNone(assets.identity(feature, stage="plan", role="frontend"))
        self.assertEqual(assets.context(feature, "plan", "backend", TEAM), "")

    def test_release_zip_installs_without_team_or_source_checkout(self):
        first = package.build(self.root / "dist")
        second = package.build(self.root / "dist2")
        self.assertEqual(first["sha256"], second["sha256"])
        extracted = self.root / "unpacked"
        with zipfile.ZipFile(first["archive"]) as archive:
            names = archive.namelist()
            self.assertIn(".qoder/skills/qa-plan/SKILL.md", names)
            self.assertNotIn("run.py", names)
            self.assertFalse(any(Path(n).name.startswith("test_") for n in names))
            archive.extractall(extracted)
        completed = subprocess.run([sys.executable, str(extracted / "install.py"),
                                    "--target", str(self.target), "--execute"],
                                   capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(completed.stdout)["status"], "installed")
        subprocess.run([sys.executable, str(extracted / "install.py"),
                        "--target", str(self.target), "--check"], check=True, capture_output=True)

    def test_team_zip_has_no_qa_kit_and_keeps_runtime_entry(self):
        builder = module("test_separate_team_package", TEAM / "package.py")
        built = builder.build(self.root / "team-dist")
        with zipfile.ZipFile(built["archive"]) as archive:
            names = archive.namelist()
            self.assertIn("run.py", names)
            self.assertFalse(any("qa-kit" in n or n.startswith(".qoder/") for n in names))
            self.assertTrue(archive.getinfo("run.py").external_attr >> 16 & 0o111)


if __name__ == "__main__":
    unittest.main()
