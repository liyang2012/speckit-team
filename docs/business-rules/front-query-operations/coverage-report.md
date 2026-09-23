# front-query-operations 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 17
- 规则数: 6
- 生命周期数: 2
- 验证案例数: 6

## 人工审校概况

- 已审校: 6
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 6
- 需要复核: 0

- COV-031A15522417 [open] [medium] open_item：Redis读取或ES请求异常没有本方法统一fallback/返回部分结果保证；只有DTO转换及最终Redis回写有局部catch。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-222C64E84D87 [open] [medium] open_item：聚合catch包装为ItemException；价格特定路径捕获后重抛，不会自动切B2B。黑名单外调没有此方法内的默认放行catch，Future等待没有本地超时保证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-4C963341DEA1 [open] [medium] open_item：活动入口和Facade捕获异常，返回可能已经部分修改的数据；空活动映射会使符合条件活动品售罄。通知发送吞错，不能承诺下次自动补偿。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-ACE2FA673C0A [open] [medium] open_item：检查异常返回null；解锁多步失败可能留下部分状态，不保证TTL自动恢复全部状态。验证码异常继续解锁属于已确认源码风险，本轮不改业务代码。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-B58DA5CF6E05 [open] [medium] open_item：聚合价格异常传播而非自动切下一级；V5正常底价匹配不是catch后的异常兜底，不能承诺任何价格故障都返回基础价。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-B8A305AACF70 [open] [medium] open_item：front ES查询捕获后重抛，CC ES7路径返回失败；ES失败不是店铺结果空，不会因此自动转DB。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
