import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from locate_code import discover


class FileDiscoveryTests(unittest.TestCase):
    def fixture(self, base):
        root = base / '.tools/source-worktrees/example'
        root.mkdir(parents=True)
        (root / 'Controller.java').write_text('findQualification();')
        (root / 'node_modules').mkdir()
        (root / 'node_modules/noise.js').write_text('findQualification();')
        (base / 'external.java').write_text('findQualification();')
        (root / 'outside.java').symlink_to(base / 'external.java')
        (root / 'outside-dir').symlink_to(base, target_is_directory=True)
        return root

    def test_no_rg_fallback_finds_source_and_does_not_follow_links(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'PATH': '/nonexistent'}):
            root = self.fixture(Path(tmp))
            result = discover(root, ['findQualification'])
            self.assertEqual([row['file'] for row in result['text_matches']], ['Controller.java'])

    @unittest.skipUnless(shutil.which('rg') and shutil.which('git'), 'requires rg and git')
    def test_explicit_ignored_worktree_root_is_searchable_with_rg(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            subprocess.run(['git', 'init', '-q', tmp], check=True)
            (base / '.gitignore').write_text('.tools/\n')
            root = self.fixture(base)
            result = discover(root, ['findQualification'])
            self.assertEqual([row['file'] for row in result['text_matches']], ['Controller.java'])

    def test_zero_hits_with_file_limit_reports_incomplete_search(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'PATH': '/nonexistent'}):
            root = Path(tmp)
            (root / 'a.py').write_text('unrelated')
            (root / 'z.py').write_text('findQualification')
            partial = discover(root, ['findQualification'], max_files=1)
            self.assertTrue(partial['scope']['truncated'])
            self.assertFalse(partial['text_matches'])
            full = discover(root, ['findQualification'], max_files=2)
            self.assertFalse(full['scope']['truncated'])
            self.assertEqual(len(full['text_matches']), 1)
