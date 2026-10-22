#!/usr/bin/env python3
"""Validate and aggregate recorded assertions; does not verify evidence content."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys


ASSERTION_STATES = {"passed", "failed", "not_run", "blocked", "inconclusive"}
RESULT_STATES = ("passed", "failed", "not_run", "blocked", "needs_review", "pending_human")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def strings(value, label, *, unique=False, nonempty_list=False):
    require(isinstance(value, list), f"{label}: expected a list")
    require(all(nonempty(item) for item in value), f"{label}: expected nonempty strings")
    if unique:
        require(len(set(value)) == len(value), f"{label}: duplicate IDs")
    if nonempty_list:
        require(bool(value), f"{label}: cannot be empty")
    return value


def validate_case(case):
    require(isinstance(case, dict), "case: expected an object")
    cid = case.get("id")
    require(nonempty(cid) and re.fullmatch(r"TC-\d{3,}", cid), "case: invalid TC ID")
    require(nonempty(case.get("mode")) and case["mode"] in {"ai", "human_ai", "human"},
            f"{cid}: invalid mode")
    boundary = case.get("boundary")
    require(isinstance(boundary, dict), f"{cid}: missing real/mock boundary")
    for key in ("real", "mock"):
        strings(boundary.get(key), f"{cid}.boundary.{key}")
    strings(case.get("data_refs"), f"{cid}.data_refs")
    planned = strings(case.get("expected_assertions"), f"{cid}.expected_assertions",
                      unique=True, nonempty_list=True)
    pattern = re.escape(cid) + r"-A[1-9]\d*"
    require(all(re.fullmatch(pattern, aid) for aid in planned), f"{cid}: invalid assertion ID")
    assertions = case.get("assertions")
    require(isinstance(assertions, list), f"{cid}: assertions must be a list")
    seen = set()
    for assertion in assertions:
        require(isinstance(assertion, dict), f"{cid}: assertion must be an object")
        aid = assertion.get("id")
        require(nonempty(aid) and aid in planned, f"{cid}: unknown assertion ID")
        require(aid not in seen, f"{cid}: duplicate assertion {aid}")
        seen.add(aid)
        require(nonempty(assertion.get("status")) and assertion["status"] in ASSERTION_STATES,
                f"{aid}: invalid assertion status")
        require("expected" in assertion, f"{aid}: missing expected value/reference")
        strings(assertion.get("evidence"), f"{aid}.evidence")

    review = case.get("human_review")
    require(isinstance(review, dict), f"{cid}: missing human_review")
    require(type(review.get("required")) is bool, f"{cid}: review.required must be boolean")
    if review["required"]:
        required = strings(review.get("required_assertions"), f"{cid}.review.required_assertions",
                           unique=True, nonempty_list=True)
        require(set(required) <= set(planned), f"{cid}: review scope outside planned assertions")
        require(nonempty(review.get("status")) and review["status"] in {"pending", "passed", "failed"},
                f"{cid}: invalid review status")
        checked = strings(review.get("checked_assertions", []), f"{cid}.review.checked_assertions",
                          unique=True)
        require(set(checked) <= set(planned), f"{cid}: checked assertions outside planned scope")
        strings(review.get("evidence", []), f"{cid}.review.evidence")
        if review["status"] in {"passed", "failed"}:
            require(nonempty(review.get("reviewer")) and nonempty(review.get("reviewed_at")),
                    f"{cid}: completed review needs actual reviewer and time")
            require(bool(checked) and bool(review.get("evidence")),
                    f"{cid}: completed review needs checked assertions and evidence")
    else:
        require(review.get("status") == "not_required", f"{cid}: review must be not_required")
        require(nonempty(review.get("reason")), f"{cid}: review exemption needs risk rationale")


def case_result(case):
    cid = case["id"]
    recorded = {item["id"]: item for item in case["assertions"]}
    flags = set()
    reasons = []
    unfinished = []
    for aid in case["expected_assertions"]:
        item = recorded.get(aid)
        status = "not_run" if item is None else item["status"]
        if status != "passed":
            flags.add("needs_review" if status == "inconclusive" else status)
            reasons.append(f"{aid}: {'missing result' if item is None else status}")
            if status != "failed":
                unfinished.append(aid)
        elif "actual" not in item or not item["evidence"]:
            flags.add("needs_review")
            reasons.append(f"{aid}: passed without actual value or evidence reference")
            unfinished.append(aid)

    review = case["human_review"]
    if review["required"]:
        if review["status"] == "failed":
            flags.add("failed")
            reasons.append("human review: failed")
        elif review["status"] == "pending":
            flags.add("pending_human")
            reasons.append("human review: pending")
        elif not set(review["required_assertions"]) <= set(review["checked_assertions"]):
            flags.add("needs_review")
            reasons.append("human review: required assertions not fully checked")

    status = next((state for state in ("failed", "blocked", "not_run", "needs_review", "pending_human")
                   if state in flags), "passed")
    return {"id": cid, "status": status, "reasons": reasons,
            "unfinished_assertions": unfinished}


def validate_manifest(manifest, run):
    """Cross-check an independent scope/assertion/review baseline, not approval."""
    require(isinstance(manifest, dict), "manifest: expected an object")
    require(manifest.get("schema_version") == "1.0", "manifest: unsupported schema_version")
    require(nonempty(manifest.get("manifest_id")), "manifest: missing manifest_id")
    baseline = manifest.get("baseline")
    require(isinstance(baseline, dict), "manifest: missing baseline")
    for field in ("spec", "cases"):
        require(nonempty(baseline.get(field)), f"manifest: missing baseline.{field}")
        require(baseline[field] == run["baseline"][field], f"manifest: baseline.{field} mismatch")
    scope = strings(manifest.get("scope"), "manifest.scope", unique=True, nonempty_list=True)
    require(set(scope) == set(run["scope"]), "manifest: run scope mismatch")
    cases = manifest.get("cases")
    require(isinstance(cases, list), "manifest: cases must be a list")
    by_id = {}
    for case in cases:
        require(isinstance(case, dict), "manifest: case must be an object")
        cid = case.get("id")
        require(nonempty(cid) and cid in scope, "manifest: unknown case ID")
        require(cid not in by_id, f"manifest: duplicate case {cid}")
        planned = strings(case.get("expected_assertions"), f"manifest.{cid}.expected_assertions",
                          unique=True, nonempty_list=True)
        pattern = re.escape(cid) + r"-A[1-9]\d*"
        require(all(re.fullmatch(pattern, aid) for aid in planned), f"manifest.{cid}: invalid assertion ID")
        review = case.get("human_review")
        require(isinstance(review, dict) and type(review.get("required")) is bool,
                f"manifest.{cid}: missing boolean review requirement")
        if review["required"]:
            required = strings(review.get("required_assertions"), f"manifest.{cid}.review scope",
                               unique=True, nonempty_list=True)
            require(set(required) <= set(planned), f"manifest.{cid}: invalid review scope")
        by_id[cid] = case
    require(set(by_id) == set(scope), "manifest: missing case definitions")
    for case in run["cases"]:
        cid = case["id"]
        planned = by_id[cid]
        require(set(case["expected_assertions"]) == set(planned["expected_assertions"]),
                f"{cid}: mandatory assertions differ from manifest")
        review, planned_review = case["human_review"], planned["human_review"]
        require(review["required"] == planned_review["required"],
                f"{cid}: human review requirement differs from manifest")
        if planned_review["required"]:
            require(set(review["required_assertions"]) == set(planned_review["required_assertions"]),
                    f"{cid}: human review scope differs from manifest")


def summarize(run, manifest=None):
    require(isinstance(run, dict), "run: expected an object")
    require(run.get("schema_version") == "1.0", "unsupported schema_version")
    require(nonempty(run.get("run_id")), "missing run_id")
    for key, fields in (("target", ("build", "environment")), ("baseline", ("spec", "cases"))):
        require(isinstance(run.get(key), dict), f"missing {key}")
        for field in fields:
            require(nonempty(run[key].get(field)), f"missing {key}.{field}")
    scope = strings(run.get("scope"), "scope", unique=True, nonempty_list=True)
    require(all(re.fullmatch(r"TC-\d{3,}", cid) for cid in scope), "invalid TC ID in scope")
    cases = run.get("cases")
    require(isinstance(cases, list), "cases must be a list")
    by_id = {}
    for case in cases:
        validate_case(case)
        cid = case["id"]
        require(cid in scope, f"{cid}: result outside run scope")
        require(cid not in by_id, f"duplicate case {cid}")
        by_id[cid] = case
    if manifest is not None:
        validate_manifest(manifest, run)
    results = []
    for cid in scope:
        if cid in by_id:
            results.append(case_result(by_id[cid]))
        else:
            results.append({"id": cid, "status": "not_run", "reasons": ["missing case result"],
                            "unfinished_assertions": None})
    counts = Counter(item["status"] for item in results)
    return {"run_id": run["run_id"], "target": run["target"], "baseline": run["baseline"],
            "total": len(scope), "counts": {state: counts[state] for state in RESULT_STATES},
            "all_records_passed": counts["passed"] == len(scope), "case_results": results,
            "baseline_check": "matched_manifest" if manifest is not None else "not_checked",
            "manifest_id": manifest["manifest_id"] if manifest is not None else None,
            "warnings": [] if manifest is not None else [
                "No independent manifest: declared scope, assertions and review requirements are not cross-checked."],
            "limitations": "Recorded states/references only; expected values, evidence content, repeated/load samples, cleanup and C1/C2/C3 are not verified."}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_json", type=Path)
    parser.add_argument("--manifest", type=Path, help="Independent confirmed scope/assertion/review manifest")
    args = parser.parse_args()
    try:
        run = json.loads(args.run_json.read_text(encoding="utf-8"),
                         object_pairs_hook=unique_object, parse_constant=reject_constant)
        manifest = None
        if args.manifest is not None:
            manifest = json.loads(args.manifest.read_text(encoding="utf-8"),
                                  object_pairs_hook=unique_object, parse_constant=reject_constant)
        print(json.dumps(summarize(run, manifest), ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError) as error:
        print(f"Invalid execution record: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
