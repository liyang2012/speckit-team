"""Project-only bridge from independent case baselines to team report records.

Reuses the project's assertion summarizer. Checks recorded data and references,
not business correctness, evidence content or human reviewer identity.
"""

import hashlib
import argparse
import importlib.util
import json
from pathlib import Path
import re
from datetime import date
from urllib.parse import urlsplit


ASSETS_SPEC = importlib.util.spec_from_file_location(
    "speckit_team_qa_project_assets", Path(__file__).with_name("project_assets.py"))
project_assets = importlib.util.module_from_spec(ASSETS_SPEC)
ASSETS_SPEC.loader.exec_module(project_assets)


def require(condition, message):
    if not condition:
        raise ValueError("QA 独立清单校验：" + message)


def local(feature, relative):
    require(isinstance(relative, str) and bool(relative) and not Path(relative).is_absolute()
            and ".." not in Path(relative).parts, "结果引用必须为需求内相对路径")
    path = feature / relative
    require(path.resolve().is_relative_to(feature.resolve()), "引用超出需求范围")
    for part in (path, *path.parents):
        if part == feature.resolve():
            break
        require(not part.is_symlink(), "不接受符号链接")
    require(path.is_file() and bool(path.read_bytes().strip()), f"文件缺失或为空：{relative}")
    return path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def confirmation_record(value):
    match = re.fullmatch(r"已确认[（(]([^,，]+)[,，][ \t]*(\d{4}-\d{2}-\d{2})[)）]", value.strip())
    if match is None or match.group(1).strip() in ("确认人", "姓名", "实际人员") or any(c in match.group(1) for c in "[]<>"):
        return False
    try:
        date.fromisoformat(match.group(2))
    except ValueError:
        return False
    return True


INDEX_COLUMNS = ["用例", "需求/验收", "批次/任务", "依赖/数据", "执行/复核"]
REQUIREMENT_PREFIXES = {"BR", "AC", "FR", "NFR", "SC", "US"}


def requirement_ids(value, case_id):
    references = []
    # ASCII boundaries also delimit an identifier directly adjacent to Chinese prose.
    tokens = re.finditer(r"\b([A-Za-z]+)(?:(?:-[A-Za-z0-9]+)+|[0-9]+)(?:[/–—.][0-9]+[A-Za-z]*)*\b",
                         value, re.ASCII)
    for token in tokens:
        reference, prefix = token[0], token[1]
        if prefix.upper() not in REQUIREMENT_PREFIXES and not re.fullmatch(r"(?:[A-Z]+-)+[0-9]+[A-Za-z]?", reference):
            continue
        pattern = r"US-?[0-9]+" if prefix == "US" else r"[A-Z]+-[0-9]+[A-Za-z]?"
        require(prefix in REQUIREMENT_PREFIXES and re.fullmatch(pattern, reference),
                f"{case_id} 需求/验收编号无法识别：{reference}，请逐项填写规格中的完整编号")
        references.append(reference)
    return references


def index_metadata(text):
    rows, in_index, has_index = {}, False, False
    for line in text.splitlines():
        if not line.startswith("|"):
            in_index = False
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells == INDEX_COLUMNS:
            in_index = has_index = True
            continue
        if not in_index or all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue
        require(len(cells) == len(INDEX_COLUMNS) and bool(re.fullmatch(r"TC-\d{3,}", cells[0])), "关联索引行格式无效")
        require(cells[0] not in rows, f"关联索引编号重复：{cells[0]}")
        cid, req, work, _data, execution = cells
        layers = [x for x in ("接口", "页面", "文件", "人工") if x in execution.split("；")[0]]
        require(bool(layers), f"{cid} 关联索引缺少验证层级")
        mode = next((m for m in ("人机", "人工", "AI") if m in execution.split("；")[1:]), None)
        require(mode is not None, f"{cid} 关联索引缺少执行方式")
        review = re.search(r"复核[ \t]*(A[1-9]\d*(?:[、,， \t]+A[1-9]\d*)*)", execution)
        require("复核" not in execution or review is not None, f"{cid} 关联索引人工复核编号缺失")
        rows[cid] = {
            "需求": requirement_ids(req, cid),
            "批次": ", ".join(re.findall(r"\bB\d+\b", work)),
            "人工复核": f"需要：{review.group(0)}" if review else "不需要",
            "人工复核断言": review.group(1) if review else "",
        }
    return rows, has_index


def case_baseline(text):
    """Read the formal project case layout, excluding fenced examples."""
    lines, fence = [], None
    for line in text.splitlines():
        marker = re.match(r"^[ \t]*(`{3,}|~{3,})", line)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence) and not line[marker.end():].strip():
                fence = None
            lines.append("")
        else:
            lines.append(line if fence is None else "")
    require(fence is None, "用例文件存在未闭合代码围栏")
    text = "\n".join(lines)
    heads = list(re.finditer(r"^## (TC-\d{3,})[ \t]+(.+)$", text, re.M))
    require(bool(heads), "用例文件未识别到 ## TC-001 标题")
    common_c1 = re.search(r"^- C1[:：][ \t]*(.*)$", text[:heads[0].start()], re.M)
    default_c1 = common_c1.group(1).strip() if common_c1 else ""
    indexed, has_index = index_metadata(text)
    result = {}
    for match in re.finditer(r"^## (TC-\d{3,})[ \t]+([^\n]+)(?:\n|\Z)(.*?)(?=^## |\Z)", text, re.M | re.S):
        cid, _title, body = match.groups()
        require(cid not in result, "用例编号重复")
        pairs = re.findall(r"^- (需求|批次|C1|人工复核|人工复核断言)[:：][ \t]*(.*)$", body, re.M)
        require(len(pairs) == len({key for key, _ in pairs}), f"{cid} 字段重复")
        fields = {key: value.strip() for key, value in pairs}
        if "需求" in fields:
            fields["需求"] = requirement_ids(fields["需求"], cid)
        for key, value in indexed.get(cid, {}).items():
            if key in fields:
                require(fields[key] == value, f"{cid} 正文与关联索引冲突：{key}")
            else:
                fields[key] = value
        if "C1" not in fields and default_c1:
            fields["C1"] = default_c1
        requirements = fields.get("需求", [])
        batches = re.findall(r"\bB\d+\b", fields.get("批次", ""))
        require(bool(requirements) and len(requirements) == len(set(requirements)), f"{cid} 需求引用缺失或重复")
        require(len(batches) == 1, f"{cid} 必须属于一个批次")
        expected = re.search(r"^- 预期（必查断言）[:：][ \t]*\n((?:[ \t]+.*\n?)+)", body, re.M)
        aids = re.findall(r"^[ \t]+- (A[1-9]\d*)(?=[（(:： \t])", expected.group(1), re.M) if expected else []
        require(bool(aids) and len(aids) == len(set(aids)), f"{cid} 必查断言未识别或重复")
        human = fields.get("人工复核", "")
        require(human.startswith("需要") or human.startswith("不需要"), f"{cid} 未明确人工复核")
        required = human.startswith("需要")
        review_aids = re.findall(r"\bA[1-9]\d*\b", fields.get("人工复核断言", "")) if required else []
        if required and not fields.get("人工复核断言"):
            review_aids = aids
        require(not required or (review_aids and len(review_aids) == len(set(review_aids)) and set(review_aids) <= set(aids)),
                f"{cid} 人工复核断言无效")
        result[cid] = {"requirements": requirements, "batch": batches[0],
                       "expected_assertions": [f"{cid}-{aid}" for aid in aids],
                       "human_review": {"required": required, "required_assertions": [f"{cid}-{aid}" for aid in review_aids]},
                       "confirmed": confirmation_record(fields.get("C1", ""))}
    require(not has_index or set(result) == set(indexed), "关联索引用例有缺失或多余")
    return result


def build_manifest(feature, batches, identifier):
    """Materialize the already-reviewed expectations, never execution results."""
    require(bool(identifier.strip()), "manifest_id 不能为空")
    require(bool(batches) and len(batches) == len(set(batches)) and
            all(re.fullmatch(r"B\d+", b) for b in batches), "批次清单无效")
    feature = Path(feature).resolve()
    paths = {name: local(feature, path) for name, path in (("spec", "spec.md"), ("cases", "qa/test-cases.md"))}
    defined = case_baseline(paths["cases"].read_text(encoding="utf-8"))
    selected = {cid: item for cid, item in defined.items() if item["batch"] in batches}
    require({item["batch"] for item in selected.values()} == set(batches), "批次不存在或没有用例")
    require(all(item["confirmed"] for item in selected.values()), "所选批次还有未登记 C1 确认的用例")
    return {"schema_version": "1.0", "manifest_id": identifier,
            "baseline": {name: "sha256:" + digest(path) for name, path in paths.items()},
            "scope": list(selected), "cases": [
                {"id": cid, "requirements": item["requirements"],
                 "expected_assertions": item["expected_assertions"], "human_review": item["human_review"]}
                for cid, item in selected.items()]}


def delivery_requirements(cases, regression):
    """Keep separately identified regression cases out of batch delivery claims."""
    requirements = list(dict.fromkeys(case["requirement"] for case in cases))
    extra = regression.get("scope", [])
    if not isinstance(extra, list) or not all(isinstance(item, str) and item.strip() for item in extra):
        raise ValueError("regression.scope 必须是需求条目字符串数组")
    if not extra:
        return requirements
    extra = set(extra)
    if regression.get("status") == "not_applicable" or not extra.issubset(requirements):
        raise ValueError("regression.scope 必须关联本批额外回归用例并登记回归结果")
    if regression.get("status") == "passed" and any(
        case["status"] != "passed" for case in cases if case["requirement"] in extra
    ):
        raise ValueError("额外回归用例尚未全部通过，不能登记回归通过")
    return [requirement for requirement in requirements if requirement not in extra]


def validate(feature, record, loaded, evidence_fingerprint):
    """Return the validated raw-input fingerprint; None preserves upstream mode."""
    if loaded is None or not loaded[1].get("qa_results"):
        return None
    root, config = loaded
    feature = Path(feature).resolve()
    module_path = root / config["qa_results"]["summarizer"]
    module_spec = importlib.util.spec_from_file_location("project_qa_summarizer", module_path)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    execution = record.get("execution")
    require(isinstance(execution, dict) and set(execution) == {"run", "manifest", "batches"}, "execution 需要 run/manifest/batches")
    batches = module.strings(execution["batches"], "execution.batches", unique=True, nonempty_list=True)
    require(all(re.fullmatch(r"B\d+", b) for b in batches), "批次编号无效")
    paths = {"spec": local(feature, "spec.md"), "cases": local(feature, "qa/test-cases.md"),
             "run": local(feature, execution["run"]), "manifest": local(feature, execution["manifest"])}
    require(paths["run"] != paths["manifest"], "运行和独立清单必须为不同文件")
    def read(path):
        try:
            return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=module.unique_object,
                              parse_constant=module.reject_constant)
        except (ValueError, UnicodeError) as error:
            raise ValueError(f"QA 结果 JSON 无效：{path.name}：{error}") from error
    run, manifest = read(paths["run"]), read(paths["manifest"])
    require(isinstance(run, dict) and isinstance(manifest, dict), "run/manifest 必须为对象")
    baseline = {name: "sha256:" + digest(paths[name]) for name in ("spec", "cases")}
    require(manifest.get("baseline") == baseline, "清单与当前 spec/用例文件内容哈希不一致")
    defined = case_baseline(paths["cases"].read_text(encoding="utf-8"))
    selected = {cid: item for cid, item in defined.items() if item["batch"] in batches}
    require({item["batch"] for item in selected.values()} == set(batches), "批次不存在或没有用例")
    scope = module.strings(manifest.get("scope"), "manifest.scope", unique=True, nonempty_list=True)
    require(set(scope) == set(selected), "清单范围遗漏或增加了所选批次用例")
    # Structural checks and the actual status aggregation use the existing tool.
    summary = module.summarize(run, manifest)
    for item in manifest["cases"]:
        expected = selected[item["id"]]
        require(expected["confirmed"], f"{item['id']} 未登记 C1 用例确认")
        require(set(item["expected_assertions"]) == set(expected["expected_assertions"]), f"{item['id']} 清单与用例必查断言不一致")
        reqs = module.strings(item.get("requirements"), "manifest.requirements", unique=True, nonempty_list=True)
        require(set(reqs) == set(expected["requirements"]), f"{item['id']} 清单需求映射不一致")
        review = item["human_review"]
        require(review["required"] == expected["human_review"]["required"] and
                set(review.get("required_assertions", [])) == set(expected["human_review"]["required_assertions"]),
                f"{item['id']} 人工复核范围与用例不一致")
    target = run["target"]
    require(target["environment"] == record["environment"] and target.get("versions") == record["versions"]
            and target.get("validation_layer") == record["validation_layer"], "原始运行与报告版本/环境/验证层级不一致")
    projected = {}
    for item in summary["case_results"]:
        status = item["status"]
        status = "blocked" if status in ("needs_review", "pending_human", "inconclusive") else status
        for req in selected[item["id"]]["requirements"]:
            projected[f"{item['id']}:{req}"] = (req, status)
    actual = {item["id"]: (item["requirement"], item["status"]) for item in record["cases"]}
    require(actual == projected, "报告用例/状态与独立断言汇总不一致（不得遗漏或假报通过）")
    expected_scope = delivery_requirements(record["cases"], record["regression"])
    require(bool(expected_scope) and set(record["scope"]) == set(expected_scope), "报告交付范围与所选批次不一致")
    references = []
    for case in run["cases"]:
        for assertion in case["assertions"]:
            references.extend(assertion.get("evidence", []))
        references.extend(case["human_review"].get("evidence", []))
    evidence = evidence_fingerprint(feature, references) if references else {}
    return {"inputs": {str(p.relative_to(feature)): digest(p) for p in paths.values()},
            "evidence": evidence, "summarizer": digest(module_path), "summary": summary}


def _load_summarizer(feature):
    loaded = project_assets.load(feature)
    require(loaded is not None and bool(loaded[1].get("qa_results")),
            "导出需要 team-assets.json 显式配置 qa_results")
    root, config = loaded
    module_path = project_assets.local_file(root, config["qa_results"]["summarizer"])
    spec = importlib.util.spec_from_file_location("project_qa_summarizer", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return root, config, module


def _evidence_fingerprint(feature, references):
    """Use the report entry's local-file / HTTPS-reference policy; never fetch URLs."""
    require(isinstance(references, list) and bool(references), "必须提供实际证据引用")
    result = {}
    for reference in references:
        require(isinstance(reference, str) and bool(reference.strip()), "证据引用必须为非空文本")
        url = urlsplit(reference)
        if url.scheme == "https" and url.netloc and not url.username and not url.password:
            result[reference] = "remote-reference-only"
        else:
            require(not url.scheme and not Path(reference).is_absolute(),
                    "证据须使用需求目录内相对路径或 HTTPS 制品链接")
            result[reference] = digest(local(feature, reference))
    return result


def _assessment(feature, defects, regression, conditions):
    """Validate explicitly supplied report facts before calculating a conclusion."""
    require(isinstance(defects, list) and isinstance(regression, dict) and isinstance(conditions, list),
            "必须显式提供 defects 数组、regression 对象和 conditions 数组")

    def text(record, key):
        require(isinstance(record.get(key), str) and bool(record[key].strip()),
                f"评估记录缺少非空文本：{key}")

    ids = set()
    for defect in defects:
        require(isinstance(defect, dict), "缺陷必须为对象")
        text(defect, "id")
        text(defect, "owner")
        require(defect["id"] not in ids, "缺陷编号重复")
        ids.add(defect["id"])
        require(defect.get("status") in ("open", "fixed", "closed")
                and type(defect.get("blocking")) is bool, "缺陷状态/阻塞标记无效")
        require(defect.get("retest") in ("passed", "failed", "not_run", "not_applicable"), "缺陷复测状态无效")
        _evidence_fingerprint(feature, defect.get("evidence"))
    require(regression.get("status") in ("passed", "failed", "not_run", "not_applicable"), "回归状态无效")
    if regression["status"] in ("passed", "failed"):
        _evidence_fingerprint(feature, regression.get("evidence"))
    else:
        text(regression, "reason")
    for condition in conditions:
        require(isinstance(condition, dict), "风险接受条件必须为对象")
        text(condition, "description")
        text(condition, "accepted_by")
        _evidence_fingerprint(feature, condition.get("evidence"))


def export_team_results(feature, run_rel, manifest_rel, batches=None, *, batch_id=None,
                        regression=None, defects=None, conditions=None):
    """Project validated raw run.json + manifest.json into team test-results.json."""
    feature = Path(feature).resolve()
    _assessment(feature, defects, regression, conditions)
    root, cfg, module = _load_summarizer(feature)
    run_path, manifest_path = local(feature, run_rel), local(feature, manifest_rel)
    run = json.loads(run_path.read_text(encoding="utf-8"), object_pairs_hook=module.unique_object,
                     parse_constant=module.reject_constant)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"), object_pairs_hook=module.unique_object,
                          parse_constant=module.reject_constant)
    defined = case_baseline(local(feature, "qa/test-cases.md").read_text(encoding="utf-8"))
    if not batches:
        batches = sorted({defined[cid]["batch"] for cid in manifest.get("scope", []) if cid in defined})
    selected = {cid: item for cid, item in defined.items() if item["batch"] in batches}
    summary = module.summarize(run, manifest)
    run_cases = {c["id"]: c for c in run.get("cases", [])}
    cases = []
    for item in summary["case_results"]:
        cid = item["id"]
        raw_status = item["status"]
        status = "blocked" if raw_status in ("needs_review", "pending_human", "inconclusive") else raw_status
        rc = run_cases.get(cid, {})
        ev = []
        for a in rc.get("assertions", []):
            for ref in a.get("evidence", []):
                if ref not in ev:
                    ev.append(ref)
        for ref in rc.get("human_review", {}).get("evidence", []):
            if ref not in ev:
                ev.append(ref)
        reason = "；".join(item.get("reasons", [])) or f"原始状态：{raw_status}"
        for req in selected[cid]["requirements"]:
            entry = {"id": f"{cid}:{req}", "requirement": req, "status": status}
            if status in ("passed", "failed"):
                entry["evidence"] = ev or [Path(run_rel).as_posix()]
            else:
                entry["reason"] = reason
            cases.append(entry)
    scope = delivery_requirements(cases, regression)
    require(bool(scope), "报告须包含本批交付用例，额外回归不能代替交付测试")
    target = run.get("target", {})
    statuses = [c["status"] for c in cases]
    has_open_blocking = any(d.get("blocking") and d.get("status") != "closed" for d in defects)
    has_unretested = any(d.get("status") in ("fixed", "closed") and d.get("retest") != "passed" for d in defects)
    reg_ok = regression.get("status") in ("passed", "not_applicable")
    if (statuses and all(s == "passed" for s in statuses)
            and not any(d.get("status") == "open" for d in defects)
            and not has_open_blocking and not has_unretested and reg_ok):
        test_finished, conclusion = True, "passed"
    elif (any(case["status"] == "passed" and case["requirement"] in scope for case in cases)
          and "failed" not in statuses and not has_open_blocking and not has_unretested and reg_ok and conditions):
        test_finished, conclusion = True, "conditional"
    else:
        test_finished = bool(statuses) and all(s in ("passed", "failed") for s in statuses)
        conclusion = "failed"
    record = {
        "schema_version": "1.0",
        "batch_id": batch_id or str(run.get("run_id") or manifest.get("manifest_id") or "-".join(batches)),
        "environment": target.get("environment", ""),
        "validation_layer": target.get("validation_layer", ""),
        "versions": target.get("versions", {}),
        "execution": {"run": Path(run_rel).as_posix(), "manifest": Path(manifest_rel).as_posix(), "batches": list(batches)},
        "scope": scope,
        "cases": cases,
        "defects": defects,
        "regression": regression,
        "conclusion": conclusion,
        "test_finished": test_finished,
        "conditions": conditions,
    }
    validate(feature, record, (root, cfg), _evidence_fingerprint)
    return record


def _safe_output(feature, output_arg):
    relative = Path(output_arg)
    require(not relative.is_absolute() and ".." not in relative.parts, "输出必须为需求内相对路径")
    output = feature / relative
    require(output.resolve().is_relative_to(feature), "输出超出需求范围")
    for part in (output, *output.parents):
        if part == feature:
            break
        require(not part.is_symlink(), "输出不接受符号链接")
    output.parent.mkdir(parents=True, exist_ok=True)
    return output


def main():
    parser = argparse.ArgumentParser(description="从已确认用例生成执行前独立清单，或将原始运行投影为团队 test-results.json")
    parser.add_argument("feature_dir", type=Path)
    parser.add_argument("--batch", action="append", default=[])
    parser.add_argument("--manifest-id", default="")
    parser.add_argument("--output", default="", help="需求内相对路径；已有文件拒绝覆盖")
    parser.add_argument("--run", default="", help="导出团队结果时指定的需求内 run.json 相对路径")
    parser.add_argument("--manifest", default="", help="导出团队结果时指定的需求内 manifest.json 相对路径")
    parser.add_argument("--assessment", default="", help="需求内 JSON，显式提供 defects、regression、conditions")
    parser.add_argument("--export-team-results", default="", help="导出 qa/verification/test-results.json 的需求内相对路径")
    parser.add_argument("--batch-id", default="", help="可选批次标识，默认取 run_id 或 manifest_id")
    args = parser.parse_args()
    try:
        feature = args.feature_dir.resolve()
        if args.export_team_results:
            require(bool(args.run and args.manifest and args.assessment),
                    "--export-team-results 需要同时提供 --run、--manifest 和 --assessment")
            _, _, module = _load_summarizer(feature)
            assessment = json.loads(local(feature, args.assessment).read_text(encoding="utf-8"),
                                    object_pairs_hook=module.unique_object, parse_constant=module.reject_constant)
            require(isinstance(assessment, dict) and set(assessment) == {"defects", "regression", "conditions"},
                    "assessment 必须且只能包含 defects、regression、conditions")
            payload = export_team_results(feature, args.run, args.manifest, args.batch or None,
                                          batch_id=args.batch_id or None, **assessment)
            output = _safe_output(feature, args.export_team_results)
        else:
            require(bool(args.batch and args.manifest_id and args.output), "生成清单需要 --batch、--manifest-id 和 --output")
            payload = build_manifest(feature, args.batch, args.manifest_id)
            output = _safe_output(feature, args.output)
        with output.open("x", encoding="utf-8") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        print(output)
    except (ValueError, OSError) as error:
        parser.exit(2, str(error) + "\n")


if __name__ == "__main__":
    main()
