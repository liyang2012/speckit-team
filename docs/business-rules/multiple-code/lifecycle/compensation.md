# 补偿与最终一致

## 触发条件与入口

正常消费重试耗尽、非事务链局部失败、Redis 关系异常、历史扩展数据缺失或活动过期清理时进入补偿链。

## 核心业务对象

| 对象 | 标识 | 当前职责 |
|---|---|---|
| 原品 ID 列表 | `originalItemStoreIds` | 指定补偿范围 |
| `ActiveHandleTypeEnum` 列表 | `methodName` | 指定必须执行的投影方法（28 个枚举值） |
| `FixActiveInfoQo` | `originalItemStoreIds` + `methodNameList` | 修复请求参数 |
| Redis 原品到活动品集合 | `ITEM_ORIGINAL_ACTIVE_RELATION` | 关系缓存 |
| 过期和已逻辑删除活动关系 | `activeEndDate` + `isDelete` + `activeState` | 定时清理目标 |

## 正常处理过程

### XXL-Job 补偿任务

| Job Handler | 调用方法 | 输入参数 | 逻辑 |
|---|---|---|---|
| `fixSyncActiveInfoJobHandler` | `multiPleCodeSyncApi.fixSyncActiveInfo(qo)` | JSON: `originalItemStoreIds` + `methodNameList` | 遍历原品 ID，按方法列表组装 `ActiveHandleTypeEnum` 发送聚合 MQ 消息，重放指定投影 |
| `refreshRedisActiveRelationJobHandler` | `itemStoreInfoActiveMinApi.refreshRedisActiveRelation(ids)` | JSON: `[原品ID列表]` | 仅在 Job 参数可解析为非空列表时调用；从 DB 查关系并按原品分组，先 DELETE 旧 key 再逐个 SADD 新关系。Job 空参数不会触发全表刷新 |
| `autoDeleteActiveJobHandler` | `itemStoreInfoActiveMinApi.jobAutoDeleteActive()` | 无 | 查询 `active_end_date <= now() - 10min` 且 `active_state IN (0,1)` 的记录。活动品仍在 DB 的发 MQ（`mqType=64`）；已不在 DB 的直接标记删除。通过 `processedKeys` 去重 |
| `autoPhysicalDeleteActiveJobHandler` | `itemStoreInfoActiveMinApi.jobAutoPhysicalDeleteActive(maxCount, days)` | JSON: `maxCount`（可选） | 查询 `is_delete=1 AND active_state=2 AND active_end_date <= now() - days`，按 `activeId-activeType-storeId` 分组，发送物理删除 MQ（`mqType=128`），含 `delItemStoreId` 列表 |
| `handleItemStoreInfoActiveExt` | `itemStoreInfoActiveMinApi.handleItemStoreInfoActiveExt()` | 无 | 修复 `item_store_info_active_ext` 表数据。**Job 仍注册，但调用接口和实现已标记废弃** |

只有声明参数的 Job 会消费 `XxlJobHelper.getJobParam()`：关系修复和指定投影修复要求非空 JSON，物理删除 Job 只把参数解析为 `maxCount`；自动逻辑删除和历史扩展修复没有可配置业务范围。

### 修复入口（`fixSyncActiveInfo`）

最通用的补偿入口，位于 `MultipleCodeSyncApiImpl`。接受 `FixActiveInfoQo`（含原品 ID 列表和方法名列表），逐原品发送聚合 MQ 消息。消费者通过反射按 `ActiveHandleTypeEnum.methodName` 调用 `ItemStoreInfoActiveMinApi` 对应方法。

### Redis 关系重建（`refreshRedisActiveRelation`）

从 DB 查询活动品关系，按原品分组后先 DELETE 旧 Redis key，再逐个 SADD 新的 `ItemOriginalActiveRelationRedisDTO`。该方法只重建 `ITEM_ORIGINAL_ACTIVE_RELATION` 正向集合，不写 `ITEM_ACTIVE_ORIGINAL_RELATION` 反向映射；DB 查询为空时直接返回，不清理空结果对应的旧 Key。这是关系重建入口的当前边界，不能推断正常逻辑删除会保留正向 Set 成员；逻辑删除的 SREM 行为见 `MC-DEL-001`。

### 初始化补齐（`initMultipleCode`）

查活动品主表和商品主表，批量更新 `store_id`、`group_id` 和 `activeId` 到关系表和商品主表。

## 状态变化与必要结果

补偿不是"Job 执行成功"即完成。必须回查对应规则的 DB、Redis、ES、消息或外围结果。

| 补偿类型 | 完成判定 |
|---|---|
| `fixSyncActiveInfo` | 声明的每种投影在目标活动品上已一致 |
| `refreshRedisActiveRelation` | 指定原品集合的 Redis 与 DB 关系一致 |
| `autoDeleteActive` | 过期活动进入删除态，无仍有效的投影 |
| `autoPhysicalDeleteActive` | 备份表和物理清理完成，ES 不再暴露 |
| `initMultipleCode` | `storeId`、`activeId`、`isDuplicate` 补齐 |

## 失败表现

- RocketMQ 最大重试 16 次（聚合消费者）或 3 次（`HasRestrictedListener`），达上限仅记录日志，**没有统一死信补偿实现**。
- Redis 修复当前只重建原品到活动品集合，不能据此证明所有反向关系和业务缓存都正确。
- `handleItemStoreInfoActiveExt` 是仍可被调度的一次性废弃路径，不应作为新需求的默认补偿方案。
- DB 查询无关系但 Redis 仍有旧集合时，`refreshRedisActiveRelation` 直接返回且不会清 Key；该返回分支不等同于逻辑删除保留正向成员。

## MQ 重试与补偿的关系

```text
第一道防线: RocketMQ 自动重试
  -> 聚合消费者最大重试 16 次
  -> 活动品消费者最大重试 3 次
  -> 达上限仅记日志

第二道防线: XXL-Job 定时补偿
  -> fixSyncActiveInfoJobHandler（手动指定范围）
  -> autoDeleteActiveJobHandler（自动过期清理）
  -> autoPhysicalDeleteActiveJobHandler（自动物理清理）
  -> refreshRedisActiveRelationJobHandler（Redis 修复）

第三道防线: 人工干预
  -> 死信日志分析
  -> 数据库直接修复
  -> 指定范围 fixSyncActiveInfo
```

## 补偿路径

本文件描述的各 Job 本身就是补偿入口；补偿失败时应保留输入参数、日志和残留投影证据，停止自动扩大修复范围。

## 关联规则

`MC-ENTRY-001`、`MC-COMP-001`、`MC-COMP-002`、`MC-CONS-001`

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/xxljob/handle/XxlJobHandler.java`：5 个补偿 Job
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/multiplecode/MultipleCodeSyncApiImpl.java`：Dubbo 修复入口
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/MultipleCodeSyncApiImpl.java`：本地 `fixSyncActiveInfo`（syncXxx 方法）
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`：Redis 重建（`refreshRedisActiveRelation`）、过期清理（`jobAutoDeleteActive`、`jobAutoPhysicalDeleteActive`）、初始化补齐（`initMultipleCode`）
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreCreateApiImpl.java`：反射调度 `aggMultiPleCodeHandle`（28 个 `ActiveHandleTypeEnum` 反射映射）
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/multiplecode/dto/ActiveHandleTypeEnum.java`：28 个投影方法枚举（跨仓共享）


## 自营商品裂变重投边界（2026-09-21）

创建消息重投命中已有有效规则后直接返回，不恢复后置 Handler 阶段；不能用重投成功证明创建投影已修复。价格规则更新的 `ProductFissionRuleEsSyncService#syncLatest` 是另一条补偿路径：持同商品规则锁，从 DB 读取最新规则后发 Kafka，不能重放旧价格快照，也不能替代创建、删除或关系缓存修复。该方法未在本轮确认外部 HTTP/Job 调度入口。
