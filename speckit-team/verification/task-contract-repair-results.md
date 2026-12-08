# 任务解析与嵌套契约引用修复、验证记录

日期：2026-10-10。修复整体检查确认的两项 P2。工具保持 speckit-team 0.4.0；模板、角色说明、Workflow 和依赖版本均未改动，不批量迁移实际需求。

## 修复结果

| 问题 | 最终行为 |
|---|---|
| 评审、实施和完成历史的任务解析不一致 | 严格实施直接采用 gates.parse_tasks；旧模式仅检查所选任务及明确依赖，不新增全局严格门禁。两模式历史保护采用同一 TASK_LINE 全文匹配，覆盖多空格、Tab 及解析器已经接受的折行任务；保留内部原文，排除正则吞入的任务前空白行。已完成任务重置、删除、正文或格式改写时拒绝登记新基线；初次生成、修复未完成任务和增量协调仍可执行 |
| 上传头与 contentSchema 的引用未校验 | 补齐 MediaType.encoding → Encoding.headers → Header/Schema，以及 3.1 Schema.contentSchema 上下文。扫描、原始结构检查、引用目标、展开和默认值子 Schema 检查共享上下文规则；坏引用不能登记或复用确认，合法本地引用纳入契约指纹。保留业务同名字段与 example/default/value 字面数据，保留 3.0/3.1 既有引用语义 |

实现：[run.py](../run.py)、[contracts.py](../contracts.py)。新增任务专项：[test_task_parsing.py](../test_task_parsing.py)；扩展契约模块及真实入口回归：[test_contracts.py](../test_contracts.py)、[test_openapi_workflow.py](../test_openapi_workflow.py)。

contentSchema 是 JSON Schema 注解：只验证其子 Schema、引用和子 Schema 自己声明的 default，不自动解析父字符串或据此断言应用数据已执行验证。依据：[OpenAPI Encoding Object](https://spec.openapis.org/oas/v3.1.2.html#encoding-object)、[JSON Schema contentSchema](https://json-schema.org/draft/2020-12/json-schema-validation#section-8.5)。

## 修复前实际复现

- 新任务回归先在原实现运行，19 个方法中有 12 个失败、4 个错误，4.025 秒。合法空白任务被误拦，完成状态重置、删除及改写被误放行；随后还补齐同一语法已接受的折行边界。
- 新增的 Encoding Header 与 contentSchema 缺失引用回归先在原实现运行，2 项均失败，0.212 秒。前一轮审查也实际执行 accept-contracts，确认悬空引用会写入 accepted 回执。

## 最终验证

所有程序与测试文件稳定后执行统一回归，335/335 通过，147.045 秒，无跳过。专项和独立复核结果如下，专项数量包含在统一回归中，不重复累加：

| 检查 | 实际结果 |
|---|---|
| 原有基础回归 | 70/70，3.873 秒；最终 run.py 上执行 |
| 任务解析与完成历史专项 | 27/27，6.375 秒 |
| 契约模块专项 | 98/98，1.418 秒 |
| OpenAPI 真实入口专项 | 22/22，1.879 秒 |
| 独立复核 | 30/30；38 次真实 main 调用，其中任务 28 次（含 8 次预览）、契约 10 次；两类网络哨兵均零调用 |
| 旧模式完整离线演练 | 16 个成功步骤、12 个预期拒绝、50 个产物 |
| 严格模式完整离线演练 | 31 个成功步骤、26 个预期拒绝、191 个产物 |
| 演练清理和指针保护 | 两模式活动 feature 指针均保留，临时 feature 均移除 |
| Python 语法和最终组合 | 11 个 Python 文件语法通过；最终全量回归前后的源码指纹一致 |
| OpenAPI 模板与 Workflow | 模板通过当前校验器；原生 Workflow 读取成功，版本 0.4.0 |
| 原生集成状态 | ok；22 个托管文件，missing / modified / invalid / unchecked 均为 0 |
| 实际需求及托管配置保护 | 快照覆盖 1006 个文件，最终检查均未改变 |
| 更新文档链接 | 4 份文档中的 56 个本地链接均有效 |

独立复核确认预览无写入、坏契约确认无写入、合法确认只写 approval、完成历史拒绝不登记新基线。完整演练通过最终程序入口执行；中间组合的回归结果不作为最终组合证据。

## 兼容及验证边界

旧模式纯 Markdown 契约、QA 适用性和固定兼容清单保持原行为；选择 OpenAPI 后，两种模式都检查新增引用位置。合法且未修改的旧契约无需因本次工具修复批量重新生成。实际有坏引用时，先协调正确契约，再由实际前后端重新确认并协调受影响方案、任务和评审。

任务生成失败不登记成功或新基线，入口仍采用既有“检测后报告、不自动回滚”的边界；操作者需审阅实际输出。不会自动改写实际 tasks、补造完成事实或改动历史报告。

验证使用隔离临时需求和 SIMULATION ONLY 证据，实际运行程序入口、解析、指纹、回执与保护逻辑，只替换 AI 派发。没有 Git、部署、真实 AI、真实中间件或业务接口执行。Java 单元 mock / 接口 mock 不适用于本次 Python 工具修复，替代检查为隔离回归及完整离线演练。格式与指纹校验仍不能证明业务语义、实际测试或产品验收。

本轮独立审查见 [复核记录](task-contract-repair-code-review.md)，完整流程见 [离线演练摘要](task-contract-repair-rehearsal-results.json)。之前的 [OpenAPI 改造记录](openapi-results.md) 和其他验证记录保留为各自范围的历史证据。
