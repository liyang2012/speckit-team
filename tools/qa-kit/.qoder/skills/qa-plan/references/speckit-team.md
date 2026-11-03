# QA Kit 与团队入口

QA Kit 独立维护技能和模板，团队通过 `.specify/team-assets.json` 加载固定版本的项目副本。公共边界见 [公共规则](common-rules.md)；完整阶段表、任务单行格式与导出命令见 [团队阶段细则](team-stages.md)。

- **入口定位**：团队运行目录优先读取当前项目 `.specify/extensions/team/`，仅源码开发项目可回退 `tools/speckit-team/`；`qa_results.py` 与 `qa-results-protocol.md` 均从该真实目录读取。单独调用 QA 技能可完成评审、规划、用例与数据调查；正式团队 `manifest` 生成与结果投影依赖 team 适配器。
- **规范产物路径**：`qa/plan.md`、`qa/research.md`、`qa/data-model.md`、`qa/tasks.md`、`qa/test-cases.md`（历史 `qa/cases.md` 只读兼容）；动态样本与就绪写 `qa/verification/preparation.md`，运行写 `qa/verification/runs/<run-id>/`。
- **任务按需加载标记**：`qa/tasks.md` 单行使用 `类型=design/prepare/run/verify`（设计 / 准备含脚本建设 / 执行 / 汇总）决定注入上下文；混合任务加载并集，旧任务或未知类型加载完整上下文。
- **阶段写边界**：`implement` 按所选任务及实际入口允许范围写用例、覆盖、脚本（如 `qa/automation/`）与验证产物，不改已评审的 `plan / research / data-model / governance`；`review` 只写指定评审报告；`report` 只汇总固定输入。范围或规则改变才回到对应阶段。
- **确认与记录**：`C1`（用例预期）、`C2`（本批执行条件）、`C3`（结论与残余风险）只记真实人员决定；团队入口本身是唯一阶段记录，不再调用 `record_run.py` 生成第二份台账。
