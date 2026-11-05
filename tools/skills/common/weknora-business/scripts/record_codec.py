"""Lossless optional encoding for large records; business prose is never encoded."""

import base64
import hashlib
import json
import lzma

MAX_RECORD_BYTES = 1024 * 1024
KEYS = {"record_schema", "encoding", "utf8_bytes", "sha256", "payload"}


def encode(g):
    raw = json.dumps(
        g, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    if len(raw) > MAX_RECORD_BYTES:
        raise ValueError("核验记录超过编码上限")
    return {
        "record_schema": 2,
        "encoding": "xz-base64",
        "utf8_bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "payload": base64.b64encode(lzma.compress(raw)).decode("ascii"),
    }


def decode(value):
    if value.get("record_schema") != 2:
        return value
    if (
        set(value) != KEYS
        or value["encoding"] != "xz-base64"
        or type(value["utf8_bytes"]) is not int
        or not 0 < value["utf8_bytes"] <= MAX_RECORD_BYTES
        or not isinstance(value["payload"], str)
        or len(value["payload"]) > 2 * MAX_RECORD_BYTES
        or not isinstance(value["sha256"], str)
    ):
        raise ValueError("编码记录字段无效")
    compressed = base64.b64decode(value["payload"], validate=True)
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=64 * 1024 * 1024)
    raw = decoder.decompress(compressed, max_length=MAX_RECORD_BYTES + 1)
    if (
        not decoder.eof
        or decoder.unused_data
        or len(raw) != value["utf8_bytes"]
        or hashlib.sha256(raw).hexdigest() != value["sha256"]
    ):
        raise ValueError("编码记录不完整或摘要不符")
    g = json.loads(raw)
    if (
        not isinstance(g, dict)
        or type(g.get("record_schema")) is not int
        or g["record_schema"] != 1
    ):
        raise ValueError("编码记录不包含兼容的完整核验记录")
    return g


def review_view(g):
    """Keep actual current conclusions and their evidence mapping readable.

    Repeated paths receive stable numbers and share only a directory prefix.
    The complete original object, including every historical event and hash,
    remains in the lossless payload. Legacy four-aspect reviews stay four.
    """
    report = g.get("review_report") or {}
    migrated = report.get("migrated_review") or {}
    assessment = migrated.get("assessment") or {}
    paths = []

    def evidence_ids(values):
        ids = []
        for path in values or []:
            if not isinstance(path, str):
                raise ValueError("审校依据的路径必须为字符串")
            if path not in paths:
                paths.append(path)
            ids.append("E" + str(paths.index(path) + 1))
        return ids

    view = {
        k: g[k]
        for k in (
            "rule_id",
            "capability",
            "kind",
            "scope",
            "confidence",
            "reviewer",
            "semantic_verified_at",
            "review_days",
            "gate_reasons",
            "conflicts",
            "runtime_evidence",
            "related_pages",
            "related_page_types",
            "reviewed_content_sha256",
            "reviewed_material_sha256",
            "reviewed_page_version",
            "withdrawn",
        )
        if k in g
    }
    if report.get("checks"):
        view["八项审校文字依据"] = report["checks"]
        view["审校报告结论"] = {
            k: report[k]
            for k in (
                "reviewer",
                "verdict",
                "semantic_verified_at",
                "remaining_conflicts",
                "remaining_gate_reasons",
            )
            if k in report
        }
    if assessment:
        view["原审校结论（保留原方面，不自动升级八项）"] = {
            k: assessment[k]
            for k in (
                "change_summary",
                "reviewed_at",
                "rule_id",
                "schema_version",
                "projection",
            )
            if k in assessment
        }
        checks = []
        for check in assessment.get("checks", []):
            row = {k: v for k, v in check.items() if k != "evidence"}
            row["evidence"] = evidence_ids(check.get("evidence"))
            checks.append(row)
        view["原审校结论（保留原方面，不自动升级八项）"]["checks"] = checks
    view["迁移审校说明"] = {
        k: migrated[k]
        for k in (
            "basis",
            "change_signals",
            "drift_sources",
            "needs_recheck",
            "notes",
            "override_summary",
            "review_status",
            "reviewed_at",
            "reviewer",
            "semantic_verified_at",
        )
        if k in migrated
    }
    check = g.get("last_check") or {}
    view["已保存源码检查（历史记录，不是本次检查）"] = {
        k: check[k]
        for k in (
            "status",
            "checked_at",
            "reasons",
            "changed_paths",
            "reason_details",
            "baseline_check",
            "applicability",
        )
        if k in check
    }
    groups = {}
    for i, path in enumerate(paths, 1):
        # These are text prefixes, not filesystem traversal or guessed paths.
        prefix, _, suffix = path.rpartition("/src/")
        prefix = prefix + "/src/" if suffix else ""
        suffix = suffix if prefix else path
        if prefix and "/com/jzt/zhcai/item/" in suffix:
            middle, suffix = suffix.split("/com/jzt/zhcai/item/", 1)
            prefix += middle + "/com/jzt/zhcai/item/"
        groups.setdefault(prefix, {})["E" + str(i)] = suffix
    if groups:
        view["证据路径（分组前缀与对应后缀直接拼接）"] = groups
    return view


def display(g):
    view = review_view(g)
    # JSON quoting keeps multiline conclusions unambiguous and avoids fence injection.
    raw = (
        "{\n"
        + ",\n".join(
            " "
            + json.dumps(key, ensure_ascii=False)
            + ": "
            + json.dumps(
                value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            )
            for key, value in sorted(view.items())
        )
        + "\n}"
    )
    return (
        "\n<details><summary>审校依据与历史检查边界</summary>\n\n```json\n"
        + raw.replace("<", "\\u003c").replace(">", "\\u003e").replace("`", "\\u0060")
        + "\n```\n\n</details>\n"
    )
