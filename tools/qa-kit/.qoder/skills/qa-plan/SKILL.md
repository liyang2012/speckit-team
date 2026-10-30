---
name: qa-plan
description: 综合已确认spec、契约、知识库/源码调查及已有前后端plan/tasks，创建或增量更新 qa/plan.md、qa/research.md、qa/data-model.md 和 qa/tasks.md：跨端风险、调查事实 R-xx、交付批次 Bn、门禁依赖 D-xx、数据模型与筛数/造数配方 S-xx 及团队测试任务 Txxx。用于“测试计划”“QA plan/tasks”“结合研发方案规划测试”“依赖与数据梳理”；不替研发制定实现方案，不执行产品测试。
---

# qa-plan：测试计划、调查沉淀、数据模型与测试任务

需要调查业务规则、数据来源或执行入口时，按 [只读调查承接](../qa-spec-review/references/readonly-discovery.md) 将代码入口、表字段归属与知识库字典规则固化到 `qa/research.md`（`R-xx`），并在 `qa/data-model.md`（`S-xx`）中形成存量筛选 SQL 模板、业务造数步骤、跨服务《上游数据准备请求单》或合成数据配方。只把当前必要调查和准备拆成具体工作，不因能读更多材料就扩展验收范围。

两种模式：
- **plan**：维护三件套——`qa/plan.md`（范围、风险、批次 `Bn`、门禁前置 `D-xx`、准入退出）、`qa/research.md`（代码/知识库/表字段调查事实 `R-xx`）、`qa/data-model.md`（测试数据定义与筛数/造数配方 `S-xx`）；严格模式同步维护 `qa/governance.json`。
- **tasks**：维护 `qa/tasks.md`（团队严格单行格式 `T001 [B1] 负责人=qa`）。`tasks` 依赖 `plan` 与 `data-model` 的批次、依赖和数据定义；缺失时先做 `plan`。

按 [关键依赖最小调查](../qa-spec-review/references/readonly-discovery.md#先判断调查是否必要) 先判断样本获取路径与关键入口是否有依据，再收敛计划；没有实际样本时明确准备工作，允许设计与准备并行。只把改变范围或预期的未知项返回澄清，不要求全量数据就绪后才生成计划。

小范围需求默认精简 Plan，只展开本次适用风险、交付和准备条件；Task 写具体动作、对象、产物与完成条件，不把研发任务逐条翻译成测试任务。生成后在同轮按 [产物内容收敛](references/output-review.md) 审读并修正重复、空泛任务、无依据异常和不明确的执行入口；review 模式只报告，不改输入。

正式产出或试点量化按 [Codex 调用与执行证据](../qa-spec-review/references/run-evidence.md) 记录输入、技能版本及产物。

## Plan / Task / Case 的评审重点

按 [产物内容收敛](references/output-review.md) 检查范围、可操作性和完成条件；按 [研发证据复用](references/cross-role-planning.md#研发自测证据如何复用) 决定 QA 补验范围。仅修正本轮获准修改的产物；只读 review 记录问题和返回阶段。

## 前置顺序与增量规则

首次需求由 `qa-spec-review` / `speckit-clarify` 按影响范围澄清。已确认场景可继续规划草案和独立准备，未决场景保留待确认；正式 `plan / research / data-model` 与 `tasks` 仍按现有团队入口的确认及阶段条件生成，不据局部确认绕过整体验证要求。研发 `plan/tasks` 和测试用例仅在已存在时读取，缺少这些文件不构成循环等待。

继续已有需求先按 [当前准备更新](references/evidence-and-invalidation.md#继续已有需求时先更新当前准备) 对齐现有用例、`qa/verification/preparation.md`、相关运行及用户决定。动态样本绑定和就绪状态更新写 `qa/verification/preparation.md`，不因填运行日志而改动已评审的 `plan / research / data-model` 基线；实际改变范围、批次、数据模型或工作时才回到 `plan / tasks` 并重新 `review`。

## speckit-team 接入

先读 [团队模式适配](references/speckit-team.md)，统一采用团队规范路径与 `T001` 任务编号；对历史需求的 `qa/cases.md` 和 `QAT` 编号保持只读兼容。

## 读取

读取当前 feature 的 `spec.md`、澄清、接口契约、`qa-spec-review` 记录的代码/知识库调查依据；研发 `plan/tasks`、已有 `qa/plan.md`、`qa/research.md`、`qa/data-model.md`、`qa/tasks.md`、`qa/test-cases.md` 只读取已存在文件。

- 按 [前后端方案与测试规划衔接](references/cross-role-planning.md) 读取已有的前后端 `plan/tasks`，将交付点、跨端连接、失败降级与已规划自测落实到 QA 风险、验证层级、批次、`D-xx / S-xx` 及任务依赖。
- 按 [跨技能证据承接](../qa-spec-review/references/evidence-handoff.md) 和 [结合代码的核验与承接](../qa-spec-review/references/code-grounded-review.md) 承接代码入口、未直接修改的共用方法/导出模板/消费者及知识库规则。
- 多仓版本、历史规则或数据准备方式不明确时，读 [材料、准备与证据衔接](references/evidence-and-invalidation.md)。
- 按项目配置的 `.specify/templates/qa-plan-template.md`、`qa-research-template.md`、`qa-data-model-template.md`、`qa-tasks-template.md` 结构填写，删除填表说明和不适用空表。

## plan：三件套各自回答的问题

异常先按 [层级与触发判断](../qa-design/references/risk-coverage.md#层级触发与执行范围) 核对业务依据、发生层、触发入口和主责。数据获取与适配方式按 [数据与执行适配](../qa-scenario-automation/references/automation-adapters.md) 设计：

1. **`qa/research.md`（调查事实 `R-xx`）**：
   - 记录知识库（WeKnora）、业务源码与只读数据库的连接状态、版本依据和未读边界；
   - 建立 `R-xx` 表：将业务场景映射到代码路径（Controller→Service→Mapper）、数据库表/字段归属与过滤条件（区分本库 vs 首营等跨服务持有）、知识库规则/字典版本及间接影响面；
   - 预留可回写知识库的表字段映射与常用筛数 SQL 沉淀区。
2. **`qa/data-model.md`（测试数据定义 `S-xx`）**：
   - 将测试数据从 `plan.md` 剥离，集中定义每项 `S-xx` 的业务场景、获取方式（**存量筛选 / 业务造数 / 上游申请 / 合成Mock**）、关联的 `R-xx` 与具体筛选 SQL 模板或业务造数步骤、独立预期来源（严禁从被测返回反推）、所属批次及隔离恢复方式；
   - 仅在需要他方协作时，在本文件说明目标业务状态、已知关联标识、目标环境和生效信号，不另建请求单文件。物理字段/枚举码仅在接口调用或查库确需且已核实时补充；未知部分交提供方补足，不为填写字段追查全部仓库。
3. **`qa/plan.md`（范围、批次 `Bn` 与门禁前置 `D-xx`）**：
   - **范围与风险**：测什么、不测什么、主验证层、研发自测复用与 QA 补验理由；
   - **交付批次（`B1, B2…`）**：按可独立开测和反馈的业务结果合批，不按每个故事或风险维度拆批；
   - **前置依赖（`D-xx`）**：**只列环境部署版本、账号权限、上游服务/配置就绪等真正门禁**，写明提供方、影响批次和可检查的就绪信号；测试数据归 `S-xx`，`C1/C2/C3` 确认作为流程节点，均不再塞入 `D-xx`；
   - **执行安排与准入退出**：列验证范围、工具/入口、执行方式（AI / 人机 / 人工）及开测（C2）、结束、缺陷回路。

## tasks：拆测试工作（`qa/tasks.md`）

1. **格式（团队严格单行协议）**：
   ```text
   - [ ] T001 [B1] 负责人=qa 类型=[design/prepare/run/verify] 目标=[具体动作与对象]；文件=[实际产物路径]；依赖=[无 或 qa:Txxx/backend:Txxx/frontend:Txxx/D-xx/S-xx/EXT:说明]；验证=[具体核验方式]；证据=[qa/verification/实际位置]；完成条件=[可核验结果]
   ```
   - 新增按最大编号递增，每行恰好一个 `负责人=qa`，同角色或跨角色任务依赖均带角色前缀；删除每条任务下重复的通用套话。
2. **四类标准任务收敛**（不按每条用例拆任务，不每批固定复制 4 项模板任务）：
   - **共享设计任务**：基于 `spec.md`、`qa/plan.md`、`qa/research.md`、`qa/data-model.md` 设计 `qa/test-cases.md` 并运行 `coverage.py` 生成 `qa/coverage.md`；
   - **共享/批次数据准备任务**：按 `qa/data-model.md` 的 `S-xx` 筛选存量或执行造数，核对当前部署版本，将真实样本 ID、源值快照和就绪状态写入 `qa/verification/preparation.md`；
   - **批次验证任务 `[Bn]`**：生成批次独立清单 `manifest.json`，通过 CLI/API 或 IDE 浏览器执行验证，原始结果与证据统一写入 `qa/verification/runs/<run-id>/`（不再导出多版外部 `dist/` 离线工单包）；
   - **按需脚本沉淀与结果汇总任务**：对稳定且需复跑的路径沉淀自动化脚本；核对必查断言与人工复核，投影生成 `qa/verification/test-results.json` 供 `report` 阶段校验。
3. **依赖与勾选纪律**：准备类任务可早于研发完成；执行类任务依赖对应研发交付与本批 `C2`。任务打勾只代表工作和证据完成，不代表用例全部通过或允许发布。

## 增量更新与交付前复核

- 前后端 `plan/tasks` 到达或变更时增量对齐受影响的批次、依赖、数据模型和任务。
- 交付前按 [规模收敛规则](../qa-design/references/risk-coverage.md#生成前收敛与用例粒度) 与 [产物内容收敛](references/output-review.md) 复核：是否重复承担研发内部自测、是否把 `C1/S-xx` 混入 `D-xx`、是否残留空泛套话任务。

新增 QA 任务明确 `类型=design`（用例设计）、`类型=prepare`（样本/条件/适配器准备）、`类型=run`（正式执行）或 `类型=verify`（结果汇总）。标记用于按需加载，不改变完成条件和已有门禁；旧任务兼容。小需求的 research/data-model 可用简短依据或无新增说明，已有事实未变化时不重复调查。
