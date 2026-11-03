"""Synthetic fixtures only; no product feature or execution result is implied."""

import tempfile
import unittest
from pathlib import Path

import coverage

SPEC = """# Spec
- **FR-001**: rule one
- **FR-002**: rule two
- **SC-001**: outcome
"""

PLAN = """# Plan
| ID | 类型 |
|---|---|
| B1 | 批次一 |
| B2 | 批次二 |
| D-01 | 上游同步 |
| S-01 | 自建数据 |
"""

CASES = """# Cases
## TC-001 rule one works
- 需求：FR-001
- 批次：B1
- 依赖：D-01
- 数据：S-01
- C1：已确认（tester, 2026-01-01）

## TC-002 rule one boundary
- 需求：FR-001, FR-009
- 批次：B2
- 依赖：无
- 数据：S-02
- C1：待确认

## TC-003 orphan
- 批次：B2
"""


class CoverageTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.feature = Path(temporary.name) / "feature"
        (self.feature / "qa").mkdir(parents=True)
        (self.feature / "spec.md").write_text(SPEC, encoding="utf-8")
        (self.feature / "qa/plan.md").write_text(PLAN, encoding="utf-8")
        (self.feature / "qa/cases.md").write_text(CASES, encoding="utf-8")

    def test_reports_all_gap_kinds(self):
        report, has_gap = coverage.build_report(self.feature)
        self.assertTrue(has_gap)
        self.assertIn("| FR-001 | TC-001, TC-002 |", report)
        self.assertIn("| FR-002 | **未覆盖** |", report)
        self.assertIn("未覆盖的需求：FR-002, SC-001", report)
        self.assertIn("spec 中不存在的需求引用：FR-009", report)
        self.assertIn("没有需求引用的用例：TC-003", report)
        self.assertIn("plan 中未定义的依赖/数据：S-02", report)
        self.assertIn("| B2 | TC-002, TC-003 |", report)
        self.assertIn("尚未 C1 确认的用例：2 条", report)

    def test_check_exit_codes(self):
        self.assertEqual(coverage.main([str(self.feature), "--check"]), 1)
        full = CASES.replace("FR-001, FR-009", "FR-001, FR-002, SC-001").replace("- 数据：S-02", "- 数据：S-01")
        full = full.replace("## TC-003 orphan\n- 批次：B2\n", "")
        (self.feature / "qa/cases.md").write_text(full, encoding="utf-8")
        self.assertEqual(coverage.main([str(self.feature), "--check", "--output", str(self.feature / "r.md")]), 0)

    def test_missing_cases_file(self):
        (self.feature / "qa/cases.md").unlink()
        self.assertEqual(coverage.main([str(self.feature)]), 2)

    def test_team_cases_override_preserves_default_and_covers_real_input(self):
        team = self.feature / "qa/test-cases.md"
        team.write_text(CASES.replace("FR-001, FR-009", "FR-001, FR-002, SC-001")
                        .replace("S-02", "S-01").replace("## TC-003 orphan\n- 批次：B2\n", ""), encoding="utf-8")
        self.assertTrue(coverage.build_report(self.feature)[1])
        self.assertFalse(coverage.build_report(self.feature, "qa/test-cases.md")[1])
        self.assertEqual(coverage.main([str(self.feature), "--cases-file", "qa/test-cases.md", "--check", "--output", str(self.feature / "r.md")]), 0)

    def test_cases_override_cannot_escape_feature(self):
        for path in ("../cases.md", str(self.feature / "qa/cases.md")):
            with self.subTest(path=path), self.assertRaises(ValueError):
                coverage.build_report(self.feature, path)

    def test_empty_or_legacy_cases_are_invalid_not_complete(self):
        for body in ("", "# 旧用例\n### 测试场景\nTC-001", "```md\n## TC-001 example\n```\n"):
            (self.feature / "qa/cases.md").write_text(body)
            with self.subTest(body=body), self.assertRaises(ValueError):
                coverage.build_report(self.feature)

    def test_unrecognized_spec_is_invalid(self):
        for body in ("", "见产品文档", "```md\nFR-001: example\n```\n"):
            (self.feature / "spec.md").write_text(body)
            with self.subTest(body=body), self.assertRaises(ValueError):
                coverage.build_report(self.feature)

    def test_plain_requirement_definitions_work(self):
        (self.feature / "spec.md").write_text(SPEC.replace("**", ""))
        self.assertIn("spec 定义需求 3 条", coverage.build_report(self.feature)[0])

    def test_duplicate_definitions_cases_and_fields_are_rejected(self):
        for relative, body in (("spec.md", SPEC + "FR-001: repeated\n"),
                               ("qa/cases.md", CASES + "## TC-001 repeated\n"),
                               ("qa/cases.md", CASES.replace("- 需求：FR-001\n", "- 需求：FR-001\n- 需求：FR-002\n")),
                               ("qa/plan.md", PLAN + "| D-01 | repeated |\n")):
            original = (self.feature / relative).read_text()
            (self.feature / relative).write_text(body)
            with self.subTest(relative=relative), self.assertRaises(ValueError):
                coverage.build_report(self.feature)
            (self.feature / relative).write_text(original)

    def test_undefined_or_missing_batch_is_a_gap(self):
        (self.feature / "qa/plan.md").write_text(PLAN.replace("| B2 | 批次二 |\n", ""))
        report, gap = coverage.build_report(self.feature)
        self.assertTrue(gap)
        self.assertIn("plan 中未定义的批次（含未分批）：B2", report)

    def test_missing_spec_or_plan_is_invalid(self):
        for relative in ("spec.md", "qa/plan.md"):
            original = (self.feature / relative).read_text()
            (self.feature / relative).unlink()
            with self.subTest(relative=relative), self.assertRaises(FileNotFoundError):
                coverage.build_report(self.feature)
            (self.feature / relative).write_text(original)

    def test_invalid_dependency_and_duplicate_reference_are_gaps(self):
        (self.feature / "qa/cases.md").write_text(CASES.replace("- 依赖：D-01", "- 依赖：D_01")
                                                .replace("- 数据：S-01", "- 数据：S-01, S-01"))
        report, gap = coverage.build_report(self.feature)
        self.assertTrue(gap)
        self.assertIn("TC-001:依赖", report)
        self.assertIn("用例字段中的重复编号引用：TC-001", report)

    def test_data_model_and_team_test_cases_fallback_supported(self):
        (self.feature / "qa/plan.md").write_text("# Plan\n| ID | 类型 |\n|---|---|\n| B1 | 批次一 |\n| B2 | 批次二 |\n| D-01 | 上游同步 |\n", encoding="utf-8")
        (self.feature / "qa/data-model.md").write_text("# Data Model\n| ID | 场景 |\n|---|---|\n| S-01 | 存量样本 |\n| S-02 | 边界样本 |\n", encoding="utf-8")
        (self.feature / "qa/cases.md").unlink()
        full = CASES.replace("FR-001, FR-009", "FR-001, FR-002, SC-001").replace("## TC-003 orphan\n- 批次：B2\n", "")
        (self.feature / "qa/test-cases.md").write_text(full, encoding="utf-8")
        report, has_gap = coverage.build_report(self.feature)
        self.assertFalse(has_gap, report)
        self.assertIn("| S-02 | TC-002 | 是 |", report)

    def test_compact_data_only_index_avoids_duplicate_global_dependency(self):
        body = '''# Cases
## TC-001 one business flow
- 前置条件：已知样本。
- 步骤：
  1. 查询。
- 预期（必查断言）：
  - A1（步骤1）：结果正确。
## 关联索引
| 用例 | 需求/验收 | 批次/任务 | 依赖/数据 | 执行/复核 |
|---|---|---|---|---|
| TC-001 | FR-001；FR-002；SC-001 | B1 / T001 | S-01 | 页面；人机 |
'''
        (self.feature / 'qa/cases.md').write_text(body)
        report, gap = coverage.build_report(self.feature)
        self.assertFalse(gap, report)
        # Still fail a real undefined-data reference and malformed reference.
        (self.feature / 'qa/cases.md').write_text(body.replace('| S-01 |', '| S-99 |'))
        self.assertIn('plan 中未定义的依赖/数据：S-99', coverage.build_report(self.feature)[0])
        (self.feature / 'qa/cases.md').write_text(body.replace('| S-01 |', '| S_01 |'))
        self.assertIn('TC-001:依赖', coverage.build_report(self.feature)[0])



if __name__ == "__main__":
    unittest.main()
