"""Synthetic assertion-protocol double for offline team bridge tests only.

This is not the separately distributed QA Kit summarizer. It derives outcomes
from the supplied fictional cases so the real qa_results bridge can be tested
without installing project assets. Passing these tests does not establish QA
Kit compatibility, business correctness, evidence quality or reviewer identity.
"""


def require(condition, message):
    if not condition:
        raise ValueError("Synthetic summarizer fixture: " + message)


def strings(value, label, *, unique=False, nonempty_list=False):
    require(isinstance(value, list), label + " must be a list")
    require(all(isinstance(item, str) and item.strip() for item in value),
            label + " must contain nonempty strings")
    require(not nonempty_list or bool(value), label + " must not be empty")
    require(not unique or len(value) == len(set(value)), label + " contains duplicates")
    return value


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError("Synthetic summarizer fixture: non-finite JSON constant " + value)


def keyed_objects(value, label):
    require(isinstance(value, list), label + " must be a list")
    result = {}
    for item in value:
        require(isinstance(item, dict), label + " entries must be objects")
        identifier = item.get("id")
        require(isinstance(identifier, str) and bool(identifier.strip()), label + " requires id")
        require(identifier not in result, label + " contains duplicate id " + identifier)
        result[identifier] = item
    return result


def human_status(actual, expected):
    require(isinstance(expected, dict) and type(expected.get("required")) is bool,
            "manifest human_review requires a boolean required")
    required = strings(expected.get("required_assertions", []), "required_assertions", unique=True)
    if not expected["required"]:
        return None
    require(bool(required), "required human review needs assertion ids")
    if not isinstance(actual, dict) or actual.get("required") is not True:
        return "pending_human"
    if actual.get("status") == "failed":
        return "failed"
    checked = strings(actual.get("checked_assertions", []), "checked_assertions", unique=True)
    evidence = strings(actual.get("evidence", []), "human_review.evidence")
    metadata = (actual.get("reviewer"), actual.get("reviewed_at"))
    if (actual.get("status") != "passed" or not set(required) <= set(checked)
            or not evidence or not all(isinstance(item, str) and item.strip() for item in metadata)):
        return "pending_human"
    return None


def summarize(run, manifest):
    """Compute synthetic results from independent expectations and raw records."""
    require(isinstance(run, dict) and isinstance(manifest, dict), "run/manifest must be objects")
    require(run.get("schema_version") == manifest.get("schema_version") == "1.0",
            "unsupported schema_version")
    require(run.get("baseline") == manifest.get("baseline"), "run baseline does not match manifest")
    scope = strings(manifest.get("scope"), "manifest.scope", unique=True, nonempty_list=True)
    run_scope = strings(run.get("scope"), "run.scope", unique=True, nonempty_list=True)
    require(set(run_scope) == set(scope), "run scope does not match manifest")
    expected_cases = keyed_objects(manifest.get("cases"), "manifest.cases")
    actual_cases = keyed_objects(run.get("cases"), "run.cases")
    require(set(expected_cases) == set(scope), "manifest cases do not match scope")
    require(set(actual_cases) <= set(scope), "run contains unselected cases")
    priorities = ("failed", "blocked", "not_run", "inconclusive", "needs_review", "pending_human")
    allowed = {"passed", *priorities}
    results = []
    counts = {status: 0 for status in ("passed", *priorities)}
    for identifier in scope:
        expected = expected_cases[identifier]
        assertion_ids = strings(expected.get("expected_assertions"), "manifest.expected_assertions",
                                unique=True, nonempty_list=True)
        actual = actual_cases.get(identifier)
        reasons = []
        statuses = []
        if actual is None:
            statuses.append("not_run")
            reasons.append("Missing raw case: " + identifier)
        else:
            declared = strings(actual.get("expected_assertions"), "run.expected_assertions", unique=True)
            require(set(declared) == set(assertion_ids), "run expectations do not match manifest")
            assertions = keyed_objects(actual.get("assertions"), "run.assertions")
            require(set(assertions) <= set(assertion_ids), "run contains undeclared assertions")
            for assertion_id in assertion_ids:
                assertion = assertions.get(assertion_id)
                if assertion is None:
                    statuses.append("not_run")
                    reasons.append("Missing raw assertion: " + assertion_id)
                    continue
                status = assertion.get("status")
                require(status in allowed, "unknown assertion status")
                strings(assertion.get("evidence", []), "assertion.evidence")
                statuses.append(status)
                if status != "passed":
                    reasons.append(assertion_id + ": " + status)
            review_status = human_status(actual.get("human_review"), expected.get("human_review"))
            if review_status:
                statuses.append(review_status)
                reasons.append("Required human review: " + review_status)
        status = next((candidate for candidate in priorities if candidate in statuses), "passed")
        counts[status] += 1
        results.append({"id": identifier, "status": status, "reasons": reasons})
    return {"case_results": results, "counts": counts}
