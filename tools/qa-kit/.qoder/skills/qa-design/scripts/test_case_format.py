"""Authoring formats preserve routing and confirmation without repeating fields."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('case_format', Path(__file__).with_name('case_format.py'))
fmt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fmt)

BODY = '''## TC-001 查看名称
- 前置条件：已知商品和正确名称。
- 步骤：
  1. 查询商品。
- 预期（必查断言）：
  - A1（步骤1）：名称正确。
'''
INDEX = '''## 关联索引
| 用例 | 需求/验收 | 批次/任务 | 依赖/数据 | 执行/复核 |
|---|---|---|---|---|
| TC-001 | FR-001；AC-001 | B1 / QAT010 | D-01；S-01 | 页面；人机；复核 A1 |
'''


class FormatTests(unittest.TestCase):
    def test_index_and_legacy_keep_same_routing(self):
        plain = fmt.read_cases('- C1：待确认\n\n' + BODY + '\n' + INDEX)[0]
        legacy = fmt.read_cases(BODY + '''- 需求：FR-001
- 验收：AC-001
- 批次：B1
- 测试任务：QAT010
- 依赖：D-01
- 数据：S-01
- 执行方式：人机
- 人工复核：需要：复核 A1
- 人工复核断言：A1
- C1：待确认
''')[0]
        for key in ('需求', '验收', '批次', '测试任务', '依赖', '数据', '执行方式', '人工复核', '人工复核断言', 'C1'):
            self.assertEqual(plain['fields'][key], legacy['fields'][key], key)
        self.assertNotIn('关联索引', plain['source_excerpt'])

    def test_missing_extra_and_duplicate_index_entries_rejected(self):
        row = INDEX.splitlines()[-1] + '\n'
        for bad in (INDEX.replace(row, ''), INDEX + row, INDEX + row.replace('TC-001', 'TC-002')):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                fmt.read_cases(BODY + '\n' + bad)

    def test_conflicting_inline_metadata_cannot_override_index(self):
        with self.assertRaisesRegex(ValueError, '冲突'):
            fmt.read_cases(BODY + '- 批次：B2\n\n' + INDEX)

    def test_common_confirmation_does_not_overwrite_case_record(self):
        case = fmt.read_cases('- C1：待确认\n\n' + BODY + '- C1：已确认（实际人员记录）\n\n' + INDEX)[0]
        self.assertTrue(case['fields']['C1'].startswith('已确认'))
        self.assertEqual(fmt.read_cases(BODY + '\n' + INDEX)[0]['fields']['C1'], '待确认')

    def test_incomplete_execution_and_review_metadata_rejected(self):
        for bad in (INDEX.replace('页面；人机', '；人机'), INDEX.replace('复核 A1', '复核'), INDEX.replace('页面；人机', '页面')):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                fmt.read_cases(BODY + '\n' + bad)

    def test_team_task_ids_supported_in_index(self):
        team_index = INDEX.replace('QAT010', 'T002, qa:T003')
        case = fmt.read_cases('- C1：待确认\n\n' + BODY + '\n' + team_index)[0]
        self.assertEqual(case['fields']['测试任务'], 'T002, qa:T003')

    def test_compact_index_allows_only_data_or_only_special_dependency(self):
        for cell, dependency, sample in [('S-01', '无', 'S-01'),
                                          ('D-01', 'D-01', '无'),
                                          ('无', '无', '无')]:
            with self.subTest(cell=cell):
                case = fmt.read_cases(BODY + INDEX.replace('D-01；S-01', cell))[0]
                self.assertEqual(case['fields']['依赖'], dependency)
                self.assertEqual(case['fields']['数据'], sample)

    def test_empty_or_malformed_compact_references_are_not_implicit_none(self):
        for cell in ('', 'S_01', 'D_01'):
            with self.subTest(cell=cell):
                case = fmt.read_cases(BODY + INDEX.replace('D-01；S-01', cell))[0]
                self.assertEqual(case['fields']['依赖'], '')
                self.assertEqual(case['fields']['数据'], '')



if __name__ == '__main__':
    unittest.main()
