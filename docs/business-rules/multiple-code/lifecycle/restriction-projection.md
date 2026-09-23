# 限购活动品投影

## 业务边界

限购是独立业务，其额度、客户范围、起订量、最小可售单位和完整生命周期见[限购业务规则](../../purchase-restriction/README.md)。

本章节只描述一品多码如何把原品限购复制或同步到活动品，不定义限购本身。

## 活动品创建

```text
ACTIVE_CREATE / THIRD_ACTIVE_CREATE + ITEM_CHANGE
-> restrictSign
-> ItemRestrictHandler
-> createDBItemRestrict / updateDBItemRestrict
-> createDBItemRestrictRecord / updateDBItemRestrictRecord
-> 活动品 item_restrict / item_restrict_cust / item_restrict_record
-> ITEM_RESTRICT_RECORD_RUNTIME_INCREMENT_REFRESH
-> 后续 ES Handler
```

- 自营当前固定 `restrictSign = 1`，新增活动品复制原品限购。
- 三方当前固定 `restrictSign = 0`，新增活动品不复制。
- 更新活动品时先清理活动品已有的限购，再按 `restrictSign` 决定是否重建。
- 新限购明细同步时先失效活动品旧 `item_restrict_record`；需要继承时复制原品当前有效明细，并广播旧/新 ID 让每个前台实例增量刷新 runtime。
- 首次创建链中的 `ItemRestrictHandler` 负责 DB 复制；不能据此推断订单 Redis 和 `hasRestricted` 已完成。

## 原品限购变更

```text
ItemRestrictApiImpl / ItemRatioApiImpl
-> MultiPleCodeSyncApi.syncActiveRestictInfo
-> ITEM_AGG_MULTIPLE_CODE_TOPIC
-> UPDATE_DB_ITEM_RESTRICT
-> UPDATE_DB_ITEM_RESTRICT_RECORD
-> UPDATE_ES_ITEM_RESTRICT
-> UPDATE_REDIS_ITEM_RESTRICT
-> 活动品旧限购 DB / 新限购明细与 front runtime / ES / hasRestricted / 订单 Redis
```

原品限购新增、修改、删除或步长变化必须覆盖全部有效活动品。聚合消息消费完成不等于每一种投影都已正确。

## 删除与补偿

- 物理删除活动品时清理 `item_restrict` 和 `item_restrict_cust`，并逻辑删除活动品 `item_restrict_record`；此路径不发送 runtime 增量广播。
- 逻辑删除 Handler 当前不直接清理限购。
- 指定投影补偿使用 `fixSyncActiveInfo`，方法列表必须同时声明旧限购 DB、新限购明细 DB、ES 和 Redis 四种限购投影。
- 原品限购为空时，非三方 DB 投影删除活动品旧限购；旧“判空前解引用”风险已不适用。三方历史主记录保留风险仍需核验。
- ES 消费者查询不到限购数据时不会主动清理旧字段。
- 三方活动品历史限购可能只删除客户关系而保留主记录。

## 完成条件

需要继承限购的活动品必须同时满足：

- `item_restrict` 与原品当前规则一致。
- `item_restrict_cust` 与原品当前客户关系一致。
- `item_restrict_record` 与原品当前有效明细一致，失效/新增 ID 已驱动前台 runtime 收敛。
- ES 额度、范围和步长字段一致。
- `hasRestricted` 与当前额度状态一致。
- 订单 Redis 日周月限制一致。

三方不继承限购的活动品需要确认没有错误新增或残留的限购投影。

## 关联规则

- `PR-QUOTA-001`
- `PR-STEP-001`
- `MC-RESTRICT-001`
- `MC-SYNC-001`
- `MC-CONS-001`

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/notran/ItemRestrictHandler.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/MultipleCodeSyncApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/HasRestrictedListener.java`
