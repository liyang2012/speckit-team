"""Shared on-demand source check; consumes remote governance, no Wiki files."""

import hashlib
import json
import re
import subprocess
from pathlib import Path
from source_fingerprint import java_member_envelope, _complete_review
from evidence_anchor import EvidenceAnchorError
from review_reasons import reason, merge_reasons


class KnowledgeError(ValueError):
    pass


def digest(raw):
    return hashlib.sha256(raw if isinstance(raw, bytes) else raw.encode()).hexdigest()


def safe_source(root, relative):
    root = Path(root).resolve()
    p = Path(relative)
    if not relative or p.is_absolute() or ".." in p.parts:
        raise KnowledgeError("源码证据必须为仓库相对路径")
    target = root / p
    if (
        not target.resolve().is_relative_to(root)
        or target.is_symlink()
        or any(
            parent.is_symlink()
            for parent in target.parents
            if parent != root and parent.is_relative_to(root)
        )
    ):
        raise KnowledgeError("源码证据路径越界或为符号链接")
    return target


def context(root, repositories):
    result = {}
    for repo in repositories:
        path = safe_source(root, repo)

        def git(*args):
            return subprocess.check_output(
                ["git", "-C", str(path), *args],
                stderr=subprocess.DEVNULL,
                text=True,
            ).strip()

        result[repo] = {
            "commit": git("rev-parse", "HEAD"),
            "branch": git("branch", "--show-current"),
        }
    return result


def inspect_evidence(governance, root):
    if root is None:
        return merge_reasons(
            {
                "status": "unknown",
                "changed_paths": [],
            },
            [
                reason(
                    "source_root_missing",
                    "evidence",
                    "当前实现未复核：未提供源码根目录",
                    origin="local",
                )
            ],
        )
    manifest = governance.get("evidence_manifest") or {}
    entries = manifest.get("entries") if isinstance(manifest, dict) else None
    entries = entries or governance.get("evidence") or []
    changed, unknown, observed, details = [], [], {}, []
    for entry in entries:
        name = entry.get("path")
        checking_path = name
        try:
            raw = safe_source(root, name).read_bytes()
            actual = digest(raw)
            if entry.get("mode") == "symbol":
                scope = entry.get("scope") or {}
                if manifest.get(
                    "algorithm"
                ) != "java-member-envelope-v1" or not _complete_review(
                    scope.get("dependency_review")
                ):
                    raise ValueError("不完整符号依赖边界")
                actual = digest(java_member_envelope(raw.decode(), entry["symbols"]))
            expected = entry.get("fingerprint", entry.get("sha256"))
            if not expected or not re.fullmatch("[0-9a-f]{64}", expected):
                raise ValueError("无有效证据摘要")
            observed[name] = actual
            if actual != expected:
                changed.append(name)
            for dep in entry.get("dependencies", []):
                checking_path = dep["path"]
                value = digest(safe_source(root, dep["path"]).read_bytes())
                observed[dep["path"]] = value
                if value != dep["sha256"]:
                    changed.append(dep["path"])
        except FileNotFoundError:
            message = str(checking_path) + ": evidence missing"
            unknown.append(message)
            details.append(
                reason(
                    "evidence_missing",
                    "evidence",
                    message,
                    origin="local",
                    path=checking_path,
                )
            )
        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            KnowledgeError,
            EvidenceAnchorError,
        ):
            message = str(checking_path) + ": 无法可靠判断证据"
            unknown.append(message)
            details.append(
                reason(
                    "evidence_unknown",
                    "evidence",
                    message,
                    origin="local",
                    path=checking_path,
                )
            )
    if not entries:
        message = "没有直接源码证据，需结合关联规则复核"
        unknown.append(message)
        details.append(
            reason("direct_evidence_missing", "evidence", message, origin="local")
        )
    if changed:
        details.append(
            reason(
                "evidence_drift",
                "evidence",
                "源码证据漂移",
                origin="local",
                paths=sorted(set(changed)),
            )
        )
    return merge_reasons(
        {
            "status": "unknown" if unknown else ("drift" if changed else "current"),
            "changed_paths": sorted(set(changed)),
            "observed": observed,
        },
        details,
    )


def inspect_source(governance, root, context_reader=context):
    """Separate evidence equality from Git identity; status keeps the old gate."""
    report = inspect_evidence(governance, root)
    report["evidence_check"] = {
        "status": report["status"],
        "scope": "declared_files_symbols_and_dependencies",
        "reason_codes": sorted({r["code"] for r in report["reason_details"]}),
    }
    recorded = governance.get("source_context") or {}
    entries = (
        (governance.get("evidence_manifest") or {}).get("entries")
        or governance.get("evidence")
        or []
    )
    paths = [
        path
        for entry in entries
        for path in [
            entry.get("path"),
            *(d.get("path") for d in entry.get("dependencies", [])),
        ]
        if isinstance(path, str)
    ]
    uncovered = sorted(
        {
            path
            for path in paths
            if not any(Path(path).is_relative_to(Path(repo)) for repo in recorded)
        }
    )
    baseline = {
        "status": "not_checked",
        "scope": "recorded_repositories",
        "repositories": sorted(recorded),
        "commit_match": None,
        "branch_match": None,
        "differences": {},
        "unknown_repositories": [],
        "uncovered_evidence_paths": uncovered,
    }
    if root is not None:
        observed = {}
        if recorded:
            try:
                observed = context_reader(root, recorded)
            except (OSError, ValueError, subprocess.SubprocessError):
                # One unavailable checkout must not hide differences in the rest.
                for repo in recorded:
                    try:
                        observed.update(context_reader(root, [repo]))
                    except (OSError, ValueError, subprocess.SubprocessError):
                        baseline["unknown_repositories"].append(repo)
        report["source_context"] = observed
        unknown = set(baseline["unknown_repositories"])
        matches = {"commit": [], "branch": []}
        for repo, expected in recorded.items():
            actual = observed.get(repo) or {}
            if set(expected) - {"commit", "branch"} or set(actual) - {
                "commit",
                "branch",
            }:
                unknown.add(repo)
            for key in ("commit", "branch"):
                expected_value, actual_value = expected.get(key), actual.get(key)
                valid = isinstance(expected_value, str) and isinstance(
                    actual_value, str
                )
                if key == "commit":
                    valid = valid and bool(expected_value) and bool(actual_value)
                if not valid:
                    unknown.add(repo)
                    matches[key].append(None)
                else:
                    matches[key].append(expected_value == actual_value)
                    if expected_value != actual_value:
                        baseline["differences"].setdefault(repo, {})[key] = {
                            "expected": expected_value,
                            "observed": actual_value,
                        }
        unknown.update(set(observed) - set(recorded))
        baseline["unknown_repositories"] = sorted(unknown)
        for key, values in matches.items():
            baseline[key + "_match"] = (
                False
                if False in values
                else (True if values and None not in values else None)
            )
        baseline["status"] = (
            "unknown"
            if not recorded or unknown or uncovered
            else ("mismatch" if baseline["differences"] else "matched")
        )
        if baseline["status"] != "matched":
            # Do not erase the independent evidence status, including drift.
            report["status"] = "unknown"
            if not recorded:
                code, message = "source_baseline_missing", "缺少共享源码基准"
            elif uncovered:
                code, message = (
                    "source_baseline_scope_incomplete",
                    "证据路径未被共享源码基准覆盖",
                )
            elif unknown:
                code, message = "source_baseline_unknown", "源码版本无法可靠判断"
            else:
                code, message = (
                    "source_baseline_mismatch",
                    "当前分支与共享源码基准不一致或缺少基准",
                )
            merge_reasons(report, [reason(code, "baseline", message, origin="local")])
    report["baseline_check"] = baseline
    evidence_status = report["evidence_check"]["status"]
    if root is None:
        applicability = "not_checked"
    elif evidence_status != "current":
        applicability = (
            "evidence_changed" if evidence_status == "drift" else "evidence_unknown"
        )
    elif baseline["status"] == "matched":
        applicability = "evidence_matches_shared_baseline"
    elif baseline["status"] == "mismatch":
        applicability = "evidence_matches_other_baseline"
    else:
        applicability = "baseline_unknown"
    report["applicability"] = {
        "status": applicability,
        "scope": "declared_evidence_only",
        "shared_check_eligible": baseline["status"] == "matched",
    }
    return report


def matches_shared_baseline(report, governance):
    """Local equality alone never authorizes a shared write or semantic review."""
    return bool(
        governance.get("source_context")
        and report.get("source_context") == governance["source_context"]
        and (report.get("baseline_check") or {}).get("status", "matched") == "matched"
    )


if __name__ == "__main__":
    import sys

    print(
        json.dumps(
            inspect_source(json.load(sys.stdin), sys.argv[1]), ensure_ascii=False
        )
    )
