"""Optional review records stored in native page content, interpreted only by the CLI."""

from copy import deepcopy
from datetime import datetime, timezone
import json
import lzma
import binascii
from record_codec import encode, decode, display
from source_check import digest
from client import KnowledgeError
from review_reasons import CATEGORIES, reason, merge_reasons, check_reasons

BEGIN = "\n\n<!-- weknora-business-record:v1:begin -->\n"
END = "\n<!-- weknora-business-record:v1:end -->"
JSON_BEGIN = "<!-- weknora-business-json\n"
JSON_END = "\n-->"
FIELDS = (
    "scope",
    "identity",
    "conditions",
    "propagation",
    "compensation",
    "completion",
    "conflicts",
    "evidence",
)


class RecordError(KnowledgeError):
    """A page's editable review record is damaged, not an absent document."""


def validate_record(g):
    """Validate consumed nested fields without requiring legacy optional fields."""

    def field(obj, key, expected, path=""):
        value = obj.get(key)
        if value is not None and not isinstance(value, expected):
            raise RecordError("核验记录字段类型无效: " + path + key)
        return value

    def strings(obj, key, path=""):
        value = field(obj, key, list, path)
        if value is not None and any(not isinstance(v, str) for v in value):
            raise RecordError("核验记录应为字符串列表: " + path + key)

    def source_context(obj, path=""):
        value = field(obj, "source_context", dict, path)
        for repo, version in (value or {}).items():
            if not isinstance(repo, str) or not isinstance(version, dict):
                raise RecordError("核验记录源码基准无效: " + path + "source_context")
            for key in ("commit", "branch"):
                field(version, key, str, path + "source_context." + repo + ".")

    def entries(values, path):
        if not isinstance(values, list):
            raise RecordError("核验记录证据列表无效: " + path)
        for i, entry in enumerate(values):
            prefix = path + "." + str(i) + "."
            if not isinstance(entry, dict):
                raise RecordError("核验记录证据项必须为对象: " + prefix)
            for key in ("path", "mode", "fingerprint", "sha256"):
                field(entry, key, str, prefix)
            strings(entry, "symbols", prefix)
            scope = field(entry, "scope", dict, prefix)
            if scope is not None:
                field(scope, "dependency_review", dict, prefix + "scope.")
            dependencies = field(entry, "dependencies", list, prefix)
            for dep in dependencies or []:
                if not isinstance(dep, dict):
                    raise RecordError("核验记录依赖项必须为对象: " + prefix)
                field(dep, "path", str, prefix + "dependencies.")
                field(dep, "sha256", str, prefix + "dependencies.")

    if not isinstance(g, dict):
        raise RecordError("核验记录必须为对象")
    for key in (
        "rule_id",
        "capability",
        "kind",
        "review_status",
        "confidence",
        "semantic_verified_at",
        "reviewer",
        "reviewed_content_sha256",
        "reviewed_material_sha256",
        "reviewed_relations_sha256",
    ):
        field(g, key, str)
    field(g, "review_days", int)
    strings(g, "gate_reasons")
    strings(g, "scope")
    for tag in g.get("scope") or []:
        if tag.startswith("app:") and tag[4:] not in {"jzzc", "fbbc", "pop", "pc"}:
            raise RecordError("前端应用 scope 必须为 jzzc/fbbc/pop/pc")
        if tag.startswith("route:") and not tag[6:].startswith("/"):
            raise RecordError("route scope 必须为应用内绝对路由，不含部署前缀")
    field(g, "conflicts", list)
    for key in ("runtime_evidence", "review_report"):
        field(g, key, dict)
    report = g.get("review_report") or {}
    field(report, "checks", dict, "review_report.")
    migrated = field(report, "migrated_review", dict, "review_report.") or {}
    assessment = (
        field(migrated, "assessment", dict, "review_report.migrated_review.") or {}
    )
    checks = (
        field(assessment, "checks", list, "review_report.migrated_review.assessment.")
        or []
    )
    for check in checks:
        if not isinstance(check, dict):
            raise RecordError("原审校的检查项必须为对象")
        strings(check, "evidence", "review_report.migrated_review.assessment.checks.")
    source_context(g)
    related = field(g, "related_pages", dict)
    if any(not isinstance(v, str) for v in (related or {}).values()):
        raise RecordError("核验记录关联摘要必须为字符串")
    types = field(g, "related_page_types", dict)
    for slug, annotation in (types or {}).items():
        if (
            slug not in (related or {})
            or not isinstance(annotation, dict)
            or set(annotation) != {"kind", "basis"}
            or annotation["kind"] not in ("dependency", "reference")
            or not isinstance(annotation["basis"], str)
            or not annotation["basis"].strip()
        ):
            raise RecordError(
                "关联分类须绑定已有目标，提供 dependency/reference 和非空 basis: "
                + str(slug)
            )
    check = field(g, "last_check", dict)
    withdrawn = field(g, "withdrawn", dict)
    if withdrawn is not None:
        if set(withdrawn) != {
            "original_version",
            "original_status",
            "original_body_sha256",
            "backup_sha256",
            "backup_member",
        }:
            raise RecordError("撤回记录字段无效")
        if (
            type(withdrawn["original_version"]) is not int
            or withdrawn["original_version"] < 1
        ):
            raise RecordError("撤回原版本无效")
        for key in set(withdrawn) - {"original_version"}:
            if not isinstance(withdrawn[key], str) or not withdrawn[key]:
                raise RecordError("撤回记录字段无效: " + key)
    if check is not None:
        for key in ("status", "checked_at", "content_sha256", "evidence_sha256"):
            field(check, key, str, "last_check.")
        strings(check, "reasons", "last_check.")
        strings(check, "changed_paths", "last_check.")
        source_context(check, "last_check.")
        field(check, "observed", dict, "last_check.")
        evidence_check = field(check, "evidence_check", dict, "last_check.")
        if evidence_check is not None:
            if evidence_check.get("status") not in ("current", "drift", "unknown"):
                raise RecordError("证据检查状态无效")
            field(evidence_check, "scope", str, "last_check.evidence_check.")
            strings(evidence_check, "reason_codes", "last_check.evidence_check.")
        baseline = field(check, "baseline_check", dict, "last_check.")
        if baseline is not None:
            if baseline.get("status") not in (
                "matched",
                "mismatch",
                "unknown",
                "not_checked",
            ):
                raise RecordError("共享基准检查状态无效")
            field(baseline, "scope", str, "last_check.baseline_check.")
            for key in (
                "repositories",
                "unknown_repositories",
                "uncovered_evidence_paths",
            ):
                strings(baseline, key, "last_check.baseline_check.")
            for key in ("commit_match", "branch_match"):
                field(baseline, key, bool, "last_check.baseline_check.")
            differences = field(
                baseline, "differences", dict, "last_check.baseline_check."
            )
            for difference in (differences or {}).values():
                if not isinstance(difference, dict):
                    raise RecordError("共享基准差异必须为对象")
                for key, values in difference.items():
                    if key not in ("commit", "branch") or not isinstance(values, dict):
                        raise RecordError("共享基准差异字段无效")
                    for name in ("expected", "observed"):
                        field(
                            values, name, str, "last_check.baseline_check.differences."
                        )
        applicability = field(check, "applicability", dict, "last_check.")
        if applicability is not None:
            if applicability.get("status") not in (
                "not_checked",
                "evidence_unknown",
                "evidence_changed",
                "evidence_matches_shared_baseline",
                "evidence_matches_other_baseline",
                "baseline_unknown",
            ):
                raise RecordError("源码适用性状态无效")
            field(applicability, "scope", str, "last_check.applicability.")
            field(
                applicability,
                "shared_check_eligible",
                bool,
                "last_check.applicability.",
            )
        details = field(check, "reason_details", list, "last_check.")
        for detail in details or []:
            if (
                not isinstance(detail, dict)
                or not isinstance(detail.get("code"), str)
                or not detail["code"]
                or not isinstance(detail.get("category"), str)
                or detail["category"] not in CATEGORIES
                or not isinstance(detail.get("message"), str)
                or not isinstance(detail.get("origin"), str)
                or type(detail.get("blocking")) is not bool
                or detail.get("level")
                != ("review_required" if detail["blocking"] else "notice")
            ):
                raise RecordError("源码检查的结构化原因无效")
    manifest = field(g, "evidence_manifest", dict)
    if manifest is not None:
        field(manifest, "algorithm", str, "evidence_manifest.")
        if "entries" in manifest:
            entries(manifest["entries"], "evidence_manifest.entries")
    if "evidence" in g and g["evidence"] is not None:
        entries(g["evidence"], "evidence")
    return g


def record_parts(content):
    """Decode and validate the payload without accepting its editable display."""
    if BEGIN not in content:
        if "weknora-business-record:" in content:
            raise RecordError("核验记录边界损坏；请检查原生版本历史")
        return content, None, None, None
    if content.count(BEGIN) != 1 or content.count(END) != 1:
        raise RecordError("重复或损坏的核验记录")
    body, block = content.split(BEGIN)
    if not block.endswith(END) or block.count(JSON_BEGIN) != 1:
        raise RecordError("核验记录格式无效")
    encoded = block.split(JSON_BEGIN)[1].removesuffix(END)
    if not encoded.endswith(JSON_END):
        raise RecordError("核验记录JSON边界无效")
    try:
        envelope = json.loads(encoded.removesuffix(JSON_END))
        if not isinstance(envelope, dict):
            raise ValueError()
        g = decode(envelope)
    except (ValueError, TypeError, UnicodeError, lzma.LZMAError, binascii.Error):
        raise RecordError("核验记录JSON无效") from None
    if (
        not isinstance(g, dict)
        or type(g.get("record_schema")) is not int
        or g["record_schema"] != 1
    ):
        raise RecordError("不支持的核验记录版本")
    validate_record(g)
    return body, g, envelope, block


def split_record(content):
    body, g, envelope, block = record_parts(content)
    if envelope is not None and envelope.get("record_schema") == 2:
        expected = record_notice(g) + display(g) + "\n"
        if block.split(JSON_BEGIN)[0] != expected:
            raise RecordError(
                "可读审校依据与完整记录不一致；请检查原生历史，不能沿用确认"
            )
    return body, g


def repair_record_notice(content):
    """Repair only a notice; keep the exact encoded payload and review basis."""
    body, g, envelope, block = record_parts(content)
    if envelope is None or envelope.get("record_schema") != 2:
        raise RecordError("说明修复要求完整的 schema2 机器记录")
    report = g.get("review_report") or {}
    checks = report.get("checks") or {}
    native_basis = all(
        isinstance(checks.get(key), str) and checks[key].strip() for key in FIELDS
    )
    legacy_checks = ((report.get("migrated_review") or {}).get("assessment") or {}).get(
        "checks"
    ) or []
    legacy_basis = {row.get("aspect") for row in legacy_checks} >= {
        "rule",
        "transaction",
        "ordering",
        "exceptions",
    } and all(
        isinstance(row.get("conclusion"), str)
        and row["conclusion"].strip()
        and row.get("evidence")
        for row in legacy_checks
    )
    if not native_basis and not legacy_basis:
        raise RecordError("审校依据不完整；须定位历史并重新审校，不能仅修复说明")
    visible, encoded = block.split(JSON_BEGIN)
    basis = display(g) + "\n"
    if not visible.endswith(basis):
        raise RecordError(
            "可读审校依据已改变；不能用说明修复覆盖，须定位历史并重新审校"
        )
    original_notice = visible[: -len(basis)]
    if not original_notice.startswith("> **历史核验记录：当前页面有效性须另行检查**\n"):
        raise RecordError("提示说明边界无效；须人工定位历史")
    repaired = body + BEGIN + record_notice(g) + basis + JSON_BEGIN + encoded
    if split_record(repaired) != (body, g):
        raise RecordError("说明修复未保留原正文与逻辑记录")
    return repaired, body, g


def join_record(body, governance):
    validate_record(governance)
    # Prevent HTML comment termination by document-supplied evidence strings.
    raw = (
        json.dumps(
            encode(governance),
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )
    return (
        body
        + BEGIN
        + record_notice(governance)
        + display(governance)
        + "\n"
        + JSON_BEGIN
        + raw
        + JSON_END
        + END
    )


def record_notice(governance):
    return (
        "> **历史核验记录：当前页面有效性须另行检查**\n> "
        + "历史审校字段 review_status="
        + str(governance.get("review_status", "needs_recheck"))
        + "；语义核验日期："
        + str(governance.get("semantic_verified_at") or "未核验")
        + "。仅适用于绑定的正文与证据；不是当前页面已确认标记。\n"
        + "> 页面编辑、回滚后必须复核；当前源码未复核，运行行为未验证，原生页面不重算此记录。\n"
        + "> 完整机器记录由薄 CLI 解码；下方保留审校文字依据，不能把旧结论当作本次确认。\n\n"
    )


def governance_for(page):
    body, g = split_record(page["content"])
    if g is None:
        # Read old metadata only as a migration baseline. Never approve it.
        metadata = page.get("page_metadata") or {}
        if not isinstance(metadata, dict):
            raise RecordError("旧核验元数据必须为对象")
        g = deepcopy(metadata.get("business") or {})
    validate_record(g)
    return body, g


def evidence_sha(g):
    return digest(
        json.dumps(
            [g.get("evidence"), g.get("evidence_manifest"), g.get("source_context")],
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
    )


def material_sha(page, body):
    material = {
        k: page.get(k) for k in ("title", "summary", "page_type", "status", "aliases")
    }
    material["content"] = body
    return digest(
        json.dumps(material, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    )


def relations_sha(g):
    return digest(
        json.dumps(
            [g.get("related_pages") or {}, g.get("related_page_types") or {}],
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
    )


def relations_reviewed(page, body, g):
    return (
        g.get("review_status") in ("confirmed", "corrected")
        and g.get("reviewed_relations_sha256") == relations_sha(g)
        and g.get("reviewed_content_sha256") == digest(body)
        and g.get("reviewed_material_sha256") == material_sha(page, body)
    )


def trust_for(page, body, g):
    validate_record(g)
    details = []
    if g.get("gate_reasons"):
        legacy = reason("legacy_gate", "review", "历史复核原因仍待处理")
        legacy["messages"] = sorted(set(g["gate_reasons"]))
        details.append(legacy)
    if g.get("record_schema") != 1:
        details.append(
            reason("record_missing", "record", "缺少随原生版本保存的核验记录")
        )
    if page.get("status") == "archived":
        details.append(reason("content_withdrawn", "content", "正文已撤回"))
    if page.get("last_edit_source") == "revert":
        details.append(
            reason("content_reverted", "content", "原生页面已回滚，须重新审校")
        )
    if g.get("review_status") not in ("confirmed", "corrected"):
        details.append(reason("review_pending", "review", "正文待复核"))
    if g.get("reviewed_content_sha256") != digest(body) or g.get(
        "reviewed_material_sha256"
    ) != material_sha(page, body):
        details.append(
            reason("content_changed", "content", "正文或页面字段与审校记录不一致")
        )
    if (
        g.get("related_page_types") or g.get("reviewed_relations_sha256")
    ) and not relations_reviewed(page, body, g):
        details.append(
            reason(
                "relations_unreviewed", "related", "关联分类或摘要尚未绑定当前语义审校"
            )
        )
    if g.get("conflicts"):
        details.append(reason("source_conflict", "conflict", "存在未解决来源冲突"))
    if g.get("confidence") == "unverified_external":
        details.append(
            reason(
                "external_behavior_unverified",
                "runtime",
                "外部行为未验证，需对应运行证据",
            )
        )
    try:
        date = datetime.strptime(g.get("semantic_verified_at", ""), "%Y-%m-%d").replace(
            tzinfo=timezone.utc
        )
        age = (datetime.now(timezone.utc) - date).days
        if age < 0 or age >= int(g.get("review_days") or 90):
            details.append(
                reason(
                    "review_date_future" if age < 0 else "review_expired",
                    "review_date",
                    "语义审校日期在未来或已到复核期限",
                )
            )
    except (ValueError, TypeError):
        details.append(
            reason("review_date_missing", "review_date", "没有有效语义核验日期")
        )
    check = g.get("last_check") or {}
    if check.get("status") != "current":
        details.append(
            reason(
                "saved_source_check_pending",
                "evidence",
                "当前实现未复核，或源码存在漂移/未知项",
            )
        )
        details.extend(check_reasons(check, "saved_check"))
    if check.get("content_sha256") != digest(body) or check.get(
        "evidence_sha256"
    ) != evidence_sha(g):
        details.append(
            reason(
                "source_check_binding_changed",
                "evidence",
                "源码检查不属于当前正文和证据",
            )
        )
    runtime = g.get("runtime_evidence") or {}
    runtime_available = all(
        runtime.get(k) for k in ("environment", "version", "captured_at", "scope")
    )
    if not runtime_available:
        details.append(
            reason(
                "runtime_unverified",
                "runtime",
                "运行行为未验证：缺少环境、版本、采集时间或范围",
                blocking=False,
            )
        )
    return merge_reasons(
        {
            "requires_source_check": False,
            "semantic_verified_at": g.get("semantic_verified_at"),
            "source_checked_at": check.get("checked_at"),
            "runtime_verification": (
                "scoped_evidence_available" if runtime_available else "unverified"
            ),
            "enforcement": "codex_cli_workflow_only",
        },
        details,
    )
