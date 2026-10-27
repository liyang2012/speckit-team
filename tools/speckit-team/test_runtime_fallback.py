import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('runtime_runner', Path(__file__).with_name('run.py'))
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def missing():
    try:
        raise ImportError('fixture missing module')
    except ImportError as cause:
        raise ValueError('missing runtime') from cause


class RuntimeFallbackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.python = self.root / '.venv-team/bin/python'
        self.python.parent.mkdir(parents=True)
        self.python.touch()
        self.env = patch.dict(os.environ, {}, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_missing_imports_probe_then_reexec_known_project_python(self):
        with patch.object(runner.contract_tools, '_dependencies', side_effect=missing), \
             patch.object(runner.subprocess, 'run', return_value=SimpleNamespace(returncode=0)) as probe, \
             patch.object(runner.os, 'execv') as execute:
            runner.check_runtime(self.root)
            self.assertEqual(probe.call_args.args[0][0], str(self.python))
            self.assertEqual(execute.call_args.args[0], str(self.python))
            self.assertEqual(os.environ['SPECKIT_TEAM_REEXEC'], '1')

    def test_no_site_and_reexec_guard_preserve_original_failure(self):
        for flags, env in [(SimpleNamespace(no_site=1), {}), (SimpleNamespace(no_site=0), {'SPECKIT_TEAM_REEXEC': '1'})]:
            with self.subTest(flags=flags), patch.object(runner.sys, 'flags', flags), \
                 patch.dict(os.environ, env), patch.object(runner.contract_tools, '_dependencies', side_effect=missing), \
                 patch.object(runner.subprocess, 'run') as probe:
                with self.assertRaisesRegex(ValueError, 'missing runtime'):
                    runner.check_runtime(self.root)
                probe.assert_not_called()

    def test_failed_probe_does_not_dispatch_or_hide_missing_dependencies(self):
        with patch.object(runner.contract_tools, '_dependencies', side_effect=missing), \
             patch.object(runner.subprocess, 'run', return_value=SimpleNamespace(returncode=1)), \
             patch.object(runner.os, 'execv') as execute:
            with self.assertRaisesRegex(ValueError, 'missing runtime'):
                runner.check_runtime(self.root)
            execute.assert_not_called()

    def test_existing_dependencies_do_not_switch_interpreter(self):
        with patch.object(runner.contract_tools, '_dependencies', return_value=()), patch.object(runner.subprocess, 'run') as probe:
            runner.check_runtime(self.root)
            probe.assert_not_called()

    def test_other_validation_failure_is_not_treated_as_missing_import(self):
        with patch.object(runner.contract_tools, '_dependencies', side_effect=ValueError('invalid')), patch.object(runner.subprocess, 'run') as probe:
            with self.assertRaisesRegex(ValueError, 'invalid'):
                runner.check_runtime(self.root)
            probe.assert_not_called()
