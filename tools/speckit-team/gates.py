"""Host-owned, version-bound planning gates for the local team workflow.

This module performs no AI dispatch, network access, deployment or Git operation.
It validates records and associations; it does not prove review semantics.
"""

from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import uuid


SCHEMA_VERSION = "1.0"
LEGACY_MANIFEST = ".specify/team-gates/legacy-features.json"
CONFIG = "contracts/gates.json"
ROLES = ("frontend", "backend", "qa")
CHECKS = ("requirements_coverage", "contract_consistency", "requirements_quality", "governance",
          "tasks_dependencies", "delivery_responsibility")
TASK_PHASES = ("pre_handoff", "handoff", "qa", "report", "release", "future")
TASK_LINE = re.compile(r"^(\s*- \[)([ xX])(\]\s+)(T\d{3,})\b([^\n]*)$", re.MULTILINE)
DEPENDENCY_TOKEN = re.compile(r"(?<![\w/\\.\-])([A-Za-z][A-Za-z0-9_-]*):(T\d+)\b(?![\w/.\\-])")
BASE_DIR = Path(__file__).resolve().parent
CONTRACTS_SPEC = importlib.util.spec_from_file_location("team_input_contracts", BASE_DIR / "contracts.py")
input_contracts = importlib.util.module_from_spec(CONTRACTS_SPEC)
CONTRACTS_SPEC.loader.exec_module(input_contracts)
AUDIT_SPEC = importlib.util.spec_from_file_location("team_input_audit", BASE_DIR / "audit.py")
input_audit = importlib.util.module_from_spec(AUDIT_SPEC)
AUDIT_SPEC.loader.exec_module(input_audit)


def safe_path(root, path):
    root = Path(root).resolve()
    path = Path(path)
    if not path.is_absolute():
        path = root / path
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"门禁路径超出范围：{path}")
    for component in (path, *path.parents):
        if component == root:
            break
        if component.is_symlink():
            raise ValueError(f"门禁不接受符号链接：{component}")
    return path


def require_file(root, relative):
    path = safe_path(root, Path(root) / relative)
    if not path.is_file() or not path.read_bytes().strip():
        raise ValueError(f"门禁缺少非空输入：{path}")
    return path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def object_hash(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def read_json(path):
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"门禁记录无法读取：{path}") from error
    if not isinstance(value, dict):
        raise ValueError(f"门禁记录必须为对象：{path}")
    return value


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _keys(value, required, optional=()):
    if not isinstance(value, dict) or set(value) - set(required) - set(optional) or set(required) - set(value):
        raise ValueError(f"门禁记录字段无效，必需字段：{', '.join(required)}")


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"门禁字段 {name} 必须为非空文本")
    return value


def _texts(value, name, nonempty=False):
    if not isinstance(value, list) or (nonempty and not value):
        raise ValueError(f"门禁字段 {name} 必须为{'非空' if nonempty else ''}列表")
    for item in value:
        _text(item, name)
    if len(value) != len(set(value)):
        raise ValueError(f"门禁字段 {name} 有重复值")
    return value


def _validate_config(config):
    _keys(config, ("schema_version", "mode", "qa"), ("contracts", "development_roles"))
    if config["schema_version"] != SCHEMA_VERSION or config["mode"] != "strict":
        raise ValueError("显式门禁配置只支持 schema_version=1.0、mode=strict")
    if "development_roles" in config:
        roles = _texts(config["development_roles"], "development_roles", True)
        if any(role not in ("frontend", "backend") for role in roles):
            raise ValueError("研发角色只支持 frontend/backend，至少选择一个")
    qa = config["qa"]
    _keys(qa, ("status",), ("reason", "alternative"))
    if qa["status"] not in ("required", "not_applicable"):
        raise ValueError("QA 适用性必须为 required/not_applicable")
    if qa["status"] == "not_applicable":
        _text(qa.get("reason"), "qa.reason")
        _text(qa.get("alternative"), "qa.alternative")
    else:
        for key in ("reason", "alternative"):
            if key in qa:
                _text(qa[key], f"qa.{key}")
    if "contracts" in config:
        contracts = config["contracts"]
        _keys(contracts, ("status",), ("reason", "alternative", "confirmation_roles"))
        if contracts["status"] not in ("required", "not_applicable"):
            raise ValueError("契约适用性必须为 required/not_applicable")
        if contracts["status"] == "not_applicable":
            _text(contracts.get("reason"), "contracts.reason")
            _text(contracts.get("alternative"), "contracts.alternative")
        elif set(contracts) - {"status", "confirmation_roles"}:
            raise ValueError("契约 required 不接受不适用理由或替代检查")
        if "confirmation_roles" in contracts:
            roles = _texts(contracts["confirmation_roles"], "contracts.confirmation_roles", True)
            if not set(roles).issubset(development_roles(config)):
                raise ValueError("契约确认角色必须是本需求参与的 frontend/backend 研发角色")
    return config


def gate_config(root, feature):
    root, feature = Path(root).resolve(), Path(feature)
    safe_path(root, feature)
    config_path = safe_path(feature, feature / CONFIG)
    if config_path.exists():
        return _validate_config(read_json(config_path))
    manifest_path = safe_path(root, root / LEGACY_MANIFEST)
    legacy = False
    if manifest_path.exists():
        manifest = read_json(manifest_path)
        _keys(manifest, ("schema_version", "feature_directories"), ("created_at", "at"))
        if manifest["schema_version"] != SCHEMA_VERSION:
            raise ValueError("兼容清单 schema_version 必须为 1.0")
        directories = _texts(manifest["feature_directories"], "feature_directories")
        for relative in directories:
            parts = Path(relative).parts
            if Path(relative).is_absolute() or len(parts) != 2 or parts[0] != "specs" or parts[1] in (".", ".."):
                raise ValueError("兼容清单只允许 specs 下直接需求目录的相对路径")
            if Path(relative).as_posix() != relative:
                raise ValueError("兼容清单路径必须使用规范相对路径")
        legacy = feature.relative_to(root).as_posix() in directories
    return {"schema_version": SCHEMA_VERSION, "mode": "legacy" if legacy else "strict",
            "qa": {"status": "required"}}


def configure_gates(root, feature, qa=None, reason="", alternative="", *, contracts=None,
                    contracts_reason="", contracts_alternative="", dev_roles=None,
                    contract_confirmation_roles=None):
    feature = Path(feature)
    safe_path(root, feature)
    previous = gate_config(root, feature)
    config = {"schema_version": SCHEMA_VERSION, "mode": "strict", "qa": dict(previous["qa"])}
    if "development_roles" in previous:
        config["development_roles"] = list(previous["development_roles"])
    if dev_roles is not None:
        _texts(dev_roles, "development_roles", True)
        if any(role not in ("frontend", "backend") for role in dev_roles):
            raise ValueError("研发角色只支持 frontend/backend，至少选择一个")
        config["development_roles"] = [role for role in ("frontend", "backend") if role in dev_roles]
    if qa is not None:
        config["qa"] = {"status": qa}
    if "contracts" in previous:
        config["contracts"] = dict(previous["contracts"])
    if contracts is not None:
        confirmation_roles = config.get("contracts", {}).get("confirmation_roles")
        config["contracts"] = {"status": contracts}
        if confirmation_roles is not None:
            config["contracts"]["confirmation_roles"] = list(confirmation_roles)
        if contracts == "not_applicable":
            config["contracts"].update({"reason": contracts_reason, "alternative": contracts_alternative})
        elif contracts_reason or contracts_alternative:
            raise ValueError("契约 required 不接受不适用理由或替代检查")
    elif contracts_reason or contracts_alternative:
        raise ValueError("契约不适用理由须同时指定 --contracts not_applicable")
    if contract_confirmation_roles is not None:
        _texts(contract_confirmation_roles, "contracts.confirmation_roles", True)
        config.setdefault("contracts", {"status": "required"})["confirmation_roles"] = list(contract_confirmation_roles)
    if qa == "not_applicable":
        config["qa"].update({"reason": reason, "alternative": alternative})
    elif reason or alternative:
        raise ValueError("QA required 不接受不适用理由或替代检查")
    _validate_config(config)
    path = safe_path(feature, feature / CONFIG)
    if path.exists() and read_json(path) == config:
        return config
    safe_path(feature, path.parent).mkdir(parents=True, exist_ok=True)
    write_json(path, config)
    return config


def required_roles(config):
    return development_roles(config) + (["qa"] if config["qa"]["status"] == "required" else [])


def task_definitions(feature, role):
    content = require_file(feature, f"{role}/tasks.md").read_bytes().decode("utf-8")
    # Normalize only the task-line checkbox; every other byte of task text matters.
    return TASK_LINE.sub(lambda match: match[1] + " " + match[3] + match[4] + match[5], content)


def parse_tasks(feature, role):
    if role not in ROLES:
        raise ValueError("任务解析要求明确角色")
    content = require_file(feature, f"{role}/tasks.md").read_bytes().decode("utf-8")
    tasks = {}
    for row in content.splitlines():
        if re.match(r"^\s*- \[[^\]]*\]\s+T\d+\b", row) and not TASK_LINE.fullmatch(row):
            raise ValueError("任务勾选状态或编号格式无效")
    for match in TASK_LINE.finditer(content):
        identifier, row = match[4], match[0]
        if identifier in tasks:
            raise ValueError(f"任务编号重复：{role}:{identifier}")
        owners = re.findall(r"负责人=([A-Za-z0-9_-]+)", row)
        if owners != [role]:
            raise ValueError(f"任务负责人必须且只能为 {role}：{identifier}")
        dependencies = []
        for other, task in DEPENDENCY_TOKEN.findall(match[5]):
            if other not in ROLES or not re.fullmatch(r"T\d{3,}", task):
                raise ValueError(f"显式任务依赖必须使用有效角色和至少三位编号：{other}:{task}")
            dependencies.append((other, task))
        tasks[identifier] = {"completed": match[2].lower() == "x", "row": row,
                             "owner": role, "dependencies": dependencies}
    if not tasks:
        raise ValueError(f"{role} 缺少可识别任务")
    return tasks


def review_paths(feature, role):
    feature = Path(feature)
    if role not in (*ROLES, "team"):
        raise ValueError("未知评审角色")
    directory = feature / "verification" if role == "team" else feature / role / "verification"
    prefix = "team-review" if role == "team" else "review"
    return {"markdown": safe_path(feature, directory / f"{prefix}.md"),
            "result": safe_path(feature, directory / f"{prefix}.json"),
            "receipt": safe_path(feature, directory / f"{prefix}-receipt.json"),
            "attempt": safe_path(feature, directory / f"{prefix}-attempt.json")}


def project_governance(root, feature, role):
    """Bind explicitly selected target directories and their ancestor AGENTS files."""
    root = Path(root).resolve()
    metadata = require_file(feature, f"{role}/governance.json")
    record = read_json(metadata)
    _keys(record, ("schema_version", "repositories", "no_repository_reason"))
    if record["schema_version"] != SCHEMA_VERSION:
        raise ValueError("治理登记 schema_version 必须为 1.0")
    repositories = _texts(record["repositories"], "repositories")
    reason = record["no_repository_reason"]
    if not isinstance(reason, str) or (repositories and reason) or (not repositories and not reason.strip()):
        raise ValueError("无目标仓库须提供 no_repository_reason；有仓库时该字段须为空")
    sources = {}
    for relative in repositories:
        target = Path(relative)
        if (target.is_absolute() or ".." in target.parts or relative in (".", "")
                or target.as_posix() != relative or "\\" in relative or ":" in relative):
            raise ValueError("治理登记须使用规范工作区相对目录，不允许绝对路径或 ..")
        directory = safe_path(root, root / target)
        if not directory.is_dir():
            raise ValueError(f"治理登记目标目录不存在：{relative}")
        for ancestor in (directory, *directory.parents):
            path = safe_path(root, ancestor / "AGENTS.md")
            if path.exists():
                name = path.relative_to(root).as_posix()
                sources[name] = input_digest(require_file(root, name))
            if ancestor == root:
                break
    return metadata, sources


def checklist_inputs(feature, roles):
    """Keep reviewer-owned checklist text and markers intact in the fingerprint."""
    inputs = {}
    for relative in ("checklists", *(f"{role}/checklists" for role in roles)):
        directory = safe_path(feature, Path(feature) / relative)
        if directory.exists():
            if not directory.is_dir():
                raise ValueError(f"质量清单路径须为目录：{relative}")
            for path in sorted(directory.rglob("*")):
                safe_path(feature, path)
                if path.is_file() and not input_audit.is_ignored_metadata(path):
                    name = path.relative_to(feature).as_posix()
                    inputs[name] = input_digest(require_file(feature, name))
    return inputs


def review_fingerprint(root, feature, role, shared, template, role_receipts=None, team_dir=None):
    root, feature = Path(root).resolve(), Path(feature)
    config = gate_config(root, feature)
    roles = review_roles(config, role)
    if role not in (*ROLES, "team"):
        raise ValueError("未知评审角色")
    inputs = {}
    for relative, expected in shared.items():
        path = require_file(feature, relative)
        if not input_matches(path, expected):
            raise ValueError("共享输入变化，不能生成评审指纹")
        inputs[relative] = expected
    checklists = checklist_inputs(feature, roles)
    inputs.update(checklists)
    project_sources = {}
    for current_role in roles:
        metadata, sources = project_governance(root, feature, current_role)
        inputs[metadata.relative_to(feature).as_posix()] = input_digest(metadata)
        project_sources.update(sources)
        parse_tasks(feature, current_role)
        inputs[f"{current_role}/tasks.md"] = input_text_digest(task_definitions(feature, current_role))
        inputs[f"{current_role}/plan.md"] = input_digest(require_file(feature, f"{current_role}/plan.md"))
        for name in ("research.md", "data-model.md", "quickstart.md"):
            path = safe_path(feature, feature / current_role / name)
            if path.exists():
                inputs[f"{current_role}/{name}"] = input_digest(require_file(feature, f"{current_role}/{name}"))
        contracts = safe_path(feature, feature / current_role / "contracts")
        if contracts.exists():
            for path in sorted(contracts.rglob("*")):
                safe_path(feature, path)
                if path.is_file() and not input_audit.is_ignored_metadata(path):
                    inputs[path.relative_to(feature).as_posix()] = input_digest(require_file(feature, path.relative_to(feature)))
    task_sets = _validate_task_graph(feature, roles, required_roles(config))
    for dependency_role in task_sets:
        if dependency_role not in roles:
            inputs[f"{dependency_role}/tasks.md"] = input_text_digest(task_definitions(feature, dependency_role))
    workspace_inputs = dict(project_sources)
    governance_sources = [".specify/memory/constitution.md", "AGENTS.md"]
    if "backend" in roles:
        governance_sources.append("docs/java-review-standards.md")
    for relative in governance_sources:
        path = safe_path(root, root / relative)
        if path.exists():
            workspace_inputs[relative] = input_digest(require_file(root, relative))
    team_dir = Path(team_dir or BASE_DIR)
    identities = {}
    for name in ("common", "product", *roles):
        path = require_file(team_dir, f"roles/{name}.md")
        identities[f"roles/{name}.md"] = digest(path)
    if role == "team":
        if not isinstance(role_receipts, dict) or set(role_receipts) != set(roles):
            raise ValueError("团队评审须绑定所有必需角色的当前通过回执")
        for current_role in roles:
            if not isinstance(role_receipts[current_role], dict) or role_receipts[current_role].get("passed") is not True:
                raise ValueError(f"缺少 {current_role} 当前通过回执")
            paths = review_paths(feature, current_role)
            for key in ("result", "markdown", "receipt"):
                path = require_file(feature, paths[key].relative_to(feature))
                inputs[path.relative_to(feature).as_posix()] = digest(path)
    elif role_receipts:
        raise ValueError("角色评审不接受团队回执输入")
    return {"schema_version": SCHEMA_VERSION, "role": role, "required_roles": required_roles(config),
            "review_roles": roles,
            "gates": config, "shared": shared, "inputs": inputs, "workspace_inputs": workspace_inputs,
            "checklists": sorted(checklists),
            "role_identity": identities, "template": template,
            "role_receipts": {name: object_hash(receipt) for name, receipt in (role_receipts or {}).items()}}


def new_review_context(fingerprint, role):
    if fingerprint.get("role") != role:
        raise ValueError("评审上下文角色不一致")
    return {"schema_version": SCHEMA_VERSION, "run_id": uuid.uuid4().hex, "role": role,
            "review_scope": fingerprint.get("review_roles", fingerprint["required_roles"]) if role == "team" else [role],
            "input_fingerprint": fingerprint,
            "required_checks": list(CHECKS) + (["handoff_mapping"] if role in ("frontend", "backend") else []),
            "mandatory_checks": list(CHECKS) + (["handoff_mapping"] if role in ("frontend", "backend") else [])}


def _input_evidence(feature, references, fingerprint):
    references = _texts(references, "evidence", True)
    verified = {}
    for relative in references:
        if relative.startswith("workspace:"):
            filename = relative[len("workspace:"):]
            if filename not in fingerprint["workspace_inputs"]:
                raise ValueError(f"评审证据不属于本轮输入：{relative}")
            path = require_file(Path(feature).parent.parent, filename)
            expected = fingerprint["workspace_inputs"][filename]
            actual = input_digest(path) if str(expected).startswith("content-v1:") else digest(path)
        else:
            if Path(relative).is_absolute() or ".." in Path(relative).parts or relative not in fingerprint["inputs"]:
                raise ValueError(f"评审证据须引用本轮真实输入：{relative}")
            path = require_file(feature, relative)
            expected = fingerprint["inputs"][relative]
            if relative in (f"{name}/tasks.md" for name in ROLES):
                text = task_definitions(feature, Path(relative).parts[0])
                actual = (input_text_digest(text) if str(expected).startswith("content-v1:")
                          else hashlib.sha256(text.encode()).hexdigest())
            else:
                actual = input_digest(path) if str(expected).startswith("content-v1:") else digest(path)
        if actual != expected:
            raise ValueError(f"评审证据已变化：{relative}")
        verified[relative] = actual
    return verified


def _delivery_mapping(feature, role, record):
    tasks = parse_tasks(feature, role)
    phases = record.get("task_phases")
    if not isinstance(phases, dict) or set(phases) != set(tasks) or any(value not in TASK_PHASES for value in phases.values()):
        raise ValueError("研发评审 task_phases 必须覆盖全部任务且使用有效阶段")
    mapping = record.get("delivery_scope")
    if not isinstance(mapping, dict) or not mapping:
        raise ValueError("研发评审须记录非空 delivery_scope")
    common = _texts(record.get("common_task_ids"), "common_task_ids")
    referenced = set(common)
    for scope, identifiers in mapping.items():
        _text(scope, "delivery_scope key")
        referenced.update(_texts(identifiers, f"delivery_scope.{scope}", True))
    if not referenced or any(identifier not in tasks or phases[identifier] != "pre_handoff" for identifier in referenced):
        raise ValueError("提测前置映射只能引用本角色 pre_handoff 任务")
    if {identifier for identifier, phase in phases.items() if phase == "pre_handoff"} != referenced:
        raise ValueError("所有 pre_handoff 任务均须映射到范围或共用前置任务")
    for identifier, task in tasks.items():
        if phases[identifier] != "pre_handoff":
            continue
        for dependency_role, dependency_id in task["dependencies"]:
            if dependency_role == role and (dependency_id not in tasks or phases[dependency_id] != "pre_handoff"):
                raise ValueError(f"提测前置任务不能依赖本角色非前置阶段：{role}:{identifier} -> {role}:{dependency_id}")
    return mapping, common


def _validate_task_graph(feature, initial_roles, applicable_roles, phase_records=None):
    """Validate explicit task references and cycles with iterations bounded by input size."""
    applicable = set(applicable_roles)
    queue = list(dict.fromkeys(initial_roles))
    task_sets = {}
    graph = {}
    if not set(queue).issubset(applicable) or not applicable.issubset(ROLES):
        raise ValueError("任务图包含不适用角色")
    # At most three applicable roles can enter this queue. Referenced role task files
    # are checked, while unrelated roles need not exist before their own review.
    for index in range(len(applicable)):
        if index >= len(queue):
            break
        current_role = queue[index]
        if current_role not in task_sets:
            task_sets[current_role] = parse_tasks(feature, current_role)
        tasks = task_sets[current_role]
        for identifier, task in tasks.items():
            node = (current_role, identifier)
            references = set(task["dependencies"])
            for target_role, target_id in references:
                if target_role not in applicable:
                    raise ValueError(f"任务依赖指向未参与角色：{current_role}:{identifier} -> {target_role}:{target_id}")
                if target_role not in task_sets:
                    task_sets[target_role] = parse_tasks(feature, target_role)
                if target_id not in task_sets[target_role]:
                    raise ValueError(f"任务依赖不存在：{current_role}:{identifier} -> {target_role}:{target_id}")
                if target_role not in queue:
                    queue.append(target_role)
                if phase_records and current_role in phase_records and target_role in phase_records:
                    source_phase = phase_records[current_role]["task_phases"][identifier]
                    target_phase = phase_records[target_role]["task_phases"][target_id]
                    if source_phase == "pre_handoff" and target_phase != "pre_handoff":
                        raise ValueError(f"提测前置任务不能依赖研发非前置阶段：{current_role}:{identifier} -> {target_role}:{target_id}")
            graph[node] = references
    # Kahn traversal visits no more nodes than there are task rows, even if every
    # task is checked complete. Checkbox state cannot make a cycle valid.
    dependents = {node: [] for node in graph}
    degrees = {node: len(references) for node, references in graph.items()}
    for node, references in graph.items():
        for target in references:
            dependents[target].append(node)
    ready = sorted(node for node, degree in degrees.items() if degree == 0)
    processed = 0
    for index in range(len(graph)):
        if index >= len(ready):
            break
        processed += 1
        for node in dependents[ready[index]]:
            degrees[node] -= 1
            if degrees[node] == 0:
                ready.append(node)
    if processed != len(graph):
        blocked = ", ".join(f"{name}:{identifier}" for (name, identifier), degree in sorted(degrees.items()) if degree > 0)
        raise ValueError(f"任务依赖存在环：{blocked}")
    return task_sets


def dependency_completion(feature, roots, applicable_roles, include_roots=False):
    """Validate and bind completion of only the roots' reachable prerequisites.

    Task files still receive the existing structural validation, independent of
    checkbox state. Traversal is bounded by the number of validated task rows;
    unrelated future tasks do not enter the completion set.
    """
    roots = list(roots)
    if not roots or any(not isinstance(node, (tuple, list)) or len(node) != 2
                        or node[0] not in ROLES or not isinstance(node[1], str)
                        for node in roots):
        raise ValueError("依赖完成校验须提供明确的角色任务集合")
    roots = list(dict.fromkeys(tuple(node) for node in roots))
    initial_roles = list(dict.fromkeys(role for role, _ in roots))
    task_sets = _validate_task_graph(feature, initial_roles, applicable_roles)
    for role, identifier in roots:
        if identifier not in task_sets[role]:
            raise ValueError(f"依赖校验根任务不存在：{role}:{identifier}")
    queue = []
    seen = set()

    def enqueue(node):
        if node not in seen:
            seen.add(node)
            queue.append(node)

    for role, identifier in roots:
        if include_roots:
            enqueue((role, identifier))
        else:
            for dependency in task_sets[role][identifier]["dependencies"]:
                enqueue(dependency)
    task_count = sum(len(tasks) for tasks in task_sets.values())
    for index in range(task_count):
        if index >= len(queue):
            break
        role, identifier = queue[index]
        for dependency in task_sets[role][identifier]["dependencies"]:
            enqueue(dependency)
    completion = {f"{role}:{identifier}": task_sets[role][identifier]["completed"]
                  for role, identifier in sorted(seen)}
    incomplete = [qualified for qualified, completed in completion.items() if not completed]
    if incomplete:
        raise ValueError(f"任务前置依赖未完成：{', '.join(incomplete)}")
    return completion


def _team_phase_records(feature, fingerprint):
    records = {}
    for current_role in fingerprint["required_roles"]:
        if current_role not in ("frontend", "backend"):
            continue
        relative = review_paths(feature, current_role)["result"].relative_to(feature).as_posix()
        _input_evidence(feature, [relative], fingerprint)
        record = read_json(require_file(feature, relative))
        if record.get("role") != current_role or record.get("schema_version") != SCHEMA_VERSION or record.get("conclusion") != "passed":
            raise ValueError(f"团队评审缺少 {current_role} 当前通过的任务映射")
        _delivery_mapping(feature, current_role, record)
        records[current_role] = record
    return records


def validate_review(feature, role, record, fingerprint, context):
    required = ("schema_version", "role", "run_id", "review_scope", "input_fingerprint", "completed", "checks", "findings", "conclusion")
    optional = ("task_phases", "delivery_scope", "common_task_ids") if role in ("frontend", "backend") else ()
    _keys(record, required, optional)
    if not isinstance(context, dict):
        raise ValueError("评审上下文必须为对象")
    if context.get("schema_version") != SCHEMA_VERSION or context.get("role") != role:
        raise ValueError("评审上下文 schema_version/role 不匹配")
    if record["schema_version"] != SCHEMA_VERSION or record["role"] != role:
        raise ValueError("评审 schema_version/role 不匹配")
    if record["run_id"] != context.get("run_id") or not re.fullmatch(r"[a-f0-9]{32}", str(record["run_id"])):
        raise ValueError("评审不是本轮运行的结果")
    scope = fingerprint.get("review_roles", fingerprint["required_roles"]) if role == "team" else [role]
    if record["review_scope"] != scope or context.get("review_scope") != scope:
        raise ValueError("评审范围不匹配")
    if record["input_fingerprint"] != fingerprint or context.get("input_fingerprint") != fingerprint:
        raise ValueError("评审输入指纹变化或不是本轮输入")
    if record["completed"] is not True:
        raise ValueError("评审尚未完成")
    checks = record["checks"]
    names = (*CHECKS, "handoff_mapping") if role in ("frontend", "backend") else CHECKS
    _keys(checks, names)
    blocked = False
    for name, check in checks.items():
        _keys(check, ("status", "evidence"), ("reason",))
        if check["status"] not in ("passed", "failed", "not_applicable"):
            raise ValueError(f"评审检查状态无效：{name}")
        if check["status"] != "passed":
            _text(check.get("reason"), f"checks.{name}.reason")
        evidence = _input_evidence(feature, check["evidence"], fingerprint)
        if name == "governance":
            required_evidence = {f"workspace:{filename}" for filename in fingerprint["workspace_inputs"]}
            required_evidence.update(filename for filename in fingerprint["inputs"] if filename.endswith("/governance.json"))
            if not required_evidence.issubset(evidence):
                raise ValueError("治理检查证据须覆盖所有本轮治理登记及适用治理文件")
        if name == "requirements_quality" and not set(fingerprint["checklists"]).issubset(evidence):
            raise ValueError("需求质量检查证据须覆盖本轮共享及角色质量清单")
        blocked = blocked or check["status"] == "failed"
    findings = record["findings"]
    if not isinstance(findings, list):
        raise ValueError("findings 必须为列表")
    ids = set()
    for finding in findings:
        _keys(finding, ("id", "severity", "blocking", "summary", "evidence"))
        identifier = _text(finding["id"], "finding.id")
        if identifier in ids:
            raise ValueError("评审问题编号重复")
        ids.add(identifier)
        if finding["severity"] not in ("CRITICAL", "HIGH", "MEDIUM", "LOW") or type(finding["blocking"]) is not bool:
            raise ValueError("评审问题等级/阻塞标志无效")
        _text(finding["summary"], "finding.summary")
        _input_evidence(feature, finding["evidence"], fingerprint)
        blocked = blocked or finding["blocking"] or finding["severity"] in ("CRITICAL", "HIGH")
    if role in ("frontend", "backend"):
        _delivery_mapping(feature, role, record)
    phase_records = _team_phase_records(feature, fingerprint) if role == "team" else ({role: record} if role in ("frontend", "backend") else {})
    initial_roles = scope
    _validate_task_graph(feature, initial_roles, fingerprint["required_roles"], phase_records)
    expected = "blocked" if blocked else "passed"
    if record["conclusion"] != expected:
        raise ValueError("评审自报结论与宿主计算的阻塞情况不一致")
    return not blocked


def _attempt_record(feature, role, run_id, status):
    paths = review_paths(feature, role)
    return {"schema_version": SCHEMA_VERSION, "role": role, "run_id": run_id,
            "status": status,
            "output_paths": {name: paths[name].relative_to(feature.parent.parent).as_posix()
                             for name in ("markdown", "result")}}


def _archived_absolute_attempt(feature, role, attempt, relative):
    """Prove a relocated, completed legacy attempt from its own archived receipt."""
    outputs = attempt["output_paths"]
    if attempt["status"] == "pending" or not isinstance(outputs, dict) or not isinstance(outputs.get("markdown"), str):
        return False
    markdown = Path(outputs["markdown"])
    suffix = Path(relative["markdown"]).parts
    if not markdown.is_absolute() or ".." in markdown.parts or markdown.parts[-len(suffix):] != suffix:
        return False
    old_root = markdown.parents[len(suffix) - 1]
    if outputs != {name: str(old_root / path) for name, path in relative.items()}:
        return False
    archive = review_paths(feature, role)["receipt"].parent / "history/review" / attempt["run_id"] / "review-receipt.json"
    if not safe_path(feature, archive).is_file():
        return False
    receipt = read_json(archive)
    context = receipt.get("context")
    return (receipt.get("role") == role and receipt.get("passed") is (attempt["status"] == "passed")
            and isinstance(context, dict) and context.get("run_id") == attempt["run_id"]
            and context.get("role") == role and context.get("output_paths") == outputs)


def _validate_attempt(feature, role, attempt):
    _keys(attempt, ("schema_version", "role", "run_id", "status", "output_paths"))
    if attempt["schema_version"] != SCHEMA_VERSION or attempt["role"] != role:
        raise ValueError("评审归属记录 schema_version/role 不匹配")
    if not re.fullmatch(r"[a-f0-9]{32}", str(attempt["run_id"])) or attempt["status"] not in ("pending", "passed", "blocked"):
        raise ValueError("评审归属记录 run_id/status 无效")
    expected = _attempt_record(feature, role, attempt["run_id"], attempt["status"])
    relative = expected["output_paths"]
    current_absolute = {name: str(feature.parent.parent / path) for name, path in relative.items()}
    if (attempt["output_paths"] not in (relative, current_absolute)
            and not _archived_absolute_attempt(feature, role, attempt, relative)):
        raise ValueError("评审归属记录不匹配当前本地输出路径")
    return attempt


def _archive_attempt(feature, role, attempt):
    """Keep partial or malformed managed outputs before a retry can replace them."""
    paths = review_paths(feature, role)
    archive = safe_path(feature, paths["attempt"].parent / "history" / "review-attempts" / attempt["run_id"])
    contents = {"attempt.json": paths["attempt"].read_bytes()}
    for key, name in (("markdown", "review.md"), ("result", "review.json"), ("receipt", "previous-receipt.json")):
        path = paths[key]
        if path.exists():
            if not path.is_file():
                raise ValueError(f"评审归档输入不是文件：{path}")
            contents[name] = path.read_bytes()
    receipt_run_id = None
    if paths["receipt"].exists():
        try:
            receipt = read_json(paths["receipt"])
            if isinstance(receipt.get("context"), dict):
                receipt_run_id = receipt["context"].get("run_id")
        except ValueError:
            # Preserve unreadable receipt bytes too; they are not accepted as a pass.
            receipt_run_id = "unreadable"
    metadata = {"schema_version": SCHEMA_VERSION, "role": role,
                "attempt_run_id": attempt["run_id"], "previous_receipt_run_id": receipt_run_id,
                "note": "previous-receipt.json retains the existing receipt, which may belong to an earlier attempt; this archive is not a passing review."}
    contents["archive.json"] = (json.dumps(metadata, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if archive.exists() and not archive.is_dir():
        raise ValueError("评审尝试历史路径不是目录")
    # Check all collisions before any archive write or change to the active marker.
    for name, content in contents.items():
        destination = safe_path(feature, archive / name)
        if destination.exists() and (not destination.is_file() or destination.read_bytes() != content):
            raise ValueError("评审尝试历史已有不同内容，拒绝覆盖")
    archive.mkdir(parents=True, exist_ok=True)
    for name, content in contents.items():
        destination = safe_path(feature, archive / name)
        if not destination.exists():
            destination.write_bytes(content)
    return archive


def start_review(feature, role, context):
    """Protect unmanaged reports and invalidate the old pass before AI dispatch."""
    if not isinstance(context, dict) or context.get("schema_version") != SCHEMA_VERSION or context.get("role") != role or not re.fullmatch(r"[a-f0-9]{32}", str(context.get("run_id"))):
        raise ValueError("评审尝试上下文无效")
    paths = review_paths(feature, role)
    if paths["attempt"].exists():
        previous = _validate_attempt(feature, role, read_json(paths["attempt"]))
        _archive_attempt(feature, role, previous)
    elif any(paths[name].exists() for name in ("markdown", "result", "receipt")):
        raise ValueError("已有评审文件没有有效宿主归属记录，拒绝覆盖；请先保留人工文件并明确整理目标路径")
    safe_path(feature, paths["attempt"].parent).mkdir(parents=True, exist_ok=True)
    record = _attempt_record(feature, role, context["run_id"], "pending")
    write_json(paths["attempt"], record)
    return record


def record_review(feature, role, context, current_fingerprint, template):
    if current_fingerprint != context.get("input_fingerprint"):
        raise ValueError("评审期间输入变化，未登记通过")
    paths = review_paths(feature, role)
    if paths["attempt"].exists():
        attempt = _validate_attempt(feature, role, read_json(paths["attempt"]))
        if attempt.get("run_id") != context.get("run_id") or attempt.get("role") != role or attempt.get("status") != "pending":
            raise ValueError("评审尝试与当前运行不匹配")
    result = read_json(require_file(feature, paths["result"].relative_to(feature)))
    passed = validate_review(feature, role, result, current_fingerprint, context)
    markdown = require_file(feature, paths["markdown"].relative_to(feature))
    receipt = {"schema_version": SCHEMA_VERSION, "at": datetime.now(timezone.utc).isoformat(),
               "role": role, "passed": passed, "fingerprint": current_fingerprint,
               "template": template, "context": context, "result": result,
               "outputs": {"markdown": digest(markdown), "result": digest(paths["result"])}}
    archive = safe_path(feature, paths["receipt"].parent / "history" / "review" / context["run_id"])
    contents = {"review.md": markdown.read_bytes(), "review.json": paths["result"].read_bytes(),
                "review-receipt.json": (json.dumps(receipt, ensure_ascii=False, indent=2) + "\n").encode("utf-8")}
    for name, content in contents.items():
        destination = safe_path(feature, archive / name)
        if destination.exists() and destination.read_bytes() != content:
            raise ValueError("评审历史归档已有不同内容，拒绝覆盖")
    archive.mkdir(parents=True, exist_ok=True)
    for name, content in contents.items():
        destination = safe_path(feature, archive / name)
        if not destination.exists():
            destination.write_bytes(content)
    receipt["archive"] = archive.relative_to(feature).as_posix()
    write_json(paths["receipt"], receipt)
    write_json(paths["attempt"], _attempt_record(feature, role, context["run_id"], "passed" if passed else "blocked"))
    return receipt


def current_review(feature, role, fingerprint, template, *, receipt=None):
    paths = review_paths(feature, role)
    if receipt is None:
        receipt = read_json(require_file(feature, paths["receipt"].relative_to(feature)))
    _keys(receipt, ("schema_version", "at", "role", "passed", "fingerprint", "template", "context", "result", "outputs", "archive"))
    if receipt["schema_version"] != SCHEMA_VERSION or receipt["role"] != role or receipt["passed"] is not True:
        raise ValueError(f"{role} 评审未通过")
    if not isinstance(receipt["context"], dict):
        raise ValueError("评审回执上下文必须为对象")
    attempt = _validate_attempt(feature, role, read_json(require_file(feature, paths["attempt"].relative_to(feature))))
    if attempt["schema_version"] != SCHEMA_VERSION or attempt["role"] != role or attempt["status"] != "passed" or attempt["run_id"] != receipt["context"].get("run_id"):
        raise ValueError(f"{role} 最近评审尚未通过，不复用旧通过回执")
    if receipt["fingerprint"] != fingerprint or receipt["template"] != template:
        raise ValueError(f"{role} 评审输入或模板变化，请重新 review")
    result = read_json(require_file(feature, paths["result"].relative_to(feature)))
    if result != receipt["result"] or not validate_review(feature, role, result, fingerprint, receipt["context"]):
        raise ValueError(f"{role} 评审结果变化或未通过")
    outputs = {name: digest(require_file(feature, paths[key].relative_to(feature)))
               for name, key in (("markdown", "markdown"), ("result", "result"))}
    if receipt["outputs"] != outputs:
        raise ValueError(f"{role} 评审报告已变化，请重新 review")
    return receipt


def handoff_scope(feature, role, record, review_receipt):
    if role not in ("frontend", "backend"):
        raise ValueError("提测前置集合仅适用于研发角色")
    if review_receipt.get("passed") is not True or review_receipt.get("role") != role:
        raise ValueError("提测须使用本角色已通过评审映射")
    if record.get("schema_version") != "1.1":
        raise ValueError("严格模式提测记录 schema_version 必须为 1.1")
    result = review_receipt.get("result")
    if not isinstance(result, dict):
        raise ValueError("提测缺少已评审任务映射")
    mapping, common = _delivery_mapping(feature, role, result)
    fingerprint = review_receipt.get("fingerprint")
    if not isinstance(fingerprint, dict):
        raise ValueError("提测缺少已评审适用角色指纹")
    applicable_roles = _texts(fingerprint.get("required_roles"), "required_roles", True)
    _validate_task_graph(feature, [role], applicable_roles, {role: result})
    scope = _texts(record.get("scope"), "scope", True)
    identifiers = set(common)
    for requirement in scope:
        if requirement not in mapping:
            raise ValueError(f"提测范围没有已评审映射：{requirement}")
        identifiers.update(mapping[requirement])
    declared = _texts(record.get("task_ids"), "task_ids", True)
    if set(declared) != identifiers:
        raise ValueError("提测 task_ids 与已评审范围前置集合不一致")
    tasks = parse_tasks(feature, role)
    closure_completion = dependency_completion(
        feature, [(role, identifier) for identifier in sorted(identifiers)],
        applicable_roles, include_roots=True)
    return {"task_ids": sorted(identifiers), "completion": {identifier: tasks[identifier]["completed"] for identifier in sorted(identifiers)},
            "closure_completion": closure_completion,
            "task_definition": input_text_digest(task_definitions(feature, role)),
            "review": object_hash(review_receipt)}


def development_roles(config):
    """Keep existing configurations on both development roles until explicitly scoped."""
    selected = config.get("development_roles", ["frontend", "backend"])
    return [role for role in ("frontend", "backend") if role in selected]


def contract_confirmation_roles(config):
    """Default to participating developers; explicit confirmation does not remove a developer."""
    return list(config.get("contracts", {}).get("confirmation_roles", development_roles(config)))


def review_roles(config, role):
    """Development can start after its own review while QA planning follows later."""
    return development_roles(config) if role == "team" else [role]


def validate_development_dependencies(feature, receipts, applicable_roles, roots=None):
    """Check reviewed phases for all development tasks or only actual dependencies."""
    records = {role: receipt["result"] for role, receipt in receipts.items()}
    if roots is None:
        _validate_task_graph(feature, list(receipts), applicable_roles, records)
        return
    task_sets = _validate_task_graph(feature, list(dict.fromkeys(role for role, _ in roots)), applicable_roles)
    queue = list(dict.fromkeys(roots))
    seen = set(queue)
    task_count = sum(len(tasks) for tasks in task_sets.values())
    for index in range(task_count):
        if index >= len(queue):
            break
        role, identifier = queue[index]
        for target_role, target_id in task_sets[role][identifier]["dependencies"]:
            if role in records and target_role in records:
                source_phase = records[role]["task_phases"][identifier]
                target_phase = records[target_role]["task_phases"][target_id]
                if source_phase == "pre_handoff" and target_phase != "pre_handoff":
                    raise ValueError(f"提测前置任务不能依赖研发非前置阶段：{role}:{identifier} -> {target_role}:{target_id}")
            target = (target_role, target_id)
            if target not in seen:
                seen.add(target)
                queue.append(target)


def input_text_digest(text):
    """Normalize explicit Markdown formatting only, never natural-language meaning."""
    text = text.replace("\r\n", "\n")
    # Literal constructs can give trailing newlines meaning. Keep them intact;
    # indentation, hard breaks, paragraph breaks and all text always remain.
    if not re.search(r"[`<]|~~~|^(?: {4}|\t)|\\\n?$", text, re.MULTILINE):
        text = text.rstrip("\n")
    return "content-v1:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def input_digest(path):
    """Content identity for planning inputs; evidence and audit use digest()."""
    path = Path(path)
    if path.suffix.lower() == ".md":
        return input_text_digest(path.read_bytes().decode("utf-8"))
    if path.suffix.lower() in (".json", ".yaml", ".yml"):
        try:
            content = input_contracts.canonical_input(path)
        except (ValueError, UnicodeError, RecursionError):
            # Do not infer equivalence for ambiguous or unsupported documents.
            # Applicable schema validation still rejects invalid contracts.
            return digest(path)
        return "content-v1:" + hashlib.sha256(content).hexdigest()
    return digest(path)


def input_matches(path, expected):
    """Old byte-only records may be reused only while the bytes still match."""
    return expected == (input_digest(path) if str(expected).startswith("content-v1:") else digest(path))
