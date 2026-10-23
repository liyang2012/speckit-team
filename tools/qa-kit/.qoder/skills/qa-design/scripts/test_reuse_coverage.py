"""Synthetic local reuse evidence; no actual product approval or result."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

import coverage


class ReuseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'qa').mkdir()
        (self.root / 'backend/verification').mkdir(parents=True)
        (self.root / 'spec.md').write_text('FR-001: 页面展示\nFR-002: 算法内部边界\n')
        self.plan = '''# Synthetic plan
## B1: 页面
## 研发验证复用
| 需求 | 复用范围 | 版本 | 研发记录 | 核对 |
|---|---|---|---|---|
| FR-002 | 纯算法全部边界，backend | fixture-v1 | backend/verification/handoff.json | 已核对（测试夹具，2026-10-23） |
'''
        (self.root / 'qa/plan.md').write_text(self.plan)
        (self.root / 'qa/test-cases.md').write_text('''## TC-001 展示
- 需求：FR-001
- 批次：B1
- 依赖：无
- 数据：无
''')
        self.record = {'schema_version': '1.0', 'role': 'backend', 'version': 'fixture-v1', 'scope': ['FR-002'],
                       'self_test': {'unit_mock': 'passed', 'interface_mock': 'passed', 'evidence': ['backend/verification/unit.md']},
                       'known_issues': [], 'not_verified': []}
        (self.root / 'backend/verification/unit.md').write_text('SYNTHETIC ONLY: local test fixture\n')
        self.save()

    def save(self):
        (self.root / 'backend/verification/handoff.json').write_text(json.dumps(self.record))

    def report(self):
        return coverage.build_report(self.root, 'qa/test-cases.md')

    def test_reuse_closes_design_gap_without_creating_qa_case_or_pass(self):
        report, gap = self.report()
        self.assertFalse(gap, report)
        self.assertIn('用例 1 条', report)
        self.assertIn('研发证据复用（不计入QA实测）', report)
        self.assertIn('sha256:', report)
        self.assertFalse((self.root / 'qa/verification/test-results.json').exists())

    def test_current_strict_handoff_schema_is_accepted(self):
        self.record.update(schema_version='1.1', task_ids=['T001'])
        self.save()
        self.assertFalse(self.report()[1])

    def test_version_scope_failure_or_unverified_remains_gap(self):
        original = copy.deepcopy(self.record)
        for field, value in (('version', 'fixture-v2'), ('scope', ['FR-001']), ('known_issues', ['unresolved']), ('not_verified', ['boundary'])):
            self.record = {**copy.deepcopy(original), field: value}
            self.save()
            with self.subTest(field=field):
                self.assertTrue(self.report()[1])
        self.record = copy.deepcopy(original)
        self.record['self_test']['unit_mock'] = 'failed'
        self.save()
        self.assertTrue(self.report()[1])

    def test_missing_or_remote_raw_evidence_does_not_count(self):
        for reference in ('backend/verification/missing.md', 'https://example.invalid/report', '../outside.md'):
            self.record['self_test']['evidence'] = [reference]
            self.save()
            with self.subTest(reference=reference):
                self.assertTrue(self.report()[1])

    def test_unknown_duplicate_or_unsigned_reuse_rejected(self):
        for plan in (self.plan.replace('FR-002 |', 'FR-999 |'), self.plan.replace('已核对（测试夹具，2026-10-23）', '待核对'), self.plan + self.plan.splitlines()[-1] + '\n'):
            (self.root / 'qa/plan.md').write_text(plan)
            self.assertTrue(self.report()[1])

    def test_symlink_evidence_cannot_escape(self):
        path = self.root / 'backend/verification/unit.md'
        path.unlink()
        path.symlink_to(self.root / 'spec.md')
        self.assertTrue(self.report()[1])

    def test_changed_source_is_visible_in_new_report_fingerprint(self):
        first = self.report()[0]
        (self.root / 'backend/verification/unit.md').write_text('SYNTHETIC changed evidence\n')
        self.assertNotEqual(first, self.report()[0])


if __name__ == '__main__':
    unittest.main()
