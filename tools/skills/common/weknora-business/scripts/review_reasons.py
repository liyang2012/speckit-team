"""Additive reason protocol; legacy blocking messages remain available."""

import json

CATEGORIES = {
    "content": "正文与页面变化",
    "evidence": "源码证据",
    "review_date": "语义核验日期",
    "conflict": "来源冲突",
    "related": "关联风险",
    "runtime": "运行证据",
    "review": "语义复核",
    "baseline": "共享源码基准",
    "record": "核验记录",
    "task": "当前任务要求",
}


def reason(code, category, message, blocking=True, origin="record", **context):
    return {
        "code": code,
        "category": category,
        "category_label": CATEGORIES[category],
        "level": "review_required" if blocking else "notice",
        "blocking": blocking,
        "message": message,
        "origin": origin,
        **({"context": context} if context else {}),
    }


def merge_reasons(report, items):
    """Keep reasons compatible: notices are in reason_details, never in reasons."""
    details = report.get("reason_details", []) + items
    unique = {json.dumps(r, sort_keys=True, ensure_ascii=False): r for r in details}
    report["reason_details"] = [unique[k] for k in sorted(unique)]
    report["reasons"] = sorted(
        {
            message
            for r in unique.values()
            if r["blocking"]
            for message in r.get("messages", [r["message"]])
        }
    )
    if "requires_source_check" in report:
        report["requires_source_check"] = bool(report["reasons"])
    return report


def check_reasons(check, origin="local"):
    """Old records have no typed causes; keep that uncertainty explicit."""
    if check.get("reason_details"):
        details = [dict(r, origin=origin) for r in check["reason_details"]]
        if check.get("status") != "current" and not any(r["blocking"] for r in details):
            details.append(
                reason(
                    "source_check_unknown",
                    "evidence",
                    "当前实现未复核，或源码存在漂移/未知项",
                    origin=origin,
                )
            )
        return details
    if check.get("status") == "current":
        return []
    return [
        reason(
            "source_check_unknown",
            "evidence",
            message,
            origin=origin,
        )
        for message in (
            check.get("reasons") or ["当前实现未复核，或源码存在漂移/未知项"]
        )
    ]
