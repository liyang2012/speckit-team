# verify / report：核验已有结果

verify 是所选汇总任务；report 入口只读原始输入，不运行产品测试或修写结果。

- 读取本轮 `run.json`、独立 `manifest.json` 和证据；按实际团队目录的 `qa-results-protocol.md` 调用 `summarize_results.py --manifest`，核对基线、全部断言/实例、环境版本及必要人工复核。
- 在获准 verify 任务中使用实际 `qa_results.py --export-team-results` 投影到 `qa/verification/test-results.json`；由 team report 校验并生成 `test-report.md`。不临时手写另一套投影。
- 必需人工复核尚未完成保留 pending_human，团队记录映射 blocked。失败、缺失和未测不得变成 passed；C3 仅记录实际人员结论。
- `coverage.md` 中的研发证据复用属于覆盖安排，不转换成 QA TC、运行通过数或真实环境证据。报告单列复用范围、版本及来源，QA 运行结论仅针对清单所含场景；全需求交付还须核对复用证据是否仍适用。
- 核对结果、证据与缺陷状态一致；失败保留缺陷或其他原因分类，修复后的通过绑定真实复测版本，风险接受引用实际决定。脚本存在、任务勾选不代表用例通过，不能删减未测项使报告看似全部通过。
- 保留首次失败、复测和历史版本。指标区分计划 TC/实例/断言、实际已测、复用研发验证和未覆盖。效率只使用实际运行计时、工具调用及人工记录；不根据文件数推断提效。
