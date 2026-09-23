# qualification-compliance 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 15
- 规则数: 6
- 生命周期数: 3
- 验证案例数: 44

## 人工审校概况

- 已审校: 6
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 3
- 需要复核: 0

- COV-0E33DB797A72 [open] [medium] open_item：覆盖导入先删后插且没有整体事务，异常被捕获后返回失败；Redis锁异常默认放行。存在部分完成和并发放行边界，实际受影响数据未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-0F8D9CE5EF89 [open] [medium] open_item：电子首营包装器把非200响应转换为false，调用方按缺证处理；外部失败与真实缺证未在该返回合同中区分。实际误禁售是否发生未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-416BFA2A3806 [open] [medium] open_item：takeDownItems 捕获异常且不检查 updateShelfStatus 的业务返回，后续通知可继续；未有运行证据时不能把调用或日志认作已下架。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
