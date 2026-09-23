# risk-control 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 16
- 规则数: 6
- 生命周期数: 3
- 验证案例数: 32

## 人工审校概况

- 已审校: 6
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 6
- 需要复核: 0

- COV-259764218AB6 [open] [medium] open_item：空event/itemStoreId检查构造成功响应却未return，后续仍可能解引用；删旧后插入或发消息失败可留下不一致。责任待确认；复核条件为具体event、两级关系、DB自动来源记录及Redis投影。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-6A5615F6956C [open] [medium] open_item：控销导入deleteItemIdList分支加入了itemStoreId而非itemId，且分批lambda转换使用外层sellPushVos，可能重复处理整批；未修业务代码。初始化游标SQL没有ORDER BY，不能保证全量覆盖。责任待确认，需专用数据和运行证据复核。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-7DD5ECCD0F9A [open] [medium] open_item：并发检查与写入之间有竞争窗口；状态可能先于异步结果更新，重试可能重复执行部分副作用。责任待确认；复核需指定策略ID、消息及不可上架原因/商品状态证据。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-8F5A5E3CA615 [open] [medium] open_item：V2/V3门禁差异和动态策略/硬编码展示差异保留，不伪造统一规则。责任待确认；复核需明确HTTP/Dubbo入口、渠道、商品、缓存/ES版本与异步消息结果。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-A6A61647D7B8 [open] [medium] open_item：混合1+2时聚合不可见但活动限销分支仍添加，必须按各投影观察；三源部分执行、重复消息及终止重试需要运行核验。责任待确认。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-AFD6866F8828 [open] [medium] open_item：提交后故障、无门店过滤的查询和异常入参需专项验证；登记风险，不修改生产代码。责任待确认。医保广播及价格黑名单运行行为由对应能力单列验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
