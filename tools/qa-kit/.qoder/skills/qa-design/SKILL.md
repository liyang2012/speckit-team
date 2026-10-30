---
name: qa-design
description: 依据已确认的 spec、接口契约、qa/plan.md、qa/research.md 和 qa/data-model.md，增量设计测试用例 qa/test-cases.md：正文保持纯业务“前置条件—步骤—预期（必查断言）”，文末关联索引表统一映射需求/验收、批次/任务 Txxx、依赖 D-xx / 数据 S-xx 与执行/复核方式，并生成覆盖报告 qa/coverage.md。用于“测试设计”“生成用例”“测试点”“审查测试覆盖”；未确认场景保持草案，正式产物遵循现有阶段要求；人员 C1 不由 AI 代签。
---

# qa-design：测试用例设计

有源码、数据库和知识库只读能力时，按 [只读材料到场景与样本](../qa-spec-review/references/readonly-discovery.md) 直接复用 `qa/research.md`（`R-xx`）的调查事实与 `qa/data-model.md`（`S-xx`）的数据定义：以确认需求与知识库规则决定独立预期，以代码入口确定观察层与触发条件。动态查到的具体商品 ID、SQL 和代码行号留在 `qa/research.md`、`qa/data-model.md` 与 `qa/verification/preparation.md`，**用例正文只写干干净净的业务前置、操作步骤与必查断言**。

生成后在同轮按 [产物内容收敛](../qa-plan/references/output-review.md) 对照本次需求和实际改动，修正重复路径、无依据异常及含糊操作；只读 `review` 阶段仅报告问题。每条 Case 保留独立验证价值，不按研发任务逐条扩展，不因模板列出风险维度就全量铺开。

正式产出或试点量化按 [Codex 调用与执行证据](../qa-spec-review/references/run-evidence.md) 记录输入、技能版本及真实产物。

## 本次需求的业务验收范围

按 [产物内容收敛](../qa-plan/references/output-review.md) 选择有依据的场景，正文写清业务前置、操作和可观察预期；真实接口也可作为业务验证手段。研发内部自测的复用与缺口处理见 [研发证据复用](../qa-plan/references/cross-role-planning.md#研发自测证据如何复用)，不以缺少自测报告为由复制整套用例。

## speckit-team 接入

先读 [团队模式适配](../qa-plan/references/speckit-team.md)。统一输出至 `qa/test-cases.md` 与 `qa/coverage.md`（对已有 `qa/cases.md` 的历史需求保持只读兼容）。正式用例仍在现有入口所需确认及 `qa/plan.md`、`qa/data-model.md`、`qa/tasks.md` 到位后按设计任务生成；局部预期明确允许先整理草案，不表示团队阶段或 C1 已通过；变更后只重审受影响用例的预期和 C1，历史运行保留原基线。

## 读取

读取当前 feature 的 `spec.md`（FR/NFR/SC、验收场景、澄清）、接口契约、`qa/plan.md`（批次 `Bn`、门禁依赖 `D-xx`、风险与分工）、`qa/research.md`（代码与知识库依据 `R-xx`）、`qa/data-model.md`（测试数据定义 `S-xx`）、`qa/tasks.md`（任务 `Txxx`）及已有 `qa/test-cases.md`。业务预期取自已确认的 `spec.md` 与知识库规则，严禁将代码现状或被测返回当作正确预期。

- 已有前后端 `plan/tasks` 时，核对 [研发交付与验证对应关系](../qa-plan/references/cross-role-planning.md)，优先按跨端连接、共享消费者和未覆盖风险设计用例。
- 生成前按 [多维覆盖与角色分工](references/risk-coverage.md) 收敛验证责任和用例粒度：相同操作路径与预期结构的取值变体优先合并为一条参数化或代表样本场景；内部字符、算法、预算和受控故障矩阵留研发原层自测，不搬到页面全量重跑。
- 涉及历史规则、跨仓调用或数据衔接时，读 [材料、准备与证据衔接](../qa-plan/references/evidence-and-invalidation.md)、[代码依据到测试场景](../qa-spec-review/references/code-grounded-review.md) 与 [跨技能证据承接](../qa-spec-review/references/evidence-handoff.md)。
- 衔接执行配置或合成样本时，读 [执行适配](../qa-scenario-automation/references/automation-adapters.md)。接收新的准备/执行事实或范围调整时，按 [当前准备更新](../qa-plan/references/evidence-and-invalidation.md#继续已有需求时先更新当前准备) 判断：纯样本 ID 绑定变化留在 `qa/verification/preparation.md`，不改动用例文件（避免触发 `qa/test-cases.md` 内容哈希失效）。

设计就绪与执行就绪分别判断：业务规则和预期已确认即可设计相关用例；样本、登录态或页面未就绪时写清业务前置并关联准备任务，不能虚构具体按钮、ID 或可执行状态。按 [关键依赖最小调查](../qa-spec-review/references/readonly-discovery.md#先判断调查是否必要) 处理未知项，页面可用后补齐真实操作；缺预期的相关用例保持草案。

## 用例格式（纯业务正文 + 文末关联索引表）

先读 [易读用例与首次执行](references/readable-cases.md) 与 [层级、触发与执行范围](references/risk-coverage.md#层级触发与执行范围)，使用 `.specify/templates/qa-cases-template.md`。

1. **文件头公共信息**：记录基线版本、状态及 `- C1：待确认`（确认后为 `- C1：已确认（实际人员，YYYY-MM-DD）`）。
2. **每条用例正文只写三项**（禁止 HTML 折叠标签，禁止在正文中堆砌 `- 需求：`、`- 批次：` 或断言行内元数据标签）：
   ```text
   ## TC-001 [具体业务场景]
   - 前置条件：[需要什么业务状态/身份，已知独立正确结果是什么]
   - 步骤：
     1. [进入明确页面/Tab或调用接口]
     2. [输入什么、点击什么、等待什么结果]
   - 预期（必查断言）：
     - A1（步骤2）：[看到的具体文字、数值、状态或文件内容]
   ```
3. **文末唯一一张 `## 关联索引` 表**：
   - 列头固定为：`用例 | 需求/验收 | 批次/任务 | 依赖/数据 | 执行/复核`
   - 示例：`| TC-001 | FR-001；AC-001 | B1 / T002 | S-01 | 页面；AI |`
   - `依赖/数据` 列只填该用例专属的 `S-xx`（定义于 `qa/data-model.md`）及特殊 `D-xx`（定义于 `qa/plan.md`），不再每行重复刷全局门禁依赖；无依赖且无数据写 `无`。
   - 需人工复核时在 `执行/复核` 列写 `页面；人机；复核 A1`（人员体验写 `人工；人工；复核 A1`）。
   - 若有存量用例合并或退役，在索引表下方用一行文字注明退役编号去向，不另建映射 JSON 文件。
   - 该格式由 [scripts/case_format.py](scripts/case_format.py) 和团队 `qa_results.py` 直接解析，同时兼容旧版行内字段。

## 覆盖与自检

设计后运行覆盖脚本生成 `qa/coverage.md`（脚本自动读取 `spec.md`、`qa/plan.md`、`qa/data-model.md` 及 `qa/test-cases.md`）：

```bash
python3 <skills_dir>/qa-design/scripts/coverage.py specs/<feature> --cases-file qa/test-cases.md --output specs/<feature>/qa/coverage.md --check
```

- `--check` 返回 `0` 表示需求已有 Case 或已核对的研发证据承接，批次、`D-xx / S-xx` 引用无缺口且无未定义引用；返回 `1` 表示存在覆盖缺口；返回 `2` 表示格式或文件错误。
- 输出：新增/修改/退役的用例及依据、`qa/coverage.md`、待确认项、需补充到 `qa/plan.md` 或 `qa/data-model.md` 的依赖与数据。“C1”只记录真实人员确认，AI 不代签。

对已由研发原层充分验证的完整需求，在 Plan 的“研发验证复用”表登记范围、匹配版本、现有 handoff.json 与实际核对人。coverage 单列复用；部分覆盖/证据待提供继续保留缺口或必要 Case，不创建仅用于凑引用的占位用例。详见 Plan 模板；登记和哈希不替代真实证据审读。
