"""Synthetic bridge regressions using a protocol stand-in, not QA Kit integration.

No real requirement, execution evidence or C1 confirmation is represented here.
"""

import copy
import json
from pathlib import Path
import subprocess
import sys

from test_gates import StrictFixture, runner


CASES = """# Fictional cases, not product evidence
## TC-001 synthetic approval
- 需求：FR-001
- 批次：B1
- 预期（必查断言）：
  - A1（步骤 1）：synthetic output
  - A2（步骤 1）：synthetic side effect
- 人工复核：不需要：isolated fixture
- C1：已确认（Fixture only, 2026-01-01）

## TC-002 synthetic boundary
- 需求：FR-001
- 批次：B1
- 预期（必查断言）：
  - A1（步骤 1）：synthetic rejection
- 人工复核：不需要：isolated fixture
- C1：已确认（Fixture only, 2026-01-01）
"""


class QaResultsTests(StrictFixture):
    def setUp(self):
        super().setUp()
        source = Path(__file__).with_name("test_fixtures") / "summarizer.py"
        self.write_root("fixtures/summarizer.py", source.read_text())
        self.write_root(runner.project_assets.CONFIG, json.dumps({"schema_version": "1.0", "qa_results": {
            "mode": "assertion_manifest", "summarizer": "fixtures/summarizer.py"}}))
        for role in ("frontend", "backend", "qa"):
            runner.record_baseline(self.feature, role, "plan")
            runner.record_baseline(self.feature, role, "tasks")
        self.approve()
        self.write("qa/test-cases.md", CASES)
        self.manifest = runner.qa_results.build_manifest(self.feature, ["B1"], "SIM-only")
        self.record = self.report_record()
        self.record["execution"] = {"run": "qa/verification/runs/SIM/run.json", "manifest": "qa/verification/runs/SIM/manifest.json", "batches": ["B1"]}
        self.record["cases"] = [{"id": f"{cid}:FR-001", "requirement": "FR-001", "status": "passed",
                                 "evidence": ["qa/verification/case.md"]} for cid in self.manifest["scope"]]
        self.run = {"schema_version": "1.0", "run_id": "SIM-only", "scope": self.manifest["scope"],
                    "target": {"build": "SIM-v1", "environment": self.record["environment"],
                               "versions": self.record["versions"], "validation_layer": "mock"},
                    "baseline": self.manifest["baseline"], "cases": []}
        for item in self.manifest["cases"]:
            self.run["cases"].append({"id": item["id"], "mode": "ai", "boundary": {"real": [], "mock": ["fixture"]},
                "data_refs": [], "expected_assertions": item["expected_assertions"],
                "assertions": [{"id": aid, "status": "passed", "expected": "SIM", "actual": "SIM",
                                "evidence": ["qa/verification/case.md"]} for aid in item["expected_assertions"]],
                "human_review": {"required": False, "status": "not_required", "reason": "synthetic fixture"}})
        self.save()

    def assessment(self):
        return {"defects": [], "regression": {"status": "not_applicable", "reason": "Synthetic fixture scope only"},
                "conditions": []}

    def export(self, assessment):
        return runner.qa_results.export_team_results(
            self.feature, self.record["execution"]["run"], self.record["execution"]["manifest"], **assessment)

    def export_command(self):
        return [runner.sys.executable, "-B", str(runner.TEAM_DIR / "qa_results.py"), str(self.feature),
                "--run", self.record["execution"]["run"], "--manifest", self.record["execution"]["manifest"],
                "--export-team-results", "qa/verification/exported-results.json"]

    def defect(self, status="open", blocking=True, retest="not_run"):
        return {"id": "SIM-BUG-001", "owner": "Fixture", "status": status, "blocking": blocking,
                "retest": retest, "evidence": ["qa/verification/case.md"]}

    def condition(self):
        return {"description": "Synthetic accepted limitation", "accepted_by": "Fixture only",
                "evidence": ["qa/verification/case.md"]}

    def save(self):
        self.write_json(self.record["execution"]["manifest"], self.manifest)
        self.write_json(self.record["execution"]["run"], self.run)
        self.write_json("qa/verification/test-results.json", self.record)

    def validate(self):
        return runner.validate_report(self.feature)

    def test_complete_report_passes_and_raw_inputs_are_bound(self):
        self.validate()
        fingerprint = runner.report_fingerprint(self.feature)["assertion_baseline"]
        self.assertEqual(fingerprint["summary"]["counts"]["passed"], 2)
        self.assertIn(self.record["execution"]["manifest"], fingerprint["inputs"])

    def test_missing_execution_or_manifest_rejected(self):
        self.write_json("qa/verification/test-results.json", {k: v for k, v in self.record.items() if k != "execution"})
        with self.assertRaisesRegex(ValueError, "execution"):
            self.validate()
        self.save()
        (self.feature / self.record["execution"]["manifest"]).unlink()
        with self.assertRaisesRegex(ValueError, "文件缺失"):
            self.validate()

    def test_omitted_case_in_report_cannot_hide_behind_same_requirement(self):
        self.record["cases"].pop()
        self.save()
        with self.assertRaisesRegex(ValueError, "报告用例/状态"):
            self.validate()

    def test_narrowing_run_and_manifest_together_is_rejected(self):
        self.manifest["scope"] = ["TC-001"]
        self.manifest["cases"].pop()
        self.run["scope"] = ["TC-001"]
        self.run["cases"].pop()
        self.record["cases"].pop()
        self.save()
        with self.assertRaisesRegex(ValueError, "清单范围"):
            self.validate()

    def test_removing_assertion_from_both_sources_is_rejected(self):
        self.manifest["cases"][0]["expected_assertions"] = ["TC-001-A1"]
        self.run["cases"][0]["expected_assertions"] = ["TC-001-A1"]
        self.run["cases"][0]["assertions"].pop()
        self.save()
        with self.assertRaisesRegex(ValueError, "必查断言不一致"):
            self.validate()

    def test_missing_assertion_is_not_run_and_can_be_reported_honestly(self):
        self.run["cases"][0]["assertions"].pop()
        self.save()
        with self.assertRaisesRegex(ValueError, "报告用例/状态"):
            self.validate()
        self.record["cases"][0].update(status="not_run", reason="missing assertion")
        self.record.update(conclusion="failed", test_finished=False)
        self.save()
        self.validate()

    def test_missing_raw_case_is_not_run_not_passed(self):
        self.run["cases"].pop()
        self.save()
        with self.assertRaisesRegex(ValueError, "报告用例/状态"):
            self.validate()
        self.record["cases"][1].update(status="not_run", reason="missing case")
        self.record.update(conclusion="failed", test_finished=False)
        self.save()
        self.validate()

    def test_human_review_cannot_be_omitted_or_forged_by_projection(self):
        self.write("qa/test-cases.md", CASES.replace("不需要：isolated fixture", "需要：synthetic human scope", 1))
        self.manifest = runner.qa_results.build_manifest(self.feature, ["B1"], "SIM-human")
        self.run["baseline"] = copy.deepcopy(self.manifest["baseline"])
        self.run["cases"][0]["human_review"] = {"required": True, "required_assertions": ["TC-001-A1", "TC-001-A2"], "status": "pending", "checked_assertions": [], "evidence": []}
        self.save()
        with self.assertRaisesRegex(ValueError, "报告用例/状态"):
            self.validate()
        self.record["cases"][0].update(status="blocked", reason="human pending")
        self.record.update(conclusion="failed", test_finished=False)
        self.save()
        self.validate()
        self.manifest["cases"][0]["human_review"] = {"required": False, "required_assertions": []}
        self.run["cases"][0]["human_review"] = {"required": False, "status": "not_required", "reason": "removed"}
        self.save()
        with self.assertRaisesRegex(ValueError, "人工复核范围"):
            self.validate()

    def test_source_drift_is_rejected(self):
        self.write("qa/test-cases.md", CASES + "\nupdated source\n")
        with self.assertRaisesRegex(ValueError, "内容哈希"):
            self.validate()

    def test_raw_target_versions_environment_and_layer_are_bound(self):
        for key, value in (("versions", {"backend": "SIM-v2"}), ("environment", "other"), ("validation_layer", "environment")):
            original = copy.deepcopy(self.run["target"])
            self.run["target"][key] = value
            self.save()
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "原始运行与报告"):
                self.validate()
            self.run["target"] = original

    def test_forged_requirement_mapping_rejected(self):
        self.manifest["cases"][0]["requirements"] = ["FR-002"]
        self.save()
        with self.assertRaisesRegex(ValueError, "需求映射"):
            self.validate()

    def test_paths_cannot_escape_or_link(self):
        self.write("qa/verification/link.json", "placeholder")
        link = self.feature / "qa/verification/link.json"
        link.unlink()
        link.symlink_to(self.feature / self.record["execution"]["run"])
        for bad in ("../outside.json", "/tmp/outside.json", "qa/verification/link.json"):
            self.record["execution"]["run"] = bad
            self.write_json("qa/verification/test-results.json", self.record)
            with self.subTest(path=bad), self.assertRaises(ValueError):
                self.validate()

    def test_missing_evidence_rejected_even_with_passed_records(self):
        self.run["cases"][0]["assertions"][0]["evidence"] = ["qa/verification/missing.log"]
        self.save()
        with self.assertRaises(ValueError):
            self.validate()

    def test_duplicate_json_keys_rejected(self):
        path = self.feature / self.record["execution"]["run"]
        path.write_text(path.read_text().replace('"run_id": "SIM-only"', '"run_id": "SIM-only", "run_id": "forged"'))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.validate()

    def test_manifest_generator_rejects_unconfirmed_or_unknown_batch(self):
        for batches in (["B9"], ["B1", "B1"]):
            with self.subTest(batches=batches), self.assertRaises(ValueError):
                runner.qa_results.build_manifest(self.feature, batches, "SIM")
        self.write("qa/test-cases.md", CASES.replace("已确认（Fixture only, 2026-01-01）", "待确认"))
        with self.assertRaises(ValueError):
            runner.qa_results.build_manifest(self.feature, ["B1"], "SIM")

    def test_inline_requirements_preserve_current_and_historical_ids(self):
        cases = CASES.replace("FR-001", "规则BR-001a与验收AC-002A（旧备注：按 read-only 场景核对）", 1)
        cases = cases.replace("FR-001", "FR-001 / NFR-001；SC-001，US1、US-2")
        self.write("qa/test-cases.md", cases)
        manifest = runner.qa_results.build_manifest(self.feature, ["B1"], "SIM")
        self.assertEqual([case["requirements"] for case in manifest["cases"]],
                         [["BR-001a", "AC-002A"], ["FR-001", "NFR-001", "SC-001", "US1", "US-2"]])

    def test_mixed_references_report_unknown_or_abbreviated_id_from_either_layout(self):
        for invalid in ("XYZ-002", "AC-XYZ", "ac-002", "BR-003/004"):
            value = f"FR-001；{invalid}"
            cases = CASES.replace("FR-001", value, 1)
            row = f"| TC-001 | {value} | B1 | 无 | 接口；AI |"
            index = "| 用例 | 需求/验收 | 批次/任务 | 依赖/数据 | 执行/复核 |\n" + row
            for layout in (cases, CASES + "\n" + index):
                self.write("qa/test-cases.md", layout)
                with self.subTest(invalid=invalid), self.assertRaises(ValueError) as error:
                    runner.qa_results.build_manifest(self.feature, ["B1"], "SIM")
                self.assertIn("TC-001", str(error.exception))
                self.assertIn(invalid, str(error.exception))

    def test_generator_cli_does_not_overwrite_or_execute(self):
        command = [sys.executable, str(runner.TEAM_DIR / "qa_results.py"), str(self.feature),
                   "--batch", "B1", "--manifest-id", "SIM-cli", "--output", "qa/verification/cli-manifest.json"]
        first = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(first.returncode, 0, first.stderr)
        before = (self.feature / "qa/verification/cli-manifest.json").read_bytes()
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 2)
        self.assertEqual((self.feature / "qa/verification/cli-manifest.json").read_bytes(), before)

    def test_placeholder_confirmation_is_not_accepted(self):
        for value in ("已确认", "已确认（确认人，2026-01-01）", "已确认（<姓名>，2026-01-01）", "已确认（Fixture，2026-99-01）"):
            self.write("qa/test-cases.md", CASES.replace("已确认（Fixture only, 2026-01-01）", value))
            with self.subTest(value=value), self.assertRaises(ValueError):
                runner.qa_results.build_manifest(self.feature, ["B1"], "SIM")

    def test_report_dispatch_binds_raw_run_and_receipt_rejects_later_edits(self):
        def simulated(command, **kwargs):
            self.write("qa/verification/test-report.md", "# Synthetic report, not product evidence")
            return subprocess.CompletedProcess(command, 0)
        result, dispatch, output = self.invoke("report", "qa", agent=simulated)
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        runner.current_report(self.feature)
        self.run["cases"][0]["assertions"][0]["actual"] = "new synthetic value"
        self.save()
        with self.assertRaisesRegex(ValueError, "版本、范围或证据已变化"):
            runner.current_report(self.feature)

    def test_false_pass_is_rejected_before_ai_dispatch(self):
        self.run["cases"][0]["assertions"].pop()
        self.save()
        from unittest.mock import patch
        with patch.object(runner.subprocess, "run") as dispatch:
            self.rejected("report", "qa")
            dispatch.assert_not_called()

    def test_bad_policy_does_not_fall_back(self):
        for policy in ({"mode": "optional", "summarizer": "fixtures/summarizer.py"},
                       {"mode": "assertion_manifest", "summarizer": "fixtures/missing.py"}):
            self.write_root(runner.project_assets.CONFIG, json.dumps({"schema_version": "1.0", "qa_results": policy}))
            with self.subTest(policy=policy), self.assertRaises(ValueError):
                runner.project_assets.load(self.feature)

    def test_trailing_index_layout_builds_manifest_and_validates(self):
        indexed_cases = """# Fictional indexed cases
- C1：已确认（Fixture only, 2026-01-01）

## TC-001 synthetic approval
- 需求：FR-001、AC-001
- 前置条件：fixture ready
- 步骤：
  1. run check
- 预期（必查断言）：
  - A1（步骤1）：synthetic output
  - A2（步骤1）：synthetic side effect

## TC-002 synthetic boundary
- 前置条件：fixture ready
- 步骤：
  1. run boundary
- 预期（必查断言）：
  - A1（步骤1）：synthetic rejection

## 关联索引

| 用例 | 需求/验收 | 批次/任务 | 依赖/数据 | 执行/复核 |
|---|---|---|---|---|
| TC-001 | FR-001；AC-001 | B1 / T002 | D-01；S-01 | 接口；AI |
| TC-002 | FR-001；AC-002 | B1 / T002 | 无 | 页面；人机；复核 A1 |
"""
        self.write("qa/test-cases.md", indexed_cases)
        manifest = runner.qa_results.build_manifest(self.feature, ["B1"], "SIM-indexed")
        self.assertEqual(manifest["scope"], ["TC-001", "TC-002"])
        self.assertEqual([case["requirements"] for case in manifest["cases"]],
                         [["FR-001", "AC-001"], ["FR-001", "AC-002"]])
        self.assertEqual(manifest["cases"][1]["human_review"],
                         {"required": True, "required_assertions": ["TC-002-A1"]})
        self.manifest = manifest
        self.run["run_id"] = "SIM-indexed"
        self.run["baseline"] = manifest["baseline"]
        self.run["cases"][1]["mode"] = "human_ai"
        self.run["cases"][1]["human_review"] = {
            "required": True, "required_assertions": ["TC-002-A1"], "status": "passed",
            "checked_assertions": ["TC-002-A1"], "reviewer": "Fixture",
            "reviewed_at": "2026-01-01T00:00:00Z", "evidence": ["qa/verification/case.md"]
        }
        self.save()
        with self.assertRaisesRegex(ValueError, "报告"):
            self.validate()
        record = self.export(self.assessment())
        self.assertEqual(record["scope"], ["FR-001", "AC-001", "AC-002"])
        self.assertEqual([case["id"] for case in record["cases"]],
                         ["TC-001:FR-001", "TC-001:AC-001", "TC-002:FR-001", "TC-002:AC-002"])
        self.write_json("qa/verification/test-results.json", record)
        self.validate()

    def test_export_team_results_projects_valid_record_and_cli_writes_file(self):
        exported = self.feature / "qa/verification/exported-results.json"
        self.write_json("qa/verification/assessment.json", self.assessment())
        result = subprocess.run(
            self.export_command() + ["--assessment", "qa/verification/assessment.json"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        record = json.loads(exported.read_text(encoding="utf-8"))
        self.assertEqual(record["conclusion"], "passed")
        self.assertTrue(record["test_finished"])
        self.assertEqual(record["execution"]["batches"], ["B1"])
        self.write_json("qa/verification/test-results.json", record)
        self.validate()

    def test_export_requires_all_assessment_facts_and_cli_does_not_create_output(self):
        for omitted in ("defects", "regression", "conditions"):
            assessment = self.assessment()
            assessment.pop(omitted)
            with self.subTest(omitted=omitted), self.assertRaisesRegex(ValueError, "必须显式提供"):
                self.export(assessment)
        result = subprocess.run(self.export_command(), capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("--assessment", result.stderr)
        self.assertFalse((self.feature / "qa/verification/exported-results.json").exists())

    def test_assessment_cli_rejects_missing_extra_duplicate_and_escaping_inputs(self):
        for value in ({"defects": [], "regression": {}}, {**self.assessment(), "conclusion": "passed"}, []):
            self.write_json("qa/verification/assessment.json", value)
            result = subprocess.run(self.export_command() + ["--assessment", "qa/verification/assessment.json"],
                                    capture_output=True, text=True)
            with self.subTest(value=value):
                self.assertEqual(result.returncode, 2, result.stderr)
        self.write("qa/verification/assessment.json", '{"defects": [], "defects": [], "regression": {}, "conditions": []}')
        result = subprocess.run(self.export_command() + ["--assessment", "qa/verification/assessment.json"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate", result.stderr)
        for reference in ("../assessment.json", str(self.feature / "qa/verification/assessment.json")):
            result = subprocess.run(self.export_command() + ["--assessment", reference], capture_output=True, text=True)
            with self.subTest(reference=reference):
                self.assertEqual(result.returncode, 2)
        self.assertFalse((self.feature / "qa/verification/exported-results.json").exists())

    def test_export_retains_explicit_defect_and_regression_failures(self):
        facts = [
            {"defects": [self.defect()]},
            {"defects": [self.defect("fixed", retest="passed")]},
            {"defects": [self.defect("closed", retest="not_run")]},
            {"regression": {"status": "failed", "evidence": ["qa/verification/case.md"]}},
            {"regression": {"status": "not_run", "reason": "Synthetic required regression pending"}},
        ]
        for overrides in facts:
            assessment = {**self.assessment(), **overrides}
            record = self.export(assessment)
            with self.subTest(overrides=overrides):
                self.assertEqual(record["conclusion"], "failed")
                self.assertEqual(record["defects"], assessment["defects"])
                self.assertEqual(record["regression"], assessment["regression"])
                self.write_json("qa/verification/test-results.json", record)
                self.validate()

    def test_export_closed_retested_defect_and_explicit_regression_can_pass(self):
        assessment = self.assessment()
        assessment.update(defects=[self.defect("closed", retest="passed")],
                          regression={"status": "passed", "evidence": ["qa/verification/case.md"]})
        record = self.export(assessment)
        self.assertEqual(record["conclusion"], "passed")
        self.write_json("qa/verification/test-results.json", record)
        self.validate()

    def test_zero_execution_with_risk_acceptance_can_only_deliver_a_failed_report(self):
        self.run["cases"].clear()
        self.save()
        assessment = {**self.assessment(), "conditions": [self.condition()]}
        record = self.export(assessment)
        self.assertEqual([case["status"] for case in record["cases"]], ["not_run", "not_run"])
        self.assertEqual((record["conclusion"], record["test_finished"]), ("failed", False))
        self.write_json("qa/verification/test-results.json", record)
        result, _, output = self.invoke("report", "qa", agent=self.summary_agent("report", "qa"))
        self.assertEqual(result, 0, output)
        self.assertEqual(runner.current_report(self.feature)["conclusion"], "failed")
        for conclusion in ("conditional", "passed"):
            with self.subTest(conclusion=conclusion):
                self.write_json("qa/verification/test-results.json", {
                    **record, "conclusion": conclusion, "test_finished": True})
                with self.assertRaisesRegex(ValueError, "没有实际执行通过的用例"):
                    self.validate()

    def test_environment_batch_keeps_additional_regression_cases_outside_the_delivery_scope(self):
        self.write("qa/test-cases.md", CASES.replace("FR-001", "FR-002", 1))
        self.manifest = runner.qa_results.build_manifest(self.feature, ["B1"], "SIM-only")
        self.run["baseline"] = self.manifest["baseline"]
        self.run["target"]["validation_layer"] = "environment"
        self.save()
        self.mark("backend", "T001", "T002", "T003")
        self.handoff()
        assessment = self.assessment()
        assessment["regression"] = {"scope": ["FR-002"], "status": "passed",
                                    "evidence": ["qa/verification/case.md"]}
        record = self.export(assessment)
        self.assertEqual(record["scope"], ["FR-001"])
        self.assertEqual({case["requirement"] for case in record["cases"]}, {"FR-001", "FR-002"})
        self.assertEqual(record["regression"]["scope"], ["FR-002"])
        self.write_json("qa/verification/test-results.json", record)
        result, _, output = self.invoke("report", "qa", agent=self.summary_agent("report", "qa"))
        self.assertEqual(result, 0, output)
        self.assertEqual(runner.current_report(self.feature)["conclusion"], "passed")

        # An executed regression case cannot make the unexecuted delivery case pass.
        self.run["cases"].pop()
        self.save()
        assessment["conditions"] = [self.condition()]
        record = self.export(assessment)
        self.assertEqual((record["conclusion"], record["test_finished"]), ("failed", False))
        self.write_json("qa/verification/test-results.json", {
            **record, "conclusion": "conditional", "test_finished": True})
        with self.assertRaisesRegex(ValueError, "没有实际执行通过的用例"):
            self.validate()

    def test_export_conditional_requires_actual_acceptance_fields(self):
        assessment = self.assessment()
        assessment.update(defects=[self.defect(blocking=False)], conditions=[self.condition()])
        record = self.export(assessment)
        self.assertEqual(record["conclusion"], "conditional")
        self.assertTrue(record["test_finished"])
        self.write_json("qa/verification/test-results.json", record)
        self.validate()
        for key in ("description", "accepted_by", "evidence"):
            changed = copy.deepcopy(assessment)
            changed["conditions"][0].pop(key)
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.export(changed)

    def test_export_rejects_malformed_assessment_and_missing_evidence(self):
        malformed = [
            {"defects": {}}, {"conditions": {}}, {"regression": {}},
            {"defects": [self.defect(), self.defect()]},
            {"defects": [{**self.defect(), "owner": ""}]},
            {"defects": [{**self.defect(), "blocking": "false"}]},
            {"defects": [{**self.defect(), "status": "unknown"}]},
            {"defects": [{**self.defect(), "retest": "unknown"}]},
            {"defects": [{**self.defect(), "evidence": ["qa/missing.log"]}]},
            {"regression": {"status": "not_applicable"}},
            {"regression": {"status": "passed", "evidence": []}},
        ]
        for overrides in malformed:
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                self.export({**self.assessment(), **overrides})

    def test_export_summarizer_requires_valid_project_local_configuration(self):
        config_path = self.root / runner.project_assets.CONFIG
        config = json.loads(config_path.read_text())
        config_path.unlink()
        with self.assertRaisesRegex(ValueError, "显式配置"):
            self.export(self.assessment())
        invalid = [{"schema_version": "1.0"}, {**config, "schema_version": "WRONG"},
                   {**config, "qa_results": {"mode": "WRONG", "summarizer": "fixtures/summarizer.py"}}]
        for value in invalid:
            self.write_root(runner.project_assets.CONFIG, json.dumps(value))
            with self.subTest(config=value), self.assertRaises(ValueError):
                self.export(self.assessment())
        marker = self.root / "imported-marker"
        outside = self.root / "outside.py"
        outside.write_text(f"from pathlib import Path\nPath({str(marker)!r}).write_text('unexpected import')\n")
        link = self.root / "fixtures/linked.py"
        link.symlink_to(outside)
        for relative in (str(outside), "../outside.py", "fixtures/linked.py"):
            value = copy.deepcopy(config)
            value["qa_results"]["summarizer"] = relative
            self.write_root(runner.project_assets.CONFIG, json.dumps(value))
            with self.subTest(path=relative), self.assertRaises(ValueError):
                self.export(self.assessment())
            self.assertFalse(marker.exists())

    def test_export_https_evidence_matches_report_policy_without_fetching(self):
        from unittest.mock import patch
        remote = "https://example.com/synthetic-evidence"
        self.run["cases"][0]["assertions"][0]["evidence"] = [remote]
        self.save()
        assessment = self.assessment()
        assessment["regression"] = {"status": "passed", "evidence": [remote]}
        with patch("urllib.request.urlopen", side_effect=AssertionError("No network access")) as fetch:
            record = self.export(assessment)
            fetch.assert_not_called()
        self.assertIn(remote, record["cases"][0]["evidence"])
        refs = [remote, "qa/verification/case.md"]
        self.assertEqual(runner.qa_results._evidence_fingerprint(self.feature, refs),
                         runner.evidence_fingerprint(self.feature, refs))
        self.write_json("qa/verification/test-results.json", record)
        self.validate()
        for reference in ("http://example.com/evidence", "https://user:secret@example.com/evidence", "../outside.log"):
            assessment["regression"]["evidence"] = [reference]
            with self.subTest(reference=reference), self.assertRaises(ValueError):
                self.export(assessment)


