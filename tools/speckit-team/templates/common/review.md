# [需求名称] — [角色/团队]严格一致性评审

> 模板身份：speckit-team/common/review；模板版本：0.5.2。
> 本阶段只写入口 `output_paths` 指定的 review Markdown 与 JSON，入口校验后生成回执。

## 实际输入与检查

完整读取本轮上下文 `input_fingerprint` 绑定的来源及实际根/项目 AGENTS.md、Constitution。继承原生 analyze 的重复、歧义、欠定义、治理冲突、覆盖缺口和一致性检查；不能将角色任务源当作全需求唯一任务源，也不能仅引用旧评审代替当前输入检查。

严格角色 plan 已登记 `governance.json` 的实际仓库/模块；核对它与方案、任务目标一致。治理检查 evidence 必须覆盖本轮 inputs 内所有 governance.json，以及 workspace_inputs 的全部治理文件，不能仅引用 spec.md 代替项目规则检查。无仓库理由仍须判断是否适用，不能用空登记隐藏实际代码/测试目标。

依次检查上下文的全部 `required_checks`：需求覆盖、契约一致性、适用治理、任务及依赖、交付责任；研发角色增加提测映射。每项给出实际输入证据；未适用或失败须说明理由，未完成不得自报通过。按显式 development_roles，单端、双端均由各研发角色完成自己的当前评审；本角色通过后可推进本角色工作，不额外强制 team review。每个角色必须完整核对共享需求、契约、治理、清单、任务依赖、交付责任及提测映射，结合实际跨角色依赖和共享 FR/AC 核对接口、责任及覆盖，不能将这些检查留给另一次评审。兼容的按需 team review 核对适用研发角色的 plan/tasks、当前回执及跨角色覆盖，不构成默认前置。QA plan/tasks/review 可后补；未被依赖的 QA 材料缺失不构成研发评审阻塞，显式 QA 任务依赖仍须完整核验。QA 自身评审及后续执行门禁保留。

如果上下文含 `prior_team_review`，实际读取其中列出的既有 team attempt/result/Markdown/receipt 材料，按当前检查项和 findings 核对未解决问题；旧通过或中断记录不能代替当前确认，不能忽略 HIGH 或明确 blocking 的问题。通过本轮角色评审后由入口放行，不新增结果字段、必查项或团队通过回执。

`requirements_quality` 实际读取本轮指纹 checklists 列表的全部共享与角色清单，检查与角色范围相关的明确阻塞项及已记录的人工例外。未勾选不自动阻塞，已勾选不是实施完成证据；无有效例外的相关明确阻塞项须报告 failed/blocked。advisory、无关、已明确延后或有效例外按实际范围说明，不新增审批。evidence 覆盖本轮全部清单；没有清单时用真实需求/方案证据说明没有额外清单门禁，不编造通过或例外。

Markdown 写明运行标识、角色/范围、输入基线、逐项检查、需求到任务映射、问题位置/证据/等级/阻塞、结论与返回阶段。代码审查和自测只检查是否已在方案任务安排，不提前要求实施证据。

## review.json 协议

以下为字段说明，不能将占位值当作实际完成结果：

| 字段 | 要求 |
| --- | --- |
| `schema_version` | `"1.0"` |
| `role` / `run_id` | 本轮上下文原值 |
| `review_scope` | 角色评审为 `[当前角色]`；team 为本轮适用研发角色列表，使用上下文 review_scope 原值 |
| `input_fingerprint` | 完整复制本轮上下文 `input_fingerprint` 对象，不删改成员或摘要 |
| `completed` | 布尔值；所有检查完成才可为 `true` |
| `checks` | 对象，恰按上下文检查 ID 提供每一项 `{status, evidence, reason}` |
| `checks.<ID>.status` | `passed`、`failed` 或 `not_applicable` |
| `checks.<ID>.evidence` | 非空相对路径数组，只引用本轮输入指纹 inputs 内实际存在且非空的来源文件；工作区治理文件可用 `workspace:.specify/memory/constitution.md`，前提是本轮指纹包含该文件 |
| `checks.<ID>.reason` | 失败或不适用时为非空实际依据；通过时可为空 |
| `findings` | 问题对象数组，无问题才为空；每项有唯一 `id`、`severity`、布尔 `blocking`、非空 `summary`、非空 `evidence` 来源路径数组 |
| `findings[].severity` | `CRITICAL`、`HIGH`、`MEDIUM`、`LOW` |
| `conclusion` | `passed` 或 `blocked`；有任何 failed 检查或阻塞问题时填 `blocked` |

固定检查 ID：`requirements_coverage`、`contract_consistency`、`requirements_quality`、`governance`、`tasks_dependencies`、`delivery_responsibility`；研发角色再加 `handoff_mapping`。CRITICAL/HIGH 不论 `blocking` 自报值均阻塞；其他等级 `blocking=true` 同样阻塞。不能用 `not_applicable` 隐藏实际问题，不能编造文件、确认人或成功证据。

## 研发提测映射

仅 frontend/backend 的 JSON 增加以下三个字段；QA/team 不增加：

| 字段 | 要求 |
| --- | --- |
| `task_phases` | `{ "T001": "pre_handoff", ... }`，覆盖全部当前任务；值只允许 `pre_handoff/handoff/qa/report/release/future` |
| `delivery_scope` | `{ "FR-001": ["T001", ...], ... }`，本角色每个交付需求/验收条目映射实际前置任务 |
| `common_task_ids` | 适用于每次本角色提测的共同前置任务数组，如代码审查、自测 |

映射引用本角色实际唯一任务，负责人正确，依赖与完成条件明确；所有映射只引用 `pre_handoff`，且所有 `pre_handoff` 必须被某项 scope 或 common 覆盖。提测汇总、QA、报告、发布阶段任务不能纳入前置集合。范围外 future 可以保留未完成，不能将本次必需工作降为 future 绕过提测。研发角色评审检查映射是否匹配共享 FR/AC、角色责任及实际依赖；单端、双端均由本角色完成全部适用核对，涉及跨端依赖时读取实际依赖材料并检查覆盖。

明确任务依赖使用 `frontend:T001`、`backend:T001`、`qa:T001`，同角色也带前缀。入口检查引用存在、负责人唯一及有向无环，不因任务已完成而忽略循环；研发前置任务不得依赖研发角色的非前置阶段。研发角色被裁剪或 QA 不适用时不能引用该角色任务；QA 必需时，评审负责区分可提前进行的准备与提测后的执行，避免语义上的循环。

## 写入与放行

研发/QA 输出默认位于本角色 `verification/review.md`、`review.json`；team 默认位于共享 `verification/team-review.md`、`team-review.json`，实际始终以本轮 `output_paths` 为准。

不得写 `review-receipt.json`、`team-review-receipt.json`、`review-attempt.json`、`team-review-attempt.json`、基线或历史；不得修改评审输入。即使结论阻塞也保存两份报告，由入口返回非零并保护历史。入口检查本轮身份、结构、检查项、严重等级和输入未变后计算通过状态。

入口在本轮派发前记录评审 pending，结束后记录 passed/blocked。最新尝试未通过时不得复用上一轮通过回执；修正后重新 review。

首次输出路径若已有独立人工报告而没有有效入口归属记录，入口拒绝派发及覆盖。先保留原文、由操作者整理冲突，再重试；AI 不自行删除或改名人工内容。入口管理的失败尝试允许重新评审。
