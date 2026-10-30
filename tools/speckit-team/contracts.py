"""Read-only OpenAPI checks for team contracts, without network retrieval.

OpenAPI 3.0.x and 3.1.x use the installed mature spec validator. References
are JSON Pointers into this document or ordinary files inside contracts/.
Nested ../ references are supported when they remain inside contracts/.
Schema recursion is supported; recursive non-schema OpenAPI objects are not.
JSON Schema resource identifiers, anchors, dynamic references, and custom
dialects are deliberately rejected rather than partly resolved. URL metadata
(servers, contact, externalDocs) is never fetched.
Link targets must be actual operations declared by this contract's paths,
webhooks, or used callbacks; isolated external Operation Objects must first be
included by a local Path Item. Ambiguous Path Item $ref field overlaps are
rejected. These are explicit team support limits, rather than the full OAS
reference repertoire. Ordinary 3.0 Reference Object / Schema $ref siblings are
ignored; 3.1 Schema $ref siblings retain their JSON Schema meaning.
For ordinary 3.1 Reference Objects, only summary/description overrides are
accepted; other sibling fields are rejected by the official meta-schema.
"""

from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit


OPENAPI = "openapi.yaml"
NOT_APPLICABLE = "http-not-applicable.json"
SUPPORTED_VERSION = re.compile(r"3\.(?:0|1)\.\d+\Z")
BLOCKED_SCHEMA_KEYS = {"$id", "$anchor", "$dynamicAnchor", "$dynamicRef", "$recursiveRef", "$recursiveAnchor"}
SCHEMA_DIALECTS = {"https://json-schema.org/draft/2020-12/schema",
                   "https://spec.openapis.org/oas/3.1/dialect/base"}
RECORD_FILES = {"approval.json", "gates.json", NOT_APPLICABLE, "README.md"}
REFERENCE_KINDS = {"schema", "path_item", "stored_path_item", "callback", "stored_callback",
                   "response", "link", "parameter", "request_body", "header", "example", "security_scheme"}


def _dependencies():
    try:
        import yaml
        from jsonschema_path import SchemaPath
        from openapi_spec_validator import OpenAPIV30SpecValidator, OpenAPIV31SpecValidator
        from openapi_schema_validator import OAS30Validator, OAS31Validator
        from referencing import Registry
        from referencing.jsonschema import DRAFT202012
    except ImportError as error:
        requirements = Path(__file__).resolve().with_name("requirements.txt")
        raise ValueError(f"OpenAPI 校验缺少依赖；请用团队入口的 Python 环境安装 {requirements}") from error
    return yaml, SchemaPath, OpenAPIV30SpecValidator, OpenAPIV31SpecValidator, OAS30Validator, OAS31Validator, Registry, DRAFT202012


def _file(directory, path):
    path = Path(path)
    if not path.resolve().is_relative_to(directory.resolve()):
        raise ValueError(f"接口引用超出 contracts 目录：{path}")
    for member in (path, *path.parents):
        if member.is_symlink():
            raise ValueError(f"接口契约不接受符号链接：{member}")
        if member == directory:
            break
    if not path.is_file() or not path.read_bytes().strip():
        raise ValueError(f"接口契约缺少非空文件：{path}")
    return path


def _hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _object_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"接口 JSON 存在重复字段：{key}")
        result[key] = value
    return result


def _not_applicable(directory, declaration):
    _file(directory, declaration)
    try:
        value = json.loads(declaration.read_text(encoding="utf-8-sig"), object_pairs_hook=_object_pairs)
    except (OSError, UnicodeError, ValueError) as error:
        raise ValueError(f"HTTP 不适用声明无法读取：{declaration}") from error
    required = {"schema_version", "reason", "alternative_contracts"}
    if not isinstance(value, dict) or set(value) != required or value["schema_version"] != "1.0":
        raise ValueError("HTTP 不适用声明必须包含 schema_version=1.0、reason、alternative_contracts")
    if not isinstance(value["reason"], str) or not value["reason"].strip():
        raise ValueError("HTTP 不适用声明必须有非空理由")
    alternatives = value["alternative_contracts"]
    if not isinstance(alternatives, list) or not alternatives:
        raise ValueError("HTTP 不适用声明必须关联至少一个实际替代契约")
    inputs = {f"contracts/{NOT_APPLICABLE}": _hash(declaration)}
    seen = set()
    for relative in alternatives:
        if not isinstance(relative, str) or not relative.strip():
            raise ValueError("alternative_contracts 必须为非空相对文件路径列表")
        path = Path(relative)
        if (path.is_absolute() or path.as_posix() != relative or ".." in path.parts
                or "\\" in relative or ":" in relative or "#" in relative or "?" in relative
                or path.name in RECORD_FILES or relative == OPENAPI):
            raise ValueError(f"替代契约必须为 contracts 内实际协议文件，不能使用管理记录：{relative}")
        if relative in seen:
            raise ValueError(f"替代契约文件不能重复：{relative}")
        seen.add(relative)
        actual = _file(directory, directory / path)
        inputs[f"contracts/{relative}"] = _hash(actual)
    return inputs


class _Documents:
    """Preload and check references before handing data to the spec validator."""

    def __init__(self, directory, yaml):
        self.directory = directory
        self.yaml = yaml
        self.documents = {}
        self.inputs = {}
        self.reference_targets = {}
        self.schema_roots = {}
        self.active_schema_roots = {}
        self.actual_operations = []
        self.link_checks = []
        self.version_31 = True
        self.raw_checked = set()
        self.validator_class = None
        self.scanned = set()

    def load(self, path):
        path = _file(self.directory, path).resolve()
        if path.suffix.lower() not in {".yaml", ".yml", ".json"}:
            raise ValueError("OpenAPI $ref 组件仅支持 YAML / JSON 文件（.yaml、.yml、.json）")
        if path in self.documents:
            return self.documents[path]
        yaml = self.yaml

        class UniqueLoader(yaml.SafeLoader):
            pass

        def mapping(loader, node, deep=False):
            loader.flatten_mapping(node)
            value = {}
            for key_node, value_node in node.value:
                key = loader.construct_object(key_node, deep=deep)
                if not isinstance(key, str):
                    raise ValueError("OpenAPI YAML 字段必须为字符串；HTTP 状态码请加引号")
                if key in value:
                    raise ValueError(f"OpenAPI YAML 存在重复字段：{key}")
                value[key] = loader.construct_object(value_node, deep=deep)
            return value

        UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)
        try:
            source = path.read_text(encoding="utf-8-sig")
            if path.suffix.lower() == ".json":
                value = json.loads(source, object_pairs_hook=_object_pairs)
            else:
                value = yaml.load(source, Loader=UniqueLoader)
        except (OSError, UnicodeError, ValueError, yaml.YAMLError) as error:
            raise ValueError(f"OpenAPI YAML 无法读取：{path}：{error}") from error
        self._json_values(value, set())
        # Register first so file-to-file recursive schemas terminate safely.
        self.documents[path] = value
        if path == (self.directory / OPENAPI).resolve() and isinstance(value, dict):
            self.version_31 = isinstance(value.get("openapi"), str) and value["openapi"].startswith("3.1.")
        self.inputs[f"contracts/{path.relative_to(self.directory).as_posix()}"] = _hash(path)
        return value

    def _json_values(self, value, ancestors):
        if value is None or isinstance(value, (str, bool, int)):
            return
        if isinstance(value, float) and math.isfinite(value):
            return
        if not isinstance(value, (dict, list)):
            raise ValueError("OpenAPI YAML 仅支持 JSON 数据类型，不接受日期、集合或非有限数值")
        if id(value) in ancestors:
            raise ValueError("OpenAPI YAML 不接受循环别名；递归 Schema 请使用 $ref")
        for child in value.values() if isinstance(value, dict) else value:
            self._json_values(child, ancestors | {id(value)})

    def resolve(self, reference, document):
        if not isinstance(reference, str) or not reference:
            raise ValueError("接口引用必须为非空文本")
        parts = urlsplit(reference)
        decoded = unquote(parts.path)
        if (parts.scheme or parts.netloc or parts.query or decoded.startswith("/")
                or "\\" in decoded or ":" in decoded or "\x00" in decoded):
            raise ValueError(f"接口引用仅接受 contracts 内本地文件与 JSON Pointer：{reference}")
        fragment = unquote(parts.fragment)
        if fragment and not fragment.startswith("/"):
            raise ValueError(f"接口引用不支持锚点，只接受 JSON Pointer：{reference}")
        target_path = (document.parent / decoded).resolve() if decoded else document
        # Check the unresolved path as well, so resolve() cannot hide symlinks.
        _file(self.directory, document.parent / decoded if decoded else document)
        target = self.load(target_path) if target_path not in self.documents else self.documents[target_path]
        tokens = fragment.split("/")[1:] if fragment else []
        decoded_tokens = []
        for token in tokens:
            if re.search(r"~(?![01])", token):
                raise ValueError(f"JSON Pointer 转义无效：{reference}")
            token = token.replace("~1", "/").replace("~0", "~")
            decoded_tokens.append(token)
            if isinstance(target, dict) and token in target:
                target = target[token]
            elif isinstance(target, list) and re.fullmatch(r"0|[1-9]\d*", token) and int(token) < len(target):
                target = target[int(token)]
            else:
                raise ValueError(f"JSON Pointer 目标不存在：{reference}")
        return target, target_path, tuple(decoded_tokens)

    def scan(self, value, document, pointer, kind="openapi"):
        identity = (document, pointer, kind)
        if identity in self.scanned or kind is None:
            return
        self.scanned.add(identity)
        if kind == "schema":
            self.schema_roots[(document, pointer)] = value
        if isinstance(value, dict):
            if kind == "schema" and set(value) & BLOCKED_SCHEMA_KEYS:
                raise ValueError("离线接口校验不支持 $id、$anchor 或动态/递归锚点；请使用本地文件与 JSON Pointer")
            if kind == "schema" and "$schema" in value and (not isinstance(value["$schema"], str) or value["$schema"] not in SCHEMA_DIALECTS):
                raise ValueError("离线接口校验仅支持标准 OpenAPI 3.1 / JSON Schema 2020-12 dialect")
            if kind == "openapi" and "jsonSchemaDialect" in value and (not isinstance(value["jsonSchemaDialect"], str) or value["jsonSchemaDialect"] not in SCHEMA_DIALECTS):
                raise ValueError("离线接口校验不支持自定义 jsonSchemaDialect")
            if "$ref" in value and kind in REFERENCE_KINDS:
                target, source, target_pointer = self.resolve(value["$ref"], document)
                self.reference_targets[(document, pointer, "$ref")] = (target, source, target_pointer)
                self.scan(target, source, target_pointer, kind)
                if not self.version_31 and kind not in ("path_item", "stored_path_item"):
                    return
            if kind == "link" and "operationRef" in value:
                self.reference_targets[(document, pointer, "operationRef")] = self.resolve(value["operationRef"], document)
            if kind == "example" and "externalValue" in value:
                reference = value["externalValue"]
                parts = urlsplit(reference) if isinstance(reference, str) else None
                if (parts is None or parts.scheme or parts.netloc or parts.query or parts.fragment
                        or unquote(parts.path).startswith("/") or "\\" in unquote(parts.path)
                        or ":" in unquote(parts.path)):
                    raise ValueError("externalValue 仅支持 contracts 内本地文件，不能使用 URL 或片段")
                target = _file(self.directory, document.parent / unquote(parts.path))
                self.inputs[f"contracts/{target.resolve().relative_to(self.directory).as_posix()}"] = _hash(target)
            discriminator = value.get("discriminator") if kind == "schema" else None
            if isinstance(discriminator, dict) and isinstance(discriminator.get("mapping"), dict):
                root = self.documents.get((self.directory / OPENAPI).resolve(), {})
                components = root.get("components", {}) if isinstance(root, dict) else {}
                names = components.get("schemas", {}) if isinstance(components, dict) else {}
                for name, reference in discriminator["mapping"].items():
                    if isinstance(reference, str) and reference in names:
                        continue  # A real component schema name, not a URI reference.
                    target, source, target_pointer = self.resolve(reference, document)
                    self.reference_targets[(document, pointer, "mapping:" + name)] = (target, source, target_pointer)
                    self.scan(target, source, target_pointer, "schema")
            for key, child in value.items():
                self.scan(child, document, pointer + (key,), self.child_kind(kind, key))
        elif isinstance(value, list):
            child_kind = "schema" if kind == "schema_list" else "parameter" if kind == "parameter_list" else None
            for index, child in enumerate(value):
                self.scan(child, document, pointer + (str(index),), child_kind)

    def retrieve(self, uri):
        # SchemaPath receives these handlers for every supported scheme. No
        # fallback retrieval is allowed, even for a URI missed by preflight.
        for path, value in self.documents.items():
            if uri == path.as_uri():
                return value
        raise ValueError(f"OpenAPI 校验拒绝未预加载的引用：{uri}")

    def schema_path_retriever(self):
        """Keep literal defaults away from SchemaPath's indiscriminate $ref read.

        All defaults have already been checked by mature instance validators
        with the safe registry. Only that annotation is omitted from the spec
        validator's private copies; source data and fingerprints stay intact.
        """
        cache = {}
        for document, data in self.documents.items():
            copy = deepcopy(data)
            for source, pointer in self.schema_roots:
                if source != document:
                    continue
                node = copy
                for token in pointer:
                    node = node[int(token)] if isinstance(node, list) else node[token]
                if isinstance(node, dict):
                    node.pop("default", None)
            cache[document.as_uri()] = copy
        def retrieve(uri):
            if uri not in cache:
                raise ValueError(f"OpenAPI 校验拒绝未预加载的引用：{uri}")
            return cache[uri]
        return retrieve

    def strip_defaults(self, value, kind="openapi"):
        if kind is None:
            return deepcopy(value)
        if isinstance(value, dict):
            return {key: self.strip_defaults(child, self.child_kind(kind, key)) for key, child in value.items()
                    if not (kind == "schema" and key == "default")}
        if isinstance(value, list):
            child_kind = "schema" if kind == "schema_list" else "parameter" if kind == "parameter_list" else None
            return [self.strip_defaults(child, child_kind) for child in value]
        return value

    def child_kind(self, kind, key):
        if kind == "openapi":
            return {"paths": "paths", "webhooks": "paths", "components": "components"}.get(key)
        if kind == "components":
            return {"pathItems": "stored_paths", "callbacks": "stored_callbacks",
                    "links": "links", "responses": "responses", "parameters": "parameters",
                    "requestBodies": "request_bodies", "headers": "headers", "examples": "examples",
                    "securitySchemes": "security_schemes", "schemas": "schema_map"}.get(key)
        if kind == "schema":
            if key in {"properties", "patternProperties", "dependentSchemas", "$defs", "definitions"}:
                return "schema_map"
            if key in {"items", "contains", "not", "if", "then", "else", "additionalProperties", "propertyNames", "unevaluatedProperties", "unevaluatedItems"}:
                return "schema"
            if key == "contentSchema" and self.version_31:
                return "schema"
            if key in {"prefixItems", "allOf", "anyOf", "oneOf"}:
                return "schema_list"
            return None
        if kind == "schema_map":
            return "schema"
        if kind in ("paths", "callback"):
            return "path_item"
        if kind in ("stored_paths", "stored_callback"):
            return "stored_path_item"
        if kind in ("callbacks", "stored_callbacks"):
            return "callback" if kind == "callbacks" else "stored_callback"
        if kind in ("path_item", "stored_path_item") and key in {"get", "put", "post", "delete", "options", "head", "patch", "trace"}:
            return "operation" if kind == "path_item" else "stored_operation"
        if kind in ("path_item", "stored_path_item") and key == "parameters":
            return "parameter_list"
        if kind in ("operation", "stored_operation"):
            return {"callbacks": "callbacks" if kind == "operation" else "stored_callbacks",
                    "responses": "responses", "parameters": "parameter_list", "requestBody": "request_body"}.get(key)
        if kind == "responses":
            return "response"
        if kind == "response":
            return {"links": "links", "headers": "headers", "content": "media_types"}.get(key)
        if kind == "links":
            return "link"
        if kind in ("parameters", "request_bodies", "headers", "examples", "security_schemes", "media_types"):
            return {"parameters": "parameter", "request_bodies": "request_body", "headers": "header",
                    "examples": "example", "security_schemes": "security_scheme", "media_types": "media_type"}[kind]
        if kind in ("request_body", "parameter", "header") and key == "content":
            return "media_types"
        if kind in ("media_type", "parameter", "header") and key == "schema":
            return "schema"
        if kind in ("media_type", "parameter", "header") and key == "examples":
            return "examples"
        if kind == "media_type" and key == "encoding":
            return "encodings"
        if kind == "encodings":
            return "encoding"
        if kind == "encoding" and key == "headers":
            return "headers"
        return None

    def structural_copy(self, value, kind="openapi"):
        """Use official schemas without their PathItem-vs-Reference shortcut.

        The 3.1 meta-schema treats any Path Item containing $ref as an ordinary
        Reference Object. OAS Path Item permits other fields, so validate those
        fields as a Path Item while preflight validates the $ref independently.
        Other reference positions retain $ref and are checked unchanged.
        """
        if kind is None:
            return deepcopy(value)
        if isinstance(value, dict):
            return {key: self.structural_copy(child, self.child_kind(kind, key)) for key, child in value.items()
                    if not (key == "$ref" and kind in ("path_item", "stored_path_item"))}
        if isinstance(value, list):
            child_kind = "schema" if kind == "schema_list" else "parameter" if kind == "parameter_list" else None
            return [self.structural_copy(child, child_kind) for child in value]
        return value

    def check_raw_target(self, value, document, pointer, kind):
        identity = (document, pointer, kind)
        if identity in self.raw_checked or kind is None:
            return
        self.raw_checked.add(identity)
        root = {"openapi": "3.1.0" if self.version_31 else "3.0.3",
                "info": {"title": "Reference validation", "version": "1.0"}, "paths": {}}
        copy = self.structural_copy(value, kind)
        if kind in ("path_item", "stored_path_item"):
            root["paths"] = {"/__reference_target": copy}
        elif kind in ("operation", "stored_operation"):
            root["paths"] = {"/__reference_target": {"get": copy}}
        elif kind in ("callback", "stored_callback", "response", "link", "parameter", "request_body", "header", "example", "security_scheme"):
            group = {"callback": "callbacks", "stored_callback": "callbacks", "response": "responses", "link": "links",
                     "parameter": "parameters", "request_body": "requestBodies", "header": "headers",
                     "example": "examples", "security_scheme": "securitySchemes"}[kind]
            root["components"] = {group: {"Target": copy}}
        else:
            return
        error = next(self.validator_class.schema_validator.iter_errors(root), None)
        if error is not None:
            raise ValueError(f"原始本地引用目标不符合 {kind} 规范：{error}")

    def expand(self, value, document, pointer=(), stack=(), kind="openapi"):
        if kind is None:
            return deepcopy(value)
        if (document, pointer) in self.schema_roots:
            self.active_schema_roots[(document, pointer)] = value
            return self.schema_copy(value, document)
        if isinstance(value, dict):
            if "$ref" in value and kind in REFERENCE_KINDS:
                target, source, target_pointer = self.reference_targets[(document, pointer, "$ref")]
                identity = (source, target_pointer)
                if identity in stack:
                    raise ValueError("非 Schema OpenAPI 对象存在循环引用")
                self.check_raw_target(target, source, target_pointer, kind)
                expanded = self.expand(target, source, target_pointer, stack + (identity,), kind)
                if isinstance(expanded, dict):
                    # Ordinary 3.0 Reference Object siblings have no effect.
                    # Path Item $ref is its own OAS field, rather than a
                    # Reference Object, so its other fields remain present.
                    if self.version_31 or kind in ("path_item", "stored_path_item"):
                        if kind in ("path_item", "stored_path_item") and (set(value) - {"$ref"}) & set(expanded):
                            raise ValueError("PathItem $ref 与本地字段重叠，须先消除合并歧义")
                        expanded.update({key: self.expand(child, document, pointer + (key,), stack,
                                                        self.child_kind(kind, key))
                                         for key, child in value.items() if key != "$ref"})
                return expanded
            expanded = {key: self.expand(child, document, pointer + (key,), stack, self.child_kind(kind, key))
                        for key, child in value.items()}
            if kind == "operation":
                self.actual_operations.append(((document, pointer), expanded))
            elif kind == "link":
                self.link_checks.append((document, pointer, expanded))
            return expanded
        if isinstance(value, list):
            child_kind = "schema" if kind == "schema_list" else "parameter" if kind == "parameter_list" else None
            return [self.expand(child, document, pointer + (str(index),), stack, child_kind) for index, child in enumerate(value)]
        return value

    def schema_copy(self, value, document, kind="schema"):
        """Preserve the retrieval base when a schema moves into the root copy."""
        if kind is None:
            return deepcopy(value)
        if isinstance(value, dict):
            effective = {"$ref": value["$ref"]} if kind == "schema" and not self.version_31 and "$ref" in value else value
            copy = {key: self.schema_copy(child, document, self.child_kind(kind, key)) for key, child in effective.items()}
            if kind == "schema" and "$ref" in value:
                _, source, pointer = self.resolve(value["$ref"], document)
                fragment = "/" + "/".join(token.replace("~", "~0").replace("/", "~1") for token in pointer) if pointer else ""
                copy["$ref"] = source.as_uri() + ("#" + fragment if fragment else "")
            return copy
        if isinstance(value, list):
            child_kind = "schema" if kind == "schema_list" else None
            return [self.schema_copy(child, document, child_kind) for child in value]
        return value

    def schema_targets(self):
        targets = dict(self.active_schema_roots)
        for identity, schema in list(targets.items()):
            self._schema_targets(schema, *identity, targets, set())
        return targets

    def _schema_targets(self, value, document, pointer, targets, seen, kind="schema"):
        identity = (document, pointer)
        if identity in seen or kind is None:
            return
        seen = seen | {identity}
        if isinstance(value, dict):
            if kind == "schema" and "$ref" in value:
                target, source, target_pointer = self.reference_targets[(document, pointer, "$ref")]
                target_identity = (source, target_pointer)
                targets[target_identity] = target
                self._schema_targets(target, source, target_pointer, targets, seen)
                if not self.version_31:
                    return
            discriminator = value.get("discriminator") if kind == "schema" else None
            if isinstance(discriminator, dict) and isinstance(discriminator.get("mapping"), dict):
                for name in discriminator["mapping"]:
                    reference = self.reference_targets.get((document, pointer, "mapping:" + name))
                    if reference is not None:
                        target, source, target_pointer = reference
                        targets[(source, target_pointer)] = target
                        self._schema_targets(target, source, target_pointer, targets, seen)
            for key, child in value.items():
                self._schema_targets(child, document, pointer + (key,), targets, seen, self.child_kind(kind, key))
        elif isinstance(value, list):
            child_kind = "schema" if kind == "schema_list" else None
            for index, child in enumerate(value):
                self._schema_targets(child, document, pointer + (str(index),), targets, seen, child_kind)

    def validate_associations(self, expanded, validator_class):
        """Check mechanically resolvable names against actual OpenAPI nodes."""
        sources = {identity for identity, _ in self.actual_operations}
        operation_ids = set()
        for _, operation in self.actual_operations:
            operation_id = operation.get("operationId")
            if operation_id is not None:
                if operation_id in operation_ids:
                    raise ValueError(f"真实 Operation 的 operationId 不能重复：{operation_id}")
                operation_ids.add(operation_id)
        for document, pointer, link in self.link_checks:
            if "operationRef" in link:
                target, source, target_pointer = self.reference_targets[(document, pointer, "operationRef")]
                if (source, target_pointer) not in sources:
                    raise ValueError("Link.operationRef 必须指向当前 paths/webhooks 或其已使用的本地 PathItem 中的真实 Operation")
                operation_spec = {"openapi": expanded["openapi"], "info": expanded["info"],
                                  "paths": {"/__team_operation_ref": {"get": target}}}
                error = next(validator_class.schema_validator.iter_errors(operation_spec), None)
                if error is not None:
                    raise ValueError(f"Link.operationRef 目标不符合 Operation 规范：{error}")
            elif "operationId" in link and link["operationId"] not in operation_ids:
                raise ValueError(f"Link.operationId 未关联当前真实 Operation：{link['operationId']}")
        security_schemes = expanded.get("components", {}).get("securitySchemes", {})
        for owner in (expanded, *(operation for _, operation in self.actual_operations)):
            for requirement in owner.get("security", []):
                for name in requirement:
                    if name not in security_schemes:
                        raise ValueError(f"security 引用了未定义的 securityScheme：{name}")

    def check_defaults(self, schema, document, validator_class, registry):
        """Validate declared defaults without discarding 3.1 $ref siblings."""
        if not isinstance(schema, dict):
            return
        copy = self.schema_copy(schema, document)
        if "default" in copy:
            validator = validator_class(copy, _resolver=registry.resolver(base_uri=document.as_uri()))
            error = next(validator.iter_errors(copy["default"]), None)
            if error is not None:
                raise ValueError(f"Schema default 不符合当前 Schema（含 $ref siblings）：{error}")
        if not self.version_31 and "$ref" in schema:
            return
        # Share the context map with scanning/copying so contentSchema and
        # future supported schema positions cannot silently skip defaults.
        for key, value in schema.items():
            child_kind = self.child_kind("schema", key)
            if child_kind == "schema_map" and isinstance(value, dict):
                for child in value.values():
                    self.check_defaults(child, document, validator_class, registry)
            elif child_kind == "schema" and isinstance(value, (dict, bool)):
                self.check_defaults(value, document, validator_class, registry)
            elif child_kind == "schema_list" and isinstance(value, list):
                for child in value:
                    self.check_defaults(child, document, validator_class, registry)


def validate_contracts(feature, required=False):
    """Return feature-relative SHA256 inputs after offline validation.

    Legacy Markdown is accepted only when neither new contract declaration is
    present and required=False. Existing OpenAPI or explicit HTTP applicability
    declarations are always checked, in either workflow mode. Nothing is written.
    """
    feature = Path(feature)
    if feature.is_symlink():
        raise ValueError("接口契约不接受符号链接 feature 路径")
    directory = feature.resolve() / "contracts"
    if directory.is_symlink():
        raise ValueError("接口契约不接受符号链接 contracts 目录")
    openapi, declaration = directory / OPENAPI, directory / NOT_APPLICABLE
    has_openapi = openapi.exists() or openapi.is_symlink()
    has_declaration = declaration.exists() or declaration.is_symlink()
    if has_openapi and has_declaration:
        raise ValueError("openapi.yaml 与 http-not-applicable.json 不能同时存在")
    if has_declaration:
        return _not_applicable(directory, declaration)
    if not has_openapi:
        if required:
            raise ValueError("共同接口设计缺少 contracts/openapi.yaml；无 HTTP 接口时须明确登记 http-not-applicable.json 和替代契约")
        return {}
    yaml, SchemaPath, V30, V31, S30, S31, Registry, DRAFT202012 = _dependencies()
    documents = _Documents(directory, yaml)
    value = documents.load(openapi)
    if not isinstance(value, dict) or not isinstance(value.get("openapi"), str) or not SUPPORTED_VERSION.fullmatch(value["openapi"]):
        raise ValueError("接口契约仅支持 OpenAPI 3.0.x / 3.1.x，团队模板默认 3.1.0")
    documents.scan(value, openapi.resolve(), ())
    version_31 = value["openapi"].startswith("3.1.")
    schema_validator = S31 if version_31 else S30
    try:
        validator_class = V31 if version_31 else V30
        documents.validator_class = validator_class
        structural_error = next(validator_class.schema_validator.iter_errors(documents.structural_copy(value)), None)
        if structural_error is not None:
            raise ValueError(str(structural_error))
        expanded = documents.expand(value, openapi.resolve())
        schema_targets = documents.schema_targets()
        for (document, pointer), schema in schema_targets.items():
            schema_validator.check_schema(documents.schema_copy(schema, document))
        registry = Registry(retrieve=lambda uri: DRAFT202012.create_resource(documents.retrieve(uri)))
        registry = registry.with_resources((path.as_uri(), DRAFT202012.create_resource(data)) for path, data in documents.documents.items())
        for (document, _), schema in schema_targets.items():
            documents.check_defaults(schema, document, schema_validator, registry)
        if schema_targets:
            components = expanded.setdefault("components", {})
            schemas = components.setdefault("schemas", {})
            for index, ((document, _), schema) in enumerate(schema_targets.items()):
                # At most len(schemas) names can collide, so this search has a
                # calculable bound even when users chose our generated prefix.
                for suffix in range(len(schemas) + 1):
                    name = f"__team_validator_external_{index}" + "_" * suffix
                    if name not in schemas:
                        break
                schemas[name] = documents.schema_copy(schema, document)
        # Non-schema references are expanded for complete official structural
        # checking. Retained schema references use only preloaded local data.
        retrieve = documents.schema_path_retriever()
        handlers = {scheme: retrieve for scheme in ("", "file", "http", "https", "<all_urls>")}
        schema_path = SchemaPath.from_dict(documents.strip_defaults(expanded), base_uri=openapi.resolve().as_uri(), handlers=handlers)
        validator = validator_class(schema_path)
        error = next(validator.iter_errors(), None)
        if error is not None:
            raise ValueError(str(error))
        documents.validate_associations(expanded, validator_class)
    except Exception as error:
        raise ValueError(f"OpenAPI 规范校验未通过：{error}") from error
    return dict(sorted(documents.inputs.items()))


def canonical_input(path):
    """Reuse strict document parsing for format-equivalent planning inputs.

    Comment-bearing YAML remains byte-bound so moving a comment to a different
    field cannot reuse a prior review. This never replaces contract validation.
    """
    import yaml

    path = Path(path)
    value = _Documents(path.parent, yaml).load(path)
    if path.suffix.lower() != ".json":
        source = path.read_text(encoding="utf-8-sig")
        scalar_ranges = [(token.start_mark.index, token.end_mark.index)
                         for token in yaml.scan(source) if isinstance(token, yaml.ScalarToken)]
        for match in re.finditer("#", source):
            if not any(start <= match.start() < end for start, end in scalar_ranges):
                raise ValueError("含注释的 YAML 输入保持原始字节绑定")
    return json.dumps(value, ensure_ascii=False,
                      sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
