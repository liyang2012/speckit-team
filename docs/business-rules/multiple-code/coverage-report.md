# multiple-code 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 41
- 规则数: 16
- 生命周期数: 7
- 验证案例数: 70

## 人工审校概况

- 已审校: 16
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 3
- 需要复核: 0

- COV-0E320FFDE025 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:59: 在一品多码语境中，上述称呼指向为活动建立或维护的门店商品投影，标识为 `activeItemStoreId`。事实入口见 [一品多码术语与对象](multiple-code/README.md#术语与对象)，创建生命周期见 [活动创建](multiple-code/lifecycle/activity-create.md)。这组别名仅用于该语境，不据此推断其他业务中的同名对象。；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-1437D51D70BB [closed] [medium] open_item：业务人员口径纠错：历史口径（2026-07-29）曾记录“软删后保留正向关系”，与实际代码行为冲突。按“代码行为 > 业务人员口径”原则，以实际执行 SREM 移除正向成员为准。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-2AE99371F8A7 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:28: | 营销活动商品仅调价、活动商品、活动价格与供应商隐藏局部更新、活动搜索轻量刷新 | 一品多码 | 仅调价入口见 MC-ACT-001；不将所有价格或展示状态归入本能力 | `jzt-item-consumer` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-728C825B0722 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:46: ## 一品多码活动品；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-8568F9F82060 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:一品多码与活动品；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-970DE904A9FB [closed] [medium] open_item：~~冲突：CONF-001 曾认为 SREM 序列化层级不匹配~~——已驳回。`stringRedisTemplate` 被 `RedisConfigure` 覆盖为 `GenericFastJsonRedisSerializer`，创建路径经过 serializer 后同样是双层序列化。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-9DFAAAC14F08 [open] [medium] open_item：冲突：空 DB 是否应删除 Redis 残留属于待业务确认的潜在风险，不在本轮擅自修改。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-A37993A58E8A [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:27: | 一品多码、活动品、裂变品、复制品 | 一品多码 | 已确认导航，限一品多码语境 | `jzt-item-consumer` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-A916B7073585 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:一品多码与活动品 / 投影同步与补偿；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-B799949A5362 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:一品多码与活动品；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-C4F393BF8605 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:一品多码与活动品 / 活动品消息与生命周期；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-C5A4E17AB9A5 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:一品多码与活动品 / 原品活动品关系与契约；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-C6CD27B76BFD [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:一品多码与活动品 / 原品活动品关系与契约；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-DD273856C18D [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item-front/item-front-server:一品多码与活动品；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-E62F8D1C5A08 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:63: 营销活动商品仅调价、活动价格与供应商隐藏局部更新、活动搜索轻量刷新，导航到 [MC-ACT-001 字段合同](multiple-code/rules/MC-ACT-001.md#仅调价字段合同) 与 [活动更新](multiple-code/lifecycle/activity-update.md)，对应 `PRICE_ONLY` → `handlePriceOnly` → `updateESItemStorePriceOnly`。这里的展示状态具体指供应商隐藏 `isHideStore`；不涵盖普通价格审核、托管、上下架或禁销。2026-09-22 已核对消费侧源码，营销生产者与实际搜索效果未验证。；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-EC53D6643AC5 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:一品多码与活动品 / 投影同步与补偿；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-FD1C165C3DCE [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:78: 一品多码 活动品 裂变品 复制品 activeItemStoreId newItemStoreId addActiveItemStoreIds sendResultMQ；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-FE3CACC6FC6F [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:一品多码与活动品 / 活动品消息与生命周期；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
