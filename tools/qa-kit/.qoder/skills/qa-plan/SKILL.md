---
name: qa-plan
description: 综合已确认 spec、契约、知识库/源码调查及已有前后端 plan/tasks，创建或增量更新 qa/plan.md、qa/research.md、qa/data-model.md 和 qa/tasks.md：跨端风险、调查事实 R-xx、交付批次 Bn、门禁依赖 D-xx、数据配方 S-xx 及测试任务 Txxx。用于“测试计划”“QA plan/tasks”“结合研发方案规划测试”“依赖与数据梳理”；不替研发制定实现方案，不执行产品测试。
---

# QA 计划与任务

先读 [公共规则](references/common-rules.md) 与 [团队适配](references/speckit-team.md)，按当前阶段执行 `plan` 或 `tasks`；`review` 模式只报告不改输入。独立正式产出需留存回执时按 [技能证据](../qa-spec-review/references/run-evidence.md) 记录。

| 需要处理的场景 | 按需读取 |
|---|---|
| 对齐前后端交付、研发自测复用与主验证层分工 | [跨端衔接](references/cross-role-planning.md) |
| 数据来源或调用链未知，需做最小调查 | [只读调查](../qa-spec-review/references/readonly-discovery.md)、[代码核验](../qa-spec-review/references/code-grounded-review.md) |
| 继续已有需求、研发变更或确认失效范围判断 | [当前准备更新](references/evidence-and-invalidation.md#继续已有需求时先更新当前准备) |
| 异常层级取舍 / 选择测试工具与数据方法 | [风险与触发](../qa-design/references/risk-coverage.md#层级触发与执行范围)、[执行适配](../qa-scenario-automation/references/automation-adapters.md) |
| 团队完整阶段表、任务单行格式与导出命令 | [团队阶段细则](references/team-stages.md) |

## 输入与最小调查

读取已确认 `spec.md`、澄清、适用契约，以及本轮相关的研发 `plan/tasks` 和既有 QA 产物（如 [证据承接](../qa-spec-review/references/evidence-handoff.md)）。研发方案未生成不构成循环等待；纯前端需求不要求补后端材料。

先确定本次改变的业务结果、主验证路径和必要差异，再只补查会影响预期、数据获取或执行方式的未知项。预期明确但样本未就绪时，设计与准备并行推进。

## plan：统筹验证三件套

按项目 `qa-plan / qa-research / qa-data-model` 模板生成，删除填表说明与不适用空表；协议要求的文件保留，小需求简述依据，不造占位编号。严格模式维护 `qa/governance.json`。

| 产物 | 记录重点 |
|---|---|
| `qa/plan.md` | 一段话说明主路径与补验理由，按需展开差异风险与分工；按独立开测条件划分批次 `Bn`（同交付同依赖合批，不按 FR/故事拆批）；真实环境/权限/上游服务前置 `D-xx`（不含样本定义与 C1-C3）；执行安排与研发验证复用 |
| `qa/research.md` | 实际核实且影响本次测试的规则、真实页面/对象原词、代码路径与字段归属 `R-xx` |
| `qa/data-model.md` | 测试数据状态与获取配方 `S-xx`（优先业务状态与可用入口，确需查库/调用时补物理字段与 SQL；跨服务协作留本文件，不另建申请单），注明独立预期来源与恢复要求 |

## tasks：拆成可执行工作

按项目 `qa-tasks-template.md` 严格单行协议维护 `qa/tasks.md`：编号按最大已有 `Txxx` 递增，保留已完成项；每行一个 `负责人=qa`，角色任务依赖带前缀（`qa:Txxx`、`backend:Txxx`、`frontend:Txxx`），外部未编号事项写 `EXT:` 及提供方。

按产物、依赖或完成时点选择实际需要的类型（不每批机械复制四条，共享设计和准备只做一次）：
- `design`：设计用例并检查覆盖 → `qa/test-cases.md`、`qa/coverage.md`。
- `prepare`：筛选/构造样本、核对条件（确需时建适配器）→ `qa/verification/preparation.md`。
- `run`：生成独立 `manifest.json` 并执行所选批次 → `qa/verification/runs/<run-id>/`。
- `verify`：核对断言、证据与人工复核状态 → 固定结果供 `report` 汇总。

任务写具体动作、对象、产物和完成条件，测试步骤留 Case；稳定且有复跑价值的路径才安排脚本沉淀，出现缺陷后再追加复测。

## 增量与自检交付

动态样本 ID 与就绪状态只改 `preparation.md`；范围、批次、D/S 定义或任务改变才回本阶段更新。交付当轮按 [内容收敛](references/output-review.md) 修正越界、重复路径与空泛任务，简述本轮产物、可推进范围与具体缺口。
