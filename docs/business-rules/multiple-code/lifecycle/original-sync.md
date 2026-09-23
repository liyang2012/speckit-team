# 原品变更投影

## 触发条件与入口

原品主数据、扩展、库存、价格、限购、限销、商圈、文件、禁退、不可售等维度变化后，上游调用 `MultipleCodeSyncApiImpl.syncXxx`。通常由 `jzt-item-cc` 的 Dubbo 实现对外接收，`jzt-item-consumer` 同名实现承担本地组装或补偿执行。

## 核心业务对象

- `AggMultiPleCodeEvent`：声明 `types` 和原品上下文。
- `ActiveHandleTypeEnum`：定义在 `jzt-item-cc/jzt-item-client`，指定本次必须执行的跨仓共享投影方法。
- `ItemStoreActiveCommonQO`：原品 ID、活动品 ID 集合和链路说明。

## 正常处理过程

1. `syncXxx` 根据变更维度组装 `ActiveHandleTypeEnum` 列表。
2. `AggMultiPleCodeRocketService` 先查询 Redis 正向关系；集合为空时直接返回成功且不发消息，非空时发送 `ITEM_AGG_MULTIPLE_CODE_TOPIC`。
3. `AggMultiPleCodeListener` 调用 `ItemStoreCreateApiImpl.aggMultiPleCodeHandle`。
4. 调度器按 `types` 顺序反射调用 `ItemStoreInfoActiveMinApi` 对应方法。
5. 如果包含主表或扩展表同步且原品属于三方店，继续发送三方基础信息同步消息。
6. 限购变更固定声明 `UPDATE_DB_ITEM_RESTRICT`、`UPDATE_DB_ITEM_RESTRICT_RECORD`、`UPDATE_ES_ITEM_RESTRICT`、`UPDATE_REDIS_ITEM_RESTRICT`，分别维护活动品旧限购 DB、新限购明细与前台 runtime、ES、`hasRestricted` 和订单 Redis；限购字段规则见独立[限购业务规则](../../purchase-restriction/README.md)。

## 状态变化与下游投影

必要投影由 `types` 决定，可能包括 DB、Redis、ES 和 Kafka。默认目标读取 Redis 正向集合，不逐条校验 DB 删除态或有效期；缓存缺失与陈旧成员都需单独核验。不能把某一种 `syncXxx` 的投影集合套用到其他入口。

限购是一组明确的四投影组合，但三方活动品存在兼容分支：当前旧限购 DB 方法会删除客户关系后返回，并可能保留历史限购主记录；新限购明细方法也不会从三方原品重建。该场景必须按 `MC-RESTRICT-001` 单独核验。

## 失败表现

Listener 异常会触发 RocketMQ 重试，达到最大重试次数后仅记录日志。反射方法异常会使当前消费失败并重试。

原品限购为空的非三方路径已先判空并删除活动品旧限购；三方/原品主表缺失仍可能仅删除客户关系后返回。ES 消费者在查不到限购数据时不会主动清空旧字段。

## 补偿路径

`fixSyncActiveInfo` 接收原品列表和投影方法列表，重新发送同一聚合 Topic。

## 关联规则

`MC-ENTRY-001`、`MC-SYNC-001`、`MC-RESTRICT-001`、`MC-COMP-001`、`MC-CONS-001`

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/MultipleCodeSyncApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/multiplecode/MultipleCodeSyncApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/AggMultiPleCodeRocketService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/AggMultiPleCodeListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreCreateApiImpl.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/multiplecode/dto/ActiveHandleTypeEnum.java`


## type2 身份与扩展缺失边界（2026-09-21）

两条主表复制方法保留目标 isDuplicate/activeId 和独立上下架字段，没有价格规则有效性筛选。已有扩展行同样保留目标身份；缺失扩展在聚合null QO路径改为逐目标读取主表的类型、活动ID及机构，避免空指针。目标主表缺失明确抛ItemException，其他异常/部分写入/重试边界不变。该缺陷已按用户后续授权修复，见 `MC-SYNC-001`、`MC-V-066/068` 和[验证记录](../verification/fission-extension-null-qo-2026-09-21.md)。
