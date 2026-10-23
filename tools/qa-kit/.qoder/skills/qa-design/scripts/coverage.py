#!/usr/bin/env python3
"""Generate requirement, batch, dependency and data coverage from qa/cases.md.

Reads only local files; it does not judge whether a case is correct or confirmed.
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from collections import defaultdict
from pathlib import Path

_fmt_spec = importlib.util.spec_from_file_location('qa_case_format', Path(__file__).with_name('case_format.py'))
_fmt = importlib.util.module_from_spec(_fmt_spec)
_fmt_spec.loader.exec_module(_fmt)
_reuse_spec = importlib.util.spec_from_file_location('qa_reuse_coverage', Path(__file__).with_name('reuse_coverage.py'))
_reuse = importlib.util.module_from_spec(_reuse_spec)
_reuse_spec.loader.exec_module(_reuse)

REQ_ID = re.compile(r"\b(?:FR|NFR|SC)-\d+\b")
REQ_DEF = re.compile(r"^[ \t]*(?:[-*][ \t]+|\d+\.[ \t]+)?(?:\*\*)?((?:FR|NFR|SC)-\d+)(?:\*\*)?[ \t]*[:：]", re.M)
CASE_HEAD = re.compile(r"^## (TC-\d+)[ \t]+(.+)$", re.M)
PLAN_ROW = re.compile(r"^\|\s*((?:D|S)-\d+)\s*\|", re.M)
PLAN_BATCH = re.compile(r"^(?:\|[ \t]*|#{2,6}[ \t]+)(B\d+)(?=[ \t|:：])", re.M)
FIELD = re.compile(r"^- (需求|批次|依赖|数据|C1)[:：]\s*(.*)$", re.M)
LIST_ID = {
    "批次": re.compile(r"\bB\d+\b"),
    "依赖": re.compile(r"\bD-\d+\b"),
    "数据": re.compile(r"\bS-\d+\b"),
}


def without_fences(text: str) -> str:
    """Examples in code fences are not requirement or case definitions."""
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
    if fence is not None:
        raise ValueError("未闭合的代码围栏；无法可靠识别正文")
    return "\n".join(lines)


def unique_ids(values: list[str], label: str) -> None:
    if len(values) != len(set(values)):
        raise ValueError(f"{label}编号重复")


def parse_cases(text: str) -> list[dict]:
    cases = []
    for case in _fmt.read_cases(text):
        fields = case['fields']
        cases.append({
            "id": case['id'],
            "title": case['title'],
            "reqs": REQ_ID.findall(fields.get("需求", "")),
            "batches": LIST_ID["批次"].findall(fields.get("批次", "")),
            "deps": LIST_ID["依赖"].findall(fields.get("依赖", "")),
            "data": LIST_ID["数据"].findall(fields.get("数据", "")),
            "c1": fields.get("C1", ""),
            "invalid_fields": [name for name, pattern in (("依赖", LIST_ID["依赖"]), ("数据", LIST_ID["数据"]))
                               if not fields.get(name) or (fields[name] != "无" and not pattern.search(fields[name]))],
        })
    unique_ids([case["id"] for case in cases], "用例")
    return cases


def build_report(feature: Path, cases_relative: str = "qa/cases.md") -> tuple[str, bool]:
    relative = Path(cases_relative)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("cases file must be relative to the feature directory")
    cases_file = feature / relative
    if not cases_file.resolve().is_relative_to(feature.resolve()):
        raise ValueError("cases file must stay inside the feature directory")
    if not cases_file.is_file() and cases_relative == "qa/cases.md":
        team_cases = feature / "qa" / "test-cases.md"
        if team_cases.is_file():
            cases_file = team_cases
    if not cases_file.is_file():
        raise FileNotFoundError(f"missing {cases_file}")
    cases = parse_cases(cases_file.read_text(encoding="utf-8"))
    if not cases:
        raise ValueError("未识别到正式用例：需要 ## TC-001 标题；旧格式应显式转换，不得按零缺口放行")

    spec_file = feature / "spec.md"
    if not spec_file.is_file():
        raise FileNotFoundError(f"missing {spec_file}")
    defined = REQ_DEF.findall(without_fences(spec_file.read_text(encoding="utf-8")))
    if not defined:
        raise ValueError("未识别到需求定义：需要 FR/NFR/SC-编号: 正文，不能按零缺口放行")
    unique_ids(defined, "需求定义")
    plan_file = feature / "qa" / "plan.md"
    if not plan_file.is_file():
        raise FileNotFoundError(f"missing {plan_file}")
    plan_text = without_fences(plan_file.read_text(encoding="utf-8"))
    data_model_file = feature / "qa" / "data-model.md"
    if data_model_file.is_file():
        plan_text += "\n" + without_fences(data_model_file.read_text(encoding="utf-8"))
    refs = PLAN_ROW.findall(plan_text)
    unique_ids(refs, "依赖/数据定义")
    plan_ids = set(refs)
    batch_ids = set(PLAN_BATCH.findall(plan_text))

    by_req, by_batch, by_ref = defaultdict(list), defaultdict(list), defaultdict(list)
    for case in cases:
        for req in case["reqs"]:
            by_req[req].append(case["id"])
        for batch in case["batches"] or ["（未分批）"]:
            by_batch[batch].append(case["id"])
        for ref in case["deps"] + case["data"]:
            by_ref[ref].append(case["id"])

    reused, reuse_errors = _reuse.read_reuse(feature, without_fences(plan_file.read_text(encoding="utf-8")), set(defined))
    uncovered = [req for req in defined if req not in by_req and req not in reused]
    unknown_reqs = sorted({req for req in by_req if defined and req not in defined})
    no_req = [case["id"] for case in cases if not case["reqs"]]
    undefined_refs = sorted(ref for ref in by_ref if ref not in plan_ids)
    undefined_batches = sorted(batch for batch in by_batch if batch not in batch_ids)
    invalid_fields = [f"{case['id']}:{name}" for case in cases for name in case["invalid_fields"]]
    repeated_refs = [case["id"] for case in cases if any(len(case[key]) != len(set(case[key])) for key in ("reqs", "batches", "deps", "data"))]
    unconfirmed = [case["id"] for case in cases if not case["c1"].startswith("已确认")]

    lines = [f"# 覆盖报告：{feature.name}", "", f"用例 {len(cases)} 条；spec 定义需求 {len(defined)} 条。", ""]
    lines += ["## 需求 → 用例", "", "| 需求 | 用例 |", "|---|---|"]
    for req in defined or sorted(by_req):
        label = ', '.join(by_req.get(req, []))
        if req in reused:
            label = (label + '；' if label else '') + '研发证据复用（不计入QA实测）'
        lines.append(f"| {req} | {label or '**未覆盖**'} |")
    if reused:
        lines += ["", "## 研发复用证据", "", "以下为已登记复用及本次读取指纹；不证明人员身份、证据内容真实性或QA环境实测通过。"]
        for req, row in reused.items():
            lines.append(f"- {req}：{row['scope']}；{row['role']} {row['version']}；{row['reviewer']}")
            for name, sha in row['inputs'].items():
                lines.append(f"  - {name}：sha256:{sha}")
    lines += ["", "## 批次 → 用例", "", "| 批次 | 用例 |", "|---|---|"]
    for batch in sorted(by_batch):
        lines.append(f"| {batch} | {', '.join(by_batch[batch])} |")
    lines += ["", "## 依赖 / 数据 → 用例", "", "| 编号 | 用例 | plan 中已定义 |", "|---|---|---|"]
    for ref in sorted(by_ref):
        lines.append(f"| {ref} | {', '.join(by_ref[ref])} | {'是' if ref in plan_ids else '**否**'} |")
    lines += ["", "## 问题", ""]
    problems = [
        ("未覆盖的需求", uncovered),
        ("研发复用未核实", reuse_errors),
        ("spec 中不存在的需求引用", unknown_reqs),
        ("没有需求引用的用例", no_req),
        ("plan 中未定义的依赖/数据", undefined_refs),
        ("plan 中未定义的批次（含未分批）", undefined_batches),
        ("依赖/数据字段缺失或未识别（无依赖请写无）", invalid_fields),
        ("用例字段中的重复编号引用", repeated_refs),
    ]
    for label, items in problems:
        lines.append(f"- {label}：{', '.join(items) if items else '无'}")
    lines.append(f"- 尚未 C1 确认的用例：{len(unconfirmed)} 条（仅提示，不算缺口）")
    has_gap = any(items for _, items in problems)
    return "\n".join(lines) + "\n", has_gap


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feature_dir", type=Path)
    parser.add_argument("--check", action="store_true", help="exit 1 when coverage gaps exist")
    parser.add_argument("--cases-file", default="qa/cases.md", help="feature-relative case file; team mode: qa/test-cases.md")
    parser.add_argument("--output", type=Path, help="write the report to this file")
    args = parser.parse_args(argv)
    try:
        report, has_gap = build_report(args.feature_dir, args.cases_file)
    except (FileNotFoundError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        sys.stdout.write(report)
    return 1 if args.check and has_gap else 0


if __name__ == "__main__":
    sys.exit(main())
