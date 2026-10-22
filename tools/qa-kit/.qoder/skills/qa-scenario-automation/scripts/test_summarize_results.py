"""Synthetic record regressions only; does not connect to a product environment."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from summarize_results import summarize


def record():
    return {
        "schema_version": "1.0", "run_id": "synthetic-validation-only",
        "target": {"build": "synthetic-build", "environment": "synthetic-env"},
        "baseline": {"spec": "synthetic-spec", "cases": "synthetic-cases"},
        "scope": ["TC-026"],
        "cases": [{
            "id": "TC-026", "mode": "ai", "boundary": {"real": ["synthetic"], "mock": []},
            "data_refs": ["synthetic-data"],
            "expected_assertions": ["TC-026-A1", "TC-026-A2"],
            "assertions": [{"id": f"TC-026-A{i}", "status": "passed", "expected": i,
                            "actual": i, "evidence": [f"synthetic-evidence-{i}"]} for i in (1, 2)],
            "human_review": {"required": False, "status": "not_required", "reason": "synthetic-policy"},
        }],
    }


def manifest(run):
    return {
        "schema_version": "1.0", "manifest_id": "synthetic-confirmed-manifest",
        "baseline": deepcopy(run["baseline"]), "scope": list(run["scope"]),
        "cases": [{"id": case["id"], "expected_assertions": list(case["expected_assertions"]),
                   "human_review": {key: deepcopy(case["human_review"][key])
                                    for key in ("required", "required_assertions")
                                    if key in case["human_review"]}} for case in run["cases"]],
    }


class ResultTests(unittest.TestCase):
    def status(self, run, expected, baseline=None):
        result = summarize(run, baseline)
        self.assertEqual(result["case_results"][0]["status"], expected)
        self.assertEqual(sum(result["counts"].values()), result["total"])
        return result

    def test_complete_record_matches_manifest(self):
        run = record()
        result = self.status(run, "passed", manifest(run))
        self.assertEqual(result["baseline_check"], "matched_manifest")

    def test_without_manifest_discloses_unchecked_baseline(self):
        result = self.status(record(), "passed")
        self.assertEqual(result["baseline_check"], "not_checked")
        self.assertTrue(result["warnings"])

    def test_missing_page_reset_result_does_not_pass(self):
        run = record(); baseline = manifest(run)
        run["cases"][0]["assertions"].pop()
        self.status(run, "not_run", baseline)

    def test_omitting_both_assertion_and_result_is_detected(self):
        run = record(); baseline = manifest(run)
        run["cases"][0]["expected_assertions"].pop()
        run["cases"][0]["assertions"].pop()
        with self.assertRaisesRegex(ValueError, "mandatory assertions"):
            summarize(run, baseline)

    def test_narrowing_run_scope_is_detected(self):
        run = record(); baseline = manifest(run)
        baseline["scope"].append("TC-027")
        second = deepcopy(baseline["cases"][0]); second["id"] = "TC-027"
        second["expected_assertions"] = ["TC-027-A1"]
        baseline["cases"].append(second)
        with self.assertRaisesRegex(ValueError, "scope mismatch"):
            summarize(run, baseline)

    def test_missing_case_remains_not_run(self):
        run = record(); baseline = manifest(run); run["cases"] = []
        self.status(run, "not_run", baseline)

    def test_failure_wins_but_unfinished_assertion_is_preserved(self):
        run = record()
        run["cases"][0]["assertions"][0]["status"] = "failed"
        run["cases"][0]["assertions"].pop()
        run["cases"][0]["status"] = "passed"
        result = self.status(run, "failed")
        self.assertEqual(result["case_results"][0]["unfinished_assertions"], ["TC-026-A2"])

    def test_incomplete_states_do_not_pass(self):
        for original, expected in (("blocked", "blocked"), ("not_run", "not_run"),
                                   ("inconclusive", "needs_review")):
            with self.subTest(original=original):
                run = record(); run["cases"][0]["assertions"][0]["status"] = original
                self.status(run, expected)

    def test_pass_needs_actual_and_evidence_reference(self):
        for field in ("actual", "evidence"):
            with self.subTest(field=field):
                run = record()
                if field == "actual": del run["cases"][0]["assertions"][0]["actual"]
                else: run["cases"][0]["assertions"][0]["evidence"] = []
                self.status(run, "needs_review")

    def review_record(self):
        run = record()
        run["cases"][0]["human_review"] = {
            "required": True, "required_assertions": ["TC-026-A1", "TC-026-A2"],
            "status": "pending", "checked_assertions": [], "evidence": [],
        }
        return run

    def test_ai_pass_pending_human_is_not_overall_pass(self):
        run = self.review_record()
        result = self.status(run, "pending_human", manifest(run))
        self.assertFalse(result["all_records_passed"])

    def test_human_review_cannot_be_removed_or_narrowed(self):
        original = self.review_record(); baseline = manifest(original)
        for change in ("remove", "narrow"):
            with self.subTest(change=change):
                run = deepcopy(original)
                if change == "remove":
                    run["cases"][0]["human_review"] = record()["cases"][0]["human_review"]
                else: run["cases"][0]["human_review"]["required_assertions"].pop()
                with self.assertRaisesRegex(ValueError, "human review"):
                    summarize(run, baseline)

    def test_human_failure_and_partial_review_are_preserved(self):
        for state, checked, expected in (("failed", ["TC-026-A1"], "failed"),
                                         ("passed", ["TC-026-A1"], "needs_review"),
                                         ("passed", ["TC-026-A1", "TC-026-A2"], "passed")):
            with self.subTest(state=state, checked=checked):
                run = self.review_record()
                run["cases"][0]["human_review"].update(
                    status=state, checked_assertions=checked, reviewer="synthetic-person",
                    reviewed_at="synthetic-time", evidence=["synthetic-review"])
                self.status(run, expected, manifest(run))

    def test_mismatched_baseline_and_duplicate_records_are_rejected(self):
        run = record(); baseline = manifest(run); baseline["baseline"]["spec"] = "old-spec"
        with self.assertRaises(ValueError): summarize(run, baseline)
        run = record(); run["cases"].append(deepcopy(run["cases"][0]))
        with self.assertRaises(ValueError): summarize(run)

    def test_shared_defect_does_not_deduplicate_failed_cases(self):
        run = record(); second = deepcopy(run["cases"][0]); second["id"] = "TC-027"
        second["expected_assertions"] = [aid.replace("026", "027") for aid in second["expected_assertions"]]
        for assertion in second["assertions"]: assertion["id"] = assertion["id"].replace("026", "027")
        run["scope"].append("TC-027"); run["cases"].append(second)
        for case in run["cases"]:
            case["assertions"][0]["status"] = "failed"; case["defect_ids"] = ["synthetic-shared-defect"]
        self.assertEqual(summarize(run, manifest(run))["counts"]["failed"], 2)

    def test_cli_manifest_and_invalid_json(self):
        script = Path(__file__).with_name("summarize_results.py")
        with tempfile.TemporaryDirectory(prefix="qa-synthetic-check-") as temp:
            run_path = Path(temp) / "run.json"; manifest_path = Path(temp) / "manifest.json"
            run = record(); run_path.write_text(json.dumps(run)); manifest_path.write_text(json.dumps(manifest(run)))
            args = [sys.executable, "-B", str(script), str(run_path), "--manifest", str(manifest_path)]
            result = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["baseline_check"], "matched_manifest")
            run_path.write_text('{"schema_version":"1.0","schema_version":"1.0"}')
            result = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("duplicate JSON key", result.stderr)


if __name__ == "__main__":
    unittest.main()
