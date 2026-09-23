# MC-RESTRICT-001 限购按经营类型投影到活动品

## 状态

有效，但存在三方历史数据兼容风险，以及活动关系未持久化 `restrictSign=3` 导致原品变更链无法精确排除“复制不同步”活动品的风险。2026-07-10 按当前代码核验旧限购与新限购明细的三方原品判断。

## 规则

本规则只定义独立限购业务向活动品的复制和投影。限购字段、客户适用范围、购买步长、审核和删除语义统一以[限购业务规则](../../purchase-restriction/README.md)为准。

活动品创建或更新时：

- `restrictSign = 1` 或 `3` 的新增活动品复制原品 `item_restrict`，并复制原品首条有效限购记录关联的 `item_restrict_cust`。
- 当前自营入口将 `restrictSign` 固定为 `1`，因此新增时复制限购。
- 当前三方入口将 `restrictSign` 固定为 `0`，因此新增时不复制限购。
- 活动品更新会先删除活动品已有限购；`restrictSign = 0` 或 `3` 时不再从原品重建，`restrictSign = 1` 时按原品重建。
- 活动品更新也会同步新限购明细：先失效活动品旧 `item_restrict_record`；`restrictSign = 0` 或 `3` 时只广播旧 ID 让前台 runtime 移除，`restrictSign = 1` 时复制原品当前有效 `item_restrict_record` 并广播旧 ID 与新 ID。
- 正常更新只查询活动品当前有效的旧 `item_restrict_record`，逻辑删除和 runtime 增量广播均按 500 条分批；历史软删 ID 只由按 `itemStoreId` 的 runtime 补偿入口重放，避免历史记录在每次同步中重复累积到 SQL 和 MQ。

原品限购发生新增、修改、删除或步长变化时，调用 `syncActiveRestictInfo`，必须按顺序声明并执行：

1. `UPDATE_DB_ITEM_RESTRICT`
2. `UPDATE_DB_ITEM_RESTRICT_RECORD`
3. `UPDATE_ES_ITEM_RESTRICT`
4. `UPDATE_REDIS_ITEM_RESTRICT`

该变更链面向原品关联的全部有效活动品，不能只更新原品。`UPDATE_DB_ITEM_RESTRICT_RECORD` 会在旧限购 DB 投影之后重建活动品 `item_restrict_record`，并把旧明细 ID 与新明细 ID 合并发送给 `item-front-server` 做 runtime 增量刷新。

上述有效活动品是业务目标范围；当前默认目标实际来自 Redis 正向关系集合，没有在 `getActiveItemStoreIds` 中逐条校验 DB 状态。缓存缺失可能导致不发送消息，陈旧成员可能进入投影，范围核验见 `MC-SYNC-001`。原品限购为空的非三方路径当前已先判空，再删除活动品旧限购，不再适用旧生命周期文档中的“判空前解引用”结论。

原品变更链判断三方原品时，旧限购 `item_restrict` 与新限购明细 `item_restrict_record` 共用 `isThirdOriginalItem(originalItemStoreId, storeId)`：优先按 `storeId` 调 `commonCacheApi.getIsThirdStore`，没有 `storeId` 时回查原品 `item_store_info.business_model`；回查不到原品主表按三方/不覆盖处理，不从原品重建活动品限购投影。

当前明细复制SQL `selectActiveByItemStoreId`要求is_delete=0，并以`time_range_count IS NULL OR end_date >= CURRENT_DATE`筛选；带时间区间额度且结束日期为空/过期不会被此SQL复制，未来开始但结束未过期可被复制。这里使用数据库CURRENT_DATE，不能等同前台查询的北京日期与关联资格门禁。

HasRestrictedListener当前对七个普通额度和timeRangeCount共八字段判非空，组装时间区间列表后调用syncRestrictOrder；仅该发送合同可确认，不以活动DB复制或消息发送推定订单已扣减。

活动品创建时，`restrictSign = 1` 或 `3` 除复制旧 `item_restrict` / `item_restrict_cust` 外，也复制原品当前有效 `item_restrict_record`。三方入口 `restrictSign = 0` 不复制新限购明细。

活动品物理删除时，对该活动品侧 `item_restrict_record` 执行逻辑删除（`is_delete=1`），但不发送 runtime 增量刷新；可通过全量构建Job重新加载，但广播送达和每实例成功未验证，不保证自动收敛。本次 Redis 物理删除缓存清理不调用 `ItemRestrictApi#syncRestrictOrder`，也不投递限购删除事件；该范围仅处理价格、库存、医保三个 Redis Key。

## 适用范围

- 自营、合营活动品的限购创建和原品变更投影。
- 三方活动品的限购隔离和历史数据兼容处理。
- 限购新增、批量修改、删除和 `minUnit/startNum` 变化触发的活动品投影。

本规则不定义限购维护入口、审核、客户匹配或购买步长计算。

## 必要投影

- MySQL：活动品 `item_restrict`。
- MySQL：活动品对应的 `item_restrict_cust`。
- ES：限购数量、次数、步长、客户关系标记和客户集合。
- MySQL/ES：`hasRestricted` 是否限购状态。
- MySQL：活动品 `item_restrict_record` 新限购明细。
- RocketMQ：`ITEM_RESTRICT_RECORD_RUNTIME_INCREMENT_REFRESH` 广播到所有 `item-front-server` 实例，消息包含失效旧 `restrict_record_id` 和新增 `restrict_record_id`。
- 订单侧 Redis：日、周、月限购数量和次数，以及当前发送合同中的 `timeRangeCountList`（ERP主键、起止日期、额度）；工作区只验证发送，订单实际写入未验证。
- RocketMQ/Kafka：限购 ES、是否限购和订单限制同步消息的最终消费结果。

首次创建和营销更新链中的 `ItemRestrictHandler` 直接负责旧 DB 复制/重建和新 `item_restrict_record` 复制/重建；ES 由后续 ES Handler 更新。订单 Redis、`hasRestricted` 和 front runtime 必须单独核验，不能从 DB 已复制推断其成功。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/notran/ItemRestrictHandler.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`
  - `createDBItemRestrict`
  - `createDBItemRestrictRecord`
  - `updateDBItemRestrict`
  - `updateDBItemRestrictRecord`
  - `updateESItemRestrict`
  - `updateREDISItemRestrict`
  - `physicalDelDBItemRestrict`
  - `physicalDelDBItemRestrictRecord`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/mapper/ItemRestrictRecordMapper.java`
- `jzt-item-consumer/src/main/resources/mapper/store/ItemRestrictRecordMapper.xml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/ItemRestrictRecordRuntimeRefreshRocketService.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/consumer/ItemRestrictRecordRuntimeIncrementRefreshListener.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/RestrictRecordRuntimeBuilder.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/MultipleCodeSyncApiImpl.java`：`syncActiveRestictInfo`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/HasRestrictedListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemRestrictApiImpl.java`：`syncRestrictOrder`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/ratio/service/ItemRatioApiImpl.java`

## 验证案例

- **Given** 一个自营原品存在限购和两个指定客户，并创建新活动品。
- **When** 自营 `ITEM_CHANGE` 新增链执行。
- **Then** 活动品复制 `item_restrict` 和两个客户关系；同时分别核验 ES、订单 Redis 和 `hasRestricted`，不能只检查 DB。
- **And** 活动品复制原品当前有效 `item_restrict_record`，并发送包含新增 `restrict_record_id` 的 runtime 增量刷新广播。

- **Given** 一个三方原品存在限购，并创建新活动品。
- **When** 三方 `ITEM_CHANGE` 新增链执行。
- **Then** 活动品不新增 `item_restrict` 和 `item_restrict_cust`。
- **And** 活动品不新增 `item_restrict_record`。

- **Given** 原品限购变更消息中没有 `storeId`，且原品主表已查不到。
- **When** `updateDBItemRestrict(ItemStoreActiveCommonQO)` 和 `updateDBItemRestrictRecord(ItemStoreActiveCommonQO)` 执行。
- **Then** 按三方/不覆盖路径跳过重建，不复制原品旧限购或新限购明细到活动品。

- **Given** 一个自营或合营原品的限购被修改。
- **When** `syncActiveRestictInfo` 聚合消息消费成功。
- **Then** 全部有效活动品的 DB、ES、订单 Redis 和 `hasRestricted` 与原品新规则一致。
- **And** 活动品 `item_restrict_record` 先失效旧行再复制当前原品有效行，增量刷新 MQ 同时包含旧 ID 和新 ID。

- **Given** 一个已有活动品被营销重新触发更新，原品存在当前有效 `item_restrict_record`。
- **When** `ItemRestrictHandler#update` 执行。
- **Then** 活动品旧 `item_restrict_record` 先失效；`restrictSign = 1` 时重建为原品当前有效明细并广播旧 ID 与新 ID，`restrictSign = 0` 或 `3` 时只广播旧 ID。

- **Given** 活动品存在大量历史软删 `item_restrict_record`，但当前有效旧明细不超过正常业务量。
- **When** 原品限购变更或活动品营销更新触发 `updateDBItemRestrictRecord`。
- **Then** 正常更新只加载当前有效旧明细，并按 500 条分批逻辑删除和广播；历史软删明细不进入本次 SQL 或 MQ，仍可由 runtime 补偿 Job 按商品重放。

- **Given** 一个活动品已存在复制的新限购明细。
- **When** 活动品物理删除链执行。
- **Then** 该活动品 `item_restrict_record` 被清理，原品明细不受影响，且不发送 runtime 增量刷新广播。
- **And** Redis 物理删除缓存阶段不处理限购；不能将物理删除 Handler 或历史 Job 的成功摘要视为所有限购投影已经收敛。

## 异常与补偿

- 聚合链失败时使用 `fixSyncActiveInfo`，方法列表必须包含 `UPDATE_DB_ITEM_RESTRICT`、`UPDATE_DB_ITEM_RESTRICT_RECORD`、`UPDATE_ES_ITEM_RESTRICT`、`UPDATE_REDIS_ITEM_RESTRICT`；补偿后回查所有必要投影。
- runtime 广播失败或部分实例消费失败时，使用 `itemRestrictRecordRuntimeIncrementRefreshByItemStoreIdsJobHandler` 按活动品 `itemStoreId` 重放增量刷新。
- 正常同步不再重复广播历史软删 ID；若历史删除消息曾丢失，必须使用上述 runtime 补偿 Job（该入口保留含软删记录查询）恢复前台实例。
- `SyncRestrictToEsListener` 达到最大重试次数后只记录日志，没有统一自动补偿。
- `HasRestrictedListener` 达到最大重试次数后只记录日志，需要人工或 Job 重放。
- 物理删除会清理活动品 `item_restrict` 和 `item_restrict_cust`；普通逻辑删除的 `ItemRestrictHandler#delete` 当前为空，不能假设逻辑删除立即清理限购表。

## 已知风险

1. `SyncRestrictToEsListener` 查询不到限购数据时直接返回，不会主动清空 ES 旧限购字段。
2. 原品限购聚合到三方原品或原品主表缺失场景时，会先删除活动品客户关系，再因三方/不覆盖判断返回；活动品 `item_restrict` 删除代码当前被注释，可能保留无客户关系的历史限购主记录。
3. 当前活动关系持久化结构未保存 `restrictSign=3`，原品变更链无法仅凭 DB 精确排除“创建复制但后续不同步”的活动品；本次实现沿用既有非三方活动品聚合范围，后续如需严格区分需补充持久化字段或可查询关系。

以上是当前代码风险，不视为已确认业务口径。相关行为修改前必须取得业务确认，并同步修订本规则和验证矩阵。

## 来源与冲突

- 代码行为：创建、聚合投影、ES、订单 Redis 和是否限购链路已核验。
- 业务人员口径：限购与限销是完全不同的业务；本规则只维护限购的一品多码投影。
- 需求文档：本轮未发现覆盖全部投影和异常语义的统一需求文档。
- 冲突：未发现明确来源冲突；三个已知风险属于待确认和待治理项。

## 维护信息

- 最后核验：2026-09-21（Codex增量源码审校；具体范围见本轮报告；未执行业务/运行验收）
- 关联规则：`PR-QUOTA-001`、`PR-STEP-001`、`MC-SYNC-001`、`MC-SYNC-002`、`MC-CONS-001`
- 关键 Topic：`ITEM_AGG_MULTIPLE_CODE_TOPIC`、`SYNC_RESTRICT_TO_ES_TOPIC`、`HAS_RESTRICTED_SEND`、`ITEM_RESTRICT_RECORD_RUNTIME_INCREMENT_REFRESH`
