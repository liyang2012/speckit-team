# 活动更新

## 触发条件与入口

营销消息携带 `MAIN_INFO`、`LIMIT_SALE`、`SALE_AREA`、`ITEM_CHANGE` 或独立的 `PRICE_ONLY`。

## 核心业务对象

- `ActivityMQType` 位标记。
- 活动主信息和 `storeMap` 店铺分组。
- 活动品关系、限销、商圈、价格和 ES 展示字段。

## 正常处理过程

1. `MAIN_INFO` 调用 `handleMainActivityChange` 按活动 ID 和类型批量更新活动关系。
2. `LIMIT_SALE`、`SALE_AREA` 按店铺分组更新扩展维度。
3. `ITEM_CHANGE` 将商品拆分为新增、更新和删除。
4. `PRICE_ONLY(256)` 独立处理；先用消息中的原品 ID 查询活动关系得到活动品 ID，再调用 `multipleCodeHandleService.esPrice`。
5. 组合位标记按活动维度和商品维度分别执行；删除类型优先处理并立即返回。

## 状态变化与下游投影

- 主活动信息写入活动关系表。
- `LIMIT_SALE` 更新 `limitSaleSign` 和活动扩展，并分批刷新活动品限销 ES。
- `limitSaleSign = 3` 时维护 `item_active_limit`；自营和三方使用不同客户类型映射。
- 当前代码只将 `0 <-> 非0` 视为限销边界变化，非零值互转需要检查旧活动客户限制残留。
- 商品变化走完整四阶段处理。
- `PRICE_ONLY` 只更新 ES 价格和展示字段，不进入 `jzt-item-consumer` 的 DB 或 Redis 写链；下游Redis是否接收需按实际消息和消费者配置另验。
- `PRICE_ONLY` 的 MQ `itemStoreId` 是原品 ID，Kafka ES 消息的 `es_id` 是映射后的活动品 ID。
- 仅调价的确切字段为 `minActivityPrice → min_activity_price`、`maxActivityPrice → max_activity_price`、`isHideStore → is_hide_store`；最后一项是供应商隐藏，不是上下架。身份映射、空值、经营模式路由及发送完成边界见 [MC-ACT-001 仅调价字段合同](../rules/MC-ACT-001.md#仅调价字段合同)。
- 消费代码仅注释假定三个字段非null；生产者实现未纳本次证据，消费者未做该非空门禁，不以注释证明输入完整。
- 活动关系查询不额外过滤删除态。

## 失败表现

- 未知位或空 `mqType` 被判为非法。
- DELETE 与其他位混合时记录告警，但删除分支仍优先执行。
- `PRICE_ONLY` 消息缺少原品 ID 时跳过该商品并记录告警。
- 原品 ID 未找到对应活动关系时不得把原品 ID直接作为 ES `es_id`。
- `addItemActiveLimit` 异常被内部捕获，活动更新链可能继续执行但 DB 与 ES 不一致。

## 补偿路径

- 一般投影可通过 `fixSyncActiveInfo` 指定 `ActiveHandleTypeEnum` 重放。
- `PRICE_ONLY` 属于营销消息专用路径，补发时应重放对应营销消息，并单独核验 ES。
- 活动限销异常优先重放原 `LIMIT_SALE` 消息，并核验活动关系、`item_active_limit` 和 ES。

## 关联规则

`MC-ACT-001`、`MC-LIMIT-001`、`MC-SYNC-002`、`MC-CONS-001`

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/dto/ActivityMQType.java`
- `ItemStoreSelfCreateApiImpl#createItemStoreInfo`
- `ItemStoreThirdCreateApiImpl#createItemStoreInfo`
- `MultipleCodeHandleService#esPrice`
- `specs/003-mq-type-optimize-price-only/`
