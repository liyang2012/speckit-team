# [需求名称] — [frontend/backend]严格提测记录

> 模板身份：speckit-team/common/strict-handoff；模板版本：0.4.0。
> 严格模式使用协议 1.1；只汇总实际输入和证据，不部署、不执行测试。

## 固定输入协议 1.1

实际工作维护本角色 `verification/handoff.json`。handoff 阶段只读输入与证据，汇总本角色 `verification/handoff.md`；不能通过改输入或创建成功证据凑齐门禁。

| 字段 | 类型与要求 |
| --- | --- |
| `schema_version` / `role` | `"1.1"` / 当前 `frontend` 或 `backend` |
| `version` / `environment` | 实际版本/制品及测试环境，非空文本 |
| `deployed` | 布尔值；只有有实际部署证据才为 `true`；未部署保留有效自测结论但不能提测完成 |
| `scope` | 非空需求/验收条目字符串数组，必须存在于本角色已通过评审的 `delivery_scope` |
| `task_ids` | 非空、不重复的本角色任务编号数组，与本轮必需集合完全一致 |
| `self_test` | 对象，`unit_mock`、`interface_mock` 为 `passed/not_applicable`，非空 `evidence` 数组；不适用层须有 `reason` 与替代检查证据 |
| `code_review` | 对象，`status: "passed"`、`blocking_findings: 0`、非空 `evidence` 数组 |
| `deployment_evidence` | 非空部署证据引用数组 |
| `known_issues` / `not_verified` | 字符串数组，如实记录实际问题与未验证链路；确实无项才为空 |

本轮必需集合 = 所有 `scope` 对应任务的并集 + `common_task_ids`。入口从当前有效角色/团队评审计算，不由本轮输入自行缩减。集合内任务唯一、负责人正确、全部勾选完成且依赖有效；handoff 自身、QA、报告、发布、范围外 future 不纳入集合。实际映射或任务定义不合理时回 plan/tasks/review 处理，handoff 不修改它们。

前端 `unit_mock` 对应适用组件/交互隔离验证，`interface_mock` 对应模拟接口；后端对应仓库的单元 mock 与接口 mock。证据为共享需求目录内实际非空文件的相对路径或 HTTPS 记录引用；入口不联网证明远端内容或人的身份。

## 汇总内容

- 当前角色、实际责任人、提测批次与时间。
- 当前需求/接口确认及角色/团队评审基线；scope、必需任务与完成记录。
- 实际版本/制品、环境、部署状态、配置/依赖、服务或页面入口及证据。
- 单元/组件与接口 mock、代码审查的实际范围、结果、证据；无适用层的依据及替代检查。
- 已知问题、mock 未覆盖链路、QA 准入资料、实际接收情况、数据清理和已授权访问范围。
- 提测状态与逐项判断依据；缺少任一前置条件为阻塞或待部署，不填提测完成。

入口完成检查后保存回执和历史副本；AI 不写回执/历史。只勾选提测汇总任务不使有效提测失效；重新打开前置任务、变更任务定义/映射、版本/证据或适用性后需重新核对并生成当前记录。新版本 QA 使用新批次复测/回归；自测、提测、QA 结论、业务接受与发布分别判断。

不自动部署、执行 Git 写操作、派生 Agent 或扩大真实系统访问。实际接收、风险接受和发布由对应人员记录，AI 不代签。
