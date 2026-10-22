import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('qa_record_run', Path(__file__).with_name('record_run.py'))
recorder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recorder)


class RecordsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.input = self.root / 'input.md'
        self.input.write_text('Confirmed requirement version one')
        self.skills = self.root / 'skills'
        for name in recorder.SKILLS:
            p = self.skills / name / 'SKILL.md'
            p.parent.mkdir(parents=True)
            p.write_text('Fixture instructions ' + name)

    def begin(self):
        return recorder.begin('qa-spec-review', [self.input], self.root / 'runs', self.skills)

    def test_snapshot_and_input_change_remain_observable(self):
        path = self.begin()
        pinned = (path.parent / 'skill-snapshot/qa-spec-review/SKILL.md').read_text()
        (self.skills / 'qa-spec-review/SKILL.md').write_text('New instructions')
        self.assertNotEqual(pinned, 'New instructions')
        self.input.write_text('Changed input after start')
        artifact = self.root / 'review.md'
        artifact.write_text('Review follows changed input')
        result = recorder.finish(path, 'completed', [artifact], ['Reviewed material'])
        self.assertFalse(result['input_state_at_finish'][0]['unchanged'])
        self.assertIsNone(result['efficiency'])
        self.assertEqual(result['steps'][0]['basis'], 'agent_declared')
        self.assertFalse(recorder.summary(path)['trace_attached'])

    def test_no_completed_run_without_artifact_or_rewrite(self):
        path = self.begin()
        with self.assertRaises(ValueError):
            recorder.finish(path, 'completed', [])
        with self.assertRaises(ValueError):
            recorder.finish(path, 'completed', [self.root / 'missing'])
        recorder.finish(path, 'failed', [])
        with self.assertRaises(ValueError):
            recorder.finish(path, 'partial', [])

    def test_no_missing_input_or_skill(self):
        with self.assertRaises(ValueError):
            recorder.begin('qa-spec-review', [self.root / 'missing'], self.root / 'runs', self.skills)
        (self.skills / 'qa-plan/SKILL.md').unlink()
        with self.assertRaises(ValueError):
            self.begin()

    def test_measurement_needs_sources_and_can_show_regression(self):
        path = self.begin()
        artifact = self.root / 'review.md'
        artifact.write_text('Actual result')
        data = {'baseline_human_minutes': 20, 'assisted_human_minutes': 30,
                'baseline_source': str(self.root / 'baseline.md'),
                'assisted_source': str(self.root / 'assisted.md')}
        measurement = self.root / 'measurement.json'
        measurement.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            recorder.finish(path, 'completed', [artifact], measurement=measurement)
        Path(data['baseline_source']).write_text('Timing fixture only')
        Path(data['assisted_source']).write_text('Timing fixture only')
        result = recorder.finish(path, 'completed', [artifact], measurement=measurement)
        self.assertEqual(result['efficiency']['human_time_reduction_percent'], -50)


if __name__ == '__main__':
    unittest.main()
