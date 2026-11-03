# verify / report：核验已有结果

`verify` 负责所选汇总任务；团队 `report` 入口只读固定输入，不运行测试或改写原始结果。公共边界见 [公共规则](../../qa-plan/references/common-rules.md)。

- 读取本轮 `run.json`、独立 `manifest.json` 与证据，按 `<team-runtime>/qa-results-protocol.md` 运行 `summarize_results.py --manifest` 核对基线哈希、全部必查断言/参数实例、环境版本与人工复核状态。
- 获准 `verify` 任务调用 `<team-runtime>/qa_results.py --export-team-results` 投影生成 `qa/verification/test-results.json`（不手写转换脚本），供 `team report` 强校验并输出 `qa/verification/test-report.md`。
- 未完成人工复核保留 `pending_human`（团队投影为 `blocked`）；`C3` 与风险接受只记录真实人员结论。
- `coverage.md` 登记的研发证据复用单列说明版本与来源（全需求交付前复核是否仍适用），不计入 QA 运行通过数。
- 核对结果、证据与缺陷状态一致（修复通过须绑定真实复测版本与新 `run-id`）；统计区分计划 `TC`/实例/断言、实际已测、研发复用与未覆盖，效率只引用真实运行计时与人工记录。
