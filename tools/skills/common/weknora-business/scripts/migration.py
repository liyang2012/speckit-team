"""Frozen, reviewable format migration batches. Never approve old business semantics."""

from copy import deepcopy
import difflib
import json
from pathlib import Path

from client import KnowledgeError
from external_record import canonical, split_reference
from governance import material_sha
from page_backup import create_backup, check_backup
from read_set import snapshot
from source_check import digest

ATTRS = ("title", "summary", "page_type", "status", "aliases")


def migrate(store, manifest, backup, apply=False):
    if not store.audit_store:
        raise KnowledgeError("迁移须配置独立核验库")
    if (
        manifest.get("format_version") != 2
        or not isinstance(manifest.get("pages"), list)
        or not 1 <= len(manifest["pages"]) <= 10
    ):
        raise KnowledgeError("批次须声明格式2和1–10页")
    if not backup:
        raise KnowledgeError("迁移须提供精确版本 ZIP 备份")
    rows = manifest["pages"]
    if len({row["slug"] for row in rows}) != len(rows):
        raise KnowledgeError("迁移清单页面重复")
    prepared, receipts = [], []
    # Preflight the entire batch before creating any remote candidates.
    for row in rows:
        page = store.page(row["slug"])
        candidate = row["candidate"]
        body = candidate["content"]
        if split_reference(body)[1] is not None or "weknora-business-record:v1" in body:
            raise KnowledgeError("候选仅可含业务正文，不得指定核验引用")
        if digest(canonical(candidate)) != row["candidate_sha256"]:
            raise KnowledgeError("候选正文或属性与审阅摘要不一致")
        old_body, g, ref, _ = store.record(page, allow_legacy=True)
        # Exact final input makes re-executing a completed manifest a safe no-op.
        if (
            ref
            and page["content"].split("\n\n<!-- weknora-business-ref:v2:begin -->", 1)[
                0
            ]
            == body
            and all(
                (
                    (page.get(k) or []) == (candidate.get(k, page.get(k)) or [])
                    if k == "aliases"
                    else page.get(k) == candidate.get(k, page.get(k))
                )
                for k in ATTRS
            )
        ):
            receipts.append(
                {"slug": page["slug"], "version": page["version"], "noop": True}
            )
            continue
        if (
            page["status"] != "published"
            or page["slug"] == "index"
            or page["page_type"] == "index"
        ):
            raise KnowledgeError("不迁移归档或原生自动索引页")
        if page["version"] != row["version"] or snapshot(page) != row["input_sha256"]:
            raise KnowledgeError(
                "迁移输入已变化，须重新读取并审阅: " + page["slug"], 409
            )
        target = dict(page, **{k: candidate[k] for k in ATTRS if k in candidate})
        changed = material_sha(page, old_body) != material_sha(target, body)
        g = deepcopy(g)
        if changed:
            g["review_status"] = "needs_recheck"
            g["gate_reasons"] = list(
                dict.fromkeys(
                    (g.get("gate_reasons") or [])
                    + [
                        "原生格式迁移改变正文或审校相关属性；旧语义日期保留，须实际审读后确认"
                    ]
                )
            )
        g["format_migration"] = {
            "original_version": page["version"],
            "original_input_sha256": snapshot(page),
            "original_review_status": store.record(page, allow_legacy=True)[1].get(
                "review_status"
            ),
            "semantic_material_changed": changed,
            "semantic_acceptance": "pending" if changed else "preserved_only",
            "batch_id": manifest["batch_id"],
        }
        prepared.append((page, body, g, candidate, row))
    originals = [item[0] for item in prepared]
    if originals:
        if Path(backup).exists():
            for page in originals:
                check_backup(backup, page)
        else:
            create_backup(backup, originals)
    for page, body, g, candidate, row in prepared:
        old_body = store.record(page, allow_legacy=True)[0]
        diff = "".join(
            difflib.unified_diff(
                old_body.splitlines(True),
                body.splitlines(True),
                fromfile="current",
                tofile="candidate",
            )
        )
        data = {"page": dict(page, content=body), "governance": g}
        result = store.save(
            data, g, apply, **{k: candidate[k] for k in ATTRS if k in candidate}
        )
        receipts.append(
            {
                "slug": page["slug"],
                "original_version": page["version"],
                "candidate_sha256": row["candidate_sha256"],
                "diff": diff,
                "property_changes": {
                    k: {"before": page.get(k), "after": candidate[k]}
                    for k in ATTRS
                    if k in candidate and page.get(k) != candidate[k]
                },
                "result": result,
            }
        )
        if result.get("status") == "partial":
            break
    return {
        "status": (
            "partial"
            if any(r.get("result", {}).get("status") == "partial" for r in receipts)
            else ("applied" if apply else "preview")
        ),
        "batch_id": manifest["batch_id"],
        "backup": str(backup),
        "receipts": receipts,
    }
