# 活动创建

## 触发条件与入口

营销发送包含 `ITEM_CHANGE` 的活动消息。自营进入 `ACTIVE_CREATE`（Topic: `self-activity-item-info-update`），三方进入 `THIRD_ACTIVE_CREATE`（Topic: `third-activity-item-info-update`），两个 Listener 均转交各自的 `createItemStoreInfo`。消费模式为 `ORDERLY`（顺序消费），线程数 4。

## 核心业务对象

| 对象 | 标识 | 当前职责 |
|---|---|---|
| `ItemStoreInfoActiveCreateMQV2DTO` | `mqType` + `activeId` | 活动、店铺分组和商品变化 |
| `ItemStoreInfoActiveCreateStoreMQDTO` | `groupId`（key） | 单个库存组织的限销/商圈/限购标记和商品列表 |
| `ItemStoreActiveCreateQO` | `originalItemStoreId` + `activeItemStoreId` | 单个原品或活动品的执行上下文 |
| `ItemStoreInfoActiveDO` | `infoActiveId` | 原品与活动品的活动关系 |

## 正常处理过程

### Listener 校验

1. 反序列化为 `ItemStoreInfoActiveCreateMQV2DTO`。
2. `mqType` 通过 `ActivityMQType.isValidType()` 校验。
3. `activeId`、`activeTimestamp` 非空校验。
4. 混合删除告警（`warnMixedDeleteType`）。
5. `activeState` 为 null 时默认设为 0。
6. 遍历 `storeMap` 中所有 `insertItemStoreId` 和 `delItemStoreId`，总数超过 **200** 则丢弃并告警。
7. `insertItemStoreId[].activityLabelItemId` 为空时告警，但 `return` 位于店铺遍历 lambda 内，只退出该分组的校验；不是 Listener 的整体返回，后续业务入口仍可能执行。
8. 异常时检查 `reconsumeTimes`，未达最大重试次数（3 次）则抛异常触发重试；达上限仅记日志。
9. 时间戳校验逻辑已被注释掉（不再根据 `activeTimestamp` 判断消息新旧）。

### 消息分流（`createItemStoreInfo`）

1. 校验 `mqType` 合法性，不合法则 warn + return。
2. `isDeleteType(type)` -> `handleDeleteActivity()` + return。
3. `isPriceOnly(type)` -> `handlePriceOnly()` + return（仅更新 ES 价格，不走完整链）。
4. `isActivityChange(type)` -> `handleActivityDimension()`（MAIN_INFO 批量更新 + LIMIT_SALE/SALE_AREA 分批处理）。
5. `isItemChange(type)` -> `handleItemDimension()`（ITEM_CHANGE 创建/更新，SOLD_OUT/RECOVER 售罄/恢复）。
6. ACTIVITY_CHANGE 和 ITEM_CHANGE 可在同一消息中组合执行。

### 单个商品处理（`handActive`）

1. 调用 `handActive` 前，先按 `insertItemStoreId[].itemStoreId`（原品 ID）查询活动关系；已存在关系按 `UPDATE` 处理，不存在按 `NEW` 处理。
2. `handActive` 前置检查：非 `DELETE/PHYSICAL_DEL` 时查询原品是否存在；原品不存在直接返回 `true`，跳过四阶段。查询本身在事务 try/catch 之外。
3. **阶段 1 — tran**：`@Transactional`，执行事务链 9 个 Handler。异常传播至事务代理触发回滚，外层捕获后返回 false，后续阶段不执行。
4. **阶段 2 — noTran**：执行非事务链 16 个 Handler，末尾为 `ItemAutoOnShelftHandler`。该 Handler 的自动上架异常自行捕获并记录 error；其他异常若逃出阶段，则按 `MC-SYNC-002` 跳过尚未调用的后续阶段。
5. **阶段 3 — redis**：执行 Redis 链 2 个 Handler。异常仅 warn。
6. **阶段 4 — es**：执行 ES 链 4 个 Handler。异常仅 warn。
7. 调用方在 `handActive=true` 时尝试发送营销结果，新增还尝试发送订单结果；两个发送方法均以活动品 ID 非空为前提。原品缺失的新增不会发送，已带活动品 ID 的更新/恢复仍可能发送；不能从结果消息反推事务已执行。

### 限购与限销处理

- 非事务链按 `restrictSign` 处理限购投影：自营当前固定 `restrictSign = 1`（复制原品限购），三方当前固定 `restrictSign = 0`（不复制）。
- 限购字段规则见独立[限购业务规则](../../purchase-restriction/README.md)。
- `limitSaleSign = 3` 时 `ItemActiveLimitHandler` 生成活动客户限制 `item_active_limit`，自营和三方使用不同客户类型映射。
- `limitSaleSign = 1/2` 的活动品在限销 ES 同步时复制原品限销，btwob 禁销有特殊过滤。

### 上下架校验处理

- 普通自营活动品创建时直接复制原品上下架信息。
- 三方活动品（`businessModel == 3`）与特价活动品（`activeType == 10`，如自营特价一品多码）在创建时执行独立上架校验：
  - 三方品或 `activeType == 10` 在事务链 `ItemStoreInfoHandler`（`createDBStoreInfo`）时清空渠道（`distributionChannel=""`），初始置为待上架（`shelfStatus=WAIT_PUT_ON (1)`，`channelShelfStatus="B2B:待上架"`）。
  - 事务链 `ItemOnOffShelfInfoHandler#create → createDBItemOnOffShelfInfo` 仅复制上下架记录；事务链完成后，由非事务链末尾 `ItemAutoOnShelftHandler#create` 调用 `autoOnShelf`：三方品调用 `itemCheckThirdStoreInfoApi.thirdPutOnCheckV2`，特价品调用 `itemStoreInfoApi.putOnCheckV2`，均核验店铺关店、核心证照等门禁。
  - 门禁通过则调用对应操作接口执行上架（`PUT_ON`，B2B 渠道），门禁不通过则执行下架（`TAKE_DOWN`，`MANUAL_OTHER_STOP`）。
  - 门禁返回未通过时执行下架；调用抛异常时由该 Handler 捕获，不能假定已执行下架。两者都不会回滚已完成的活动关系事务，后续 Redis/ES 仍可继续。

## 状态变化与必要结果

| 表面 | 必要结果 | 代码证据 |
|---|---|---|
| DB: `item_store_info` | 活动品门店商品主表（克隆原品，`isDuplicate=1`） | `ItemStoreInfoHandler.create` -> `createDBStoreInfo` |
| DB: `item_store_info_active` | 原品-活动品关系记录 | `ItemStoreInfoActiveHandler.create` -> `createDBItemStoreInfoActive` |
| DB: 15 张关联表 | 按 Handler 链逐表复制或同步 | 事务链 + 非事务链各 Handler |
| Redis: 正向/反向关系 | 原品->活动品 Set + 活动品->原品 String | `RedisItemStoreInfoActiveRelationHandler`（嵌在事务链中） |
| Redis: 业务缓存 | 禁售/限购/价格/库存/医保缓存刷新 | `RedisItemStoreInfoActiveCreateHandler` |
| ES: 搜索/分类/销售 | 4 个 ES 投影 Handler 执行 | ES 链 4 个 Handler |
| MQ: 营销结果 | `item_store_info_active_create` | `sendResultMQ` |
| MQ: 订单结果（仅新增） | `item_store_info_active_create_to_order` | `sendResultMQToOrder` |

## 失败表现

- 非法 `mqType` 直接记录告警并返回。
- `activityLabelItemId` 为空时只退出当前店铺的校验 lambda，不能视作整条消息被拒绝。
- Listener 单条消息商品量超过 200 时直接返回。
- 事务段异常使 `handActive` 返回 `false`，不发送结果消息。
- 非事务、Redis 或 ES 异常被捕获后 `handActive` 仍返回 `true`，需要通过投影校验发现局部不一致。
- 限购投影和活动客户限制 Handler 都内部捕获异常，创建结果消息成功不能证明对应投影成功。
- Listener 最大重试 3 次，本地判断 `reconsumeTimes == 3` 时仅记日志并返回；代码没有统一死信补偿实现，不能据此断言 Broker 的死信配置。

## 补偿路径

- 指定维度重放：`fixSyncActiveInfoJobHandler`。
- Redis 关系修复：`refreshRedisActiveRelationJobHandler`。
- 历史扩展数据修复：`handleItemStoreInfoActiveExt`（已标记废弃，Job 仍注册）。

## 并发、顺序与幂等

- Listener 声明 `ORDERLY`；同一队列的实际顺序交付仍需 Broker 与生产路由运行证据。
- 重复新增消息会查询已有活动关系，走 UPDATE 路径而非创建第二个活动品。
- 事务链中嵌入的 Redis 操作不随 DB 事务回滚；不一致时根据日志定位，`refreshRedisActiveRelation` 可按 DB 查询结果补偿重建。逻辑删除会对 Redis 正向 Set 执行 SREM，反向 Key 的删除代码被注释；不能继续用“软删后保留正向关系”解释执行结果，见 `MC-DEL-001`。

## 关联规则

`MC-ACT-001`、`MC-ACT-002`、`MC-SYNC-002`、`MC-SELF-001`、`MC-THIRD-001`、`MC-SHELF-001`、`MC-RESTRICT-001`、`MC-LIMIT-001`、`MC-CONS-001`

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ItemStoreInfoActiveSelfCreateMQListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ItemStoreInfoActiveThirdCreateMQListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/self/service/impl/ItemStoreSelfCreateApiImpl.java`：`createItemStoreInfo`、`handActive`、`handleItemChange`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/third/service/impl/ItemStoreThirdCreateApiImpl.java`：同上
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/MultipleCodeHandleService.java`：`tran`、`noTran`、`redis`、`es`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/ConcreteHandlerConfig.java`：`initHandlers`


## 自营商品裂变创建分支（2026-09-21）

`/item/store/fission/create` 经 Web 准入后，使用 `MqSendMsgUtil.syncOrderlySendStrict` 按 `storeId_originalItemStoreId` 路由独立 Topic `core_item-web_product-fission-create`。Consumer `ProductFissionCreateMQListener` 声明 ORDERLY、单消费线程；`ProductFissionCreateService#create` 在该线程内同步执行。

1. 消息要求 type2、mqType=8、activeType=0、activeState=0、一个店铺和一个原品，并校验价格参数。
2. 按店铺和原品查询有效价格规则，命中即返回；不比较消息 activeId，也不检查投影进度。
3. 原品须存在、属于对应店铺、自营、type0、未删除。按 NEW 进入共享四阶段，限购/限销/商圈标记均为1。
4. 事务链第5位写价格规则，与商品及关系 DB 数据共同提交；创建事务抛异常会传播到 Listener，未达重试上限时重抛。Redis 关系仍位于事务链第8位，不受本地 DB 回滚保护。
5. DB 提交后按 noTran→redis→es 尝试投影；逃出异常时跳过剩余阶段并记日志，不重新抛出，不发送营销/订单创建结果。
6. 消息重投若命中有效规则则不会重跑后置投影。创建成功不等于投影完成，按 `MC-CONS-001` 保留缺失投影及补偿证据。

初始主表、渠道、ES 的口径冲突见 [本轮审校](../semantic-review-2026-09-21.md)，用户已确认按源码记录差异并保留待办；不引用既有“全部待上架”的描述作为完成证明。

### 2026-09-21 type2 渠道初始化修复

事务链渠道Handler读取已创建目标商品的类型，type2的每条复制渠道统一设待上架1、渠道原因0、说明空串；type1保持原品渠道状态。原品无渠道仍不补建。主表初始停售原因、DataX汇总主表与Kafka同步ES的最终结果须独立核验；不能用渠道单测替代运行验收。见MC-SHELF-001、MC-V-067及[修复记录](../verification/fission-channel-waiting-2026-09-21.md)。
