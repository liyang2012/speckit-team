# 项目 QA 断言清单协议（适配器 1.1.0）

仅当 `.specify/team-assets.json` 配置 `qa_results.mode=assertion_manifest` 时强制启用。独立导出也要求此有效配置；缺失或无效时拒绝执行。文档布局可替换，机器协议仍需遵守。

## 执行前

1. `qa/test-cases.md` 使用自有正式模板（正文只写前置条件、步骤和 `A1/A2…` 必查断言，批次、需求引用、人工复核范围统一写在文末 `## 关联索引` 表，头部登记 `- C1：已确认（实际人员，YYYY-MM-DD）`；同时兼容历史行内字段格式）。占位姓名或无效日期不能通过生成检查；不能由结果反推预期或补签 C1。
2. 人员确认后，从用例正文生成独立清单。可以选一批或多批，必须包含所选批次全部用例；要做部分批次，先在计划/用例中明确新的独立批次并重新评审，不能在报告时删除失败项。
3. 在运行前保存清单；原始运行引用同一清单。复测用新目录，保留失败运行。输出文件已存在时生成器拒绝覆盖。

```bash
python3 -B .specify/extensions/team/qa_results.py specs/<实际需求> \
  --batch B1 --manifest-id <实际运行标识> \
  --output qa/verification/runs/<实际运行标识>/manifest.json
```

生成器只提取已登记的期望，不验证确认人身份，也不证明确认已实际发生。

## 原始运行与报告

`run.json` 沿用自有 `summarize_results.py` 协议。`baseline.spec/cases` 必须与清单一致，为当前文件内容的 `sha256:<64位摘要>`；`target` 额外携带与报告完全相同的 `versions` 和 `validation_layer`，`environment` 也相同。

```json
{
  "execution": {
    "run": "qa/verification/runs/<实际运行标识>/run.json",
    "manifest": "qa/verification/runs/<实际运行标识>/manifest.json",
    "batches": ["B1"]
  }
}
```

以上 `execution` 加到固定 `test-results.json` 顶层，其余固定字段保留。导出前，在需求目录内保存实际评估 JSON，例如 `qa/verification/assessment.json`，包含且仅包含 `defects`、`regression`、`conditions` 三个字段，类型与 [固定输入协议](templates/qa/report.md) 一致。

这三项必须显式提供：空缺陷列表表示已核对当前缺陷情况，回归不适用必须写明实际依据，有条件通过必须引用真实接受人和证据；未知情况不能用空列表或不适用代替。缺少评估文件、字段、有效状态或证据时拒绝导出。导出函数同样要求调用者提供三项事实，不自动补齐；用例通过不能覆盖未关闭阻塞缺陷、未通过回归或未经接受的风险。

通过 CLI 从原始运行、独立清单和实际评估投影导出：

```bash
python3 -B .specify/extensions/team/qa_results.py specs/<实际需求> \
  --run qa/verification/runs/<实际运行标识>/run.json \
  --manifest qa/verification/runs/<实际运行标识>/manifest.json \
  --assessment qa/verification/assessment.json \
  --export-team-results qa/verification/test-results.json
```

- 清单每条用例的 `requirements` 取自关联索引或历史正文的需求栏。逐项填写完整的 `BR`、`AC`、`FR`、`NFR`、`SC` 编号，保持已有后缀和大小写（如 `BR-001a`、`AC-002A`）。用户故事可沿用 `US1` 或 `US-1`。编号可以用中文标点或空格分隔。遇到未知前缀或 `BR-003/004` 等数字简写，生成器指出用例和原引用，须按规格核对。
- `test-results.json.cases` 按用例和需求分别投影。如同一用例引用 `BR-001` 和 `AC-001`，报告有 `TC-001:BR-001`、`TC-001:AC-001` 两行，共用原始执行证据。复核旧清单时，若原用例已写入此前漏记的编号，须以完整映射准备新的清单和批次，历史记录保留原样。
- 同一批次包含额外回归用例时，在评估文件的 `regression.scope` 列出这些需求。导出保留所有用例及断言结果，顶层 `scope` 只汇总本批交付需求。省略 `regression.scope` 时，全部用例按交付范围核对。每条投影须与独立汇总状态一致，`needs_review/pending_human` 投影为 `blocked`，缺少记录或断言投影为 `not_run`。
- 人工复核默认覆盖该用例全部必查断言。仅需一部分时，用例增加 `- 人工复核断言：A1, A2`，由确认人确定，不由运行结果缩减范围。
- 当前一次报告绑定一个 run（可覆盖多批）。分次运行各保留记录、分别报告；需要汇总时生成保留各实例和来源证据的完整运行，不得仅取最后一次通过覆盖历史失败。

## 入口校验与边界

report 入口实际调用配置的自有汇总工具，核对当前 spec/用例哈希、批次完整范围、需求映射、必查断言、人工复核范围、原始运行版本和报告状态；同时绑定原始输入及证据指纹。漏清单、漏断言、遗漏用例、待必要人工复核而报 passed 均拒绝。

失败、未运行和阻塞可以如实出报告。本批交付用例全部未执行时，导出 `conclusion=failed` 和 `test_finished=false`。有条件通过须有实际执行通过的交付用例，并记录实际风险接受人和证据。内容哈希不证明预期正确或执行真实；截图/日志内容、实际确认人和业务接受仍需核验，AI 不签 C1/C2/C3。

导出和报告入口均接受非空本地证据文件或合法 HTTPS 引用。HTTPS 仅作为引用记录，不下载、不核验远端内容；引用存在不代表执行事实已核验。
