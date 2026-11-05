"""Construct isolated business/audit clients only from configured credential refs."""

from client import Client, KnowledgeError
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
        if set(verification) != {"kb_id", "reader", "writer"}:
            raise KnowledgeError("核验库配置只接受库ID和专用凭据引用")
        if (
            verification["reader"] == config["reader"]
            or verification["writer"] == config["writer"]
        ):
            raise KnowledgeError("核验库需要独立凭据引用，不得复用业务库凭据")
        audit = store_class(client_class(dict(config, **verification), write=write))
    return (
        store_class(client_class(config, write=write), audit)
        if audit
        else store_class(client_class(config, write=write))
    )
