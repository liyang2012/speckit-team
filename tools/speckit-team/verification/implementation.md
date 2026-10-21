# speckit-team 0.3.0 实施说明

日期：2026-10-10。范围：`tools/speckit-team` 的配置、模板、入口、文档和隔离检查。

## 实际方案

本机 Spec Kit CLI 为 1.1.2。已读取当前原生 `common.sh` 的 `resolve_template/resolve_template_content` 与 `setup-plan.sh/setup-tasks.sh`：模板来源按工作区 overrides/presets/extensions/core 解析，没有本地角色选择入口；setup-plan 的已有 plan 不会被模板拷贝覆盖，setup-tasks 则继续返回公共开发任务模板。

因此采用计划允许的团队专用生成步骤：

- `plan/tasks` 使用 Workflow prompt；入口从 `templates/common/<stage>.md` 与 `templates/<role>/<stage>.md` 读取完整正文，实际组合后通过参数传入 Workflow。
- 模板身份记录工具版本、源文件相对路径与 SHA256、组合正文 SHA256，并写入角色方案/任务基线。
- 原生 `review`（analyze）、`implement`、`converge` 继续复用；角色目录的 spec 引用和环境变量保持原有协议。
- 普通 Spec Kit 的公共模板、生成 Skill、活动 feature 指针、Constitution、extension/workflow registry 不需要修改；原有无模板身份的 0.2.0 基线可以继续使用，不批量迁移。

使用已安装 Spec Kit 的真实 CLI 输入解析、类型处理和表达式插值，在临时上下文核对 frontend/backend/qa 的 plan/tasks 共六种组合，完整模板正文和 JSON 身份均进入最终 prompt。未启动 AI。此结果支持实际输入绑定，不等于 AI 生成内容质量验收。

## 交接与报告

- `handoff --role frontend/backend`：核验已有 `verification/handoff.json`、实际版本、自测/审查/部署证据；阶段仅汇总 `handoff.md`，成功后由入口写 `handoff-receipt.json`。
- `report --role qa`：核验已有 `verification/test-results.json`，环境层结果要求版本/环境与当前有效提测一致；阶段仅汇总 `test-report.md`，成功后由入口写 `test-report.json`。
- 报告交付、测试结束、质量结论与业务接受分别记录。失败报告可以交付；隔离层结论不会自动转换成真实环境通过。条件接受是实际人员声明及证据引用，不是身份认证。
- `current_handoff/current_report` 可在复用结果前重验版本、输入、证据、摘要和模板身份；报告摘要状态还与来源 JSON 逐项比对。
- 交接和报告在 `verification/history/<stage>/<指纹>/` 保存输入、摘要和回执副本；相同归档已有不同内容时拒绝覆盖。新版本不能因旧 Markdown 尚存在而登记完成。

结构与本地文件检查不能证明文件内容语义、实际部署、远程系统状态或人员身份。HTTPS 证据仅作为引用，不在汇总阶段联网读取。

## 范围保护与兼容

阶段前后比较受保护文件指纹。接口阶段只允许协作 plan 和非确认记录的共享 contracts；角色 plan 允许适用设计文件；tasks/converge 只允许任务变更；review 全程只读；handoff/report 只允许对应摘要输出。发现越界改动时拒绝登记成功，并提示审阅实际已写内容，不声称已回滚，也不是权限沙箱。

任务生成保留旧 ID 与已完成行；converge 保留原全文并只追加。实施的明确跨角色任务引用检查对端基线、唯一编号、负责人和完成标记；实际业务前置及证据语义继续由实施者核验。

保留本机锁、默认预览无写入、指定角色/任务范围和 `SPECIFY_FEATURE_NO_PERSIST=1`。未增加自动多 Agent 调度、跨机器并发、部署、发布、真实系统访问或 Git 写操作。

## 产物与验证

新增 14 个模板，更新四个角色及公共约定、入口、Workflow、README/TUTORIAL；补充 70 项隔离回归和虚构需求演练。

- [代码审查](code-review.md)
- [自测结果](self-test-results.md)
- [离线演练摘要](rehearsal-results.json)
- [执行教程](../TUTORIAL.md)

配置改造对应计划 T001—T012 完成。T013 真实业务试点尚未选择或执行；真实 AI 生成质量、应用代码 mock 自测、实际环境测试、部署及业务验收未验证。
