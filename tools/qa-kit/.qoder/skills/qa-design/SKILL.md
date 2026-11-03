---
name: qa-design
description: 依据已确认 spec、契约与 qa/plan.md、qa/research.md、qa/data-model.md，增量设计 qa/test-cases.md（纯业务“前置条件—步骤—必查断言”正文 + 文末关联索引表）并生成 qa/coverage.md。用于“测试设计”“生成用例”“测试点”“审查测试覆盖”；未确认场景保持草案，AI 不代签 C1。
---

# QA 用例设计

先读 [公共规则](../qa-plan/references/common-rules.md)、[团队适配](../qa-plan/references/speckit-team.md) 和 [易读用例](references/readable-cases.md)。正式输出 `qa/test-cases.md` 与 `qa/coverage.md`（历史 `qa/cases.md` 只读兼容）；独立正式产出需留存回执时按 [技能证据](../qa-spec-review/references/run-evidence.md) 记录。

按需再读：复杂跨端或异常层级取舍读 [风险覆盖](references/risk-coverage.md)；核对研发自测分工读 [跨端衔接](../qa-plan/references/cross-role-planning.md)；涉及历史规则、代码边界或确认失效时读 [证据与失效范围](../qa-plan/references/evidence-and-invalidation.md)、[代码核验](../qa-spec-review/references/code-grounded-review.md)。

## 输入与设计顺序

读取已确认 `spec.md`/澄清、适用契约、`qa/plan.md`、`qa/research.md`、`qa/data-model.md`、`qa/tasks.md` 及已有用例。样本或新页面未就绪时写清业务前置并关联准备任务，不虚构 ID 或控件；仅样本绑定变化改 `preparation.md`，操作或预期变化才改用例并重核相应 C1。

1. **先写主流程**：围绕本次改变的业务结果写自然操作路径，同次可观察的字段、文案和状态合并为相关断言（`A1, A2…`）。
2. **再补独立差异**：补充独立触发、不同前置或不同业务结果的路径；同一路径的输入变体放入 `S-xx` 参数化，不把多个独立准备/恢复塞进一条巨型长 Case。
3. **过滤冗余与越界**：每条新增 Case 须能回答“去掉会漏掉什么业务结果”；不按 FR 或研发任务逐条翻译，内部算法/字符/Mock 故障矩阵留研发原层验证。
4. **对齐真实原词**：对照截图、可访问页面或 `qa/research.md` 使用真实页面、Tab、对象和按钮名称，区分现状与需求目标；技术字段和动态 ID 留在 R/S 与 preparation。
5. **反查行为覆盖**：对照确认规则及已有研发方案中的业务可见状态变化，检查现有 Case 是否具备触发前置、操作和对应预期。遗漏优先补入原场景；合并时不删必要触发或结果，只给独立业务路径另立 Case。编号引用齐全不能代替行为覆盖；真实验收缺口保留，不造占位用例或靠删难测范围压条数。

## 格式与覆盖检查

严格按 `qa-cases-template.md` 编写：公共入口与 `C1` 状态写一次；每例仅含标题、前置条件、步骤、预期（必查断言 `A1…`），不用 HTML 折叠标签；需求/验收、批次/任务 `Txxx`、依赖 `D-xx` / 数据 `S-xx`、执行/复核统一放文末 `## 关联索引` 表，合并或退役编号在表后一行注明去向。

生成后运行（由 [case_format.py](scripts/case_format.py) 与团队 `qa_results.py` 共用解析规则）：

```bash
python3 <skills_dir>/qa-design/scripts/coverage.py specs/<feature> --cases-file qa/test-cases.md --output specs/<feature>/qa/coverage.md --check
```

退出码：`0` 引用/格式及明示覆盖通过，`1` 存在覆盖缺口，`2` 格式或文件错误。完整需求的研发验证复用按 `qa/plan.md` 登记版本、原始证据与核对人（单列统计，不计入 QA 实测）。交付当轮按 [内容收敛](../qa-plan/references/output-review.md) 自检修正（`review` 模式只报告问题与返回阶段），简要说明新增/修改/退役用例、覆盖结果和未决项。
