"""Exercise contract generation, confirmation and review gates without AI."""

import json
import subprocess
from unittest.mock import patch

from test_gates import LEGACY, OPENAPI_FIXTURE, SIMULATION, StrictFixture, runner, workflow_inputs


REVIEWERS = ("--reviewer", "frontend=Fixture frontend", "--reviewer", "backend=Fixture backend")


class OpenAPIWorkflowTests(StrictFixture):
    def no_dispatch(self, *args, **kwargs):
        self.fail("Invalid or read-only contracts must not dispatch AI")

    def nested_reference_contract(self, location, reference):
        media_type = {
            "schema": {"type": "object", "properties": {"file": {"type": "string"}}},
        }
        if location == "encoding_header":
            media_type["encoding"] = {"file": {"headers": {"X-Upload": {"$ref": reference}}}}
        elif location == "encoding_header_schema":
            media_type["encoding"] = {"file": {"headers": {"X-Upload": {"schema": {"$ref": reference}}}}}
        elif location == "content_schema":
            media_type["schema"]["properties"]["payload"] = {
                "type": "string", "contentMediaType": "application/json",
                "contentSchema": {"$ref": reference},
            }
        else:
            raise AssertionError(f"Unknown reference fixture location: {location}")
        return {
            "openapi": "3.1.0", "info": {"title": SIMULATION, "version": "SIM-v1"},
            "paths": {"/upload": {"post": {
                "operationId": "simulateUpload",
                "requestBody": {"content": {"multipart/form-data": media_type}},
                "responses": {"200": {"description": SIMULATION}},
            }}},
        }

    def mark_legacy(self):
        self.write_root(LEGACY, json.dumps({"schema_version": "1.0", "feature_directories": ["specs/001-strict"]}))

    def no_http(self):
        (self.feature / "contracts/openapi.yaml").unlink()
        self.write("contracts/dubbo.md", "# SIMULATION ONLY Dubbo contract\nInterface, method, payload and errors.")
        self.write_json("contracts/http-not-applicable.json", {
            "schema_version": "1.0", "reason": "SIMULATION ONLY Dubbo-only change.",
            "alternative_contracts": ["dubbo.md"],
        })

    def test_valid_yaml_confirmation_records_real_current_fingerprint_without_ai(self):
        result, dispatch, _ = self.invoke("accept-contracts", extra=REVIEWERS, agent=self.no_dispatch)
        self.assertEqual(result, 0)
        dispatch.assert_not_called()
        receipt = runner.read_json(self.feature / runner.RECEIPT)
        self.assertEqual(receipt["files"]["contracts/openapi.yaml"], runner.gates.input_digest(self.feature / "contracts/openapi.yaml"))
        self.assertEqual(receipt["reviewers"]["frontend"], "Fixture frontend")

    def test_missing_strict_yaml_cannot_confirm_or_plan(self):
        (self.feature / "contracts/openapi.yaml").unlink()
        original = (self.feature / runner.RECEIPT).read_bytes()
        self.rejected("accept-contracts", extra=REVIEWERS, agent=self.no_dispatch)
        self.rejected("plan", "backend", agent=self.no_dispatch)
        self.assertEqual((self.feature / runner.RECEIPT).read_bytes(), original)

    def test_contract_preview_can_repair_missing_outputs_without_writes(self):
        (self.feature / "contracts/openapi.yaml").unlink()
        before = {str(p.relative_to(self.feature)): p.read_bytes() for p in self.feature.rglob("*") if p.is_file()}
        result, dispatch, _ = self.invoke("contracts", agent=self.no_dispatch, execute=False)
        self.assertEqual(result, 0)
        dispatch.assert_not_called()
        self.assertEqual(before, {str(p.relative_to(self.feature)): p.read_bytes() for p in self.feature.rglob("*") if p.is_file()})

    def test_contract_dispatch_gets_yaml_template_and_independent_identity(self):
        def simulated(command, **kwargs):
            inputs = workflow_inputs(command)
            self.assertIn("openapi: 3.1.0", inputs["template_content"])
            self.assertIn("contracts/openapi.yaml", inputs["template_content"])
            identity = json.loads(inputs["template_identity"])
            self.assertEqual(identity["version"], "0.4.4")
            self.assertIn("templates/common/openapi.yaml", identity["sources"])
            return subprocess.CompletedProcess(command, 0)

        original = (self.feature / runner.RECEIPT).read_bytes()
        result, dispatch, output = self.invoke("contracts", agent=simulated)
        self.assertEqual(result, 0, output)
        self.assertEqual(dispatch.call_count, 1)
        self.assertEqual((self.feature / runner.RECEIPT).read_bytes(), original)
        self.assertEqual(runner.template_identity("plan", "backend")["version"], "0.4.2")

    def test_zero_exit_cannot_pass_missing_or_malformed_generated_yaml(self):
        for content in (None, "openapi: [", "openapi: 3.1.0\ninfo: {}\npaths: {}\n"):
            with self.subTest(content=content):
                self.write("contracts/openapi.yaml", OPENAPI_FIXTURE)
                original = (self.feature / runner.RECEIPT).read_bytes()

                def simulated(command, **kwargs):
                    if content is None:
                        (self.feature / "contracts/openapi.yaml").unlink()
                    else:
                        self.write("contracts/openapi.yaml", content)
                    return subprocess.CompletedProcess(command, 0)

                self.rejected("contracts", agent=simulated)
                self.assertEqual((self.feature / runner.RECEIPT).read_bytes(), original)

    def test_malformed_yaml_rejects_confirmation_preview_without_writes(self):
        self.write("contracts/openapi.yaml", "openapi: [")
        original = (self.feature / runner.RECEIPT).read_bytes()
        with self.assertRaises(SystemExit):
            self.invoke("accept-contracts", extra=REVIEWERS, agent=self.no_dispatch, execute=False)
        self.assertEqual((self.feature / runner.RECEIPT).read_bytes(), original)

    def test_forged_matching_receipt_cannot_bypass_invalid_openapi(self):
        self.write("contracts/openapi.yaml", "openapi: [")
        forged = runner.read_json(self.feature / runner.RECEIPT)
        forged["files"] = {str(p.relative_to(self.feature)): runner.digest(p)
                           for p in (self.feature / "spec.md", self.feature / "coordination.md",
                                     self.feature / "contracts/README.md", self.feature / "contracts/openapi.yaml")}
        self.write_json(runner.RECEIPT, forged)
        self.rejected("plan", "backend", agent=self.no_dispatch)
        self.rejected("implement", "backend", ("--tasks", "T001"), agent=self.no_dispatch)

    def test_role_stage_cannot_change_confirmed_openapi(self):
        original = (self.feature / "contracts/openapi.yaml").read_bytes()
        approval = (self.feature / runner.RECEIPT).read_bytes()

        def tamper(command, **kwargs):
            self.write("contracts/openapi.yaml", OPENAPI_FIXTURE.replace("SIM-v1", "SIM-v2"))
            return subprocess.CompletedProcess(command, 0)

        self.rejected("plan", "backend", agent=tamper)
        self.assertEqual((self.feature / runner.RECEIPT).read_bytes(), approval)
        (self.feature / "contracts/openapi.yaml").write_bytes(original)
        runner.accepted_fingerprint(self.feature)

    def test_yaml_edit_invalidates_confirmation_and_passing_role_team_reviews(self):
        self.approve()
        self.write("contracts/openapi.yaml", OPENAPI_FIXTURE.replace("SIM-v1", "SIM-v2"))
        with self.assertRaises(ValueError):
            runner.accepted_fingerprint(self.feature)
        self.rejected("implement", "backend", ("--tasks", "T001"), agent=self.no_dispatch)
        self.invoke("accept-contracts", extra=REVIEWERS, agent=self.no_dispatch)
        with self.assertRaises(ValueError):
            runner.current_review(self.feature, "backend")
        with self.assertRaises(ValueError):
            runner.current_review(self.feature, "team")

    def test_local_component_edit_is_bound_and_invalidates_approval(self):
        self.write("contracts/components.yaml", "type: object\nproperties:\n  value:\n    type: string\n")
        self.write("contracts/openapi.yaml", OPENAPI_FIXTURE + "components:\n  schemas:\n    Approval:\n      $ref: './components.yaml'\n")
        self.invoke("accept-contracts", extra=REVIEWERS, agent=self.no_dispatch)
        self.assertIn("contracts/components.yaml", runner.accepted_fingerprint(self.feature))
        self.write("contracts/components.yaml", "type: object\nproperties:\n  value:\n    type: integer\n")
        with self.assertRaises(ValueError):
            runner.accepted_fingerprint(self.feature)

    def test_explicit_non_http_contract_can_be_confirmed_without_fake_api(self):
        self.no_http()
        result, dispatch, _ = self.invoke("accept-contracts", extra=REVIEWERS, agent=self.no_dispatch)
        self.assertEqual(result, 0)
        dispatch.assert_not_called()
        current = runner.accepted_fingerprint(self.feature)
        self.assertIn("contracts/http-not-applicable.json", current)
        self.assertIn("contracts/dubbo.md", current)
        self.assertNotIn("contracts/openapi.yaml", current)

    def test_non_http_declaration_cannot_hide_coexisting_http_yaml(self):
        self.no_http()
        self.write("contracts/openapi.yaml", OPENAPI_FIXTURE)
        self.rejected("accept-contracts", extra=REVIEWERS, agent=self.no_dispatch)

    def test_legacy_markdown_acceptance_remains_compatible(self):
        self.mark_legacy()
        (self.feature / "contracts/openapi.yaml").unlink()
        result, dispatch, _ = self.invoke("accept-contracts", extra=REVIEWERS, agent=self.no_dispatch)
        self.assertEqual(result, 0)
        dispatch.assert_not_called()
        runner.accepted_fingerprint(self.feature)

    def test_legacy_opted_yaml_is_still_validated(self):
        self.mark_legacy()
        self.write("contracts/openapi.yaml", "openapi: [")
        self.rejected("accept-contracts", extra=REVIEWERS, agent=self.no_dispatch)

    def test_legacy_new_contract_generation_cannot_return_only_markdown(self):
        self.mark_legacy()

        def simulated(command, **kwargs):
            (self.feature / "contracts/openapi.yaml").unlink()
            return subprocess.CompletedProcess(command, 0)

        self.rejected("contracts", agent=simulated)

    def test_no_http_declaration_rejects_blank_reason_and_missing_evidence(self):
        self.no_http()
        original = runner.read_json(self.feature / "contracts/http-not-applicable.json")
        for update in ({"reason": " "}, {"alternative_contracts": []}, {"alternative_contracts": ["missing.md"]},
                       {"alternative_contracts": ["README.md"]}, {"alternative_contracts": ["approval.json"]}):
            with self.subTest(update=update):
                self.write_json("contracts/http-not-applicable.json", dict(original, **update))
                self.rejected("accept-contracts", extra=REVIEWERS, agent=self.no_dispatch)

    def test_missing_yaml_dependency_fails_closed_and_keeps_confirmation(self):
        original = (self.feature / runner.RECEIPT).read_bytes()
        real_import = __import__

        def missing(name, *args, **kwargs):
            if name == "yaml":
                raise ImportError("SIMULATION ONLY missing PyYAML")
            return real_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=missing):
            self.rejected("accept-contracts", extra=REVIEWERS, agent=self.no_dispatch)
        self.assertEqual((self.feature / runner.RECEIPT).read_bytes(), original)

    def test_nested_bad_references_cannot_register_confirmation_in_either_mode(self):
        self.write_root("outside.yaml", "type: string\n")
        self.write_json("contracts/components.yaml", {"Schema": {"type": "string"}})
        previous = (self.feature / runner.RECEIPT).read_bytes()
        for mode in ("strict", "legacy"):
            if mode == "legacy":
                self.mark_legacy()
            for location in ("encoding_header", "encoding_header_schema", "content_schema"):
                for reference in ("missing.yaml", "https://example.invalid/component.yaml",
                                  "../outside.yaml", "components.yaml#/Missing"):
                    with self.subTest(mode=mode, location=location, reference=reference):
                        self.write_json("contracts/openapi.yaml", self.nested_reference_contract(location, reference))
                        self.rejected("accept-contracts", extra=REVIEWERS, agent=self.no_dispatch)
                        self.assertEqual((self.feature / runner.RECEIPT).read_bytes(), previous)

    def test_nested_valid_local_references_are_confirmed_and_bound(self):
        for location in ("encoding_header", "encoding_header_schema", "content_schema"):
            with self.subTest(location=location):
                self.write_json("contracts/components.yaml", {
                    "Header": {"description": SIMULATION, "schema": {"type": "string"}},
                    "Schema": {"type": "object", "properties": {"id": {"type": "string"}}},
                })
                target = "Header" if location == "encoding_header" else "Schema"
                document = self.nested_reference_contract(location, f"components.yaml#/{target}")
                self.write_json("contracts/openapi.yaml", document)
                code, dispatch, output = self.invoke("accept-contracts", extra=REVIEWERS, agent=self.no_dispatch)
                self.assertEqual(code, 0, output)
                dispatch.assert_not_called()
                current = runner.accepted_fingerprint(self.feature)
                self.assertEqual(current["contracts/components.yaml"], runner.gates.input_digest(self.feature / "contracts/components.yaml"))
                self.write_json("contracts/components.yaml", {
                    "Header": {"description": SIMULATION, "schema": {"type": "integer"}},
                    "Schema": {"type": "object", "properties": {"id": {"type": "integer"}}},
                })
                with self.assertRaises(ValueError):
                    runner.accepted_fingerprint(self.feature)

    def test_nested_bad_references_reject_confirmation_preview_without_writes(self):
        for location in ("encoding_header", "content_schema"):
            with self.subTest(location=location):
                self.write_json("contracts/openapi.yaml", self.nested_reference_contract(location, "missing.yaml"))
                before = {str(p.relative_to(self.feature)): p.read_bytes()
                          for p in self.feature.rglob("*") if p.is_file()}
                with self.assertRaises(SystemExit):
                    self.invoke("accept-contracts", extra=REVIEWERS, agent=self.no_dispatch, execute=False)
                self.assertEqual(before, {str(p.relative_to(self.feature)): p.read_bytes()
                                          for p in self.feature.rglob("*") if p.is_file()})

    def test_zero_exit_cannot_pass_nested_bad_generated_references(self):
        for location in ("encoding_header", "content_schema"):
            with self.subTest(location=location):
                self.write("contracts/openapi.yaml", OPENAPI_FIXTURE)
                previous = (self.feature / runner.RECEIPT).read_bytes()

                def invalid_generation(command, **kwargs):
                    self.write_json("contracts/openapi.yaml", self.nested_reference_contract(location, "missing.yaml"))
                    return subprocess.CompletedProcess(command, 0)

                self.rejected("contracts", agent=invalid_generation)
                self.assertEqual((self.feature / runner.RECEIPT).read_bytes(), previous)

    def test_forged_matching_confirmation_cannot_hide_nested_bad_reference(self):
        self.write_json("contracts/openapi.yaml", self.nested_reference_contract("encoding_header", "missing.yaml"))
        forged = runner.read_json(self.feature / runner.RECEIPT)
        forged["files"] = {str(p.relative_to(self.feature)): runner.digest(p)
                           for p in (self.feature / "spec.md", self.feature / "coordination.md", self.feature / "contracts/README.md",
                                     self.feature / "contracts/openapi.yaml")}
        self.write_json(runner.RECEIPT, forged)
        self.rejected("plan", "backend", agent=self.no_dispatch)
        self.rejected("implement", "backend", ("--tasks", "T001"), agent=self.no_dispatch)
