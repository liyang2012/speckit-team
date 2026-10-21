"""Preserve handoff/report originals through the real entry point, offline only."""

import hashlib
import json
import shutil
import subprocess
import unittest
from unittest.mock import patch

import test_gates as strict_tests
import test_run as legacy_tests


COMBINATIONS = (("legacy", "handoff"), ("legacy", "report"),
                ("strict", "handoff"), ("strict", "report"))


class SummaryHistoryTests(unittest.TestCase):
    def fixture(self, mode, stage):
        if mode == "legacy":
            fixture = legacy_tests.DeliveryEvidenceTests("test_handoff_preview_checks_inputs_but_writes_no_receipt")
            runner = legacy_tests.runner
            fixture.setUp()
        else:
            fixture = strict_tests.StrictFixture("runTest")
            runner = strict_tests.runner
            fixture.setUp()
            fixture.approve()
            if stage == "handoff":
                fixture.mark("backend", "T001", "T002", "T003")
                fixture.write_json("backend/verification/handoff.json", fixture.handoff_record())
            else:
                fixture.write_json("qa/verification/test-results.json", fixture.report_record())
        self.addCleanup(fixture.doCleanups)
        return fixture, runner

    def paths(self, fixture, stage):
        role = "backend" if stage == "handoff" else "qa"
        directory = fixture.feature / role / "verification"
        output_name = "handoff.md" if stage == "handoff" else "test-report.md"
        receipt_name = "handoff-receipt.json" if stage == "handoff" else "test-report.json"
        return role, directory / output_name, directory / receipt_name

    def invoke(self, fixture, mode, stage, agent=None, execute=True):
        role, _, _ = self.paths(fixture, stage)
        if mode == "legacy":
            return fixture.run_stage(stage, role, agent=agent, execute=execute)
        return fixture.invoke(stage, role, agent=agent, execute=execute)

    def summary_agent(self, fixture, stage, content=b"# SIMULATION ONLY\nCurrent evidence summary.\n"):
        _, output, _ = self.paths(fixture, stage)

        def simulated(command, **kwargs):
            output.write_bytes(content)
            return subprocess.CompletedProcess(command, 0)

        return simulated

    def assert_current(self, fixture, runner, stage):
        if stage == "handoff":
            runner.current_handoff(fixture.feature, "backend")
        else:
            runner.current_report(fixture.feature)

    def assert_snapshot(self, fixture, stage, old_output=None, old_receipt=None):
        role, output, receipt = self.paths(fixture, stage)
        expected = {output.name: old_output, receipt.name: old_receipt}
        hashes = {name: hashlib.sha256(content).hexdigest() if content is not None else None
                  for name, content in expected.items()}
        history = fixture.feature / role / "verification/history/summary-attempts"
        candidates = list(history.iterdir()) if history.exists() else []
        for archive in candidates:
            metadata_path = archive / "archive.json"
            if not archive.is_dir() or not metadata_path.is_file():
                continue
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            if metadata.get("files") != hashes:
                continue
            self.assertEqual(metadata["schema_version"], "1.0")
            self.assertEqual(metadata["kind"], "pre-dispatch-summary-backup")
            self.assertEqual(metadata["role"], role)
            self.assertEqual(metadata["stage"], stage)
            self.assertIs(metadata["backup_only"], True)
            self.assertEqual(archive.name, hashlib.sha256(metadata_path.read_bytes()).hexdigest())
            for name, content in expected.items():
                if content is None:
                    self.assertFalse((archive / name).exists())
                else:
                    self.assertEqual((archive / name).read_bytes(), content)
            return archive
        self.fail(f"No complete raw snapshot found for {stage}")

    def file_tree(self, feature):
        entries = {}
        for path in feature.rglob("*"):
            relative = str(path.relative_to(feature))
            if path.is_symlink():
                entries[relative] = ("symlink", str(path.readlink()))
            elif path.is_file():
                entries[relative] = ("file", path.read_bytes())
            else:
                entries[relative] = ("directory", None)
        return entries

    def test_first_human_summary_is_preserved_before_success(self):
        for mode, stage in COMBINATIONS:
            with self.subTest(mode=mode, stage=stage):
                fixture, runner = self.fixture(mode, stage)
                _, output, receipt = self.paths(fixture, stage)
                original = b"\xef\xbb\xbf# Human report\r\nKeep unresolved decisions.\r\n"
                output.write_bytes(original)

                def simulated(command, **kwargs):
                    self.assert_snapshot(fixture, stage, original)
                    return self.summary_agent(fixture, stage)(command, **kwargs)

                result, dispatch, _ = self.invoke(fixture, mode, stage, simulated)
                self.assertEqual(result, 0)
                self.assertEqual(dispatch.call_count, 1)
                self.assert_snapshot(fixture, stage, original)
                self.assertTrue(receipt.is_file())
                self.assert_current(fixture, runner, stage)

    def test_manual_addendum_and_previous_receipt_remain_exact(self):
        for mode, stage in COMBINATIONS:
            with self.subTest(mode=mode, stage=stage):
                fixture, runner = self.fixture(mode, stage)
                self.invoke(fixture, mode, stage, self.summary_agent(fixture, stage))
                _, output, receipt = self.paths(fixture, stage)
                amended = output.read_bytes() + "\r\n人工补充：待处理的业务说明。\r\n".encode("utf-8")
                output.write_bytes(amended)
                old_receipt = receipt.read_bytes()
                with self.assertRaises(ValueError):
                    self.assert_current(fixture, runner, stage)
                result, _, _ = self.invoke(fixture, mode, stage, self.summary_agent(fixture, stage))
                self.assertEqual(result, 0)
                self.assert_snapshot(fixture, stage, amended, old_receipt)
                self.assert_current(fixture, runner, stage)

    def test_invalid_utf8_originals_are_preserved_without_decoding(self):
        for mode, stage in COMBINATIONS:
            with self.subTest(mode=mode, stage=stage):
                fixture, runner = self.fixture(mode, stage)
                _, output, receipt = self.paths(fixture, stage)
                original = b"\xff\xfe\x00\r\nHuman bytes\r\n"
                old_receipt = b"\xff{Unreadable old receipt}\r\n"
                output.write_bytes(original)
                receipt.write_bytes(old_receipt)
                result, _, _ = self.invoke(fixture, mode, stage, self.summary_agent(fixture, stage))
                self.assertEqual(result, 0)
                self.assert_snapshot(fixture, stage, original, old_receipt)
                self.assert_current(fixture, runner, stage)

    def test_broken_json_receipt_is_backed_up_and_can_be_repaired(self):
        for mode, stage in COMBINATIONS:
            for old_receipt in (b"{partial", b"[]", b"{\"handoff_completed\": false}"):
                with self.subTest(mode=mode, stage=stage, old_receipt=old_receipt):
                    fixture, runner = self.fixture(mode, stage)
                    _, output, receipt = self.paths(fixture, stage)
                    original = b"# Human summary accompanying an unreadable receipt\n"
                    output.write_bytes(original)
                    receipt.write_bytes(old_receipt)
                    result, _, _ = self.invoke(fixture, mode, stage, self.summary_agent(fixture, stage))
                    self.assertEqual(result, 0)
                    self.assert_snapshot(fixture, stage, original, old_receipt)
                    self.assert_current(fixture, runner, stage)

    def test_receipt_without_summary_is_preserved_as_backup_only(self):
        for mode, stage in COMBINATIONS:
            with self.subTest(mode=mode, stage=stage):
                fixture, runner = self.fixture(mode, stage)
                _, output, receipt = self.paths(fixture, stage)
                self.assertFalse(output.exists())
                old_receipt = b"{\"human_note\": \"This is not a passing receipt\"}\r\n"
                receipt.write_bytes(old_receipt)
                result, _, _ = self.invoke(fixture, mode, stage, self.summary_agent(fixture, stage))
                self.assertEqual(result, 0)
                self.assert_snapshot(fixture, stage, None, old_receipt)
                self.assert_current(fixture, runner, stage)

    def test_no_original_documents_creates_no_backup_directory(self):
        for mode, stage in COMBINATIONS:
            with self.subTest(mode=mode, stage=stage):
                fixture, _ = self.fixture(mode, stage)
                role, _, _ = self.paths(fixture, stage)
                result, _, _ = self.invoke(fixture, mode, stage, self.summary_agent(fixture, stage))
                self.assertEqual(result, 0)
                self.assertFalse((fixture.feature / role / "verification/history/summary-attempts").exists())

    def test_failure_exception_and_interrupt_keep_backup_without_new_receipt(self):
        for mode, stage in COMBINATIONS:
            for failure in (1, RuntimeError("Offline dispatcher failed"), KeyboardInterrupt()):
                with self.subTest(mode=mode, stage=stage, failure=type(failure).__name__):
                    fixture, runner = self.fixture(mode, stage)
                    _, output, receipt = self.paths(fixture, stage)
                    original = b"# Human original before failed dispatch\r\n"
                    old_receipt = b"{Old partial receipt}\r\n"
                    replacement = b"# Partial generated content after failure\n"
                    output.write_bytes(original)
                    receipt.write_bytes(old_receipt)

                    def failing(command, **kwargs):
                        self.assert_snapshot(fixture, stage, original, old_receipt)
                        output.write_bytes(replacement)
                        if isinstance(failure, int):
                            return subprocess.CompletedProcess(command, failure)
                        raise failure

                    if isinstance(failure, int):
                        result, _, _ = self.invoke(fixture, mode, stage, failing)
                        self.assertEqual(result, failure)
                    else:
                        with self.assertRaises(type(failure)):
                            self.invoke(fixture, mode, stage, failing)
                    self.assert_snapshot(fixture, stage, original, old_receipt)
                    self.assertEqual(output.read_bytes(), replacement)
                    self.assertEqual(receipt.read_bytes(), old_receipt)
                    with self.assertRaises(ValueError):
                        self.assert_current(fixture, runner, stage)

    def test_unchanged_unmanaged_original_never_becomes_a_pass(self):
        for mode, stage in COMBINATIONS:
            with self.subTest(mode=mode, stage=stage):
                fixture, runner = self.fixture(mode, stage)
                _, output, receipt = self.paths(fixture, stage)
                original = b"# Human report without a valid current receipt\n"
                output.write_bytes(original)
                with self.assertRaises(SystemExit):
                    self.invoke(fixture, mode, stage,
                                lambda command, **kwargs: subprocess.CompletedProcess(command, 0))
                self.assert_snapshot(fixture, stage, original)
                self.assertEqual(output.read_bytes(), original)
                self.assertFalse(receipt.exists())
                with self.assertRaises(ValueError):
                    self.assert_current(fixture, runner, stage)

    def test_backup_is_idempotent_and_keeps_manual_historical_notes(self):
        for mode, stage in COMBINATIONS:
            with self.subTest(mode=mode, stage=stage):
                fixture, runner = self.fixture(mode, stage)
                role, output, receipt = self.paths(fixture, stage)
                original, old_receipt = b"# Original\r\n", b"{Raw receipt}\r\n"
                output.write_bytes(original)
                receipt.write_bytes(old_receipt)
                archive = runner.archive_existing_summary(fixture.feature, role, stage)
                (archive / "manual-history-note.md").write_bytes(b"Preserve this independent human history.\n")
                before = self.file_tree(fixture.feature)
                second = runner.archive_existing_summary(fixture.feature, role, stage)
                self.assertEqual(second, archive)
                self.assertEqual(self.file_tree(fixture.feature), before)
                self.assert_snapshot(fixture, stage, original, old_receipt)

    def test_existing_snapshot_conflicts_or_damage_reject_dispatch_without_writes(self):
        for mode, stage in COMBINATIONS:
            for corruption in ("body", "receipt", "metadata", "missing-body", "missing-receipt",
                               "missing-metadata", "body-directory", "archive-file"):
                with self.subTest(mode=mode, stage=stage, corruption=corruption):
                    fixture, runner = self.fixture(mode, stage)
                    role, output, receipt = self.paths(fixture, stage)
                    output.write_bytes(b"# Original\n")
                    receipt.write_bytes(b"{Raw old receipt}\n")
                    archive = runner.archive_existing_summary(fixture.feature, role, stage)
                    name = {"body": output.name, "receipt": receipt.name, "metadata": "archive.json",
                            "missing-body": output.name, "missing-receipt": receipt.name,
                            "missing-metadata": "archive.json", "body-directory": output.name}.get(corruption)
                    if corruption == "archive-file":
                        shutil.rmtree(archive)
                        archive.write_bytes(b"Human history at an occupied archive path\n")
                    elif corruption.startswith("missing-"):
                        (archive / name).unlink()
                    elif corruption == "body-directory":
                        (archive / name).unlink()
                        (archive / name).mkdir()
                    else:
                        (archive / name).write_bytes(b"Different human historical content\n")
                    before = self.file_tree(fixture.feature)
                    called = []

                    def forbidden(command, **kwargs):
                        called.append(command)
                        raise AssertionError("Damaged snapshot permitted AI dispatch")

                    with self.assertRaises(SystemExit):
                        self.invoke(fixture, mode, stage, forbidden)
                    self.assertEqual(called, [])
                    self.assertEqual(self.file_tree(fixture.feature), before)

    def test_snapshot_symlink_and_source_directory_reject_dispatch(self):
        for mode, stage in COMBINATIONS:
            for invalid_path in ("snapshot-symlink", "source-directory"):
                with self.subTest(mode=mode, stage=stage, invalid_path=invalid_path):
                    fixture, runner = self.fixture(mode, stage)
                    role, output, _ = self.paths(fixture, stage)
                    original = b"# Original\n"
                    output.write_bytes(original)
                    if invalid_path == "snapshot-symlink":
                        archive = runner.archive_existing_summary(fixture.feature, role, stage)
                        (archive / output.name).unlink()
                        (archive / output.name).symlink_to(output)
                    else:
                        output.unlink()
                        output.mkdir()
                    before = self.file_tree(fixture.feature)
                    called = []

                    def forbidden(command, **kwargs):
                        called.append(command)
                        raise AssertionError("Invalid path permitted AI dispatch")

                    with self.assertRaises(SystemExit):
                        self.invoke(fixture, mode, stage, forbidden)
                    self.assertEqual(called, [])
                    self.assertEqual(self.file_tree(fixture.feature), before)

    def test_snapshot_absent_receipt_cannot_become_present(self):
        for mode, stage in COMBINATIONS:
            with self.subTest(mode=mode, stage=stage):
                fixture, runner = self.fixture(mode, stage)
                role, output, receipt = self.paths(fixture, stage)
                output.write_bytes(b"# Original with no receipt\n")
                archive = runner.archive_existing_summary(fixture.feature, role, stage)
                (archive / receipt.name).write_bytes(b"Human receipt contradicts the archived absence.\n")
                before = self.file_tree(fixture.feature)
                called = []

                def forbidden(command, **kwargs):
                    called.append(command)
                    raise AssertionError("Contradictory archive presence permitted AI dispatch")

                with self.assertRaises(SystemExit):
                    self.invoke(fixture, mode, stage, forbidden)
                self.assertEqual(called, [])
                self.assertEqual(self.file_tree(fixture.feature), before)

    def test_snapshot_modification_is_a_protected_write(self):
        for mode, stage in COMBINATIONS:
            with self.subTest(mode=mode, stage=stage):
                fixture, _ = self.fixture(mode, stage)
                _, output, receipt = self.paths(fixture, stage)
                original = b"# Protected original\n"
                output.write_bytes(original)

                def invalid_agent(command, **kwargs):
                    archive = self.assert_snapshot(fixture, stage, original)
                    (archive / output.name).write_bytes(b"SIMULATION ONLY: invalid history change\n")
                    return self.summary_agent(fixture, stage)(command, **kwargs)

                with self.assertRaises(SystemExit):
                    self.invoke(fixture, mode, stage, invalid_agent)
                self.assertFalse(receipt.exists())

    def test_changed_inputs_keep_original_backup_without_accepting_new_summary(self):
        for mode, stage in COMBINATIONS:
            with self.subTest(mode=mode, stage=stage):
                fixture, runner = self.fixture(mode, stage)
                _, output, receipt = self.paths(fixture, stage)
                original = b"# Original before input drift\n"
                output.write_bytes(original)
                input_path = output.parent / ("handoff.json" if stage == "handoff" else "test-results.json")

                def invalid_agent(command, **kwargs):
                    record = runner.read_json(input_path)
                    if stage == "handoff":
                        record["version"] = "SIM-v2"
                    else:
                        record["batch_id"] = "SIM-new-batch"
                    runner.write_json(input_path, record)
                    return self.summary_agent(fixture, stage)(command, **kwargs)

                with self.assertRaises(SystemExit):
                    self.invoke(fixture, mode, stage, invalid_agent)
                self.assert_snapshot(fixture, stage, original)
                self.assertFalse(receipt.exists())

    def test_preview_preserves_entire_tree_and_creates_no_snapshots(self):
        for mode, stage in COMBINATIONS:
            with self.subTest(mode=mode, stage=stage):
                fixture, _ = self.fixture(mode, stage)
                _, output, receipt = self.paths(fixture, stage)
                output.write_bytes(b"# Human original\r\n")
                receipt.write_bytes(b"{Malformed existing receipt}\r\n")
                before = self.file_tree(fixture.feature)
                result, dispatch, _ = self.invoke(fixture, mode, stage, execute=False)
                self.assertEqual(result, 0)
                dispatch.assert_not_called()
                self.assertEqual(self.file_tree(fixture.feature), before)

    def test_failed_atomic_publish_does_not_dispatch_or_leave_partial_archive(self):
        for mode, stage in COMBINATIONS:
            with self.subTest(mode=mode, stage=stage):
                fixture, runner = self.fixture(mode, stage)
                role, output, receipt = self.paths(fixture, stage)
                original = b"# Original before archive commit failure\n"
                output.write_bytes(original)
                called = []

                def forbidden(command, **kwargs):
                    called.append(command)
                    raise AssertionError("Failed backup commit permitted AI dispatch")

                with patch.object(runner.os, "rename", side_effect=OSError("Offline simulated rename failure")):
                    with self.assertRaises(SystemExit):
                        self.invoke(fixture, mode, stage, forbidden)
                self.assertEqual(called, [])
                self.assertEqual(output.read_bytes(), original)
                self.assertFalse(receipt.exists())
                history = fixture.feature / role / "verification/history/summary-attempts"
                self.assertEqual(list(history.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
