"""Select configured libraries and bind their business/audit clients."""

from copy import deepcopy

from client import Client, KnowledgeError, identifier
from native import NativeStore


def configured_store(config, write=False, client_class=Client, store_class=NativeStore):
    if config.get("format_policy") not in (None, "external_only"):
        raise KnowledgeError("未知的格式策略")
    if config.get("format_policy") == "external_only" and not config.get(
        "verification"
    ):
        raise KnowledgeError("现行格式策略需要独立核验库配置")
    audit = None
    if config.get("verification"):
        verification = config["verification"]
        if (
            not isinstance(verification, dict)
            or "kb_id" not in verification
            or set(verification) - {"kb_id", "reader", "writer"}
        ):
            raise KnowledgeError("核验库配置只接受kb_id及可选的reader、writer凭据引用")
        if verification["kb_id"] == config.get("kb_id"):
            raise KnowledgeError("核验库须与业务库隔离")
        audit = store_class(client_class(dict(config, **verification), write=write))
    return (
        store_class(client_class(config, write=write), audit)
        if audit
        else store_class(client_class(config, write=write))
    )


def library_configs(config, selectors=None, multiple=False):
    """Resolve aliases/IDs before clients or writes are constructed."""
    selectors = [] if selectors is None else selectors
    if "libraries" not in config:
        if selectors and any(
            value not in {config.get("kb_id"), config.get("name")}
            for value in selectors
        ):
            raise KnowledgeError("所选知识库不在当前配置中")
        return [config]
    entries = config["libraries"]
    if not isinstance(entries, list) or not entries or "kb_id" in config:
        raise KnowledgeError("多库配置须提供非空libraries，不能同时设置顶层kb_id")
    common = {key: value for key, value in config.items() if key != "libraries"}
    libraries, names, ids = [], set(), set()
    allowed = {
        "name",
        "kb_id",
        "reader",
        "writer",
        "verification",
        "shared_repositories",
        "review_days",
        "format_policy",
    }
    for entry in entries:
        if (
            not isinstance(entry, dict)
            or not {"name", "kb_id"} <= set(entry)
            or set(entry) - allowed
        ):
            raise KnowledgeError("libraries每项须有name和kb_id，其他字段仅支持库级覆盖")
        name, kb_id = entry["name"], identifier(entry["kb_id"])
        if not isinstance(name, str) or not name or name != name.strip():
            raise KnowledgeError("知识库名称须为非空字符串，不能带首尾空白")
        if name in names or kb_id in ids:
            raise KnowledgeError("知识库名称或ID重复，无法可靠选择")
        names.add(name)
        ids.add(kb_id)
        libraries.append(deepcopy(dict(common, **entry)))
    for library in libraries:
        verification = library.get("verification")
        if verification is not None and (
            not isinstance(verification, dict)
            or "kb_id" not in verification
            or set(verification) - {"kb_id", "reader", "writer"}
        ):
            raise KnowledgeError("核验库配置须包含kb_id，可覆盖reader和writer")
        if verification and identifier(verification["kb_id"]) in ids:
            raise KnowledgeError("核验库不能同时列为待查询业务库")
    if selectors:
        selected = []
        for value in selectors:
            matches = [
                item for item in libraries if value in {item["name"], item["kb_id"]}
            ]
            if len(matches) != 1:
                raise KnowledgeError("所选知识库不存在或名称与ID有歧义")
            if matches[0] not in selected:
                selected.append(matches[0])
        libraries = selected
    if not multiple and len(libraries) != 1:
        raise KnowledgeError(
            "此命令须用--kb明确选择一个知识库；不能跨库读取或写入同名页面"
        )
    return libraries
