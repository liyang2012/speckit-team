# category-brand-tag 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 13
- 规则数: 6
- 生命周期数: 3
- 验证案例数: 24

## 人工审校概况

- 已审校: 6
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 6
- 需要复核: 0

- COV-7E3A4D68AE64 [open] [medium] open_item：校验只填DTO，不是上架或下单事务。桥接删后插无整体事务；异常重消费恰为3时只记录，其他抛异常。两端差异、空数据早返回旧关系残留需业务意图和运行样本复核。 责任待确认；需要指定输入与对应状态/消息证据复核，不计作已解决。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-CE2AC996CBC3 [open] [medium] open_item：物理删除后简码关系残留、保存多步部分完成、并发检查与写入竞态、Redis失败及事件发送失败需验证；不宣称自动恢复或跨系统原子性。 责任待确认；需要指定输入与对应状态/消息证据复核，不计作已解决。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-ED09AE54B0BE [open] [medium] open_item：父记录缺失仍启用、编码循环无硬上限、查询查重的并发窗口均保留为代码风险；不修改业务实现。 责任待确认；需要指定输入与对应状态/消息证据复核，不计作已解决。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-F0D593FC95BD [open] [medium] open_item：handle异常先写ERROR/failReason再重新抛出，外层除重消费恰为16仅日志外会重试；旧文“SQL失败不自动重试”错误。关系事务与状态/投影不是一体；时间窗口延迟、HashSet无稳定顺序及交集错误需专项验证。 责任待确认；需要指定输入与对应状态/消息证据复核，不计作已解决。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-F367F3559214 [open] [medium] open_item：Redis失败无自动DB兜底；初始化false分支与未生效的排序wrapper需要专项复核。内存跨实例刷新时效和Redis有效值均未验证。 责任待确认；需要指定输入与对应状态/消息证据复核，不计作已解决。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-F99EB3C7236F [open] [medium] open_item：归档每批异常捕获后继续推进游标，可能部分完成；expriedDeleteAllPage SQL未使用pageSize LIMIT。延期/回收/关系同步也非跨DB-MQ事务；jobSyncPostpon捕获异常仅记录，不能保证下次必补齐。 责任待确认；需要指定输入与对应状态/消息证据复核，不计作已解决。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
