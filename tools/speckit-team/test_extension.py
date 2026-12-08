"""Package and install the team extension in temporary native Spec Kit projects.

The installed CLI and extension manager execute normally. A local process replaces
Codex; no model, business project, middleware, deployment or Git write is used.
"""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

import yaml


SOURCE = Path(__file__).resolve().parent
SPECIFY = shutil.which("specify")
STAGES = ("configure-gates", "contracts", "accept-contracts", "plan", "tasks",
          "review", "analyze", "implement", "converge", "handoff", "report")


def load_module(path, name):
    specification = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


packager = load_module(SOURCE / "package.py", "team_extension_packager")


class PackageTests(unittest.TestCase):
    def test_archive_is_deterministic_and_contains_only_runtime_payload(self):
        with tempfile.TemporaryDirectory(prefix="team-package-test-") as temporary:
            output = Path(temporary)
            first = packager.build(output)
            original = Path(first["archive"]).read_bytes()
            second = packager.build(output)
            self.assertEqual(original, Path(second["archive"]).read_bytes())
            self.assertEqual(first["sha256"], hashlib.sha256(original).hexdigest())
            self.assertEqual(Path(first["sha256_file"]).read_text(),
                             first["sha256"] + "  " + Path(first["archive"]).name + "\n")
            with zipfile.ZipFile(first["archive"]) as bundle:
                names = set(bundle.namelist())
                self.assertIn("extension.yml", names)
                self.assertIn("audit.py", names)
                self.assertEqual(len([name for name in names if name.startswith("commands/")]), 11)
                self.assertNotIn("package.py", names)
                self.assertNotIn("rehearse.py", names)
                self.assertFalse(any(name.startswith(("test_", "test_fixtures/", "verification/")) for name in names))
                self.assertFalse(any("__pycache__" in name or name.endswith(".pyc") for name in names))
                for name in names:
                    self.assertFalse(Path(name).is_absolute())
                    self.assertNotIn("..", Path(name).parts)
                    self.assertEqual(bundle.read(name), (SOURCE / name).read_bytes())

    def test_missing_runtime_and_symlinked_payload_are_rejected(self):
        with tempfile.TemporaryDirectory(prefix="team-package-invalid-") as temporary:
            fixture = Path(temporary) / "source"
            shutil.copytree(SOURCE, fixture, ignore=shutil.ignore_patterns("__pycache__", "verification"))
            (fixture / "audit.py").unlink()
            with self.assertRaisesRegex(ValueError, "audit.py"):
                packager.build(Path(temporary) / "output", fixture)
            (fixture / "audit.py").symlink_to(SOURCE / "audit.py")
            with self.assertRaisesRegex(ValueError, "audit.py"):
                packager.build(Path(temporary) / "output", fixture)

    def test_manifest_exposes_eleven_namespaced_stages_without_global_overrides(self):
        manifest = yaml.safe_load((SOURCE / "extension.yml").read_text())
        self.assertEqual(manifest["extension"]["id"], "team")
        self.assertRegex(manifest["extension"]["version"], r"^[0-9]+\.[0-9]+\.[0-9]+$")
        self.assertEqual(manifest["requires"]["speckit_version"], ">=1.2.2")
        self.assertEqual({item["name"] for item in manifest["provides"]["commands"]},
                         {"speckit.team." + stage for stage in STAGES})
        self.assertEqual(manifest["provides"]["scripts"][0]["runtimes"], ["python"])
        self.assertNotIn("templates", manifest["provides"])
        self.assertNotIn("hooks", manifest)
        self.assertNotIn("events", manifest)


@unittest.skipUnless(SPECIFY, "Installed Spec Kit CLI required; no automatic installation")
class NativeExtensionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="team-extension-native-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name).resolve()
        self.root = self.base / "临时项目 with spaces"
        self.root.mkdir()
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith(("SPECIFY_", "SPECKIT_"))}
        self.env.update({"SPECIFY_INIT_DIR": str(self.root), "SPECIFY_FEATURE_NO_PERSIST": "1"})
        stub_dir = self.base / "替身 bin"
        stub_dir.mkdir()
        stub_script = stub_dir / "codex.py"
        stub_script.write_text(
            "import json, os, sys\nfrom pathlib import Path\n"
            "root=Path(os.environ['TEAM_EXTENSION_STUB_ROOT'])\n"
            "config=json.loads((root/'stub-config.json').read_text())\n"
            "with (root/'stub-calls.jsonl').open('a') as output:\n"
            " output.write(json.dumps({'argv':sys.argv[1:],'cwd':str(Path.cwd()),'feature':os.environ.get('SPECIFY_FEATURE_DIRECTORY')})+'\\n')\n"
            "for relative, content in config.get('writes',{}).items():\n"
            " path=(root/relative).resolve()\n"
            " assert path.is_relative_to(root)\n"
            " path.parent.mkdir(parents=True,exist_ok=True)\n"
            " path.write_text(content)\n"
            "print('SIMULATION ONLY: extension Codex substitute')\n"
            "raise SystemExit(config.get('exit_code',0))\n", encoding="utf-8")
        stub = stub_dir / "codex"
        stub.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(stub_script))} \"$@\"\n")
        stub.chmod(0o700)
        self.env.update({"PATH": str(stub_dir) + os.pathsep + self.env.get("PATH", ""),
                         "SPECKIT_INTEGRATION_CODEX_EXECUTABLE": str(stub),
                         "TEAM_EXTENSION_STUB_ROOT": str(self.root)})
        self.process([SPECIFY, "init", "--here", "--integration", "codex",
                      "--integration-options=--skills", "--script", "sh", "--ignore-agent-tools",
                      "--force", "--non-interactive"])
        self.feature = self.root / "specs/001-simulation"
        (self.feature / "contracts").mkdir(parents=True)
        self.write("specs/001-simulation/spec.md", "# SIMULATION ONLY shared feature\nFR-001: evidence\n")
        self.write("specs/001-simulation/coordination.md", "# SIMULATION ONLY coordination\n")
        self.write("specs/001-simulation/contracts/README.md", "# SIMULATION ONLY contract\n")
        self.write("specs/001-simulation/contracts/openapi.yaml", "openapi: 3.1.0\ninfo:\n  title: SIMULATION ONLY\n  version: '1'\npaths: {}\n")
        self.write("AGENTS.md", "# SIMULATION ONLY project governance\n")
        self.write(".specify/feature.json", '{"feature_directory":"specs/untouched-simulation"}\n')
        self.write("stub-config.json", '{}')
        self.protected = {str(path.relative_to(self.root)): path.read_bytes() for path in (
            self.root / "AGENTS.md", self.root / ".specify/feature.json", self.feature / "spec.md",
            self.root / ".agents/skills/speckit-plan/SKILL.md",
            self.root / ".agents/skills/speckit-tasks/SKILL.md")}
        self.process([SPECIFY, "extension", "add", str(SOURCE), "--dev"])
        self.installed = self.root / ".specify/extensions/team"

    def process(self, arguments, expected=0, cwd=None, env=None):
        result = subprocess.run(arguments, cwd=cwd or self.root, env=env or self.env,
                                input="", text=True, capture_output=True, timeout=45)
        if expected is not None:
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def write(self, relative, content):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def entry(self, stage, *arguments, source=False, expected=0, cwd=None):
        directory = SOURCE if source else self.installed
        return self.process([sys.executable, "-B", str(directory / "run.py"), stage,
                             "specs/001-simulation", "--project-root", str(self.root), *arguments],
                            expected=expected, cwd=cwd)

    def calls(self):
        path = self.root / "stub-calls.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def assert_protected(self):
        for relative, content in self.protected.items():
            self.assertEqual((self.root / relative).read_bytes(), content, relative)
        self.assertFalse((self.root / ".git").exists())

    def confirm_fixture(self):
        self.entry("configure-gates", "--qa", "required", "--execute")
        self.entry("accept-contracts", "--reviewer", "frontend=SIMULATION Frontend",
                   "--reviewer", "backend=SIMULATION Backend", "--execute")

    def test_native_install_renders_all_eleven_skills_and_preserves_core_state(self):
        registry = json.loads((self.root / ".specify/extensions/.registry").read_text())
        manifest = yaml.safe_load((SOURCE / "extension.yml").read_text())
        self.assertEqual(registry["extensions"]["team"]["version"], manifest["extension"]["version"])
        self.assertEqual(set(registry["extensions"]["team"]["registered_commands"]["codex"]),
                         {"speckit.team." + stage for stage in STAGES})
        for stage in STAGES:
            skill = self.root / f".agents/skills/speckit-team-{stage}/SKILL.md"
            self.assertTrue(skill.is_file())
            self.assertFalse(skill.is_symlink())
            body = skill.read_text()
            self.assertIn(f".specify/extensions/team/run.py {stage} --project-root .", body)
            self.assertNotIn("{SCRIPT}", body)
            self.assertNotIn("tools/speckit-team/run.py", body)
        self.assertFalse((self.installed / "test_gates.py").exists())
        self.assertFalse((self.installed / "test_fixtures").exists())
        self.assertFalse((self.installed / "rehearse.py").exists())
        self.assertFalse((self.installed / "package.py").exists())
        self.assertFalse((self.installed / "verification").exists())
        self.assertEqual(self.calls(), [])
        self.assert_protected()

    def test_source_and_installed_layout_preview_match_without_writes(self):
        before = {path.relative_to(self.feature).as_posix(): path.read_bytes()
                  for path in self.feature.rglob("*") if path.is_file()}
        child = self.root / "child"
        child.mkdir()
        for source in (False, True):
            output = self.entry("contracts", source=source, cwd=child)
            self.assertIn("仅预览", output.stdout)
            self.assertIn(str(self.feature), output.stdout)
        after = {path.relative_to(self.feature).as_posix(): path.read_bytes()
                 for path in self.feature.rglob("*") if path.is_file()}
        self.assertEqual(before, after)
        self.assertEqual(self.calls(), [])
        self.assert_protected()

    def test_missing_runtime_module_rejects_execution_without_writes_or_dispatch(self):
        before = {path.relative_to(self.feature).as_posix(): path.read_bytes()
                  for path in self.feature.rglob("*") if path.is_file()}
        for filename in ("project_assets.py", "qa_results.py"):
            with self.subTest(filename=filename):
                path = self.installed / filename
                content = path.read_bytes()
                path.unlink()
                try:
                    result = self.entry("contracts", "--execute", expected=None)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(filename, result.stdout + result.stderr)
                    after = {item.relative_to(self.feature).as_posix(): item.read_bytes()
                             for item in self.feature.rglob("*") if item.is_file()}
                    self.assertEqual(before, after)
                    self.assertEqual(self.calls(), [])
                    self.assert_protected()
                finally:
                    path.write_bytes(content)

    def test_all_generated_stage_invocations_run_help_without_execution(self):
        for stage in STAGES:
            with self.subTest(stage=stage):
                body = (self.root / f".agents/skills/speckit-team-{stage}/SKILL.md").read_text()
                blocks = re.findall(r"```text\n([^\n]*\.specify/extensions/team/run\.py [^\n]+)\n```", body)
                self.assertEqual(len(blocks), 1)
                arguments = shlex.split(blocks[0])
                self.assertIn("-B", arguments)
                self.assertIn("--in-session", arguments)
                self.assertNotIn("--execute", arguments)
                self.assertEqual(arguments[-1], "$ARGUMENTS")
                output = self.process([*arguments[:-1], "--help"])
                self.assertIn("--project-root", output.stdout)
        self.assertEqual(self.calls(), [])
        self.assert_protected()

    def test_source_and_installed_role_templates_have_identical_identity(self):
        source = load_module(SOURCE / "run.py", "source_team_extension_runner")
        installed = load_module(self.installed / "run.py", "installed_team_extension_runner")
        for stage, role in (("contracts", "team"), ("plan", "frontend"), ("plan", "backend"),
                            ("plan", "qa"), ("tasks", "backend"), ("review", "team"),
                            ("handoff", "backend"), ("report", "qa")):
            for mode in ("strict", "legacy"):
                self.assertEqual(source.template_identity(stage, role, mode),
                                 installed.template_identity(stage, role, mode))
        self.assert_protected()

    def test_install_lifecycle_disable_enable_reinstall_and_remove(self):
        registry_path = self.root / ".specify/extensions/.registry"
        self.process([SPECIFY, "extension", "disable", "team"])
        self.assertFalse(json.loads(registry_path.read_text())["extensions"]["team"]["enabled"])
        self.process([SPECIFY, "extension", "enable", "team"])
        self.assertTrue(json.loads(registry_path.read_text())["extensions"]["team"]["enabled"])
        self.process([SPECIFY, "extension", "add", str(SOURCE), "--dev", "--force"])
        self.assertTrue((self.installed / "run.py").is_file())
        self.process([SPECIFY, "extension", "remove", "team", "--force"])
        self.assertNotIn("team", json.loads(registry_path.read_text())["extensions"])
        self.assertFalse(self.installed.exists())
        self.assertFalse(any((self.root / ".agents/skills").glob("speckit-team-*")))
        self.assertEqual(self.calls(), [])
        self.assert_protected()

    def test_extracted_zip_installs_with_native_directory_route(self):
        result = packager.build(self.base / "release")
        extracted = self.base / "extracted release"
        with zipfile.ZipFile(result["archive"]) as bundle:
            bundle.extractall(extracted)
        self.process([SPECIFY, "extension", "add", str(extracted), "--dev", "--force"])
        self.entry("contracts")
        self.assertEqual((self.installed / "run.py").read_bytes(), (extracted / "run.py").read_bytes())
        self.assert_protected()

    def test_native_workflow_receives_selected_role_paths_and_template(self):
        self.confirm_fixture()
        self.write("stub-config.json", json.dumps({"writes": {
            "specs/001-simulation/backend/plan.md": "# SIMULATION ONLY backend plan\n",
            "specs/001-simulation/backend/governance.json": json.dumps({
                "schema_version": "1.0", "repositories": [],
                "no_repository_reason": "SIMULATION ONLY documentation fixture"})}}))
        self.entry("plan", "--role", "backend", "--execute")
        calls = self.calls()
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["cwd"], str(self.root))
        self.assertEqual(calls[0]["feature"], str(self.feature / "backend"))
        prompt = calls[0]["argv"][1]
        self.assertIn(str(self.feature), prompt)
        self.assertIn(str(self.feature / "coordination.md"), prompt)
        self.assertIn(str(self.installed / "roles/common.md"), prompt)
        self.assertIn("backend", prompt)
        baseline = json.loads((self.feature / "backend/.team-baseline.json").read_text())
        installed = load_module(self.installed / "run.py", "dispatched_team_extension_runner")
        self.assertEqual(baseline["plan_template"], installed.template_identity("plan", "backend", "strict"))
        self.assert_protected()

    def test_missing_python_dependencies_fail_before_any_stage_write_or_dispatch(self):
        before = {path.relative_to(self.feature).as_posix(): path.read_bytes()
                  for path in self.feature.rglob("*") if path.is_file()}
        result = self.process([sys.executable, "-S", str(self.installed / "run.py"), "contracts",
                               "specs/001-simulation", "--project-root", str(self.root)], expected=None)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requirements.txt", result.stdout + result.stderr)
        after = {path.relative_to(self.feature).as_posix(): path.read_bytes()
                 for path in self.feature.rglob("*") if path.is_file()}
        self.assertEqual(before, after)
        self.assertEqual(self.calls(), [])
        self.assert_protected()


    def test_installed_sessions_complete_using_the_printed_command_without_cli_on_path(self):
        skill = self.root / ".agents/skills/speckit-team-plan/SKILL.md"
        self.assertIn("--executor qoder", skill.read_text())
        self.assertFalse((self.root / ".qoder").exists())
        env = dict(self.env, PATH="")
        command = [sys.executable, "-B", str(self.installed / "run.py")]
        feature_args = ["specs/001-simulation", "--project-root", str(self.root)]
        self.process([*command, "configure-gates", *feature_args, "--in-session",
                      "--contracts", "not_applicable", "--contracts-reason", "No protocol changes in fixture",
                      "--contracts-alternative", "Isolated fixture checks", "--execute"], env=env)
        for client, flags in (("Codex", ["--in-session"]), ("Qoder", ["--executor", "qoder"])):
            with self.subTest(client=client):
                result = self.process([*command, "plan", *feature_args, "--role", "backend",
                                       *flags, "--execute"], env=env)
                finish = shlex.split(result.stdout.splitlines()[-1])
                self.assertEqual(finish[-2], "--finish")
                self.assertIn(f"{client} 执行已准备，尚未完成：{finish[-1]}", result.stdout)
                for flag in flags:
                    self.assertIn(flag, finish)
                self.write("specs/001-simulation/backend/plan.md", f"# SIMULATION ONLY {client} backend plan")
                self.write("specs/001-simulation/backend/governance.json", json.dumps({
                    "schema_version": "1.0", "repositories": [], "no_repository_reason": "SIMULATION ONLY fixture"}))
                self.process(finish, env=env)
                self.assertTrue((self.feature / "backend/.team-baseline.json").is_file())
        self.assertEqual(self.calls(), [])
        self.assert_protected()


if __name__ == "__main__":
    unittest.main()
