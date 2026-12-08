"""Format-equivalent input regressions; fixtures never dispatch a real model."""

import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml

from test_gates import SIMULATION, StrictFixture, runner


class InputDigestTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="speckit-input-digest-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()

    def fingerprint(self, name, content):
        path = self.root / name
        path.write_bytes(content.encode("utf-8"))
        return runner.gates.input_digest(path)

    def test_plain_markdown_crlf_and_final_newlines_are_equivalent(self):
        original = "# Approved requirement\n\nThe value is 12.\n"
        self.assertEqual(self.fingerprint("spec.md", original),
                         self.fingerprint("spec.md", original.replace("\n", "\r\n") + "\r\n"))

    def test_markdown_semantic_and_literal_changes_remain_distinct(self):
        pairs = (
            ("Limit 12\n", "Limit 13\n"),
            ("- Parent\n  - Child\n", "- Parent\n- Child\n"),
            ("First  \nSecond\n", "First\nSecond\n"),
            ("First\n\nSecond\n", "First\nSecond\n"),
            ("| Cost | 12 |\n", "| Cost | 13 |\n"),
            ("- [ ] Reviewed\n", "- [x] Reviewed\n"),
            ("```python\nx = 'a b'\n```\n", "```python\nx = 'a  b'\n```\n"),
            ("    code()\n", "    code()\n\n"),
            ("<pre>value</pre>\n", "<pre>value</pre>\n\n"),
        )
        for before, after in pairs:
            with self.subTest(before=before, after=after):
                self.assertNotEqual(self.fingerprint("spec.md", before),
                                    self.fingerprint("spec.md", after))

    def test_json_mapping_order_and_layout_are_equivalent(self):
        self.assertEqual(self.fingerprint("governance.json", '{"a":1,"b":[true,"x"]}'),
                         self.fingerprint("governance.json", '{\n  "b": [true, "x"],\n  "a": 1\n}\n'))

    def test_json_types_array_order_and_string_spaces_remain_distinct(self):
        for before, after in (("true", '"true"'), ("1", '"1"'),
                              ("[1,2]", "[2,1]"), ('"a b"', '"a  b"')):
            with self.subTest(before=before, after=after):
                self.assertNotEqual(self.fingerprint("value.json", before),
                                    self.fingerprint("value.json", after))

    def test_yaml_mapping_formatting_and_quoting_are_equivalent(self):
        self.assertEqual(self.fingerprint("input.yaml", "a: 1\nb: [true, value]\n"),
                         self.fingerprint("input.yaml", '"b":\n  - true\n  - "value"\n"a": 1\n'))

    def test_yaml_comments_remain_review_inputs(self):
        self.assertNotEqual(self.fingerprint("input.yaml", "a: 1 # needs review\n"),
                            self.fingerprint("input.yaml", "a: 1 # approved\n"))

    def test_moving_yaml_comment_to_another_field_is_not_equivalent(self):
        self.assertNotEqual(self.fingerprint("input.yaml", "a: 1 # review this field\nb: 2\n"),
                            self.fingerprint("input.yaml", "a: 1\nb: 2 # review this field\n"))

    def test_ambiguous_structured_inputs_remain_byte_bound(self):
        cases = (("input.json", '{"a":1,"a":2}'),
                 ("input.json", '{"a":NaN}'),
                 ("input.yaml", "a: 1\na: 2\n"),
                 ("input.yaml", "a: .inf\n"),
                 ("input.yaml", "a: 2026-10-30\n"),
                 ("input.yaml", "a: &cycle [*cycle]\n"))
        for name, text in cases:
            with self.subTest(text=text):
                actual = self.fingerprint(name, text)
                self.assertEqual(actual, runner.digest(self.root / name))

    def test_old_hash_matches_only_original_bytes(self):
        path = self.root / "spec.md"
        path.write_bytes(b"# Requirement\n")
        old_hash = runner.digest(path)
        new_hash = runner.gates.input_digest(path)
        self.assertTrue(runner.gates.input_matches(path, old_hash))
        path.write_bytes(b"# Requirement\r\n\r\n")
        self.assertFalse(runner.gates.input_matches(path, old_hash))
        self.assertTrue(runner.gates.input_matches(path, new_hash))


class InputGateTests(StrictFixture):
    def approve_development(self):
        self.review("frontend")
        self.review("backend")
        self.review("team")

    def format_markdown(self, relative):
        path = self.feature / relative
        text = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
        path.write_bytes((text.rstrip("\n") + "\n\n").replace("\n", "\r\n").encode("utf-8"))

    def assert_implementation_ready(self):
        result, dispatch, output = self.invoke("implement", "backend", ("--tasks", "T001"), execute=False)
        self.assertEqual(result, 0, output)
        dispatch.assert_not_called()

    def test_formatting_preserves_confirmation_reviews_and_implementation_preflight(self):
        self.write("checklists/quality.md", "# Quality\n- [x] Requirement reviewed\n")
        self.approve_development()
        receipt_paths = [self.feature / runner.RECEIPT,
                         *(self.review_paths(role)["receipt"] for role in ("frontend", "backend", "team"))]
        receipts = {path: path.read_bytes() for path in receipt_paths}
        for relative in ("spec.md", "coordination.md", "contracts/README.md", "backend/plan.md",
                         "backend/tasks.md", "checklists/quality.md"):
            self.format_markdown(relative)
        contract = self.feature / "contracts/openapi.yaml"
        contract.write_text(yaml.safe_dump(yaml.safe_load(contract.read_text()), sort_keys=True, indent=4), encoding="utf-8")
        governance = self.feature / "backend/governance.json"
        governance.write_text(json.dumps(json.loads(governance.read_text()), sort_keys=True), encoding="utf-8")
        runner.accepted_fingerprint(self.feature)
        runner.current_review(self.feature, "backend")
        runner.current_review(self.feature, "team")
        self.assert_implementation_ready()
        self.assertEqual(receipts, {path: path.read_bytes() for path in receipt_paths})

    def test_changed_requirement_needs_new_confirmation(self):
        self.approve_development()
        path = self.feature / "spec.md"
        path.write_text(path.read_text().replace("AC-001: allowed approval", "AC-001: approval forbidden"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "重新评审并确认"):
            runner.accepted_fingerprint(self.feature)

    def test_task_completion_remains_valid_but_definition_changes_require_review(self):
        self.approve_development()
        self.mark("backend", "T001")
        runner.current_review(self.feature, "team")
        path = self.feature / "backend/tasks.md"
        path.write_text(path.read_text().replace("实施 FR-001", "实施不同规则 FR-001"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "重新 review"):
            runner.current_review(self.feature, "backend")

    def test_checklist_completion_change_requires_review(self):
        self.write("checklists/quality.md", "- [ ] Requirement review pending\n")
        self.approve_development()
        self.write("checklists/quality.md", "- [x] Requirement review pending\n")
        with self.assertRaisesRegex(ValueError, "重新 review"):
            runner.current_review(self.feature, "backend")

    def test_code_literal_change_in_plan_requires_plan_review(self):
        path = self.feature / "backend/plan.md"
        path.write_text(path.read_text() + "\n```python\nvalue = 'a b'\n```\n", encoding="utf-8")
        runner.record_baseline(self.feature, "backend", "plan")
        runner.record_baseline(self.feature, "backend", "tasks")
        self.approve_development()
        path.write_text(path.read_text().replace("'a b'", "'a  b'"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "方案基线已变化"):
            runner.current_review(self.feature, "backend")

    def test_old_confirmation_is_not_migrated_or_reinterpreted_after_formatting(self):
        receipt = runner.read_json(self.feature / runner.RECEIPT)
        receipt["files"] = runner.shared_fingerprint(self.feature, normalized=False)
        self.write_json(runner.RECEIPT, receipt)
        original = (self.feature / runner.RECEIPT).read_bytes()
        self.assertEqual(runner.accepted_fingerprint(self.feature), receipt["files"])
        self.format_markdown("spec.md")
        with self.assertRaisesRegex(ValueError, "重新评审并确认"):
            runner.accepted_fingerprint(self.feature)
        self.assertEqual((self.feature / runner.RECEIPT).read_bytes(), original)

    def test_unchanged_plan_run_retains_tasks_and_reviews(self):
        self.approve_development()
        def equivalent_plan(command, **kwargs):
            self.format_markdown("backend/plan.md")
            return subprocess.CompletedProcess(command, 0)
        result, _, output = self.invoke("plan", "backend", agent=equivalent_plan)
        self.assertEqual(result, 0, output)
        baseline = runner.read_json(self.feature / "backend" / runner.BASELINE)
        self.assertEqual(baseline["tasks_plan"], baseline["plan"])
        self.assertIn("tasks_template", baseline)
        runner.current_review(self.feature, "team")
        self.assert_implementation_ready()

    def test_real_governance_change_during_plan_requires_task_reconciliation(self):
        self.approve_development()
        self.write_root("other-backend/AGENTS.md", "# Other repository\n" + SIMULATION)
        def changed_governance(command, **kwargs):
            self.write_json("backend/governance.json", {
                "schema_version": "1.0", "repositories": ["other-backend"], "no_repository_reason": "",
            })
            return subprocess.CompletedProcess(command, 0)
        result, _, output = self.invoke("plan", "backend", agent=changed_governance)
        self.assertEqual(result, 0, output)
        baseline = runner.read_json(self.feature / "backend" / runner.BASELINE)
        self.assertNotIn("tasks_plan", baseline)
        with self.assertRaisesRegex(ValueError, "重新运行 tasks"):
            runner.current_review(self.feature, "backend")

    def test_review_output_formatting_still_invalidates_its_receipt(self):
        self.approve_development()
        self.format_markdown("backend/verification/review.md")
        with self.assertRaisesRegex(ValueError, "评审报告已变化"):
            runner.current_review(self.feature, "backend")

    def test_protected_and_audited_inputs_remain_byte_bound(self):
        protected = runner.protected_fingerprint(self.root, self.feature, "backend", "implement")
        before = runner.audit.workspace_manifest(self.root)
        self.format_markdown("spec.md")
        self.assertNotEqual(protected, runner.protected_fingerprint(self.root, self.feature, "backend", "implement"))
        changes = runner.audit.compare(before, runner.audit.workspace_manifest(self.root))
        self.assertIn({"path": "specs/001-strict/spec.md", "kind": "modified"}, changes)

    def test_review_cannot_reformat_protected_spec_and_register_success(self):
        self.rejected("review", "backend", agent=self.review_agent(
            "backend", extra_write=lambda: self.format_markdown("spec.md")))
        self.assertFalse(self.review_paths("backend")["receipt"].exists())

    def test_evidence_formatting_still_changes_evidence_fingerprint(self):
        reference = "backend/verification/self-test.md"
        self.write(reference, "# Actual test evidence\n" + SIMULATION)
        before = runner.evidence_fingerprint(self.feature, [reference])
        self.format_markdown(reference)
        self.assertNotEqual(before, runner.evidence_fingerprint(self.feature, [reference]))

    def test_formatting_plan_after_handoff_preserves_current_handoff(self):
        self.approve_development()
        self.mark("backend", "T001", "T002", "T003")
        previous = self.handoff()
        self.format_markdown("backend/plan.md")
        self.assertEqual(previous, runner.current_handoff(self.feature, "backend"))

    def test_formatting_qa_plan_after_report_preserves_current_report(self):
        self.approve()
        self.write_json("qa/verification/test-results.json", self.report_record())
        result, _, output = self.invoke("report", "qa", agent=self.summary_agent("report", "qa"))
        self.assertEqual(result, 0, output)
        previous = runner.current_report(self.feature)
        self.format_markdown("qa/plan.md")
        self.assertEqual(previous, runner.current_report(self.feature))


if __name__ == "__main__":
    unittest.main()
