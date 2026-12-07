"""Temporary-workspace review-audit regressions; no real feature or AI runs."""

import importlib.util
import json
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

    def commit_fixture(self, content, directory=None):
        directory = directory or self.root
        (directory / "fixture.txt").write_text(content, encoding="utf-8")
        self.git("add", "fixture.txt", directory=directory)
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgSign=false",
                 "commit", "-qm", "audit fixture", directory=directory)
        return self.git("rev-parse", "HEAD", directory=directory).strip()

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
    def test_git_config_hooks_and_new_custom_refs_remain_protected(self):
        self.init_git()
        self.write("fixture.txt")
        object_id = self.git("hash-object", "-w", "fixture.txt").strip()
        before = self.snapshot()
        self.git("config", "core.filemode", "false")
        self.write(".git/hooks/pre-commit", "#!/bin/sh\nexit 0\n")
        self.git("update-ref", "refs/custom/review-ref", object_id)
        found = {(item["path"], item["kind"]) for item in self.changes(before)}
        self.assertIn((".git/config", "modified"), found)
        self.assertIn((".git/hooks/pre-commit", "added"), found)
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

    def test_metadata_exclusion_is_exact_and_does_not_follow_links(self):
        metadata = self.write(".DS_Store")
        self.assertTrue(audit.is_ignored_metadata(metadata))
        self.assertFalse(audit.is_ignored_metadata(self.write(".DS_Store.backup")))
        self.assertFalse(audit.is_ignored_metadata(self.root / "missing/.DS_Store"))
        metadata.unlink()
        metadata.mkdir()
        self.assertFalse(audit.is_ignored_metadata(metadata))
        metadata.rmdir()
        metadata.symlink_to(self.write("ordinary.txt"))
        self.assertFalse(audit.is_ignored_metadata(metadata))

    def test_regular_metadata_create_modify_delete_do_not_hide_other_dotfiles(self):
        metadata = self.write(".DS_Store", "finder before\n")
        nested = self.write("nested/.DS_Store", "nested finder before\n")
        self.write(".specify/rule.md")
        self.write(".DS_Store.backup")
        before = self.snapshot()
        self.assertNotIn(".DS_Store", before["entries"])
        self.assertNotIn("nested/.DS_Store", before["entries"])
        metadata.write_text("finder after\n")
        nested.unlink()
        self.write(".specify/.DS_Store")
        self.assertEqual(self.changes(before), [])
        self.write(".specify/rule.md", "changed governance\n")
        self.write(".DS_Store.backup", "changed ordinary hidden file\n")
        found = {(item["path"], item["kind"]) for item in self.changes(before)}
        self.assertEqual(found, {(".specify/rule.md", "modified"), (".DS_Store.backup", "modified")})

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_tracked_metadata_worktree_is_ignored_but_index_changes_are_protected(self):
        self.init_git()
        for relative in (".DS_Store", "node_modules/package/.DS_Store"):
            self.write(relative, "indexed finder data\n")
        self.git("add", "-f", ".DS_Store", "node_modules/package/.DS_Store")
        before = self.snapshot()
        self.assertNotIn(".DS_Store", before["entries"])
        self.assertNotIn("node_modules/package/.DS_Store", before["entries"])
        self.write(".DS_Store", "updated finder data\n")
        (self.root / "node_modules/package/.DS_Store").unlink()
        self.assertEqual(self.changes(before), [])
        self.git("add", "-f", ".DS_Store")
        self.assertIn({"path": ".git", "kind": "git_changed"}, self.changes(before))

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_finder_metadata_inside_git_does_not_hide_real_git_metadata_changes(self):
        self.init_git()
        self.write(".git/.DS_Store")
        self.write(".git/hooks/.DS_Store")
        before = self.snapshot()
        self.write(".git/.DS_Store", "updated finder data\n")
        (self.root / ".git/hooks/.DS_Store").unlink()
        self.write(".git/refs/.DS_Store")
        self.assertEqual(self.changes(before), [])
        self.git("config", "core.filemode", "false")
        self.assertIn({"path": ".git", "kind": "git_changed"}, self.changes(before))

    def test_same_named_directory_link_and_file_type_changes_remain_protected(self):
        metadata = self.write(".DS_Store")
        before = self.snapshot()
        metadata.unlink()
        metadata.symlink_to("missing-target")
        self.assertEqual(self.changes(before), [{"path": ".DS_Store", "kind": "added"}])
        linked = self.snapshot()
        metadata.unlink()
        metadata.write_text("finder data\n")
        self.assertEqual(self.changes(linked), [{"path": ".DS_Store", "kind": "deleted"}])
        metadata.unlink()
        metadata.mkdir()
        self.write(".DS_Store/source.py")
        directory = self.snapshot()
        self.write(".DS_Store/source.py", "changed source\n")
        self.assertEqual(self.changes(directory), [{"path": ".DS_Store/source.py", "kind": "modified"}])
        metadata.chmod(0o700)
        self.assertIn({"path": ".DS_Store", "kind": "mode_changed"}, self.changes(directory))

    def test_metadata_creation_and_deletion_during_scan_are_tolerated(self):
        self.write("source.py")
        original = os.scandir
        for operation in ("create", "delete"):
            with self.subTest(operation=operation):
                before = self.snapshot()
                changed = False

                def mutate(descriptor):
                    nonlocal changed
                    iterator = original(descriptor)
                    if not changed:
                        changed = True
                        if operation == "create":
                            self.write(".DS_Store")
                        else:
                            (self.root / ".DS_Store").unlink()
                    return iterator

                with patch.object(audit.os, "scandir", side_effect=mutate):
                    after = self.snapshot()
                self.assertEqual(audit.compare(before, after), [])

    def test_metadata_churn_does_not_hide_source_addition_or_symlink_during_scan(self):
        metadata = self.write(".DS_Store")
        self.write("source.py")
        original = os.scandir
        for operation in ("add_source", "replace_metadata_with_link"):
            with self.subTest(operation=operation):
                changed = False

                def mutate(descriptor):
                    nonlocal changed
                    iterator = original(descriptor)
                    if not changed:
                        changed = True
                        metadata.unlink()
                        if operation == "add_source":
                            metadata.write_text("new finder data\n")
                            self.write("new-source.py")
                        else:
                            metadata.symlink_to("missing-target")
                    return iterator

                with patch.object(audit.os, "scandir", side_effect=mutate), self.assertRaisesRegex(ValueError, "发生变化"):
                    self.snapshot()

    def test_metadata_churn_after_earlier_directory_scan_is_tolerated(self):
        metadata = self.write("a/.DS_Store")
        self.write("a/source.py")
        self.write("z-source.py")
        before = self.snapshot()
        original = audit._capture

        def mutate(parent_fd, name, info, relative):
            if relative == "z-source.py":
                metadata.unlink()
                self.write(".DS_Store")
            return original(parent_fd, name, info, relative)

        with patch.object(audit, "_capture", side_effect=mutate):
            after = self.snapshot()
        self.assertEqual(audit.compare(before, after), [])

    def test_metadata_disappearing_before_type_check_fails_closed(self):
        metadata = self.root / ".DS_Store"
        original = os.listdir
        for kind in ("file", "directory", "symlink"):
            with self.subTest(kind=kind):
                if kind == "file":
                    metadata.write_text("finder data\n")
                elif kind == "directory":
                    metadata.mkdir()
                else:
                    metadata.symlink_to("missing-target")
                changed = False

                def remove_before_type_check(descriptor):
                    nonlocal changed
                    names = original(descriptor)
                    if not changed and ".DS_Store" in names:
                        changed = True
                        if kind == "directory":
                            metadata.rmdir()
                        else:
                            metadata.unlink()
                    return names

                with patch.object(audit.os, "listdir", side_effect=remove_before_type_check):
                    with self.assertRaisesRegex(ValueError, "无法完整读取工作区审计路径"):
                        self.snapshot()
                self.assertTrue(changed)

    def test_only_regular_idea_workspace_files_are_ignored(self):
        metadata_paths = (".idea/workspace.xml", "nested/.idea/workspace.xml")
        protected_paths = (".idea/misc.xml", ".idea/workspace.xml.backup", "workspace.xml",
                           "other/workspace.xml", ".idea/nested/workspace.xml")
        for relative in (*metadata_paths, *protected_paths):
            self.write(relative)
        before = self.snapshot()
        for relative in metadata_paths:
            self.assertTrue(audit.is_ignored_metadata(self.root / relative))
            self.assertNotIn(relative, before["entries"])
        self.write(metadata_paths[0], "changed IDE layout\n")
        (self.root / metadata_paths[1]).unlink()
        self.assertEqual(self.changes(before), [])
        self.write(metadata_paths[1], "recreated IDE layout\n")
        self.assertEqual(self.changes(before), [])
        for relative in protected_paths:
            self.assertFalse(audit.is_ignored_metadata(self.root / relative))
            self.write(relative, "protected project data changed\n")
        self.assertEqual({(item["path"], item["kind"]) for item in self.changes(before)},
                         {(relative, "modified") for relative in protected_paths})

    def test_idea_workspace_directories_links_and_parent_mode_are_protected(self):
        metadata = self.write(".idea/workspace.xml")
        before = self.snapshot()
        metadata.unlink()
        metadata.symlink_to("missing-target")
        self.assertFalse(audit.is_ignored_metadata(metadata))
        self.assertEqual(self.changes(before), [{"path": ".idea/workspace.xml", "kind": "added"}])
        linked = self.snapshot()
        metadata.unlink()
        metadata.write_text("IDE layout\n")
        self.assertEqual(self.changes(linked), [{"path": ".idea/workspace.xml", "kind": "deleted"}])
        metadata.unlink()
        metadata.mkdir()
        self.assertFalse(audit.is_ignored_metadata(metadata))
        self.write(".idea/workspace.xml/source.py")
        directory = self.snapshot()
        self.write(".idea/workspace.xml/source.py", "changed source\n")
        self.assertEqual(self.changes(directory),
                         [{"path": ".idea/workspace.xml/source.py", "kind": "modified"}])
        (self.root / ".idea").chmod(0o700)
        self.assertIn({"path": ".idea", "kind": "mode_changed"}, self.changes(directory))

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_tracked_idea_workspace_worktree_is_ignored_but_index_stays_protected(self):
        self.init_git()
        self.write(".idea/workspace.xml", "indexed IDE layout\n")
        self.git("add", "-f", ".idea/workspace.xml")
        before = self.snapshot()
        self.assertNotIn(".idea/workspace.xml", before["entries"])
        self.write(".idea/workspace.xml", "updated IDE layout\n")
        self.assertEqual(self.changes(before), [])
        (self.root / ".idea/workspace.xml").unlink()
        self.assertEqual(self.changes(before), [])
        self.write(".idea/workspace.xml", "staged IDE layout\n")
        self.git("add", "-f", ".idea/workspace.xml")
        self.assertIn({"path": ".git", "kind": "git_changed"}, self.changes(before))

    @unittest.skipUnless(GIT, "Git executable required for temporary local repositories")
    def test_real_fetch_and_remote_ref_pruning_do_not_change_audit_semantics(self):
        with tempfile.TemporaryDirectory(prefix="speckit-audit-remote-") as temporary:
            remote = Path(temporary).resolve()
            self.init_git(remote)
            self.git("symbolic-ref", "HEAD", "refs/heads/main", directory=remote)
            first = self.commit_fixture("first remote commit\n", directory=remote)
            self.git("branch", "obsolete", first, directory=remote)
            self.init_git()
            self.git("remote", "add", "origin", str(remote))
            self.git("-c", "gc.auto=0", "fetch", "--no-tags", "origin")
            self.git("checkout", "-q", "-b", "local", "origin/main")
            before = self.snapshot()
            second = self.commit_fixture("second remote commit\n", directory=remote)
            self.git("branch", "-D", "obsolete", directory=remote)
            self.git("branch", "new-remote", second, directory=remote)
            self.git("tag", "jenkins_tag_121", second, directory=remote)
            self.git("-c", "gc.auto=0", "fetch", "--prune", "origin")
            self.assertNotEqual(first, second)
            self.assertEqual(self.git("rev-parse", "HEAD").strip(), first)
            self.assertEqual(self.git("rev-parse", "refs/remotes/origin/main").strip(), second)
            self.assertEqual(self.git("rev-parse", "refs/remotes/origin/new-remote").strip(), second)
            self.assertEqual(self.git("for-each-ref", "refs/remotes/origin/obsolete").strip(), "")
            self.assertEqual(self.git("rev-parse", "refs/tags/jenkins_tag_121").strip(), second)
            self.assertIn(second, (self.root / ".git/FETCH_HEAD").read_text())
            self.assertEqual(self.changes(before), [])
            self.git("pack-refs", "--all", "--prune")
            self.assertTrue((self.root / ".git/packed-refs").is_file())
            self.assertEqual(self.changes(before), [])
            self.git("update-ref", "refs/tags/jenkins_tag_121", first, directory=remote)
            self.git("-c", "gc.auto=0", "fetch", "--force", "--tags", "origin")
            self.assertEqual(self.git("rev-parse", "refs/tags/jenkins_tag_121").strip(), first)
            self.assertEqual(self.changes(before), [])
            self.git("tag", "-d", "jenkins_tag_121", directory=remote)
            self.git("-c", "gc.auto=0", "fetch", "--prune", "--prune-tags", "origin")
            self.assertEqual(self.git("for-each-ref", "refs/tags/jenkins_tag_121").strip(), "")
            self.assertEqual(self.changes(before), [])

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_ref_packing_is_ignored_but_other_local_namespaces_stay_protected(self):
        self.init_git()
        first = self.commit_fixture("first local commit\n")
        second = self.commit_fixture("second local commit\n")
        references = ("refs/heads/kept", "refs/notes/kept", "refs/custom/kept")
        for reference in references:
            self.git("update-ref", reference, first)
        # Current-session execution reloads the original Git snapshot from JSON.
        before = json.loads(json.dumps(self.snapshot()))
        self.git("pack-refs", "--all", "--prune")
        self.assertTrue((self.root / ".git/packed-refs").is_file())
        self.assertEqual(self.changes(before), [])
        for reference in references:
            with self.subTest(reference=reference):
                unchanged = self.snapshot()
                self.git("update-ref", reference, second)
                self.assertIn({"path": ".git", "kind": "git_changed"}, self.changes(unchanged))
                changed = self.snapshot()
                self.git("update-ref", "-d", reference)
                self.assertIn({"path": ".git", "kind": "git_changed"}, self.changes(changed))
                deleted = self.snapshot()
                self.git("update-ref", reference, first)
                self.assertIn({"path": ".git", "kind": "git_changed"}, self.changes(deleted))

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_nonremote_symbolic_ref_target_change_is_protected_even_at_same_commit(self):
        self.init_git()
        commit = self.commit_fixture("local commit\n")
        self.git("update-ref", "refs/heads/target-a", commit)
        self.git("update-ref", "refs/heads/target-b", commit)
        self.git("symbolic-ref", "refs/custom/alias", "refs/heads/target-a")
        before = self.snapshot()
        self.git("symbolic-ref", "refs/custom/alias", "refs/heads/target-b")
        self.assertEqual(self.git("rev-parse", "refs/custom/alias").strip(), commit)
        self.assertIn({"path": ".git", "kind": "git_changed"}, self.changes(before))

    @unittest.skipUnless(GIT, "Git executable required for temporary local worktrees")
    def test_external_worktree_common_remote_updates_and_repacking_are_ignored(self):
        with tempfile.TemporaryDirectory(prefix="speckit-audit-common-") as common_temp:
            with tempfile.TemporaryDirectory(prefix="speckit-audit-remote-") as remote_temp:
                common, remote = Path(common_temp).resolve(), Path(remote_temp).resolve()
                self.init_git(remote)
                self.git("symbolic-ref", "HEAD", "refs/heads/main", directory=remote)
                first = self.commit_fixture("first remote commit\n", directory=remote)
                self.init_git(common)
                self.git("remote", "add", "origin", str(remote), directory=common)
                self.git("-c", "gc.auto=0", "fetch", "--no-tags", "origin", directory=common)
                self.git("checkout", "-q", "-b", "local", "origin/main", directory=common)
                self.git("branch", "shared", first, directory=common)
                self.git("worktree", "add", "--detach", str(self.root), "HEAD", directory=common)
                before = self.snapshot()
                second = self.commit_fixture("second remote commit\n", directory=remote)
                self.git("tag", "jenkins_tag_829", second, directory=remote)
                self.git("-c", "gc.auto=0", "fetch", "origin")
                self.assertEqual(self.git("rev-parse", "refs/remotes/origin/main").strip(), second)
                self.assertEqual(self.git("rev-parse", "refs/tags/jenkins_tag_829").strip(), second)
                self.assertEqual(self.git("rev-parse", "HEAD").strip(), first)
                self.assertEqual(self.changes(before), [])
                self.git("pack-refs", "--all", "--prune", directory=common)
                self.assertTrue((common / ".git/packed-refs").is_file())
                self.assertEqual(self.changes(before), [])
                self.git("update-ref", "refs/heads/shared", second, directory=common)
                self.assertIn({"path": ".git", "kind": "git_changed"}, self.changes(before))

    def test_idea_workspace_churn_during_directory_scan_is_tolerated(self):
        workspace = self.write(".idea/workspace.xml")
        self.write(".idea/misc.xml")
        directory_info = workspace.parent.stat()
        original = os.scandir
        for operation in ("delete", "create"):
            with self.subTest(operation=operation):
                before = self.snapshot()
                changed = False

                def mutate(descriptor):
                    nonlocal changed
                    iterator = original(descriptor)
                    info = os.fstat(descriptor)
                    if not changed and (info.st_dev, info.st_ino) == (directory_info.st_dev, directory_info.st_ino):
                        changed = True
                        if operation == "delete":
                            workspace.unlink()
                        else:
                            workspace.write_text("recreated IDE layout\n")
                    return iterator

                with patch.object(audit.os, "scandir", side_effect=mutate):
                    after = self.snapshot()
                self.assertTrue(changed)
                self.assertEqual(audit.compare(before, after), [])

    def test_git_runtime_names_outside_git_do_not_exclude_source(self):
        protected_paths = ("FETCH_HEAD", "packed-refs", "refs/remotes/source.py", "refs/tags/source.py")
        for relative in protected_paths:
            self.write(relative)
        before = self.snapshot()
        for relative in protected_paths:
            self.write(relative, "changed source\n")
        self.assertEqual({(item["path"], item["kind"]) for item in self.changes(before)},
                         {(relative, "modified") for relative in protected_paths})

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_dangling_nonremote_symbolic_ref_add_change_and_delete_are_protected(self):
        self.init_git()
        before = self.snapshot()
        self.git("symbolic-ref", "refs/heads/alias", "refs/heads/missing-one")
        self.assertEqual(self.git("for-each-ref").strip(), "")
        self.assertIn({"path": ".git", "kind": "git_changed"}, self.changes(before))
        added = self.snapshot()
        self.git("symbolic-ref", "refs/heads/alias", "refs/heads/missing-two")
        self.assertEqual(self.git("for-each-ref").strip(), "")
        self.assertIn({"path": ".git", "kind": "git_changed"}, self.changes(added))
        changed = self.snapshot()
        self.git("symbolic-ref", "--delete", "refs/heads/alias")
        self.assertIn({"path": ".git", "kind": "git_changed"}, self.changes(changed))

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_invalid_ref_parent_contents_and_children_remain_protected(self):
        self.init_git()
        parents = (".git/refs/heads/.hidden", ".git/refs/heads/dir.lock",
                   ".git/refs/remotes/origin/.hidden", ".git/refs/remotes/origin/dir.lock",
                   ".git/refs/tags/.hidden", ".git/refs/tags/dir.lock")
        for parent in parents:
            with self.subTest(parent=parent):
                relative = f"{parent}/probe"
                self.write(relative, "unrecognized ref data\n")
                before = self.snapshot()
                self.write(relative, "changed unrecognized ref data\n")
                self.assertIn({"path": relative, "kind": "modified"}, self.changes(before))
                unchanged = self.snapshot()
                added_relative = f"{parent}/new-probe"
                self.write(added_relative, "new unrecognized ref data\n")
                self.assertIn({"path": added_relative, "kind": "added"}, self.changes(unchanged))
                added = self.snapshot()
                (self.root / added_relative).unlink()
                self.assertIn({"path": added_relative, "kind": "deleted"}, self.changes(added))

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_remote_lock_files_under_invalid_ref_parents_remain_protected(self):
        self.init_git()
        for parent in (".hidden", "dir.lock"):
            with self.subTest(parent=parent):
                relative = f".git/refs/remotes/origin/{parent}/probe.lock"
                path = self.write(relative, "unrecognized lock data\n")
                self.assertFalse(audit.is_ignored_metadata(path))
                before = self.snapshot()
                self.assertIn(relative, before["entries"])
                path.write_text("changed unrecognized lock data\n")
                self.assertIn({"path": relative, "kind": "modified"}, self.changes(before))
                changed = self.snapshot()
                path.unlink()
                self.assertIn({"path": relative, "kind": "deleted"}, self.changes(changed))

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_only_fetch_pack_and_valid_remote_or_tag_ref_locks_are_ignored(self):
        self.init_git()
        allowed = (".git/FETCH_HEAD.lock", ".git/packed-refs.lock",
                   ".git/refs/remotes/origin/main.lock", ".git/refs/tags/jenkins_tag_829.lock")
        for relative in allowed:
            self.write(relative, "runtime lock\n")
            self.assertTrue(audit.is_ignored_metadata(self.root / relative))
        before = self.snapshot()
        for relative in allowed:
            self.assertNotIn(relative, before["entries"])
            self.write(relative, "changed runtime lock\n")
        self.assertEqual(self.changes(before), [])
        for relative in allowed:
            (self.root / relative).unlink()
        self.assertEqual(self.changes(before), [])
        for relative in allowed:
            self.write(relative, "recreated runtime lock\n")
        self.assertEqual(self.changes(before), [])
        protected = (".git/index.lock", ".git/config.lock", ".git/refs/heads/local.lock")
        for relative in protected:
            with self.subTest(relative=relative):
                absent = self.snapshot()
                path = self.write(relative, "protected lock\n")
                self.assertFalse(audit.is_ignored_metadata(path))
                self.assertIn({"path": relative, "kind": "added"}, self.changes(absent))
                added = self.snapshot()
                path.write_text("changed protected lock\n")
                self.assertIn({"path": relative, "kind": "modified"}, self.changes(added))
                changed = self.snapshot()
                path.unlink()
                self.assertIn({"path": relative, "kind": "deleted"}, self.changes(changed))

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_nested_annotated_and_lightweight_tag_changes_are_ignored(self):
        nested = self.root / "nested/repository"
        self.init_git(nested)
        first = self.commit_fixture("first commit\n", directory=nested)
        second = self.commit_fixture("second commit\n", directory=nested)
        before = self.snapshot()
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "-c", "tag.gpgSign=false", "tag", "-a", "release/annotated", "-m", "fixture", first,
                 directory=nested)
        self.git("tag", "release/lightweight", first, directory=nested)
        self.assertEqual(self.changes(before), [])
        self.git("pack-refs", "--all", "--prune", directory=nested)
        packed = self.snapshot()
        self.assertEqual(audit.compare(before, packed), [])
        self.git("update-ref", "refs/tags/release/annotated", second, directory=nested)
        self.git("update-ref", "refs/tags/release/lightweight", second, directory=nested)
        self.assertEqual(self.changes(packed), [])
        self.git("tag", "-d", "release/annotated", "release/lightweight", directory=nested)
        self.assertEqual(self.changes(packed), [])
        self.git("update-ref", "refs/heads/main", first, directory=nested)
        self.assertIn({"path": "nested/repository/.git", "kind": "git_changed"}, self.changes(packed))

    @unittest.skipUnless(GIT, "Git executable required for a temporary repository")
    def test_tag_filesystem_links_and_permissions_remain_protected(self):
        self.init_git()
        commit = self.commit_fixture("commit\n")
        self.git("tag", "kept", commit)
        tag = self.root / ".git/refs/tags/kept"
        before = self.snapshot()
        tag.chmod(0o600)
        self.assertIn({"path": ".git/refs/tags/kept", "kind": "mode_changed"}, self.changes(before))
        tag.chmod(0o644)
        before = self.snapshot()
        tag.unlink()
        tag.symlink_to("../../HEAD")
        self.assertIn({"path": ".git/refs/tags/kept", "kind": "type_changed"}, self.changes(before))


if __name__ == "__main__":
    unittest.main()
