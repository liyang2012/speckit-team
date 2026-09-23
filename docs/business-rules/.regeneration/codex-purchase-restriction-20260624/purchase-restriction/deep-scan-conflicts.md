# purchase-restriction 深度扫描冲突与发现

扫描日期: 2026-06-24
扫描范围: 跨 5 仓库入口链、审核前后副作用、修复入口回查、MQ 投影完整性、批量采购导入分流

## 风险登记索引

| 冲突 ID | 严重度 | 状态 | 标题 |
|---|---|---|---|
| CONF-001 | 高 | confirmed-risk | 删除限购后 ES 字段未清空 |
| CONF-002 | 高 | confirmed-risk | 活动品覆盖路径未处理限购投影 |
| CONF-003 | 中 | deferred | hasRestricted 消费失败后的补偿口径缺失 |
| CONF-004 | 中 | deferred | 超 500 客户关系的前台回查待运行验证 |
| CONF-006 | 中 | deferred | 批量采购导入方式的限购检查不对称 |

上述风险均为已知问题，本轮不修改业务代码；发布时登记为 `identified`，不等同于已修复或业务接受。

## DSC-PR-001: 删除限购后 ES 字段未清空

**状态**: `confirmed-risk`  
**优先级**: P1

`SyncRestrictToEsListener.handle()` 查询不到限购数据时记录 FIXME 后直接返回，未将 ES 中已有的额度、步长和客户关系字段恢复默认值。删除完成不能以消息消费成功代替，需清理或重建 ES 后回查。

**证据**: `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`，`handle`，L111-115。

## DSC-PR-002: 活动品覆盖路径未处理限购投影

**状态**: `confirmed-risk`  
**优先级**: P1

`ItemStoreInfoActiveMinApiImpl.updateDBItemRestrict()` 在 `isCover=true` 时直接返回；注释明确将放开条件依赖于完成前述 ES 清理 FIXME。原品覆盖变更时，活动品限购投影不能视为已完成。

**证据**: `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`，`updateDBItemRestrict`，L3027-3031。

## DSC-PR-003: hasRestricted 消费失败后的补偿口径缺失

**状态**: `deferred`  
**优先级**: P2

`HasRestrictedListener` 最大重试次数为 3，达到上限后只记录日志；日志文案仍指向其他消费者。重试次数和日志问题已由代码确认，但当前没有限购消息重试 SLA、死信队列或人工重放记录，不能推断该路径已具备充分补偿。

**证据**: `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/HasRestrictedListener.java`，`MAX_RETRY_TIMES`、`handleOverMaxRetryTimes`。

**处置**: 补齐失败消息的重放和 DB/ES 回查运行证据后，决定关闭或登记整改风险。

## DSC-PR-004: 超 500 客户关系的前台回查待运行验证

**状态**: `deferred`  
**优先级**: P2

消费者对客户关系数不少于 500 的规则只写 `isCustRef=true`，不把客户 ID 写入 ES。这是明确的降级策略，不直接定性为缺陷；需要以运行证据确认前台在客户 ID 为空时确实回查 `item_restrict_cust`。

**证据**: `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`，`handle`，L152-166。

## DSC-PR-005: 全量限购 ES 重发入口已核验

**状态**: `resolved`  
**优先级**: P3

`SyncTaskApiImpl#syncRestrictToEs` 已直接核验：其异步分页查询限购记录并逐商品发送 `SyncRestrictToEsQo`。原“全量修复入口未验证”待办关闭；异步中断后的批次回查仍由 `PR-SYNC-001` 与 `PR-V-032` 管理。

**证据**: `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/SyncTaskApiImpl.java`，`syncRestrictToEs`，L149-184。

## DSC-PR-006: 批量采购导入方式的限购检查不对称

**状态**: `deferred`  
**优先级**: P2

`matchingProducts()` 将商品编码/订单号导入分流到 `importItemByItemStoreId()`，该方法不调用 `getCustCartNum()`；品名/规格/厂家和自定义模板分流到 `importItemByName()`，仅该路径在 `purchaseLimitLtQty=2` 时调用限购数量校验。当前代码差异已确认，但未提供“所有导入方式必须统一限购”的业务口径。

**证据**: `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/BullProurementServiceImpl.java`，`matchingProducts`、`importItemByItemStoreId`、`importItemByName`，L345-357、L373-437、L573-576。

**处置**: 业务确认后决定统一校验、显式豁免或新增渠道规则；确认前不得将名称导入的规则外推到商品编码/订单号导入。
