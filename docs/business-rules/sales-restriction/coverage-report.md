# sales-restriction 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 13
- 规则数: 6
- 生命周期数: 2
- 验证案例数: 22

## 人工审校概况

- 已审校: 6
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 4
- 需要复核: 0

- COV-0CA6B6C526CE [open] [medium] open_item：**P2** ItemRestrictApiImpl.findStepInfoV3 存在两份代码（jzt-item-cc 2100 行 / jzt-item-consumer 480 行），步长逻辑重复且可能有差异。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-0CCADA158512 [open] [medium] open_item：**P2** ItemBackLimitApiImpl 仅在 jzt-item-consumer 实现，无 Dubbo 服务注册，仅被内部调用。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-1248722AF2E6 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:限销与销售控制 / 限销规则；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-216B437B7930 [open] [medium] open_item：智药通固定0-与B2B不同；陈旧投影及未标准化渠道字符串可能影响命中。当前无运行验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-299BBF5FD8B5 [open] [medium] open_item：投影消息 | 价格展示和联系人按各自聚合规则生成；ES落点、页面展示未验证 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-31664DC432D6 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:限销与销售控制；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-3703B1A9D62B [open] [medium] open_item：投影消息 | 以LS002/LS003分组构造reject_bloc/only_bloc；ES应用未验证 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-3754BA57AF73 [open] [medium] open_item：配置/消息/ES的实际状态未验证；达到代码重试边界后无本地补偿实现。责任待指定，复核需目标商品、ERP限销记录、消息与ES字段。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-5754D6BF7B07 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:限销与销售控制；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-7D4B8A7A9ED8 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:限销与销售控制 / 禁销、回限与出库限制；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-8280DE5A73BC [open] [medium] open_item：客户匹配资料为空时存在跳过普通限销的分支；格式错误的字段可能在 `trimStr` / 匹配中抛错。数据装配和外部投影状态未验证，不能保证实时门禁。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-8EB114B44E90 [open] [medium] open_item：**P1** ItemOutBoundLimitApiImpl.batchSave 手动事务管理（非注解）与 MQ 发送不一致：@Transactional 被注释，手动 commit 后发送 MQ，但一品多码同步在事务外，如果 MQ 成功但多码同步失败会产生不一致。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-9179461664C6 [open] [medium] open_item：DB写成功不等于投影完成；未找到活动关系可静默跳过，删除入口也未在本方法触发投影。均登记为源码边界，实际影响需以专用运行数据核验；本轮不修改业务代码。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-91C13D12ED0B [open] [medium] open_item：展示状态、联系人、价格展示来自不同聚合维度，可能不对应同一命中记录；这是当前实现事实，业务意图是否符合预期未确认。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-A3C77585F3F8 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:限销与销售控制 / 限销规则；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-A695DC7D9B37 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:限销与销售控制 / 销售区域控制；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-B01F78FD95B0 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:限销与销售控制 / 销售区域控制；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-C165BF0414E9 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:限销与销售控制 / 禁销、回限与出库限制；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-CDC4D6CF4C48 [open] [medium] open_item：Kafka消息 | 满足活动关系等条件时构建客户类型禁销token；发送完成和ES效果未验证 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-F15188B88591 [open] [medium] open_item：批量 DB 操作与消息投影无已证实的统一原子边界；逐商品 catch 和未等待 Kafka 结果可能留下缺口。恢复需核对 DB 生效记录、消费日志和 ES 字段，本轮未执行运行验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
