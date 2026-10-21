"""Temporary-workspace review-audit regressions; no real feature or AI runs."""

import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location("team_workspace_audit", Path(__file__).with_name("audit.py"))
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)
GIT = shutil.which("git")


class WorkspaceAuditTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="speckit-audit-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()

    def write(self, relative, content="fixture\n"):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def snapshot(self):
        return audit.workspace_manifest(self.root)

    def changes(self, before, **kwargs):
        return audit.compare(before, self.snapshot(), **kwargs)

    def git(self, *arguments, directory=None):
        environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        result = subprocess.run(
            [GIT, "--no-optional-locks", "-C", str(directory or self.root), *arguments],
            env=environment, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def init_git(self, directory=None):
        directory = directory or self.root
        directory.mkdir(parents=True, exist_ok=True)
        self.git("init", "-q", directory=directory)

    def test_actual_existing_dirty_and_untracked_contents_are_the_baseline(self):
        self.write("src/service.py", "existing user edits\n")
        self.write("notes/untracked.md", "existing personal note\n")
        before = self.snapshot()
        self.assertEqual(self.changes(before), [])
        self.write("src/service.py", "changed during review\n")
        self.assertEqual(self.changes(before), [{"path": "src/service.py", "kind": "modified"}])

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_gitignore_does_not_hide_source_or_existing_dirty_content(self):
        self.init_git()
        self.write(".gitignore", "ignored/\n")
        tracked = self.write("src/tracked.py", "index content\n")
        self.git("add", ".gitignore", "src/tracked.py")
        tracked.write_text("already dirty\n")
        self.write("ignored/source.py", "already ignored\n")
        before = self.snapshot()
        self.assertEqual(self.changes(before), [])
        self.write("ignored/source.py", "review mutation\n")
        self.assertIn({"path": "ignored/source.py", "kind": "modified"}, self.changes(before))

    def test_add_delete_rename_type_and_mode_changes_are_reported(self):
        self.write("deleted.txt")
        self.write("renamed.txt")
        self.write("mode.sh")
        self.write("type.txt")
        before = self.snapshot()
        (self.root / "deleted.txt").unlink()
        (self.root / "renamed.txt").rename(self.root / "new-name.txt")
        (self.root / "mode.sh").chmod(0o755)
        (self.root / "type.txt").unlink()
        (self.root / "type.txt").mkdir()
        found = {(item["path"], item["kind"]) for item in self.changes(before)}
        self.assertTrue({("deleted.txt", "deleted"), ("renamed.txt", "deleted"),
                         ("new-name.txt", "added"), ("mode.sh", "mode_changed"),
                         ("type.txt", "type_changed")}.issubset(found))

    def test_symlinks_are_recorded_without_reading_external_targets(self):
        with tempfile.TemporaryDirectory(prefix="speckit-audit-external-") as external:
            outside = Path(external)
            (outside / "secret.txt").write_text("external fixture must not be read\n")
            (self.root / "linked-directory").symlink_to(outside, target_is_directory=True)
            before = self.snapshot()
            self.assertEqual(before["entries"]["linked-directory"]["target"], str(outside))
            self.assertFalse(any(name.startswith("linked-directory/") for name in before["entries"]))
            (outside / "secret.txt").write_text("external change\n")
            self.assertEqual(self.changes(before), [])
            (self.root / "linked-directory").unlink()
            (self.root / "linked-directory").symlink_to(outside / "secret.txt")
            self.assertEqual(self.changes(before), [{"path": "linked-directory", "kind": "modified"}])

    def test_caches_are_pruned_but_ordinary_build_target_dist_are_not(self):
        for directory in audit.CACHE_DIRECTORIES - {".git"}:
            self.write(f"{directory}/generated.bin")
        for directory in ("build", "target", "dist", "src/build"):
            self.write(f"{directory}/source.py")
        before = self.snapshot()
        for directory in audit.CACHE_DIRECTORIES - {".git"}:
            self.write(f"{directory}/generated.bin", "cache changed\n")
        self.assertEqual(self.changes(before), [])
        self.write("src/build/source.py", "source changed\n")
        self.assertIn({"path": "src/build/source.py", "kind": "modified"}, self.changes(before))

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_tracked_files_override_cache_exclusions(self):
        self.init_git()
        self.write(".gitnexus/tracked.py")
        self.write("node_modules/package/tracked.js")
        self.write(".gitnexus/huge-cache.bin")
        self.git("add", "-f", ".gitnexus/tracked.py", "node_modules/package/tracked.js")
        before = self.snapshot()
        self.assertNotIn(".gitnexus/huge-cache.bin", before["entries"])
        self.write(".gitnexus/tracked.py", "changed tracked source\n")
        self.write("node_modules/package/tracked.js", "changed dependency fixture\n")
        found = {(item["path"], item["kind"]) for item in self.changes(before)}
        self.assertIn((".gitnexus/tracked.py", "modified"), found)
        self.assertIn(("node_modules/package/tracked.js", "modified"), found)

    @unittest.skipUnless(GIT, "Git executable required for temporary repositories")
    def test_root_and_nested_git_index_are_independently_audited(self):
        self.init_git()
        nested = self.root / "nested/repository"
        self.init_git(nested)
        self.write("tracked.txt")
        self.write("nested/repository/tracked.txt")
        self.git("add", "tracked.txt")
        self.git("add", "tracked.txt", directory=nested)
        before = self.snapshot()
        self.assertEqual(set(before["git"]), {".", "nested/repository"})
        self.write("nested/repository/untracked.txt")
        self.git("add", "untracked.txt", directory=nested)
        self.assertIn({"path": "nested/repository/.git", "kind": "git_changed"}, self.changes(before))

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_git_branch_changes_are_detected_without_hashing_object_storage(self):
        self.init_git()
        before = self.snapshot()
        self.git("symbolic-ref", "HEAD", "refs/heads/review-changed-branch")
        self.assertIn({"path": ".git", "kind": "git_changed"}, self.changes(before))

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_git_config_hooks_and_new_tag_refs_remain_protected(self):
        self.init_git()
        self.write("fixture.txt")
        object_id = self.git("hash-object", "-w", "fixture.txt").strip()
        before = self.snapshot()
        self.git("config", "core.filemode", "false")
        self.write(".git/hooks/pre-commit", "#!/bin/sh\nexit 0\n")
        self.git("update-ref", "refs/tags/review-tag", object_id)
        found = {(item["path"], item["kind"]) for item in self.changes(before)}
        self.assertIn((".git/config", "modified"), found)
        self.assertIn((".git/hooks/pre-commit", "added"), found)
        self.assertIn((".git/refs/tags/review-tag", "added"), found)
        self.assertIn((".git", "git_changed"), found)

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_git_fsmonitor_cookies_are_pruned_and_read_commands_disable_monitor(self):
        self.init_git()
        self.git("config", "core.fsmonitor", "true")
        cookie = self.write(".git/fsmonitor--daemon/cookies/fixture-cookie")
        original_config = (self.root / ".git/config").read_bytes()
        original_run = subprocess.run
        commands = []

        def read_with_cookie_activity(command, **kwargs):
            commands.append(command)
            cookie.write_text(f"background cookie update {len(commands)}\n")
            self.write(".git/fsmonitor--daemon/cookies/another-cookie", "background fixture\n")
            return original_run(command, **kwargs)

        with patch.object(audit.subprocess, "run", side_effect=read_with_cookie_activity):
            before = self.snapshot()
            self.assertEqual(self.changes(before), [])
        self.assertTrue(commands)
        self.assertTrue(all("core.fsmonitor=false" in command for command in commands))
        self.assertNotIn(".git/fsmonitor--daemon/cookies", before["entries"])
        self.assertEqual(before["entries"][".git/fsmonitor--daemon"]["type"], "directory")
        self.assertEqual((self.root / ".git/config").read_bytes(), original_config)
        self.git("config", "core.filemode", "false")
        self.assertIn({"path": ".git/config", "kind": "modified"}, self.changes(before))
        (self.root / ".git/fsmonitor--daemon").chmod(0o700)
        self.assertIn({"path": ".git/fsmonitor--daemon", "kind": "mode_changed"}, self.changes(before))

    def test_fsmonitor_name_outside_git_metadata_does_not_exclude_source(self):
        self.write("fsmonitor--daemon/source.py")
        before = self.snapshot()
        self.write("fsmonitor--daemon/source.py", "changed source\n")
        self.assertIn({"path": "fsmonitor--daemon/source.py", "kind": "modified"}, self.changes(before))

    @unittest.skipUnless(GIT, "Git executable required for temporary worktrees")
    def test_external_worktree_common_metadata_is_audited_without_following_its_objects(self):
        with tempfile.TemporaryDirectory(prefix="speckit-audit-git-common-") as temporary:
            common = Path(temporary).resolve()
            self.init_git(common)
            (common / "fixture.txt").write_text("worktree fixture\n")
            self.git("add", "fixture.txt", directory=common)
            self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                     "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgSign=false",
                     "commit", "-qm", "fixture", directory=common)
            self.git("worktree", "add", "--detach", str(self.root), "HEAD", directory=common)
            before = self.snapshot()
            self.assertEqual(before["entries"][".git"]["type"], "file")
            self.assertFalse(any("/objects/" in name for name in before["git"]["."]["common_metadata"]))
            (common / ".git/hooks/pre-commit").write_text("#!/bin/sh\nexit 1\n")
            self.git("config", "core.filemode", "false", directory=common)
            self.assertIn({"path": ".git", "kind": "git_changed"}, self.changes(before))

    def test_pruned_directory_replacement_with_symlink_is_detected(self):
        self.write("node_modules/cache.bin")
        before = self.snapshot()
        shutil.rmtree(self.root / "node_modules")
        (self.root / "node_modules").symlink_to("outside-target", target_is_directory=True)
        self.assertEqual(self.changes(before), [{"path": "node_modules", "kind": "type_changed"}])

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_git_read_errors_fail_closed(self):
        (self.root / ".git").mkdir()
        with self.assertRaisesRegex(ValueError, "仓库审计状态"):
            self.snapshot()

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_deleted_tracked_parent_and_existing_symlink_are_valid_dirty_baselines(self):
        self.init_git()
        self.write("deleted-parent/file.py")
        self.write("linked-parent/file.py")
        self.git("add", "deleted-parent/file.py", "linked-parent/file.py")
        shutil.rmtree(self.root / "deleted-parent")
        shutil.rmtree(self.root / "linked-parent")
        (self.root / "linked-parent").symlink_to("missing-target", target_is_directory=True)
        before = self.snapshot()
        self.assertEqual(self.changes(before), [])
        self.assertNotIn("deleted-parent/file.py", before["entries"])

    def test_missing_git_fails_closed_only_when_repository_is_present(self):
        with patch.object(audit.shutil, "which", return_value=None):
            self.snapshot()
            (self.root / ".git").mkdir()
            with self.assertRaisesRegex(ValueError, "PATH.*git"):
                self.snapshot()

    def test_only_exact_reports_and_required_new_directories_are_allowed(self):
        reports = ("specs/feature/verification/review.md", "specs/feature/verification/review.json")
        before = self.snapshot()
        for report in reports:
            self.write(report)
        self.assertEqual(self.changes(before, allowed_paths=[self.root / path for path in reports]), [])
        self.write("specs/feature/verification/unauthorized.md")
        self.assertIn({"path": "specs/feature/verification/unauthorized.md", "kind": "added"},
                      self.changes(before, allowed_paths=reports))

    def test_existing_report_parent_mode_and_symlink_outputs_are_protected(self):
        self.write("verification/review.md")
        before = self.snapshot()
        (self.root / "verification").chmod(0o700)
        self.assertIn({"path": "verification", "kind": "mode_changed"},
                      self.changes(before, allowed_paths=["verification/review.md"]))
        (self.root / "verification/review.md").unlink()
        (self.root / "verification/review.md").symlink_to("../outside.md")
        with self.assertRaisesRegex(ValueError, "普通文件"):
            self.changes(before, allowed_paths=["verification/review.md"])

    def test_allowance_cannot_traverse_symlink_ancestors_or_escape_root(self):
        (self.root / "linked").symlink_to("missing-target", target_is_directory=True)
        before = self.snapshot()
        for path in ("../outside.md", "/outside.md", "linked/review.md"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                audit.compare(before, before, allowed_paths=[path])

    def test_native_run_only_allows_known_regular_files_and_atomic_temps(self):
        before = self.snapshot()
        native = ".specify/workflows/runs/fresh-id"
        for name in (*audit.NATIVE_FILES, ".state.json.random.tmp", ".inputs.json.random.tmp"):
            self.write(f"{native}/{name}")
        self.assertEqual(self.changes(before, native_run_id="fresh-id"), [])
        self.write(f"{native}/arbitrary.txt")
        self.assertIn({"path": f"{native}/arbitrary.txt", "kind": "added"},
                      self.changes(before, native_run_id="fresh-id"))

    def test_old_runs_remain_protected_and_existing_run_cannot_be_reused(self):
        self.write(".specify/workflows/runs/old-id/state.json")
        before = self.snapshot()
        self.write(".specify/workflows/runs/old-id/state.json", "changed old run\n")
        self.write(".specify/workflows/runs/new-id/state.json")
        self.assertIn({"path": ".specify/workflows/runs/old-id/state.json", "kind": "modified"},
                      self.changes(before, native_run_id="new-id"))
        with self.assertRaisesRegex(ValueError, "已经存在"):
            self.changes(before, native_run_id="old-id")
        for identifier in ("../escape", "", "/absolute"):
            with self.subTest(identifier=identifier), self.assertRaises(ValueError):
                self.changes(before, native_run_id=identifier)

    def test_native_run_symbolic_link_and_unknown_directories_are_rejected(self):
        before = self.snapshot()
        directory = self.root / ".specify/workflows/runs/fresh"
        directory.mkdir(parents=True)
        (directory / "state.json").symlink_to("../../../../outside.json")
        (directory / "unknown-directory").mkdir()
        changes = self.changes(before, native_run_id="fresh")
        self.assertIn({"path": ".specify/workflows/runs/fresh/state.json", "kind": "added"}, changes)
        self.assertIn({"path": ".specify/workflows/runs/fresh/unknown-directory", "kind": "added"}, changes)

    def test_unreadable_path_fails_closed(self):
        self.write("secret.txt")
        original = os.open

        def denied(name, *args, **kwargs):
            if name == "secret.txt":
                raise PermissionError("fixture denied")
            return original(name, *args, **kwargs)

        with patch.object(audit.os, "open", side_effect=denied), self.assertRaisesRegex(ValueError, "secret.txt"):
            self.snapshot()

    def test_file_changed_during_hashing_fails_closed_and_is_not_rolled_back(self):
        target = self.write("changing.txt", "before\n")
        original = os.read
        changed = False

        def mutate(descriptor, size):
            nonlocal changed
            block = original(descriptor, size)
            if block and not changed:
                changed = True
                target.write_text("after\n")
            return block

        with patch.object(audit.os, "read", side_effect=mutate), self.assertRaisesRegex(ValueError, "发生变化"):
            self.snapshot()
        self.assertEqual(target.read_text(), "after\n")

    def test_directory_changed_during_scan_fails_closed(self):
        self.write("initial.txt")
        original = os.scandir
        changed = False

        def mutate(descriptor):
            nonlocal changed
            iterator = original(descriptor)
            if not changed:
                changed = True
                self.write("new-during-scan.txt")
            return iterator

        with patch.object(audit.os, "scandir", side_effect=mutate), self.assertRaisesRegex(ValueError, "发生变化"):
            self.snapshot()


if __name__ == "__main__":
    unittest.main()
