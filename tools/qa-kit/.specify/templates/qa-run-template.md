# 运行记录：[run-id]

自动化或交互运行均保留脚本/配置版本、独立预期数据及参数清单的内容哈希、实际对象与数据来源、逐实例结果和工具观察。合成/Mock 层次与真实环境分别记录；环境异常、清理未完成、结果未知及人员复验不能由脚本运行结束推定通过。

位置：`qa/verification/runs/<run-id>/run.md`，同目录放 `run.json`（逐断言结果）、`manifest.json`（本次必查断言清单）、`evidence/`。每次执行、重试、复测都新建目录，不覆盖旧运行。`qa/verification/test-report.md` 只汇总引用各次运行，不另写一份结果。

- 批次 / 任务：[Bn；Txxx]
- 范围：[本次选定的 TC；C2 为 partial 时写明只测了哪些]
- 目标版本：[前后端构建或服务版本、环境、访问地址]
- 调查与数据绑定依据：[引用 `qa/research.md`（R-xx）、`qa/data-model.md`（S-xx）及 `qa/verification/preparation.md` 中本轮绑定的真实样本与源值快照]
- 前次运行：[复测时填前次 run-id 和缺陷 ID；首次写“无”]
- 执行人与时间：[AI 工具/人员；开始～结束]

## 结果

遵守 `<team-runtime>/qa-results-protocol.md`（优先 `.specify/extensions/team/qa-results-protocol.md`）：执行前从已确认的 `qa/test-cases.md` 生成独立批次清单 `manifest.json`，`run.json.baseline` 引用相同内容哈希，`target` 携带实际 `versions`、`environment`、`validation_layer`。汇总任务将结果投影为 `qa/verification/test-results.json`（含 `execution.run/manifest/batches`），由 `report` 阶段强制调用 `summarize_results.py run.json --manifest manifest.json` 重新核算，不能手改状态或缩减清单。

| TC | 结果 | 失败或未完成的断言 | 证据 |
|---|---|---|---|

## 失败与分类

| 断言 | 首次结果 | 分类（产品 / 脚本 / 环境数据 / 待核实） | 缺陷或处理 | 后续运行 |
|---|---|---|---|---|

## 有副作用的操作

[造数、提交、创建任务、触发上游等操作：执行前写对象、身份、恢复方式；结果不确定时先只读核对，不重复提交。没有则写“无”。]

## 人工复核

[复核人、时间、范围、证据与差异；未完成写“待复核”]

## 清理

[恢复动作、残留对象、核验证据、责任人]
