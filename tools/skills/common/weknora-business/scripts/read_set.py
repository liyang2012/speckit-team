"""Read an explicit evidence list; never infer completeness from search hits."""

from datetime import datetime, timezone
import json

from client import KnowledgeError, identifier
from governance import RecordError
from source_check import digest


def page_slug(value):
    if not isinstance(value, str) or not value:
        raise KnowledgeError("来源须为规则编号或页面 slug")
    if value == "index":
        return value
    if "/" not in value:
        return "concept/" + identifier(value).lower()
    if len(value) > 512:
        raise KnowledgeError("页面 slug 过长")
    for part in value.split("/"):
        identifier(part)
    return value


def snapshot(page):
    return digest(
        json.dumps(
            {
                key: page.get(key)
                for key in (
                    "id",
                    "slug",
                    "knowledge_base_id",
                    "version",
                    "content",
                    "title",
                    "summary",
                    "aliases",
                    "page_type",
                    "status",
                    "page_metadata",
                    "source_refs",
                    "out_links",
                )
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
    )


def context_page(data):
    """Return prose and current boundaries, without duplicating review history."""
    g = data["governance"]
    return {
        "page": data["page"],
        "rule_id": g.get("rule_id"),
        "capability": g.get("capability"),
        "scope": g.get("scope", []),
        "semantic_verified_at": g.get("semantic_verified_at"),
        "recorded_review_status": g.get("review_status"),
        "last_check": {
            key: (g.get("last_check") or {}).get(key)
            for key in (
                "status",
                "checked_at",
                "source_context",
                "evidence_check",
                "baseline_check",
                "applicability",
            )
        },
        "trust": data["trust"],
        "local_check": data["local_check"],
        "related_check": data["related_check"],
        "requires_source_check": data["requires_source_check"],
        "content_sha256": data["content_sha256"],
        "evidence_sha256": data["evidence_sha256"],
        "verification_record": data.get("verification_record"),
        "record_error": data.get("record_error"),
        "usage": data.get("usage"),
    }


def read_set(
    store,
    required,
    navigation=None,
    root=None,
    task="general",
    max_pages=12,
    max_bytes=250000,
):
    if (
        type(max_pages) is not int
        or not 1 <= max_pages <= 12
        or type(max_bytes) is not int
        or not 1 <= max_bytes <= 250000
    ):
        raise KnowledgeError("阅读上限应为 1–12 页、1–250000 正文字节")
    if not isinstance(required, list) or not 1 <= len(required) <= 64:
        raise KnowledgeError("须声明 1–64 个必要来源")
    navigation = [] if navigation is None else navigation
    if not isinstance(navigation, list) or len(navigation) > 64:
        raise KnowledgeError("导航来源最多 64 个")
    slugs = [page_slug(value) for value in required]
    nav = [page_slug(value) for value in navigation]
    if len(set(required)) != len(required) or len(set(nav)) != len(nav):
        raise KnowledgeError("来源清单包含重复页面")
    explicit = {value for value in required if value == "index" or "/" in value}
    if set(required) & set(navigation) or explicit & set(nav):
        raise KnowledgeError("必要来源不能同时声明为仅导航")

    started = datetime.now(timezone.utc).isoformat()
    cache, rows = {}, []
    catalog = None
    resolution_errors = []
    if any("/" not in value and value != "index" for value in required):
        try:
            catalog = store.source_catalog()
            resolution_errors = catalog[1]
        except KnowledgeError as exc:
            resolution_errors = [{"stage": "catalog", "error": str(exc)}]
            catalog = ({}, resolution_errors)
    returned_bytes = 0
    resolved = set()
    for index, slug in enumerate(slugs):
        row = {"slug": slug, "role": "required", "read_status": "not_read"}
        if index >= max_pages:
            row["reason"] = "page_budget_exceeded"
        else:
            try:
                slug = store.resolve_source(required[index], catalog)
                row["slug"] = slug
                if slug in resolved:
                    raise KnowledgeError("来源清单包含重复解析页面: " + slug)
                if slug in nav:
                    raise KnowledgeError("必要来源不能同时声明为仅导航: " + slug)
                resolved.add(slug)
                data = store.read(slug, root, task, _cache=cache)
                page = data["page"]
                size = len(page["content"].encode("utf-8"))
                row.update(version=page["version"], body_utf8_bytes=size)
                if page.get("status") == "archived" or data["governance"].get(
                    "withdrawn"
                ):
                    row.update(read_status="withdrawn", reason="not_current_knowledge")
                elif size > max_bytes - returned_bytes:
                    row.update(read_status="withheld", reason="body_budget_exceeded")
                else:
                    row.update(
                        read_status=(
                            "navigation_only"
                            if data.get("record_error")
                            else "complete"
                        ),
                        data=context_page(data),
                    )
                    returned_bytes += size
            except (
                KnowledgeError,
                RecordError,
                OSError,
                ValueError,
                KeyError,
                TypeError,
            ) as exc:
                row.update(
                    read_status=(
                        "missing"
                        if getattr(exc, "status", None) == 404
                        else (
                            "withdrawn"
                            if getattr(exc, "status", None) == 410
                            else "failed"
                        )
                    ),
                    reason=(
                        str(exc)
                        if isinstance(exc, (KnowledgeError, RecordError))
                        else "页面、核验记录或源码检查协议无效"
                    ),
                )
        rows.append(row)

    # Include dependencies actually inspected by read(), not unvisited links.
    # A changed input invalidates this bundle; stale prose is not returned.
    changes = store.stability(cache, root)
    if changes:
        for row in rows:
            if row["read_status"] in {"complete", "navigation_only"} and "data" in row:
                row.update(read_status="invalidated", reason="inputs_not_stable")
                row.pop("data")
        returned_bytes = 0

    for row in rows:
        row["context_returned"] = "data" in row
        row["fetched_for_check"] = row["slug"] in cache

    complete = all(row["read_status"] == "complete" for row in rows)
    return {
        "status": (
            "completed"
            if complete
            and not resolution_errors
            and not any(row.get("data", {}).get("record_error") for row in rows)
            else "partial"
        ),
        "resolution_errors": resolution_errors,
        "source_of_truth": "native_weknora_wiki",
        "coverage_scope": "caller_declared_sources",
        "declared_sources_complete": complete,
        "consumer_read_status": "not_attested",
        "selection_completeness": "not_verified",
        "answer_semantics": "not_verified",
        "runtime_verification": "not_performed",
        "requires_source_check": bool(resolution_errors)
        or not complete
        or any(row["data"]["requires_source_check"] for row in rows if "data" in row),
        "required_sources": rows,
        "navigation_sources": [
            {
                "slug": slug,
                "role": "navigation",
                "read_status": "navigation_only",
                "context_returned": False,
                "fetched_for_check": slug in cache,
            }
            for slug in nav
        ],
        "read_check": {
            "started_at": started,
            "finished_at": datetime.now(timezone.utc).isoformat(),
            "pages_rechecked": len(cache),
            "changes": changes,
            "body_utf8_bytes_returned": returned_bytes,
            "max_pages": max_pages,
            "max_body_utf8_bytes": max_bytes,
            "scope": "sampled pages and inspected dependencies; not an atomic snapshot",
        },
        "guidance": (
            "仅证明调用方声明的清单已读取；不证明必要来源选择完备、语义正确或运行已验证。"
            "搜索候选和仅导航页面不计为已读。逐页使用版本、语义日期与实时信任限制，"
            "不得统一套日期；partial 时列明缺口，补齐或明确未完成。"
        ),
    }
