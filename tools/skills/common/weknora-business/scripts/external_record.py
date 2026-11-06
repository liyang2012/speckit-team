"""Version-bound native audit pages; no business prose is stored in this library."""

from copy import deepcopy
import json
from urllib.parse import quote
from uuid import uuid4

from client import KnowledgeError, identifier
from governance import RecordError, validate_record, material_sha
from source_check import digest

BEGIN = "\n\n<!-- weknora-business-ref:v2:begin -->\n"
END = "\n<!-- weknora-business-ref:v2:end -->"
JSON = "<!-- weknora-business-reference\n"
AUDIT_BEGIN = "\n```json\n"
AUDIT_END = "\n```\n"
IDENTITY = ("rule_id", "capability", "kind", "scope")


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def identity(g):
    return {k: deepcopy(g.get(k, [] if k == "scope" else None)) for k in IDENTITY}


def split_reference(content):
    if BEGIN not in content:
        if "weknora-business-ref:v2" in content:
            raise RecordError("外置核验引用标记损坏")
        return content, None
    body, tail = content.split(BEGIN, 1)
    try:
        if not tail.endswith(END) or tail.count(JSON) != 1 or content.count(BEGIN) != 1:
            raise ValueError()
        raw = tail.split(JSON, 1)[1].split("\n-->", 1)[0]
        ref = json.loads(raw)
        if set(ref) != {"format_version", "identity", "audit_slug", "audit_version"}:
            raise ValueError()
        if (
            ref["format_version"] != 2
            or type(ref["audit_version"]) is not int
            or ref["audit_version"] < 1
        ):
            raise ValueError()
        if not isinstance(ref["identity"], dict) or set(ref["identity"]) != set(
            IDENTITY
        ):
            raise ValueError()
        validate_record(ref["identity"])
        for part in ref["audit_slug"].split("/"):
            identifier(part)
        if not ref["audit_slug"].startswith("audit/"):
            raise ValueError()
    except (ValueError, KeyError, TypeError, AttributeError):
        raise RecordError("外置核验引用无效；正文只能作导航") from None
    return body, ref


def join_reference(body, g, audit_slug, audit_version=1):
    ref = {
        "format_version": 2,
        "identity": identity(g),
        "audit_slug": audit_slug,
        "audit_version": audit_version,
    }
    tags = "、".join(g.get("scope") or []) or "以正文范围为准"
    text = (
        "## 核验引用\n\n"
        f"格式：2；规则：{g.get('rule_id') or '无编号'}；能力：{g.get('capability')}；"
        f"角色：{g.get('kind')}；scope：{tags}。\n\n"
        f"核验记录：`{audit_slug}`，版本 {audit_version}。通过薄 CLI 联合读取与检查绑定；"
        "普通跨库链接不代表已核验。\n"
    )
    return body + BEGIN + text + "\n" + JSON + canonical(ref) + "\n-->" + END


def binding(page, body):
    return {
        "knowledge_base_id": page["knowledge_base_id"],
        "page_id": page["id"],
        "slug": page["slug"],
        "version": page["version"],
        "content_sha256": digest(page["content"]),
        "body_sha256": digest(body),
        # Native empty aliases round-trip as null. Normalize the transport
        # binding only; historical semantic review hashes remain unchanged.
        "material_sha256": material_sha(
            dict(page, aliases=page.get("aliases") or []), body
        ),
    }


def audit_content(page, body, g):
    validate_record(g)
    payload = {"format_version": 2, "binding": binding(page, body), "governance": g}
    note = (
        "# 版本绑定核验记录\n\n"
        f"业务页：`{page['slug']}`，版本 {page['version']}。\n\n"
        f"保留审校状态：{g.get('review_status', 'unknown')}；"
        f"语义日期：{g.get('semantic_verified_at') or '未知'}；"
        f"冲突 {len(g.get('conflicts') or [])} 项。\n\n"
        "以下完整 JSON 保留证据、源码基准、审校历史、关联、冲突和运行证据。"
        "未被目标业务页引用的候选不构成有效核验；格式迁移不等于源码或运行验收。\n"
    )
    return (
        note
        + AUDIT_BEGIN
        + json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2)
        + AUDIT_END
    )


def parse_audit(audit):
    try:
        content = audit["content"]
        if content.count(AUDIT_BEGIN) != 1 or not content.endswith(AUDIT_END):
            raise ValueError()
        data = json.loads(content.split(AUDIT_BEGIN, 1)[1][: -len(AUDIT_END)])
        if (
            set(data) != {"format_version", "binding", "governance"}
            or data["format_version"] != 2
        ):
            raise ValueError()
        validate_record(data["governance"])
        return data
    except (KeyError, TypeError, ValueError):
        raise RecordError("独立核验记录损坏") from None


def resolve(store, page, body, ref):
    if store.audit_store is None:
        raise RecordError("未配置专用核验库，禁止从业务库代读核验记录")
    audit = store.audit_store.page(ref["audit_slug"])
    data = parse_audit(audit)
    if audit["version"] != ref["audit_version"] or audit.get("status") != "published":
        raise RecordError("核验页版本或发布状态失配")
    if (
        data["binding"] != binding(page, body)
        or identity(data["governance"]) != ref["identity"]
    ):
        raise RecordError("核验记录与目标页身份、版本或摘要失配")
    return data["governance"], audit


def publish(store, data, g, apply=False, **fields):
    if store.audit_store is None:
        raise KnowledgeError("外置发布需要专用核验库")
    original = store.page(data["page"]["slug"])
    if original["version"] != data["page"]["version"]:
        raise KnowledgeError("页面版本冲突，已重新读取；未发布候选", 409)
    if not data.get("_historical_recovery") and split_reference(original["content"])[1]:
        store.record(
            original
        )  # Refuse a damaged or concurrently changed active record.
    body = data["page"]["content"]
    slug = "audit/" + original["id"] + "/" + uuid4().hex
    target = dict(original, **fields, version=original["version"] + 1)
    target["content"] = join_reference(body, g, slug)
    content = audit_content(target, body, g)
    payload = {
        k: target[k]
        for k in ("content", "title", "summary", "page_type", "status", "aliases")
    }
    payload["version"] = original["version"]
    # JSON null means "do not update" for the native optional aliases field.
    # An explicit empty array is needed when restoring an empty historical set.
    payload["aliases"] = target.get("aliases") or []
    if not apply:
        return {
            "preview": payload,
            "slug": original["slug"],
            "audit_candidate": {"slug": slug, "content": content},
        }
    candidate = {
        "slug": slug,
        "title": "核验 " + original["slug"] + " v" + str(target["version"]),
        "page_type": "summary",
        "status": "published",
        "summary": "版本绑定的证据与历史审校记录。",
        "content": content,
        "aliases": [],
    }
    # Never retry an uncertain POST or CAS. Inspect the unique candidate/target first.
    try:
        store.audit_store.call("POST", "/pages", candidate)
    except KnowledgeError as exc:
        try:
            observed = store.audit_store.page(slug)
            if observed["content"] != content or observed["version"] != 1:
                raise RecordError("候选回读失配")
        except KnowledgeError:
            return {
                "status": "partial",
                "saved": False,
                "stage": "audit_candidate",
                "audit_slug": slug,
                "error": str(exc),
            }
    # Even an acknowledged POST is not enough: verify the candidate exists
    # and contains the exact frozen binding before changing the active page.
    try:
        candidate_readback = store.audit_store.page(slug)
        if (
            candidate_readback["content"] != content
            or candidate_readback["version"] != 1
            or candidate_readback.get("status") != "published"
            or parse_audit(candidate_readback)["binding"] != binding(target, body)
        ):
            raise RecordError("核验候选未完整创建或绑定失配，未写业务页")
    except KnowledgeError as exc:
        return {
            "status": "partial",
            "saved": False,
            "stage": "audit_candidate",
            "audit_slug": slug,
            "error": str(exc),
        }
    try:
        store.call("PUT", "/pages/" + quote(original["slug"], safe="/"), payload)
    except KnowledgeError as exc:
        try:
            observed = store.page(original["slug"])
            matched = binding(observed, body) == binding(target, body)
        except KnowledgeError:
            matched = False
        if not matched:
            return {
                "status": "partial",
                "saved": False,
                "stage": "business_cas",
                "audit_slug": slug,
                "http_status": exc.status,
                "error": str(exc),
                "re_read": True,
            }
    try:
        result = store.read(original["slug"])
        if (
            result.get("status") == "partial"
            or result["page"]["version"] != target["version"]
            or result["governance"] != g
        ):
            raise RecordError("两页回读失配")
    except KnowledgeError as exc:
        return {
            "status": "partial",
            "saved": None,
            "stage": "readback",
            "audit_slug": slug,
            "error": str(exc),
        }
    return {"saved": True, **result}
