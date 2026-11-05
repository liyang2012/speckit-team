"""Native Wiki adapter. Current knowledge is fetched from WeKnora on demand."""

from urllib.parse import quote, urlencode
from client import KnowledgeError, ResponseTooLarge, identifier
from copy import deepcopy
from collections import deque
from datetime import datetime, timezone
import re
from source_check import digest, context, inspect_source, matches_shared_baseline
from governance import (
    FIELDS,
    RecordError,
    validate_record,
    governance_for,
    join_record,
    split_record,
    repair_record_notice,
    evidence_sha,
    material_sha,
    trust_for,
    relations_sha,
    relations_reviewed,
)
from review_reasons import reason, merge_reasons, check_reasons
from page_backup import ensure_backup, check_backup
import external_record as external

WITHDRAWAL_BODY = (
    "# 此页面已撤回\n\n"
    "本页不属于当前正式规则，不能根据旧地址引用业务结论。\n\n"
    "原正文及完整审校记录保存在原生版本历史和撤回备份中；"
    "恢复后须重新核验。仅显示旧语义核验日期，不代表当前确认。\n"
)


def withdrawal_payload(original, receipt):
    body, old = governance_for(original)
    g = {
        k: deepcopy(old[k])
        for k in (
            "rule_id",
            "capability",
            "kind",
            "origin",
            "semantic_verified_at",
            "reviewer",
            "confidence",
            "conflicts",
            "gate_reasons",
        )
        if k in old
    }
    g.update(
        record_schema=1,
        review_status="needs_recheck",
        withdrawn={
            "original_version": original["version"],
            "original_status": original["status"],
            "original_body_sha256": digest(body),
            "backup_sha256": receipt["sha256"],
            "backup_member": receipt["member"],
        },
    )
    return {
        "version": original["version"],
        "content": join_record(WITHDRAWAL_BODY, g),
        "status": "archived",
    }


class NativeStore:
    MAX_RELATED_PAGES = 64
    MAX_RELATED_EDGES = 256

    def __init__(self, client, audit_store=None):
        self.client = client
        self.base = "/knowledgebase/" + client.kb + "/wiki"
        self.audit_store = audit_store
        if audit_store is not None and audit_store.client.kb == client.kb:
            raise KnowledgeError("核验库须与业务库隔离")

    def record(self, page, allow_legacy=False):
        body, ref = external.split_reference(page["content"])
        if ref is None:
            body, g = governance_for(page)
            if (
                not allow_legacy
                and page.get("status") == "published"
                and page.get("slug") != "index"
                and getattr(self.client, "config", {}).get("format_policy")
                == "external_only"
            ):
                raise RecordError(
                    "现行页缺少独立核验引用或仍为内嵌记录；须迁移或历史定位，不能沿用旧确认"
                )
            return body, g, None, None
        g, audit = external.resolve(self, page, body, ref)
        return body, g, ref, audit

    def stability(self, cache, root=None):
        from read_set import snapshot

        changes = []
        for slug, (page, _, g, _, local) in cache.items():
            try:
                if snapshot(self.page(slug)) != snapshot(page):
                    changes.append({"slug": slug, "reason": "page_changed_during_read"})
                audit = page.get("__audit_page")
                if audit and snapshot(self.audit_store.page(audit["slug"])) != snapshot(
                    audit
                ):
                    changes.append(
                        {"slug": slug, "reason": "audit_changed_during_read"}
                    )
                if root is not None and self.inspect(g, root) != local:
                    changes.append(
                        {"slug": slug, "reason": "source_changed_during_read"}
                    )
            except (KnowledgeError, OSError, ValueError, KeyError, TypeError):
                changes.append({"slug": slug, "reason": "recheck_failed"})
        return changes

    def call(self, method, path, body=None):
        return self.client.call(method, self.base + path, body, raw=True)

    def page(self, slug):
        page = self.call("GET", "/pages/" + quote(slug, safe="/"))
        if (
            not isinstance(page, dict)
            or page.get("knowledge_base_id") != self.client.kb
            or page.get("slug") != slug
            or not isinstance(page.get("content"), str)
            or type(page.get("version")) is not int
            or page["version"] < 1
        ):
            raise KnowledgeError("远端页面协议无效；不能作为未命中处理")
        return page

    def _node(self, slug, root, cache):
        if slug in cache:
            return cache[slug]
        page = self.page(slug)
        try:
            body, g, ref, audit = self.record(page)
            if ref:
                page.update(__audit_page=audit, __audit_ref=ref)
        except KnowledgeError as exc:
            retired_inline = (
                "weknora-business-record:v1" in page["content"]
                and getattr(self.client, "config", {}).get("format_policy")
                == "external_only"
            )
            strict_missing = (
                getattr(self.client, "config", {}).get("format_policy")
                == "external_only"
                and page.get("status") == "published"
                and page.get("slug") != "index"
            )
            if (
                "weknora-business-ref:v2" not in page["content"]
                and not retired_inline
                and not strict_missing
            ):
                raise
            body = (
                governance_for(page)[0]
                if retired_inline
                else page["content"].split(external.BEGIN, 1)[0]
            )
            g = {
                "record_schema": 1,
                "review_status": "needs_recheck",
                "gate_reasons": [str(exc)],
            }
            page["__record_error"] = str(exc)
        node = (page, body, g, trust_for(page, body, g), self.inspect(g, root))
        cache[slug] = node
        return node

    def read(self, slug, root=None, task="general", _cache=None):
        # Cache only within this query/audit; never reuse knowledge across calls.
        cache = {} if _cache is None else _cache
        page, body, g, base_trust, local = self._node(slug, root, cache)
        trust = deepcopy(base_trust)
        pending = deque()

        def enqueue(owner, owner_page, owner_body, owner_g):
            reviewed = relations_reviewed(owner_page, owner_body, owner_g)
            for target, expected in (owner_g.get("related_pages") or {}).items():
                annotation = (owner_g.get("related_page_types") or {}).get(target, {})
                declared = annotation.get("kind", "unclassified")
                # Only an explicitly reviewed reference can stop propagation.
                effective = declared if reviewed else "unclassified"
                pending.append(
                    (
                        owner,
                        target,
                        expected,
                        declared,
                        effective,
                        annotation.get("basis"),
                    )
                )

        enqueue(slug, page, body, g)
        edges, related_reasons, issues, references = [], [], {}, set()
        edge_kinds = {"dependency": 0, "reference": 0, "unclassified": 0}
        edges_checked = 0
        visited = {slug}
        for _ in range(self.MAX_RELATED_EDGES):
            if not pending:
                break
            owner, related, expected, declared, effective, basis = pending[0]
            if (
                effective != "reference"
                and related not in visited
                and len(visited) >= self.MAX_RELATED_PAGES
            ):
                break
            pending.popleft()
            edges_checked += 1
            edge_kinds[effective] += 1
            edge = {
                "from": owner,
                "slug": related,
                "declared_kind": declared,
                "effective_kind": effective,
                "basis": basis,
            }
            if owner == slug:
                edges.append(edge)
            if effective == "reference":
                edge.update(status="navigation_only", blocking=False, causes=[])
                references.add(related)
                continue
            first_visit = related not in visited
            visited.add(related)
            causes = []
            try:
                other_page, other_body, other_g, other_trust, other_local = self._node(
                    related, root, cache
                )
                if digest(other_body) != expected:
                    causes.append("content_changed")
                causes.extend(
                    r["code"] for r in other_trust["reason_details"] if r["blocking"]
                )
                if root is not None and other_local["status"] != "current":
                    causes.extend(r["code"] for r in check_reasons(other_local))
                if first_visit:
                    enqueue(related, other_page, other_body, other_g)
            except RecordError:
                causes.append("related_record_invalid")
            except KnowledgeError as exc:
                if exc.status != 404:
                    raise
                causes.append("related_page_missing")
            edge.update(
                status="needs_recheck" if causes else "current",
                blocking=bool(causes),
                causes=sorted(set(causes)),
            )
            if causes:
                issue = issues.setdefault(
                    related, {"via": owner, "effective_kind": effective, "causes": []}
                )
                issue["causes"] = sorted(set(issue["causes"]) | set(causes))
        if issues:
            item = reason(
                "related_needs_recheck",
                "related",
                "关联结论需复核，目标和原因见 related_check.issues",
                origin="related",
            )
            item["messages"] = [
                "关联文档需复核: " + target for target in sorted(issues)
            ]
            related_reasons.append(item)
        if references:
            related_reasons.append(
                reason(
                    "reference_navigation_only",
                    "related",
                    "普通引用仅作导航，未核验目标",
                    blocking=False,
                    origin="related",
                    targets=sorted(references),
                )
            )
        if pending:
            related_reasons.append(
                reason(
                    "related_check_truncated",
                    "related",
                    "关联检查达到上限，未完整核验",
                    origin="related",
                )
            )
        merge_reasons(trust, related_reasons + check_reasons(local))
        if task != "general":
            merge_reasons(
                trust,
                [
                    reason(
                        "task_source_required",
                        "task",
                        "当前任务须复核源码: " + task,
                        origin="task",
                    )
                ],
            )
        raw_page = page
        page = {k: v for k, v in page.items() if not k.startswith("__")}
        page["content"] = body
        page.pop("page_metadata", None)
        result = {
            "page": page,
            "governance": g,
            "trust": trust,
            "local_check": local,
            "related_check": {
                "pages_checked": len(visited) - 1,
                "truncated": bool(pending),
                "edges_checked": edges_checked,
                "edge_kinds": edge_kinds,
                "edge_scope": "direct_only; transitive risks in issues",
                "edges": edges,
                "issues": issues,
            },
            "requires_source_check": bool(
                trust["requires_source_check"]
                or local["status"] != "current"
                or task != "general"
            ),
            "content_sha256": digest(body),
            "evidence_sha256": evidence_sha(g),
            "relations_sha256": relations_sha(g),
            "source_of_truth": "native_weknora_wiki",
        }
        result["verification_record"] = (
            dict(
                raw_page["__audit_ref"],
                knowledge_base_id=self.audit_store.client.kb,
                page_id=raw_page["__audit_page"]["id"],
            )
            if raw_page.get("__audit_ref")
            else None
        )
        if raw_page.get("__record_error"):
            result.update(
                status="partial",
                usage="navigation_only",
                record_error=raw_page["__record_error"],
                requires_source_check=True,
            )
        if _cache is None and (
            self.audit_store or "weknora-business-ref:v2" in raw_page["content"]
        ):
            changes = self.stability(cache, root)
            if changes:
                result.update(
                    status="partial",
                    usage="navigation_only",
                    input_changes=changes,
                    requires_source_check=True,
                )
                merge_reasons(
                    trust,
                    [
                        reason(
                            "inputs_not_stable",
                            "record",
                            "读取期间两页或源码变化，须重新读取",
                        )
                    ],
                )
        return result

    def inspect(self, g, root):
        return inspect_source(g, root, context_reader=context)

    def pages(self):
        for page_size in (100, 50, 25, 10, 1):
            try:
                return self._pages(page_size)
            except ResponseTooLarge:
                if page_size == 1:
                    raise

    def _pages(self, page_size):
        # A smaller page size changes offsets, so restart without partial rows.
        rows = []
        for page in range(1, 1001):
            response = self.call(
                "GET", "/pages?" + urlencode({"page": page, "page_size": page_size})
            )
            if (
                not isinstance(response, dict)
                or not isinstance(response.get("pages"), list)
                or type(response.get("total_pages")) is not int
                or type(response.get("total")) is not int
            ):
                raise KnowledgeError("远端页面分页协议无效")
            batch = response["pages"]
            rows.extend(batch)
            if page >= response["total_pages"]:
                if len(rows) != response["total"] or len(
                    {p["slug"] for p in rows}
                ) != len(rows):
                    raise KnowledgeError("检查期间页面分页变化或不完整，请重新读取")
                return rows
            if not batch:
                raise KnowledgeError("远端页面分页不完整")
        raise KnowledgeError("页面分页超过上限")

    def source_catalog(self):
        """Resolve IDs from current published pages, never from a local index."""
        catalog, errors = {}, []
        for page in self.pages():
            if page.get("status") not in {"published", "archived"}:
                continue
            try:
                body, ref = external.split_reference(page["content"])
                if (
                    not ref
                    and page.get("status") == "published"
                    and page.get("slug") != "index"
                    and getattr(self.client, "config", {}).get("format_policy")
                    == "external_only"
                ):
                    raise RecordError("现行页缺少独立核验引用，规则目录不完整")
                rule_id = (
                    ref["identity"].get("rule_id")
                    if ref
                    else governance_for(page)[1].get("rule_id")
                )
                if rule_id:
                    catalog.setdefault(rule_id, []).append(
                        {"slug": page["slug"], "status": page["status"]}
                    )
            except KnowledgeError as exc:
                if page.get("status") == "published":
                    errors.append(
                        {
                            "slug": page["slug"],
                            "version": page.get("version"),
                            "error": str(exc),
                        }
                    )
        return catalog, errors

    def resolve_source(self, value, catalog=None):
        if not isinstance(value, str) or not value:
            raise KnowledgeError("来源须为规则编号或页面 slug")
        if value == "index" or "/" in value:
            if len(value) > 512:
                raise KnowledgeError("页面 slug 过长")
            for part in value.split("/"):
                identifier(part)
            return value
        identifier(value)
        catalog, errors = self.source_catalog() if catalog is None else catalog
        matches = [
            row for row in catalog.get(value, []) if row["status"] == "published"
        ]
        if len(matches) > 1:
            raise KnowledgeError("规则编号重复，不能选择页面: " + value)
        if not matches:
            if catalog.get(value):
                raise KnowledgeError("规则已撤回，不属于当前正式来源: " + value, 410)
            if errors:
                raise KnowledgeError(
                    "规则目录含损坏记录，无法确认编号是否存在: " + value
                )
            raise KnowledgeError("没有已发布页面使用规则编号: " + value, 404)
        return matches[0]["slug"]

    def search(self, terms, limit=10, capability=None, errors=None):
        if isinstance(terms, str):
            terms = [terms]
        if (
            not isinstance(terms, list)
            or not 1 <= len(terms) <= 12
            or any(not isinstance(term, str) or not term.strip() for term in terms)
        ):
            raise KnowledgeError("检索词须为 1–12 个非空字符串；未执行搜索")
        failures = [] if errors is None else errors
        batches = []
        catalog = None
        for term in terms:
            # Old callers anchored the ID at the beginning of the title.
            # Recognized IDs use the identity directory; other regexes keep
            # the native search semantics, independent of title layout.
            anchored = re.fullmatch(r"\^([A-Za-z0-9][A-Za-z0-9_.-]{0,159})\$?", term)
            if anchored and catalog is None:
                catalog = self.source_catalog()
                for error in catalog[1]:
                    if error not in failures:
                        failures.append(error)
            if anchored and anchored[1] in catalog[0]:
                try:
                    slug = self.resolve_source(anchored[1], catalog)
                    result = {"pages": [self.page(slug)]}
                    for error in catalog[1]:
                        if error not in failures:
                            failures.append(error)
                except KnowledgeError as exc:
                    failures.append(
                        {"term": term, "stage": "identity", "error": str(exc)}
                    )
                    batches.append([])
                    continue
            else:
                result = self.call(
                    "GET", "/search?" + urlencode({"q": term, "limit": 50})
                )
            if not isinstance(result, dict) or not isinstance(
                result.get("pages"), list
            ):
                raise KnowledgeError("远端搜索协议无效；不能作为未命中处理")
            batch = []
            identities = {}
            for page in result["pages"]:
                if (
                    not isinstance(page, dict)
                    or not isinstance(page.get("slug"), str)
                    or not isinstance(page.get("content"), str)
                ):
                    failures.append(
                        {
                            "slug": (
                                page.get("slug") if isinstance(page, dict) else None
                            ),
                            "stage": "candidate",
                            "error": "候选页面协议无效",
                        }
                    )
                    continue
                if page.get("status") == "archived":
                    continue
                try:
                    _, ref = external.split_reference(page["content"])
                    g = ref["identity"] if ref else governance_for(page)[1]
                except KnowledgeError as exc:
                    failure = {
                        "slug": page.get("slug"),
                        "version": page.get("version"),
                        "stage": "candidate",
                        "error": str(exc),
                    }
                    if failure not in failures:
                        failures.append(failure)
                    continue
                missing_ref = (
                    not ref
                    and page.get("status") == "published"
                    and page.get("slug") != "index"
                    and getattr(self.client, "config", {}).get("format_policy")
                    == "external_only"
                )
                if missing_ref:
                    g = {}
                    failures.append(
                        {
                            "slug": page["slug"],
                            "stage": "candidate",
                            "error": "缺少核验引用；只能作导航，不能确认能力身份",
                        }
                    )
                if missing_ref or not capability or g.get("capability") == capability:
                    identities[page["slug"]] = g
                    batch.append(page)
            # Native order within each type; business questions prefer rules,
            # keeping lifecycle/navigation available after rule candidates.
            batch.sort(key=lambda p: not bool(identities[p["slug"]].get("rule_id")))
            batches.append(batch)
        rows = {}
        # Interleave distinct subquestions so one topic cannot fill all slots.
        for i in range(50):
            for batch in batches:
                if i < len(batch):
                    p = batch[i]
                    rows.setdefault(p["slug"], p)
        if errors is None and failures:
            raise KnowledgeError("部分候选损坏；使用 query 获取逐页部分失败回执")
        return list(rows.values())[:limit]

    def query(
        self,
        question,
        terms=None,
        limit=5,
        detail="summary",
        root=None,
        task="general",
        capability=None,
        intent=None,
    ):
        failures = []
        pages = self.search(
            [question] if terms is None else terms, limit, capability, failures
        )
        results = []
        cache = {}
        for p in pages:
            try:
                data = self.read(p["slug"], root, task, _cache=cache)
            except (KnowledgeError, OSError, ValueError, KeyError, TypeError) as exc:
                failures.append(
                    {
                        "slug": p["slug"],
                        "version": p.get("version"),
                        "stage": "read",
                        "error": (
                            str(exc)
                            if isinstance(exc, KnowledgeError)
                            else "读取、源码检查或页面协议无效"
                        ),
                    }
                )
                continue
            if data.get("status") == "partial":
                failures.append(
                    {
                        "slug": p["slug"],
                        "stage": "verification",
                        "error": data.get("record_error", "输入不稳定"),
                    }
                )
            verification = data.get("verification_record")
            failure_fields = {
                k: data[k]
                for k in ("status", "usage", "record_error", "input_changes")
                if k in data
            }
            if detail == "summary":
                g = data.get("governance") or {}
                page = data["page"]
                data = {
                    "page": {
                        k: page.get(k)
                        for k in ("slug", "title", "version", "status", "summary")
                    },
                    "rule_id": g.get("rule_id"),
                    "capability": g.get("capability"),
                    "scope": g.get("scope", []),
                    "semantic_verified_at": g.get("semantic_verified_at"),
                    "review_status": g.get("review_status"),
                    "last_check": {
                        k: (g.get("last_check") or {}).get(k)
                        for k in (
                            "status",
                            "checked_at",
                            "source_context",
                            "evidence_check",
                            "baseline_check",
                            "applicability",
                        )
                    },
                    "trust": data["trust"],
                    "requires_source_check": data["requires_source_check"],
                    "local_check": {
                        k: data["local_check"].get(k)
                        for k in (
                            "status",
                            "reasons",
                            "changed_paths",
                            "reason_details",
                            "evidence_check",
                            "baseline_check",
                            "applicability",
                        )
                    },
                    "related_check": data.get("related_check"),
                    "content_sha256": data["content_sha256"],
                    "evidence_sha256": data.get("evidence_sha256"),
                    "relations_sha256": data.get("relations_sha256"),
                    "evidence_paths": [
                        e.get("path")
                        for e in (g.get("evidence_manifest") or {}).get(
                            "entries", g.get("evidence") or []
                        )
                    ],
                    "source_of_truth": "native_weknora_wiki",
                }
                data["verification_record"] = verification
                data.update(failure_fields)
            results.append(data)
        if self.audit_store:
            changes = self.stability(cache, root)
            if changes:
                failures.extend(changes)
                for item in results:
                    item.update(requires_source_check=True, input_changes=changes)
        # Intent is selected by the calling Codex, separate from page trust.
        status = (
            intent
            if intent
            in {"source_required", "runtime_required", "ambiguous", "not_found"}
            else ("matched" if results else "not_found")
        )
        return {
            "status": "partial" if failures else status,
            "query_intent": intent,
            "failures": failures,
            "query": question,
            "terms": terms or [question],
            "task": task,
            "requires_source_check": bool(failures)
            or not results
            or any(p["requires_source_check"] for p in results),
            "results": results,
            "guidance": "命中与已确认分开判定；逐页读取原文、版本与信任信息。未命中由 Codex 提取业务词、别名、代码标识重试。",
        }

    def repair_record(self, slug, expected, apply=False, backup=None, root=None):
        # Normal read/edit intentionally refuses the inconsistent notice.
        page = self.page(slug)
        if type(expected) is not int or expected != page["version"]:
            raise KnowledgeError("页面版本冲突", 409)
        repaired, body, g = repair_record_notice(page["content"])
        report = {
            "slug": slug,
            "version": expected,
            "body_sha256": digest(body),
            "logical_record_unchanged": True,
            "semantic_verified_at": g.get("semantic_verified_at"),
            "review_status": g.get("review_status"),
        }
        if repaired == page["content"]:
            return {"noop": True, "saved": False, **report}
        payload = {"version": expected, "content": repaired}
        if not apply:
            return {"preview": payload, "saved": False, **report}
        if not backup:
            raise KnowledgeError("记录修复须提供精确版本 --backup；未提交")
        receipt = ensure_backup(backup, page)
        try:
            self.call("PUT", "/pages/" + quote(slug, safe="/"), payload)
        except KnowledgeError as exc:
            if exc.status == 409:
                try:
                    latest = self.page(slug)
                except KnowledgeError:
                    raise KnowledgeError(
                        "页面版本冲突409；最新页面回读失败，须重新读取比较，未重试", 409
                    ) from exc
                raise KnowledgeError(
                    "页面版本冲突409；已回读当前版本 "
                    + str(latest["version"])
                    + "，须重新比较和备份，未重试",
                    409,
                ) from exc
            if exc.status is not None and exc.status < 500:
                raise
            return {
                "status": "partial",
                "saved": None,
                "save_status": "unconfirmed",
                "write_attempted": True,
                "backup": receipt,
                "error": str(exc),
                "guidance": "先回读精确页面，不能盲重试",
                **report,
            }
        try:
            current = self.page(slug)
            if current["content"] != repaired or current["version"] != expected + 1:
                raise KnowledgeError("修复已提交但回读不一致；先回读，不能盲重试")
            result = self.read(slug, root)
        except KnowledgeError as exc:
            return {
                "status": "partial",
                "saved": True,
                "save_status": "saved_unverified",
                "write_attempted": True,
                "backup": receipt,
                "error": str(exc),
                **report,
            }
        return {"saved": True, "backup": receipt, "repair": report, **result}

    def save(self, data, g, apply=False, **fields):
        if self.audit_store:
            if (
                data.get("record_error")
                and not data.get("_historical_recovery")
                and not data.get("_initializing")
            ):
                raise KnowledgeError("核验记录失效，须先历史定位与审校，不能覆盖")
            return external.publish(self, data, g, apply, **fields)
        if getattr(self.client, "config", {}).get("format_policy") == "external_only":
            raise KnowledgeError("现行写入必须配置独立核验库，不再写内嵌记录")
        page = data["page"]
        payload = {
            "version": page["version"],
            "content": join_record(page["content"], g),
            **fields,
        }
        if not apply:
            return {"preview": payload, "slug": page["slug"]}
        self.call("PUT", "/pages/" + quote(page["slug"], safe="/"), payload)
        return self.read(page["slug"])

    def audit(self, root=None, apply=False, shared=False, slug=None):
        if apply and (not root or not shared):
            raise KnowledgeError(
                "保存检查须明确 --shared-baseline 并提供 --source-root；个人分支检查只影响本次结果"
            )
        rows = [{"slug": slug}] if slug else self.pages()
        results = []
        cache = {}
        for row in rows:
            receipt = {
                "slug": row["slug"],
                "saved": False,
                "write_attempted": False,
                "save_status": "read_only",
                "check": {"status": "unknown", "reasons": [], "changed_paths": []},
                "trust": {"requires_source_check": True, "reasons": []},
            }
            try:
                data = self.read(row["slug"], root, _cache=cache)
                g = deepcopy(data["governance"])
                receipt.update(
                    version=data["page"]["version"],
                    trust=data["trust"],
                    related_check=data["related_check"],
                    verification_record=data.get("verification_record"),
                )
                if data.get("record_error"):
                    raise RecordError(data["record_error"])
                if (
                    not g
                    and row["slug"] == "index"
                    and data["page"].get("page_type") == "index"
                ):
                    receipt.update(save_status="exempt", exempt=True)
                    results.append(receipt)
                    continue
                initial_check = deepcopy(data["local_check"])
                report = deepcopy(initial_check)
                report.update(
                    content_sha256=data["content_sha256"],
                    evidence_sha256=data["evidence_sha256"],
                )
                receipt["check"] = report
                if not g.get("kind"):
                    merge_reasons(
                        receipt["trust"],
                        [
                            reason(
                                "identity_missing",
                                "record",
                                "缺少业务身份，须显式初始化核验记录",
                            )
                        ],
                    )
                if apply:
                    if not g.get("kind") or not matches_shared_baseline(report, g):
                        receipt.update(
                            save_status="skipped",
                            error="缺少业务身份、共享基准，或个人分支不匹配；未保存共享检查",
                        )
                    else:
                        if self.inspect(g, root) != initial_check:
                            raise KnowledgeError("检查期间源码变化，结果失效")
                        old = {
                            k: v
                            for k, v in (g.get("last_check") or {}).items()
                            if k != "checked_at"
                        }
                        if old == report:
                            receipt["save_status"] = "unchanged"
                        else:
                            report["checked_at"] = datetime.now(
                                timezone.utc
                            ).isoformat()
                            g.update(last_check=report, record_schema=1)
                            receipt["write_attempted"] = True
                            if self.audit_store:
                                saved = self.save(data, g, True)
                                if saved.get("status") == "partial":
                                    raise KnowledgeError(
                                        saved.get("error", "两页发布未确认")
                                    )
                            else:
                                payload = self.save(data, g)["preview"]
                                self.call(
                                    "PUT",
                                    "/pages/" + quote(row["slug"], safe="/"),
                                    payload,
                                )
                            receipt.update(saved=True, save_status="saved")
                            cache.clear()
                            data = self.read(row["slug"], root)
                            receipt.update(
                                version=data["page"]["version"],
                                trust=data["trust"],
                                related_check=data["related_check"],
                            )
                            if (
                                self.inspect(g, root) != initial_check
                                or data["local_check"] != initial_check
                            ):
                                raise KnowledgeError(
                                    "提交期间源码变化，已保存记录不能作为当前确认"
                                )
            except (KnowledgeError, OSError, ValueError, KeyError, TypeError) as exc:
                if receipt["saved"]:
                    save_status = "saved_unverified"
                elif receipt["write_attempted"] and (
                    not getattr(exc, "status", None) or exc.status >= 500
                ):
                    receipt["saved"] = None
                    save_status = "unconfirmed"
                else:
                    save_status = "error"
                message = (
                    str(exc)
                    if isinstance(exc, KnowledgeError)
                    else "配置、输入或远端治理协议无效"
                )
                receipt.update(save_status=save_status, error=message)
                failure = reason(
                    "audit_failed",
                    "record",
                    message,
                    origin="local",
                    save_status=save_status,
                )
                receipt["trust"] = merge_reasons(
                    {"requires_source_check": True}, [failure]
                )
                receipt["check"] = merge_reasons(
                    {
                        "status": "unknown",
                        "changed_paths": [],
                    },
                    [failure],
                )
                cache.clear()
            results.append(receipt)
        partial = any(
            r["save_status"] in ("skipped", "error", "unconfirmed", "saved_unverified")
            for r in results
        )
        changes = self.stability(cache, root) if self.audit_store else []
        partial = partial or bool(changes)
        return {
            "status": "partial" if partial else "completed",
            "mode": "saved_shared_check" if apply else "read_only",
            "input_changes": changes,
            "results": results,
            "queue": [
                r["slug"]
                for r in results
                if not r.get("exempt")
                and (
                    r["trust"]["requires_source_check"]
                    or r["check"]["status"] != "current"
                )
            ],
            "server_governance_enforcement": False,
        }

    def expected(self, slug, version, root=None):
        data = self.read(slug, root)
        if (
            type(version) is not int
            or version < 1
            or version != data["page"]["version"]
        ):
            raise KnowledgeError("页面版本冲突", 409)
        return data

    def update(self, slug, content, expected, apply=False):
        data = self.expected(slug, expected)
        if "weknora-business-ref:v2" in content:
            raise KnowledgeError("edit 仅接收业务正文，不得提供核验引用")
        body, supplied_record = split_record(content)
        if supplied_record is not None:
            raise KnowledgeError("edit 仅接收正文；核验记录由 evidence/review 维护")
        g = deepcopy(data["governance"])
        if body != data["page"]["content"]:
            g["review_status"] = "needs_recheck"
        g["record_schema"] = 1
        data["page"]["content"] = body
        return self.save(data, g, apply)

    def evidence(self, slug, g, expected, apply=False, initialize=False):
        data = self.expected(slug, expected)
        validate_record(g)
        identity = ("rule_id", "capability", "kind")
        current = deepcopy(data["governance"])
        if initialize:
            raw = self.page(slug)
            if data.get("record_error") and (
                raw["version"] != 1 or "weknora-business-" in raw["content"]
            ):
                raise KnowledgeError(
                    "已有历史或损坏引用不能当新页面初始化；先保存差异并历史恢复"
                )
            data["_initializing"] = True
            if any(current.get(key) for key in identity):
                raise KnowledgeError("已有业务身份，不得重复初始化或改写")
            if (
                g.get("kind")
                not in {"rule", "lifecycle", "verification", "journey", "navigation"}
                or not str(g.get("capability") or "").strip()
            ):
                raise KnowledgeError("初始化须提供有效 kind 和 capability")
            identifier(g["capability"])
            if g["kind"] == "rule":
                if not str(g.get("rule_id") or "").strip():
                    raise KnowledgeError("规则初始化须提供稳定 rule_id")
                identifier(g["rule_id"])
                for page in self.pages():
                    if (
                        page["slug"] != slug
                        and self.record(page)[1].get("rule_id") == g["rule_id"]
                    ):
                        raise KnowledgeError("规则编号已被其他页面使用")
            elif g.get("rule_id"):
                raise KnowledgeError("非规则页面不得设置 rule_id")
            current.update({key: g[key] for key in identity if key in g})
            if "scope" in g:
                current["scope"] = g["scope"]
            current["record_origin"] = "native_cli_initialization"
        else:
            for key in identity:
                if g.get(key) != current.get(key):
                    raise KnowledgeError(
                        "证据维护不得改写规则身份；新页面请显式使用 --initialize"
                    )
        for key in (
            "evidence",
            "evidence_manifest",
            "source_context",
            "related_pages",
            "related_page_types",
            "runtime_evidence",
        ):
            if key in g:
                current[key] = g[key]
        current.update(record_schema=1, review_status="needs_recheck")
        return self.save(data, current, apply)

    def review(self, slug, report, expected, root, apply=False):
        data = self.expected(slug, expected, root)
        g = deepcopy(data["governance"])
        if (
            not root
            or data["local_check"]["status"] != "current"
            or not matches_shared_baseline(data["local_check"], g)
        ):
            raise KnowledgeError("审校要求当前源码与共享基准一致")
        if (
            not isinstance(report, dict)
            or not str(report.get("reviewer") or "").strip()
            or report.get("verdict") not in ("approved", "corrected")
            or not isinstance(report.get("checks"), dict)
            or any(
                not isinstance(report["checks"].get(k), str)
                or not report["checks"][k].strip()
                for k in FIELDS
            )
        ):
            raise KnowledgeError("审校须提供实际审校者、结论和八项文字依据")
        try:
            reviewed = datetime.strptime(
                report["semantic_verified_at"], "%Y-%m-%d"
            ).date()
            if not 0 <= (datetime.now(timezone.utc).date() - reviewed).days < 90:
                raise ValueError()
        except (KeyError, ValueError, TypeError):
            raise KnowledgeError("审校日期无效或已过期") from None
        if g.get("conflicts") and report.get("remaining_conflicts") != []:
            raise KnowledgeError(
                "已有冲突须显式审校并列出 remaining_conflicts；未解决不能确认"
            )
        if report.get("remaining_conflicts") or report.get(
            "remaining_gate_reasons", g.get("gate_reasons")
        ):
            raise KnowledgeError("仍有未解决冲突或复核原因")
        if self.inspect(g, root) != data["local_check"]:
            raise KnowledgeError("审校期间源码变化，结果失效")
        check = dict(
            data["local_check"],
            content_sha256=data["content_sha256"],
            evidence_sha256=data["evidence_sha256"],
            checked_at=datetime.now(timezone.utc).isoformat(),
        )
        g.update(
            record_schema=1,
            review_status=(
                "corrected" if report["verdict"] == "corrected" else "confirmed"
            ),
            semantic_verified_at=report["semantic_verified_at"],
            reviewer=report["reviewer"],
            review_report=report,
            reviewed_content_sha256=data["content_sha256"],
            reviewed_material_sha256=material_sha(
                data["page"], data["page"]["content"]
            ),
            reviewed_page_version=expected,
            reviewed_relations_sha256=relations_sha(g),
            conflicts=[],
            gate_reasons=[],
            last_check=check,
        )
        result = self.save(data, g, apply)
        if apply and self.inspect(g, root) != data["local_check"]:
            raise KnowledgeError(
                "提交期间源码变化，已保存记录不能作为当前确认；请重新检查"
            )
        return result

    def withdraw(self, slug, expected, apply=False, backup=None):
        data = self.expected(slug, expected)
        if (
            data["page"]["status"] == "archived"
            and data["governance"].get("withdrawn")
            and data["page"]["content"] == WITHDRAWAL_BODY
        ):
            return {"noop": True, "reason": "已保存撤回说明", **data}
        original = self.page(slug)
        if original["version"] != expected:
            raise KnowledgeError("撤回期间页面版本变化", 409)
        if self.record(original)[:2] != (data["page"]["content"], data["governance"]):
            raise KnowledgeError("撤回期间页面输入变化", 409)
        if apply:
            receipt = ensure_backup(backup, original)
        elif backup:
            receipt = check_backup(backup, original)
        else:
            receipt = {"sha256": "预览，未生成备份", "member": "待备份"}
        logical_original = dict(
            original, content=join_record(data["page"]["content"], data["governance"])
        )
        payload = withdrawal_payload(logical_original, receipt)
        if self.audit_store:
            body, g = split_record(payload["content"])
            data["page"]["content"] = body
            return self.save(data, g, apply, status="archived")
        if not apply:
            return {"preview": payload, "slug": slug}
        self.call("PUT", "/pages/" + quote(slug, safe="/"), payload)
        return self.read(slug)

    def revert(self, slug, target, expected, apply=False):
        data = self.expected(slug, expected)
        revision = self.call(
            "GET",
            "/revisions/"
            + quote(slug, safe="/")
            + "?"
            + urlencode({"version": target}),
        )
        if (
            not isinstance(revision, dict)
            or revision.get("version") != target
            or not isinstance(revision.get("content"), str)
        ):
            raise KnowledgeError("历史版本协议无效")
        body, ref = external.split_reference(revision["content"])
        if ref:
            # A historical record is checked against its historical target, never today's version.
            historical = {**self.page(slug), **revision, "version": target}
            g, _ = external.resolve(self, historical, body, ref)
        else:
            body, g = split_record(revision["content"])
        if g is None:
            # Original history did not expose metadata. Do not reuse a later approval/date as an old review.
            g = {
                k: deepcopy(data["governance"].get(k))
                for k in ("rule_id", "capability", "kind", "origin")
            }
            g["gate_reasons"] = [
                "旧版本未包含可读取核验记录；需查迁移备份并重新建立证据"
            ]
        g.update(record_schema=1, review_status="needs_recheck")
        data["page"]["content"] = body
        fields = {
            k: revision[k]
            for k in ("title", "summary", "page_type", "status", "aliases")
            if k in revision
        }
        data["_historical_recovery"] = True
        return self.save(data, g, apply, **fields)
