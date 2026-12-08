import importlib.util
import os
from pathlib import Path
import tempfile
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


class RuntimeDependencyTests(unittest.TestCase):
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

    def test_missing_imports_preserve_cause_without_switching_project_python(self):
        with patch.object(runner.contract_tools, '_dependencies', side_effect=missing), \
             patch.object(runner.subprocess, 'run') as probe, \
             patch.object(runner.os, 'execv') as execute:
            with self.assertRaisesRegex(ValueError, 'missing runtime') as error:
                runner.check_runtime()
            self.assertIsInstance(error.exception.__cause__, ImportError)
            probe.assert_not_called()
            execute.assert_not_called()
            self.assertNotIn('SPECKIT_TEAM_REEXEC', os.environ)

    def test_existing_dependencies_do_not_switch_interpreter(self):
        with patch.object(runner.contract_tools, '_dependencies', return_value=()) as dependencies, \
             patch.object(runner.subprocess, 'run') as probe, \
             patch.object(runner.os, 'execv') as execute:
            runner.check_runtime()
            dependencies.assert_called_once_with()
            probe.assert_not_called()
            execute.assert_not_called()

    def test_other_validation_failure_is_not_treated_as_missing_import(self):
        with patch.object(runner.contract_tools, '_dependencies', side_effect=ValueError('invalid')), \
             patch.object(runner.subprocess, 'run') as probe, \
             patch.object(runner.os, 'execv') as execute:
            with self.assertRaisesRegex(ValueError, 'invalid'):
                runner.check_runtime()
            probe.assert_not_called()
            execute.assert_not_called()
