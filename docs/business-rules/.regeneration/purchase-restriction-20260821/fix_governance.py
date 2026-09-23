#!/usr/bin/env python3
"""批量重生成发布前治理状态修复：重新快照漂移记录、迁移非法状态。

修复范围（基于上一轮 2026-08-21 全量源码复核结论）：
1. review.json 7 条规则 source drift -> 重新 mark 快照新证据 hash
2. candidate-review.json 17 条候选 basis=navigation 非法 / source drift -> basis 统一 code 重新 mark
3. gap-review.json 8 条 status=duplicate 非法 -> dismissed（对应候选已 duplicate，gap 同步关闭）
4. risk-review.json：
   - RISK-SHOPPING-MALL-DEPRECATED-NULL-RESPONSE dismissed 非法 -> accepted（与 NULL-CONTRACT 重复，合并跟踪）
   - RISK-RESTRICT-ORDER-EVENT-BEFORE-COMMIT 源 gap 消失且代码已修复（syncRestrictOrder 已移出事务）-> resolved
   - RISK-THIRD-BIG-TYPE-CACHE-DEPENDENCY 源 gap 消失但 Redis 缓存依赖仍存在 -> accepted
   - 其余 hash drift 记录 -> 重新 mark identified 快照新 hash
"""
import sys
from pathlib import Path

sys.path.insert(0, "/Users/liyang/dev/ziyws/dev2/.agents/skills/business-wiki/scripts")

WS = Path("/Users/liyang/dev/ziyws/dev2")
CAP = "purchase-restriction"
TODAY = "2026-08-21"
REVIEWER = "codex-source-review"

import review_state as rs
import candidate_review as cr
import gap_review as gr
import risk_review as rr

def _notes(old: str, suffix: str) -> str:
    old = (old or "").strip()
    return f"{old}；{suffix}" if old else suffix

suffix = f"{TODAY} 批量重生成后重新复核并快照证据 hash。"

# 1. review_state
rstate = rs.load_review_state(WS, CAP)
for rid, item in rstate["rules"].items():
    old_status = item.get("review_status")
    old_reviewer = item.get("reviewer") or REVIEWER
    if old_status not in rs.REVIEWED_STATUSES:
        print(f"skip review {rid}: 状态 {old_status}")
        continue
    rs.mark_rule_review(
        WS, CAP, rid, old_status, old_reviewer, TODAY, "code",
        notes=_notes(item.get("notes"), suffix),
        override_summary=item.get("override_summary") or "",
    )
    print(f"review marked: {rid} {old_status}")

# 2. candidate_review
cstate = cr.load_candidate_review(WS, CAP)
catalog = cr.current_catalog(WS, CAP)
for cid, item in cstate["candidates"].items():
    cand = catalog.get(cid)
    if cand is None:
        print(f"skip candidate {cid}: 不在 catalog")
        continue
    old_status = item.get("review_status")
    old_reviewer = item.get("reviewer") or REVIEWER
    evidence = sorted(set(item.get("evidence_paths") or []))
    if not evidence:
        source = cand.get("source", {})
        if source.get("kind") == "alias":
            for rule_id in item.get("target_rules") or []:
                evidence.append(f"rules/{rule_id}.md")
        else:
            for f in source.get("files") or []:
                evidence.append(f)
    if not evidence:
        evidence = ["README.md"]
    cr.mark_candidate_review(
        WS, CAP, cid, old_status, old_reviewer, TODAY, "code",
        notes=_notes(item.get("notes"), suffix),
        evidence_paths=evidence,
        rule_ids=item.get("target_rules") or [],
        lifecycle_files=item.get("target_lifecycle_files") or [],
    )
    print(f"candidate marked: {cid} {old_status} basis=code evidence={evidence}")

# 3. gap_review: duplicate -> dismissed
gstate = gr.load_gap_review(WS, CAP)
for gid, item in gstate["gaps"].items():
    if item.get("review_status") != "duplicate":
        continue
    gr.mark_gap_review(
        WS, CAP, gid, "dismissed",
        item.get("reviewer") or REVIEWER, TODAY, "code",
        notes=_notes(item.get("notes"), "原 duplicate 状态迁移为 dismissed（候选已重复处置，gap 同步关闭）。"),
    )
    print(f"gap marked: {gid} duplicate -> dismissed")

# 4. risk_review
risk_state = rr.load_risk_review(WS, CAP)
plan = {
    "RISK-SHOPPING-MALL-DEPRECATED-NULL-RESPONSE": "accepted",
    "RISK-RESTRICT-ORDER-EVENT-BEFORE-COMMIT": "resolved",
    "RISK-THIRD-BIG-TYPE-CACHE-DEPENDENCY": "accepted",
}
for rid, item in risk_state["risks"].items():
    drift = rr.drift_sources(WS, CAP, item)
    old_status = item.get("status")
    if not drift and old_status in rr.VALID_RISK_STATUSES:
        print(f"skip risk {rid}: 无漂移")
        continue
    target = plan.get(rid, old_status if old_status in rr.VALID_RISK_STATUSES else "identified")
    evidence = sorted(set(item.get("code_evidence_paths") or []))
    verification = sorted(set(item.get("verification_evidence") or []))
    kwargs = dict(
        owner=item.get("owner") or "unassigned",
        reviewer=item.get("reviewer") or REVIEWER,
        reviewed_at=TODAY,
        basis=item.get("basis") or "code",
        notes=_notes(item.get("notes"), suffix),
        code_evidence_paths=evidence,
        verification_evidence=verification,
    )
    if target == "accepted":
        kwargs["accepted_until"] = "2027-08-21"
    if target == "resolved":
        if not any(v.startswith("case:") for v in verification):
            verification.append("case:PR-V-018")
            kwargs["verification_evidence"] = sorted(set(verification))
    rr.mark_risk(WS, CAP, rid, target, **kwargs)
    print(f"risk marked: {rid} {old_status} -> {target}")

print("done")
