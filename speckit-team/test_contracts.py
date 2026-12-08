"""Offline contract validation, applicability, reference and no-write checks."""

import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contracts
import yaml


SPEC = {"openapi": "3.1.0", "info": {"title": "Team interface", "version": "1.0.0"},
        "paths": {"/items/{id}": {"get": {
            "operationId": "getItem", "parameters": [{"name": "id", "in": "path", "required": True,
                                                       "schema": {"type": "string"}}],
            "responses": {"200": {"description": "Found", "content": {"application/json": {
                "schema": {"$ref": "#/components/schemas/Item"}}}}}}}},
        "components": {"schemas": {"Item": {"type": "object", "properties": {"id": {"type": "string"}},
                                               "required": ["id"]}}}}


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="team-contract-validation-")
        self.feature = Path(self.temp.name) / "feature"
        self.directory = self.feature / "contracts"
        self.directory.mkdir(parents=True)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, relative, value):
        target = self.directory / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(value, str):
            target.write_text(value, encoding="utf-8")
        else:
            target.write_text(yaml.safe_dump(value, sort_keys=False), encoding="utf-8")
        return target

    def spec(self, value=None):
        return self.write("openapi.yaml", copy.deepcopy(SPEC) if value is None else value)

    def validate(self, required=True):
        return contracts.validate_contracts(self.feature, required=required)

    def external_schema(self, reference="schemas/item.yaml"):
        value = copy.deepcopy(SPEC)
        value["components"]["schemas"]["Item"] = {"$ref": reference}
        self.spec(value)
        return value

    def na(self, **changes):
        value = {"schema_version": "1.0", "reason": "Only a Dubbo interface changes",
                 "alternative_contracts": ["dubbo.md"]}
        value.update(changes)
        (self.directory / "http-not-applicable.json").write_text(json.dumps(value), encoding="utf-8")
        return value

    def test_valid_openapi_returns_fingerprint_and_writes_nothing(self):
        target = self.spec()
        before = {str(p.relative_to(self.feature)): p.read_bytes() for p in self.feature.rglob("*") if p.is_file()}
        result = self.validate()
        self.assertEqual(result, {"contracts/openapi.yaml": hashlib.sha256(target.read_bytes()).hexdigest()})
        self.assertEqual(before, {str(p.relative_to(self.feature)): p.read_bytes() for p in self.feature.rglob("*") if p.is_file()})

    def test_legacy_markdown_remains_accepted_without_dependencies(self):
        self.write("README.md", "Existing shared Markdown contract")
        with patch.object(contracts, "_dependencies", side_effect=AssertionError("must not import dependencies")):
            self.assertEqual(self.validate(required=False), {})

    def test_required_missing_openapi_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "缺少 contracts/openapi.yaml"):
            self.validate()

    def test_existing_openapi_checked_in_legacy_mode(self):
        self.spec({"openapi": "3.1.0", "paths": {}})
        with self.assertRaisesRegex(ValueError, "规范校验"):
            self.validate(required=False)

    def test_supports_30_and_31_patch_versions(self):
        for version in ("3.0.0", "3.0.3", "3.1.0", "3.1.1", "3.1.2"):
            with self.subTest(version=version):
                value = copy.deepcopy(SPEC)
                value["openapi"] = version
                self.spec(value)
                self.validate()

    def test_unsupported_versions_are_rejected(self):
        for version in ("2.0", "3.2.0", "3.1", "3.1.0-extra", 3.1):
            with self.subTest(version=version):
                value = copy.deepcopy(SPEC)
                value["openapi"] = version
                self.spec(value)
                with self.assertRaisesRegex(ValueError, "3.0.x / 3.1.x"):
                    self.validate()

    def test_duplicate_yaml_keys_rejected(self):
        self.spec("openapi: 3.1.0\ninfo: {title: A, title: B, version: '1'}\npaths: {}\n")
        with self.assertRaisesRegex(ValueError, "重复字段"):
            self.validate()

    def test_bad_yaml_rejected(self):
        self.spec("openapi: [\n")
        with self.assertRaisesRegex(ValueError, "无法读取"):
            self.validate()

    def test_numeric_response_keys_rejected_with_explanation(self):
        self.spec("openapi: 3.1.0\ninfo: {title: A, version: '1'}\npaths: {/a: {get: {responses: {200: {description: OK}}}}}\n")
        with self.assertRaisesRegex(ValueError, "状态码请加引号"):
            self.validate()

    def test_non_json_yaml_values_rejected(self):
        for suffix in ("x-date: 2026-10-10\n", "x-values: !!set {a: null}\n", "x-number: .inf\n"):
            with self.subTest(suffix=suffix):
                self.spec(yaml.safe_dump(SPEC) + suffix)
                with self.assertRaisesRegex(ValueError, "JSON 数据类型"):
                    self.validate()

    def test_yaml_alias_cycles_rejected(self):
        self.spec("openapi: 3.1.0\ninfo: {title: A, version: '1'}\npaths: {}\nx-cycle: &cycle {value: *cycle}\n")
        with self.assertRaisesRegex(ValueError, "循环别名|recursive node"):
            self.validate()

    def test_local_external_schema_hashed(self):
        self.external_schema()
        target = self.write("schemas/item.yaml", {"type": "object", "properties": {"id": {"type": "integer"}}})
        result = self.validate()
        self.assertEqual(result["contracts/schemas/item.yaml"], hashlib.sha256(target.read_bytes()).hexdigest())

    def test_external_json_schema_supported(self):
        self.external_schema("schemas/item.json")
        self.write("schemas/item.json", '{"type":"integer"}')
        self.assertIn("contracts/schemas/item.json", self.validate())

    def test_external_json_must_use_actual_json_syntax(self):
        self.external_schema("schemas/item.json")
        self.write("schemas/item.json", "type: integer\n")
        with self.assertRaisesRegex(ValueError, "无法读取"):
            self.validate()

    def test_external_markdown_reference_rejected(self):
        self.external_schema("schemas/item.md")
        self.write("schemas/item.md", "type: integer\n")
        with self.assertRaisesRegex(ValueError, "仅支持 YAML / JSON"):
            self.validate()

    def test_external_schema_invalid_type_rejected(self):
        self.external_schema()
        self.write("schemas/item.yaml", {"type": "invented-type"})
        with self.assertRaisesRegex(ValueError, "规范校验"):
            self.validate()

    def test_external_schema_invalid_nested_schema_rejected(self):
        self.external_schema()
        self.write("schemas/item.yaml", {"type": "object", "additionalProperties": {"type": "invented-type"}})
        with self.assertRaisesRegex(ValueError, "规范校验"):
            self.validate()

    def test_external_schema_invalid_default_rejected(self):
        self.external_schema()
        self.write("schemas/item.yaml", {"type": "integer", "default": "wrong-type"})
        with self.assertRaisesRegex(ValueError, "规范校验"):
            self.validate()

    def test_nested_external_reference_preserves_original_base(self):
        self.external_schema("responses/ok.yaml#/content/application~1json/schema")
        self.write("responses/ok.yaml", {"description": "Found", "content": {"application/json": {"schema": {
            "type": "object", "properties": {"id": {"$ref": "../schemas/id.yaml"}}}}}})
        self.write("schemas/id.yaml", {"type": "integer"})
        result = self.validate()
        self.assertEqual(set(result), {"contracts/openapi.yaml", "contracts/responses/ok.yaml", "contracts/schemas/id.yaml"})

    def test_external_response_structure_checked(self):
        value = copy.deepcopy(SPEC)
        value["paths"]["/items/{id}"]["get"]["responses"]["200"] = {"$ref": "responses/ok.yaml"}
        self.spec(value)
        self.write("responses/ok.yaml", {"description": 123})
        with self.assertRaisesRegex(ValueError, "规范校验"):
            self.validate()

    def test_references_in_forbidden_openapi_positions_rejected(self):
        for location in ("root", "info", "operation"):
            for version in ("3.0.3", "3.1.0"):
                with self.subTest(location=location, version=version):
                    value = copy.deepcopy(SPEC)
                    value["openapi"] = version
                    if location == "root":
                        value["$ref"] = "#/x-target"
                        value["x-target"] = {"openapi": version, "info": value["info"], "paths": {}}
                    elif location == "info":
                        value["x-info"] = value["info"]
                        value["info"] = {"$ref": "#/x-info"}
                    else:
                        value["x-op"] = value["paths"]["/items/{id}"]["get"]
                        value["paths"]["/items/{id}"]["get"] = {"$ref": "#/x-op"}
                    self.spec(value)
                    with self.assertRaisesRegex(ValueError, "规范校验"):
                        self.validate()

    def test_local_discriminator_reference_target_schema_checked(self):
        value = copy.deepcopy(SPEC)
        value["components"]["schemas"]["Item"]["discriminator"] = {
            "propertyName": "kind", "mapping": {"item": "schemas/item.yaml"}}
        self.spec(value)
        self.write("schemas/item.yaml", {"type": "invented-type"})
        with self.assertRaisesRegex(ValueError, "规范校验"):
            self.validate()

    def test_discriminator_real_component_name_supported(self):
        value = copy.deepcopy(SPEC)
        value["components"]["schemas"]["Item"]["discriminator"] = {
            "propertyName": "kind", "mapping": {"item": "Item"}}
        self.spec(value)
        self.validate()

    def test_discriminator_component_name_with_file_extension_is_not_fetched(self):
        value = copy.deepcopy(SPEC)
        value["components"]["schemas"]["item.yaml"] = {"type": "string"}
        value["components"]["schemas"]["Item"]["discriminator"] = {
            "propertyName": "kind", "mapping": {"item": "item.yaml"}}
        self.spec(value)
        self.assertEqual(set(self.validate()), {"contracts/openapi.yaml"})

    def test_discriminator_missing_component_or_file_is_rejected(self):
        value = copy.deepcopy(SPEC)
        value["components"]["schemas"]["Item"]["discriminator"] = {
            "propertyName": "kind", "mapping": {"item": "UnknownSchema"}}
        self.spec(value)
        with self.assertRaisesRegex(ValueError, "缺少非空文件"):
            self.validate()

    def test_30_reference_and_schema_siblings_are_ignored(self):
        value = copy.deepcopy(SPEC)
        value["openapi"] = "3.0.3"
        value["components"]["responses"] = {"Ok": {"description": "Valid target"}}
        value["paths"]["/items/{id}"]["get"]["responses"]["200"] = {
            "$ref": "#/components/responses/Ok", "description": 7,
            "content": {"application/json": {"schema": {"type": "invalid-ignored-schema"}}}}
        value["components"]["schemas"]["Real"] = {"type": "string"}
        value["components"]["schemas"]["Item"] = {"$ref": "#/components/schemas/Real", "type": "invalid-ignored-type"}
        self.spec(value)
        self.validate()

    def test_31_reference_summary_and_description_override_supported(self):
        value = copy.deepcopy(SPEC)
        value["components"]["responses"] = {"Ok": {"description": "Original"}}
        value["paths"]["/items/{id}"]["get"]["responses"]["200"] = {
            "$ref": "#/components/responses/Ok", "description": "Current description"}
        self.spec(value)
        self.validate()

    def test_31_reference_extra_fields_are_rejected(self):
        value = copy.deepcopy(SPEC)
        value["components"]["responses"] = {"Ok": {"description": "Original"}}
        value["paths"]["/items/{id}"]["get"]["responses"]["200"] = {
            "$ref": "#/components/responses/Ok", "content": {"application/json": {"schema": {"type": "string"}}}}
        self.spec(value)
        with self.assertRaisesRegex(ValueError, "规范校验"):
            self.validate()

    def test_31_schema_siblings_retain_constraints(self):
        value = copy.deepcopy(SPEC)
        value["components"]["schemas"]["Real"] = {"type": "string"}
        value["components"]["schemas"]["Item"] = {"$ref": "#/components/schemas/Real", "minLength": 2, "default": "a"}
        self.spec(value)
        with self.assertRaisesRegex(ValueError, "规范校验"):
            self.validate()

    def test_pathitem_reference_local_operations_preserved_in_both_versions(self):
        for version in ("3.0.3", "3.1.0"):
            with self.subTest(version=version):
                value = copy.deepcopy(SPEC)
                value["openapi"] = version
                value["paths"] = {"/items": {
                    "$ref": "paths.yaml#/items", "put": {"operationId": "putItem", "responses": {"200": {"description": "Saved"}}}}
                }
                value["components"]["links"] = {"save": {"operationId": "putItem"}}
                self.spec(value)
                self.write("paths.yaml", {"items": {"get": {"operationId": "getItems", "responses": {"200": {"description": "Found"}}}}})
                self.validate()

    def test_pathitem_reference_ambiguous_overlap_rejected(self):
        value = copy.deepcopy(SPEC)
        value["paths"]["/items/{id}"] = {"$ref": "paths.yaml#/items", "get": {"responses": {"200": {"description": "Override"}}}}
        self.spec(value)
        self.write("paths.yaml", {"items": {"get": {"responses": {"200": {"description": "Original"}}}}})
        with self.assertRaisesRegex(ValueError, "合并歧义"):
            self.validate()

    def test_link_operationref_points_to_actual_inline_operation(self):
        value = copy.deepcopy(SPEC)
        value["components"]["links"] = {"item": {"operationRef": "#/paths/~1items~1{id}/get"}}
        self.spec(value)
        self.validate()

    def test_link_operationref_points_to_used_external_pathitem_operation(self):
        value = copy.deepcopy(SPEC)
        value["paths"] = {"/items": {"$ref": "paths.yaml#/items"}}
        value["components"]["links"] = {"item": {"operationRef": "paths.yaml#/items/get"}}
        self.spec(value)
        self.write("paths.yaml", {"items": {"get": {"operationId": "getItems", "responses": {"200": {"description": "Found"}}}}})
        self.validate()

    def test_external_pathitem_cannot_clean_an_illegal_operation_reference(self):
        value = copy.deepcopy(SPEC)
        value["paths"] = {"/items": {"$ref": "paths.yaml#/items"}}
        self.spec(value)
        self.write("paths.yaml", {"items": {"get": {"$ref": "operation.json"}}})
        self.write("operation.json", '{"responses":{"200":{"description":"OK"}}}')
        with self.assertRaisesRegex(ValueError, "原始本地引用目标"):
            self.validate()

    def test_external_response_cannot_clean_an_illegal_media_type_reference(self):
        value = copy.deepcopy(SPEC)
        value["paths"]["/items/{id}"]["get"]["responses"]["200"] = {"$ref": "response.yaml"}
        self.spec(value)
        self.write("response.yaml", {"description": "OK", "content": {"application/json": {"$ref": "media.yaml"}}})
        self.write("media.yaml", {"schema": {"type": "string"}})
        with self.assertRaisesRegex(ValueError, "原始本地引用目标"):
            self.validate()

    def test_link_operationref_wrong_type_or_isolated_operation_rejected(self):
        for reference, target in (("#/info/title", None), ("next.json", '{"notAnOperation":"anything"}'),
                                  ("next.json", '{"operationId":"isolated","responses":{"200":{"description":"OK"}}}')):
            with self.subTest(reference=reference, target=target):
                value = copy.deepcopy(SPEC)
                value["components"]["links"] = {"item": {"operationRef": reference}}
                self.spec(value)
                if target is not None:
                    self.write("next.json", target)
                with self.assertRaisesRegex(ValueError, "真实 Operation"):
                    self.validate()

    def test_link_operationid_must_exist_as_actual_operation(self):
        value = copy.deepcopy(SPEC)
        value["components"]["links"] = {"item": {"operationId": "doesNotExist"}}
        value["x-fake-operation"] = {"operationId": "doesNotExist", "responses": {"200": {"description": "Fake"}}}
        self.spec(value)
        with self.assertRaisesRegex(ValueError, "未关联当前真实 Operation"):
            self.validate()

    def test_link_operationref_extension_cannot_pose_as_real_operation(self):
        value = copy.deepcopy(SPEC)
        value["x-fake-operation"] = {"operationId": "fake", "responses": {"200": {"description": "Fake"}}}
        value["components"]["links"] = {"fake": {"operationRef": "#/x-fake-operation"}}
        self.spec(value)
        with self.assertRaisesRegex(ValueError, "真实 Operation"):
            self.validate()

    def test_unused_component_pathitem_does_not_create_real_operation(self):
        value = copy.deepcopy(SPEC)
        value["components"]["pathItems"] = {"Unused": {"get": {"operationId": "unused", "responses": {"200": {"description": "Unused"}}}}}
        value["components"]["links"] = {"unused": {"operationId": "unused"}}
        self.spec(value)
        with self.assertRaisesRegex(ValueError, "真实 Operation"):
            self.validate()

    def test_used_component_pathitem_is_a_real_operation(self):
        value = copy.deepcopy(SPEC)
        value["components"]["pathItems"] = {"Used": value["paths"]["/items/{id}"]}
        value["paths"]["/items/{id}"] = {"$ref": "#/components/pathItems/Used"}
        value["components"]["links"] = {"item": {"operationRef": "#/components/pathItems/Used/get"}}
        self.spec(value)
        self.validate()

    def test_webhook_and_used_callback_operations_can_be_linked(self):
        for source in ("webhook", "callback"):
            with self.subTest(source=source):
                value = copy.deepcopy(SPEC)
                operation = {"operationId": "notifyItem", "responses": {"200": {"description": "Accepted"}}}
                if source == "webhook":
                    value["webhooks"] = {"notify": {"post": operation}}
                else:
                    value["paths"]["/items/{id}"]["get"]["callbacks"] = {"notify": {"{$request.query.callback}": {"post": operation}}}
                value["components"]["links"] = {"notify": {"operationId": "notifyItem"}}
                self.spec(value)
                self.validate()

    def test_duplicate_operationids_in_paths_and_webhooks_rejected(self):
        value = copy.deepcopy(SPEC)
        value["webhooks"] = {"notify": {"post": {"operationId": "getItem", "responses": {"200": {"description": "Accepted"}}}}}
        self.spec(value)
        with self.assertRaisesRegex(ValueError, "operationId 不能重复"):
            self.validate()

    def test_security_requirement_names_must_be_defined(self):
        for owner in ("root", "operation"):
            with self.subTest(owner=owner):
                value = copy.deepcopy(SPEC)
                target = value if owner == "root" else value["paths"]["/items/{id}"]["get"]
                target["security"] = [{"DoesNotExist": []}]
                value["x-securitySchemes"] = {"DoesNotExist": {"type": "http", "scheme": "bearer"}}
                self.spec(value)
                with self.assertRaisesRegex(ValueError, "未定义的 securityScheme"):
                    self.validate()

    def test_declared_security_scheme_with_optional_auth_supported(self):
        value = copy.deepcopy(SPEC)
        value["components"]["securitySchemes"] = {"Bearer": {"type": "http", "scheme": "bearer"}}
        value["security"] = [{}, {"Bearer": []}]
        value["paths"]["/items/{id}"]["get"]["security"] = []
        self.spec(value)
        self.validate()

    def test_external_parameter_structure_checked(self):
        value = copy.deepcopy(SPEC)
        value["paths"]["/items/{id}"]["get"]["parameters"] = [{"$ref": "parameters/id.yaml"}]
        self.spec(value)
        self.write("parameters/id.yaml", {"name": "id", "in": "path", "required": False, "schema": {"type": "string"}})
        with self.assertRaisesRegex(ValueError, "规范校验"):
            self.validate()

    def test_local_recursive_schema_supported(self):
        value = copy.deepcopy(SPEC)
        value["components"]["schemas"]["Item"]["properties"]["children"] = {
            "type": "array", "items": {"$ref": "#/components/schemas/Item"}}
        self.spec(value)
        self.validate()

    def test_file_to_file_recursive_schema_supported(self):
        self.external_schema("schemas/a.yaml")
        self.write("schemas/a.yaml", {"type": "object", "properties": {"child": {"$ref": "b.yaml"}}})
        self.write("schemas/b.yaml", {"type": "object", "properties": {"parent": {"$ref": "a.yaml"}}})
        self.validate()

    def test_non_schema_recursive_references_rejected(self):
        value = copy.deepcopy(SPEC)
        value["paths"]["/items/{id}"] = {"$ref": "paths.yaml#/item"}
        self.spec(value)
        self.write("paths.yaml", {"item": {"$ref": "paths.yaml#/item"}})
        with self.assertRaisesRegex(ValueError, "非 Schema.*循环引用"):
            self.validate()

    def test_json_pointer_escaped_names_supported(self):
        value = copy.deepcopy(SPEC)
        value["components"]["schemas"]["Item"] = {"$ref": "schemas.yaml#/a~1b~0c"}
        self.spec(value)
        self.write("schemas.yaml", {"a/b~c": {"type": "integer"}})
        self.validate()

    def test_json_pointer_array_supported(self):
        self.external_schema("schemas.yaml#/0")
        self.write("schemas.yaml", [{"type": "string"}])
        self.validate()

    def test_missing_reference_file_rejected(self):
        self.external_schema("absent.yaml")
        with self.assertRaisesRegex(ValueError, "缺少非空文件"):
            self.validate()

    def test_bad_pointer_rejected(self):
        for reference in ("#/components/schemas/Absent", "#/components/schemas/a~2b", "#anchor"):
            with self.subTest(reference=reference):
                self.external_schema(reference)
                with self.assertRaisesRegex(ValueError, "JSON Pointer"):
                    self.validate()

    def test_remote_and_absolute_references_rejected_without_network(self):
        for reference in ("https://example.invalid/schema.json", "http://example.invalid/schema.json", "file:///tmp/a.yaml", "/tmp/a.yaml", "//example.invalid/a", "schemas.yaml?key=x", "C:/a.yaml"):
            with self.subTest(reference=reference):
                self.external_schema(reference)
                with patch("socket.socket", side_effect=AssertionError("network forbidden")):
                    with self.assertRaisesRegex(ValueError, "本地文件与 JSON Pointer"):
                        self.validate()

    def test_parent_escape_and_encoded_escape_rejected(self):
        (self.feature / "outside.yaml").write_text("type: string\n")
        for reference in ("../outside.yaml", "%2e%2e/outside.yaml", "%2ftmp/a.yaml"):
            with self.subTest(reference=reference):
                self.external_schema(reference)
                with self.assertRaises(ValueError):
                    self.validate()

    def test_reference_file_symlink_rejected(self):
        self.external_schema("linked.yaml")
        real = self.write("real.yaml", {"type": "integer"})
        (self.directory / "linked.yaml").symlink_to(real)
        with self.assertRaisesRegex(ValueError, "符号链接"):
            self.validate()

    def test_reference_directory_symlink_rejected(self):
        self.external_schema("linked/item.yaml")
        self.write("real/item.yaml", {"type": "integer"})
        (self.directory / "linked").symlink_to(self.directory / "real", target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "符号链接"):
            self.validate()

    def test_contract_directory_symlink_rejected(self):
        self.directory.rmdir()
        real = self.feature / "real"
        real.mkdir()
        self.directory.symlink_to(real, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "符号链接"):
            self.validate()

    def test_schema_resource_and_dynamic_keywords_explicitly_rejected(self):
        for key in sorted(contracts.BLOCKED_SCHEMA_KEYS):
            with self.subTest(key=key):
                value = copy.deepcopy(SPEC)
                value["components"]["schemas"]["Item"][key] = "https://example.invalid/schema"
                self.spec(value)
                with self.assertRaisesRegex(ValueError, "离线接口校验不支持"):
                    self.validate()

    def test_custom_schema_dialects_rejected(self):
        for keyword in ("$schema", "jsonSchemaDialect"):
            with self.subTest(keyword=keyword):
                value = copy.deepcopy(SPEC)
                target = value["components"]["schemas"]["Item"] if keyword == "$schema" else value
                target[keyword] = "https://example.invalid/dialect"
                self.spec(value)
                with self.assertRaisesRegex(ValueError, "dialect|Dialect"):
                    self.validate()

    def test_bad_dialect_shapes_return_clear_validation_errors(self):
        for keyword in ("$schema", "jsonSchemaDialect"):
            with self.subTest(keyword=keyword):
                value = copy.deepcopy(SPEC)
                target = value["components"]["schemas"]["Item"] if keyword == "$schema" else value
                target[keyword] = []
                self.spec(value)
                with self.assertRaisesRegex(ValueError, "dialect|Dialect"):
                    self.validate()

    def test_generated_schema_names_do_not_overwrite_user_components(self):
        value = copy.deepcopy(SPEC)
        value["components"]["schemas"]["__team_validator_external_0"] = {"type": "integer"}
        value["components"]["schemas"]["__team_validator_external_0_"] = {"type": "string"}
        self.spec(value)
        self.validate()

    def test_standard_schema_dialect_supported(self):
        value = copy.deepcopy(SPEC)
        value["components"]["schemas"]["Item"]["$schema"] = "https://json-schema.org/draft/2020-12/schema"
        self.spec(value)
        self.validate()

    def test_real_schema_validation_has_no_network(self):
        self.external_schema("schemas/a.yaml")
        self.write("schemas/a.yaml", {"type": "integer", "default": 1})
        with patch("socket.socket", side_effect=AssertionError("network forbidden")), patch("urllib.request.urlopen", side_effect=AssertionError("network forbidden")), patch("requests.get", side_effect=AssertionError("network forbidden")):
            self.validate()

    def test_missing_dependency_explained(self):
        self.spec()
        import builtins
        original = builtins.__import__
        def missing(name, *args, **kwargs):
            if name == "yaml":
                raise ImportError("test dependency absent")
            return original(name, *args, **kwargs)
        with patch("builtins.__import__", side_effect=missing):
            with self.assertRaisesRegex(ValueError, "requirements.txt"):
                self.validate()

    def test_valid_not_applicable_returns_actual_protocol_inputs(self):
        self.write("dubbo.md", "Actual method, request, response and compatibility definition")
        self.na()
        self.assertEqual(set(self.validate()), {"contracts/http-not-applicable.json", "contracts/dubbo.md"})

    def test_not_applicable_is_checked_in_legacy_mode(self):
        self.na(reason="")
        with self.assertRaisesRegex(ValueError, "非空理由"):
            self.validate(required=False)

    def test_both_openapi_and_not_applicable_rejected(self):
        self.spec()
        self.na()
        with self.assertRaisesRegex(ValueError, "不能同时存在"):
            self.validate()

    def test_not_applicable_bad_shape_or_version_rejected(self):
        for change in ({"schema_version": "2.0"}, {"extra": "x"}):
            with self.subTest(change=change):
                self.na(**change)
                with self.assertRaisesRegex(ValueError, "必须包含"):
                    self.validate()

    def test_not_applicable_missing_empty_or_duplicate_protocol_rejected(self):
        for alternatives in ([], ["missing.md"], ["empty.md"], ["dubbo.md", "dubbo.md"], [""]):
            with self.subTest(alternatives=alternatives):
                self.write("empty.md", "  \n")
                self.write("dubbo.md", "Actual protocol")
                self.na(alternative_contracts=alternatives)
                with self.assertRaises(ValueError):
                    self.validate()

    def test_not_applicable_management_records_cannot_be_alternatives(self):
        for filename in ("approval.json", "gates.json", "http-not-applicable.json", "README.md", "openapi.yaml", "nested/approval.json"):
            with self.subTest(filename=filename):
                if filename != "http-not-applicable.json" and filename != "openapi.yaml":
                    self.write(filename, "A management record")
                self.na(alternative_contracts=[filename])
                with self.assertRaisesRegex(ValueError, "管理记录"):
                    self.validate()

    def test_not_applicable_bad_paths_rejected(self):
        for filename in ("../elsewhere.md", "/tmp/a.md", "a//b.md", "http://example.invalid/a.md", "a\\b.md", "dubbo.md#fragment"):
            with self.subTest(filename=filename):
                self.na(alternative_contracts=[filename])
                with self.assertRaises(ValueError):
                    self.validate()

    def test_not_applicable_symlink_alternative_rejected(self):
        real = self.write("real.md", "Actual contract")
        (self.directory / "dubbo.md").symlink_to(real)
        self.na()
        with self.assertRaisesRegex(ValueError, "符号链接"):
            self.validate()

    def test_not_applicable_duplicate_json_keys_rejected(self):
        (self.directory / "http-not-applicable.json").write_text('{"schema_version":"1.0","reason":"A","reason":"B","alternative_contracts":["dubbo.md"]}')
        with self.assertRaisesRegex(ValueError, "无法读取"):
            self.validate()

    def test_local_external_examples_are_hashed(self):
        value = copy.deepcopy(SPEC)
        media = value["paths"]["/items/{id}"]["get"]["responses"]["200"]["content"]["application/json"]
        media["examples"] = {"item": {"externalValue": "examples/item.json"}}
        self.spec(value)
        self.write("examples/item.json", '{"id":"1"}')
        self.assertIn("contracts/examples/item.json", self.validate())

    def test_remote_example_and_operation_references_rejected(self):
        for field in ("externalValue", "operationRef"):
            with self.subTest(field=field):
                value = copy.deepcopy(SPEC)
                group = "examples" if field == "externalValue" else "links"
                value["components"][group] = {"item": {field: "https://example.invalid/data"}}
                self.spec(value)
                with self.assertRaises(ValueError):
                    self.validate()

    def test_schema_property_names_are_not_reference_keywords(self):
        for name in ("operationRef", "externalValue", "$id", "$ref"):
            with self.subTest(name=name):
                value = copy.deepcopy(SPEC)
                value["components"]["schemas"]["Item"]["properties"][name] = {"type": "string"}
                self.spec(value)
                self.validate()

    def test_schema_literal_payloads_are_not_reference_keywords(self):
        for keyword in ("example", "default"):
            for name in ("operationRef", "externalValue", "$id", "$ref"):
                with self.subTest(keyword=keyword, name=name):
                    value = copy.deepcopy(SPEC)
                    schema = value["components"]["schemas"]["Item"]
                    schema["properties"][name] = {"type": "string"}
                    schema[keyword] = {"id": "1", name: "https://example.invalid/business-literal"}
                    self.spec(value)
                    self.assertEqual(set(self.validate()), {"contracts/openapi.yaml"})

    def test_actual_example_value_is_literal_and_externalvalue_still_checked(self):
        value = copy.deepcopy(SPEC)
        value["components"]["examples"] = {"item": {"value": {"$ref": "https://example.invalid/literal", "$id": "business-id"}}}
        self.spec(value)
        self.validate()
        value["components"]["examples"]["remote"] = {"externalValue": "https://example.invalid/actual-reference"}
        self.spec(value)
        with self.assertRaisesRegex(ValueError, "externalValue"):
            self.validate()

    def test_schema_map_names_are_literal_but_actual_resource_ids_rejected(self):
        value = copy.deepcopy(SPEC)
        value["components"]["schemas"]["Item"]["$defs"] = {"$id": {"type": "string"}}
        value["components"]["schemas"]["Item"]["patternProperties"] = {"operationRef": {"type": "string"}}
        self.spec(value)
        self.validate()
        value["components"]["schemas"]["Item"]["$defs"]["$id"]["$id"] = "https://example.invalid/resource"
        self.spec(value)
        with self.assertRaisesRegex(ValueError, "离线接口校验不支持"):
            self.validate()

    def upload_spec(self, header, version="3.1.0"):
        value = copy.deepcopy(SPEC)
        value["openapi"] = version
        value["paths"] = {"/upload": {"post": {
            "operationId": "uploadItem", "requestBody": {"content": {"multipart/form-data": {
                "schema": {"type": "object", "properties": {"file": {"type": "string"}}},
                "encoding": {"file": {"headers": {"X-Upload": header}}}}}},
            "responses": {"200": {"description": "Uploaded"}}}}}
        return value

    def content_schema_spec(self, child, version="3.1.0"):
        value = copy.deepcopy(SPEC)
        value["openapi"] = version
        value["components"]["schemas"]["Item"]["properties"]["payload"] = {
            "type": "string", "contentMediaType": "application/json", "contentSchema": child}
        return value

    def test_encoding_header_missing_reference_rejected(self):
        self.spec(self.upload_spec({"$ref": "missing-header.yaml"}))
        with self.assertRaisesRegex(ValueError, "缺少非空文件"):
            self.validate()

    def test_content_schema_missing_reference_rejected(self):
        self.spec(self.content_schema_spec({"$ref": "missing-schema.yaml"}))
        with self.assertRaisesRegex(ValueError, "缺少非空文件"):
            self.validate()

    def test_encoding_header_and_its_nested_schema_inputs_are_bound_read_only(self):
        for version in ("3.0.3", "3.1.0"):
            with self.subTest(version=version):
                self.spec(self.upload_spec({"$ref": "headers/upload.yaml"}, version))
                self.write("headers/upload.yaml", {"description": "Upload tag", "schema": {"$ref": "../schemas/tag.yaml"}})
                self.write("schemas/tag.yaml", {"type": "string", "default": "item-upload"})
                before = {str(p.relative_to(self.feature)): p.read_bytes() for p in self.feature.rglob("*") if p.is_file()}
                with patch("socket.socket", side_effect=AssertionError("network forbidden")), patch("urllib.request.urlopen", side_effect=AssertionError("network forbidden")), patch("requests.get", side_effect=AssertionError("network forbidden")):
                    result = self.validate()
                self.assertEqual(set(result), {"contracts/openapi.yaml", "contracts/headers/upload.yaml", "contracts/schemas/tag.yaml"})
                self.assertEqual(before, {str(p.relative_to(self.feature)): p.read_bytes() for p in self.feature.rglob("*") if p.is_file()})

    def test_inline_encoding_header_schema_reference_is_validated(self):
        for version in ("3.0.3", "3.1.0"):
            with self.subTest(version=version):
                self.spec(self.upload_spec({"schema": {"$ref": "tag.yaml"}}, version))
                self.write("tag.yaml", {"type": "integer", "default": 2})
                self.assertIn("contracts/tag.yaml", self.validate())
                self.write("tag.yaml", {"type": "invalid-type"})
                with self.assertRaisesRegex(ValueError, "规范校验"):
                    self.validate()

    def test_encoding_header_and_inline_schema_missing_files_rejected_in_both_versions(self):
        for version in ("3.0.3", "3.1.0"):
            for header in ({"$ref": "missing.yaml"}, {"schema": {"$ref": "missing.yaml"}}):
                with self.subTest(version=version, header=header):
                    self.spec(self.upload_spec(header, version))
                    with self.assertRaisesRegex(ValueError, "缺少非空文件"):
                        self.validate()

    def test_encoding_header_references_reject_remote_and_outside_paths(self):
        (self.feature / "outside.yaml").write_text("schema: {type: string}\n", encoding="utf-8")
        for reference in ("https://example.invalid/header.yaml", "../outside.yaml", "/tmp/header.yaml"):
            for header in ({"$ref": reference}, {"schema": {"$ref": reference}}):
                with self.subTest(reference=reference, header=header):
                    self.spec(self.upload_spec(header))
                    with patch("socket.socket", side_effect=AssertionError("network forbidden")):
                        with self.assertRaises(ValueError):
                            self.validate()

    def test_encoding_header_references_reject_symlinks(self):
        self.write("actual.yaml", {"schema": {"type": "string"}, "type": "string"})
        (self.directory / "linked.yaml").symlink_to(self.directory / "actual.yaml")
        for header in ({"$ref": "linked.yaml"}, {"schema": {"$ref": "linked.yaml"}}):
            with self.subTest(header=header):
                self.spec(self.upload_spec(header))
                with self.assertRaisesRegex(ValueError, "符号链接"):
                    self.validate()

    def test_encoding_header_bad_external_target_rejected_before_expansion(self):
        self.spec(self.upload_spec({"$ref": "header.yaml"}))
        self.write("header.yaml", {"description": 42, "schema": {"type": "string"}})
        with self.assertRaisesRegex(ValueError, "原始本地引用目标不符合 header"):
            self.validate()

    def test_encoding_header_bad_inline_and_external_defaults_rejected(self):
        for header in ({"schema": {"type": "integer", "default": "wrong"}}, {"$ref": "header.yaml"}):
            with self.subTest(header=header):
                self.spec(self.upload_spec(header))
                self.write("header.yaml", {"schema": {"type": "integer", "default": "wrong"}})
                with self.assertRaisesRegex(ValueError, "Schema default"):
                    self.validate()

    def test_encoding_header_literal_default_reference_remains_business_data(self):
        self.spec(self.upload_spec({"schema": {"type": "object", "properties": {"$ref": {"type": "string"}},
                                             "default": {"$ref": "https://example.invalid/business-literal"}}}))
        self.assertEqual(set(self.validate()), {"contracts/openapi.yaml"})

    def test_content_schema_external_inputs_are_bound_read_only(self):
        self.spec(self.content_schema_spec({"$ref": "schemas/payload.yaml"}))
        self.write("schemas/payload.yaml", {"type": "object", "properties": {"code": {"$ref": "code.yaml"}},
                                            "default": {"code": "A"}})
        self.write("schemas/code.yaml", {"type": "string", "default": "A"})
        before = {str(p.relative_to(self.feature)): p.read_bytes() for p in self.feature.rglob("*") if p.is_file()}
        with patch("socket.socket", side_effect=AssertionError("network forbidden")), patch("urllib.request.urlopen", side_effect=AssertionError("network forbidden")), patch("requests.get", side_effect=AssertionError("network forbidden")):
            result = self.validate()
        self.assertEqual(set(result), {"contracts/openapi.yaml", "contracts/schemas/payload.yaml", "contracts/schemas/code.yaml"})
        self.assertEqual(before, {str(p.relative_to(self.feature)): p.read_bytes() for p in self.feature.rglob("*") if p.is_file()})

    def test_content_schema_remote_and_outside_references_rejected(self):
        (self.feature / "outside.yaml").write_text("type: string\n", encoding="utf-8")
        for reference in ("https://example.invalid/schema.yaml", "../outside.yaml", "/tmp/schema.yaml"):
            with self.subTest(reference=reference):
                self.spec(self.content_schema_spec({"$ref": reference}))
                with patch("socket.socket", side_effect=AssertionError("network forbidden")):
                    with self.assertRaises(ValueError):
                        self.validate()

    def test_content_schema_symlink_rejected(self):
        real = self.write("actual.yaml", {"type": "string"})
        (self.directory / "linked.yaml").symlink_to(real)
        self.spec(self.content_schema_spec({"$ref": "linked.yaml"}))
        with self.assertRaisesRegex(ValueError, "符号链接"):
            self.validate()

    def test_content_schema_bad_external_schema_rejected(self):
        for target in ({"type": "invalid-type"}, {"type": "object", "properties": {"code": {"type": "invalid-type"}}}, "42\n"):
            with self.subTest(target=target):
                self.spec(self.content_schema_spec({"$ref": "payload.yaml"}))
                self.write("payload.yaml", target)
                with self.assertRaisesRegex(ValueError, "规范校验"):
                    self.validate()

    def test_content_schema_inline_and_external_bad_defaults_rejected(self):
        for child in ({"type": "integer", "default": "wrong"}, {"$ref": "payload.yaml"},
                      {"type": "object", "contentSchema": {"type": "integer", "default": "wrong"}}):
            with self.subTest(child=child):
                self.spec(self.content_schema_spec(child))
                self.write("payload.yaml", {"type": "object", "properties": {"count": {"type": "integer", "default": "wrong"}}})
                with self.assertRaisesRegex(ValueError, "Schema default"):
                    self.validate()

    def test_content_schema_recursive_local_references_supported(self):
        self.spec(self.content_schema_spec({"$ref": "schemas/a.yaml"}))
        self.write("schemas/a.yaml", {"type": "string", "contentMediaType": "application/json",
                                      "contentSchema": {"type": "object", "properties": {"next": {"$ref": "b.yaml"}}}})
        self.write("schemas/b.yaml", {"type": "object", "properties": {"encoded": {"$ref": "a.yaml"}}})
        self.assertEqual(set(self.validate()), {"contracts/openapi.yaml", "contracts/schemas/a.yaml", "contracts/schemas/b.yaml"})

    def test_content_schema_is_31_only_but_30_reference_siblings_stay_ignored(self):
        self.spec(self.content_schema_spec({"type": "object"}, "3.0.3"))
        with self.assertRaisesRegex(ValueError, "规范校验"):
            self.validate()
        value = copy.deepcopy(SPEC)
        value["openapi"] = "3.0.3"
        value["components"]["schemas"]["Real"] = {"type": "string"}
        value["components"]["schemas"]["Item"] = {"$ref": "#/components/schemas/Real",
                                                  "contentSchema": {"$ref": "https://example.invalid/ignored-sibling"}}
        self.spec(value)
        self.assertEqual(set(self.validate()), {"contracts/openapi.yaml"})

    def test_content_schema_annotation_does_not_decode_or_assert_parent_default(self):
        value = self.content_schema_spec(False)
        value["components"]["schemas"]["Item"]["properties"]["payload"]["default"] = "not automatically decoded as JSON"
        self.spec(value)
        self.validate()

    def test_encoding_and_content_schema_business_names_and_literals_are_preserved(self):
        value = self.upload_spec({"schema": {"type": "string"}})
        payload = {"encoding": {"file": {"headers": {"X": {"$ref": "https://example.invalid/literal"}}}},
                   "contentSchema": {"$ref": "https://example.invalid/literal"}}
        value["components"]["schemas"]["Item"]["properties"].update({"encoding": {"type": "object"}, "contentSchema": {"type": "object"}})
        value["components"]["schemas"]["Item"]["example"] = payload
        value["components"]["schemas"]["Item"]["default"] = {"id": "1", **payload}
        value["components"]["examples"] = {"literal": {"value": payload}}
        value["paths"]["/upload"]["post"]["requestBody"]["content"]["multipart/form-data"]["example"] = payload
        self.spec(value)
        self.assertEqual(set(self.validate()), {"contracts/openapi.yaml"})


if __name__ == "__main__":
    unittest.main()
