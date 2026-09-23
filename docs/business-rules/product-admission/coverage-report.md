# product-admission 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 34
- 规则数: 10
- 生命周期数: 5
- 验证案例数: 29

## 人工审校概况

- 已审校: 10
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 4
- 需要复核: 0

- COV-04907530828D [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:商品准入与申码 / 三方申码；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-17D0477B7E5F [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:商品准入与申码 / 标品与行业库匹配；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-1B42177F22DC [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:26: | 三方申码、三方商品创建申码、三方失败重提、三方申码库存/价格同步 | 商品准入与申码 | 已确认导航 | `jzt-item-web`、`jzt-item-cc`、`jzt-item-consumer` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-1D93BC6CC4BD [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:商品准入与申码 / 合营申码与首营申请；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-1F2481D28988 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:商品准入与申码；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-24C3CF3234AB [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:商品准入与申码 / 标品与行业库匹配；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-25DF660F464F [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:商品准入与申码；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-4071C205B679 [open] [medium] open_item：`ItemSalesApplyToSfApiImpl#batchSaveSaleApplySfByMq` 在 `BATCH_JK` 批量创建中，单条商品写库或补充信息异常时只回滚该条事务并记录日志，不额外落失败申码记录；后续条目继续处理。失败商品可能无法通过 `item_sales_apply` 追踪。syncItemStoreIds 在单条事务提交前加入 ID，回滚时未移除，外层提交后通知也可能包含该 ID；需结合日志与实际记录确认补偿，不将通知 ID 等同于成功商品。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-44F76AE09E2D [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:商品准入与申码 / 合营申码与首营申请；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-626EC8223308 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:商品准入与申码 / 三方申码；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-7B383FB8EB3B [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:商品准入与申码 / 标品与行业库匹配；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-8142E8820772 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:商品准入与申码；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-8271BB63E1E1 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:商品准入与申码 / 合营申码与首营申请；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-85A3DC0F2C5C [open] [medium] open_item：先落库后同步签署/MQ，失败不自动回滚已落记录；普通 ERP handle 捕获异常及取锁失败返回不会保证触发 MQ 重试。当前只能确认此失败边界，运行补偿状态未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-8F086A5BA6C6 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:25: | 申码、合营申码、合营首营申请、合营快速申码、自动跨店申码 | 商品准入与申码 | 已确认导航 | `jzt-item-web`、`jzt-item-cc`、`jzt-item-consumer` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-AE9EE0A2D596 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:商品准入与申码 / 三方申码；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-E09400B48375 [open] [medium] open_item：工艺标签匹配（糖度/浓缩/人工或天然）存在已确认的代码级弱匹配风险：糖度允许源商品未标注时匹配目标"有糖"并写入 `sugarTag=2`，浓缩仅区分"非浓缩"/"浓缩"/双方未标注，人工/天然分支存在复用糖度未标注变量的实现；该风险不影响当前状态机事实，但需要业务确认是否接受该弱匹配口径。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
