# MC-LIMIT-001 一品多码按营销 LIMIT_SALE 维护活动品限销投影

## 状态

有效，但非零标记互转和重复写入存在风险。2026-06-10 按当前代码核验。

## 规则

本规则只描述一品多码消费营销 `LIMIT_SALE` 后如何维护活动品限销投影，不是限销业务的事实入口。该消息维护活动关系的 `limitSaleSign`、活动限销 ES 字段以及必要时的 `item_active_limit`。限购是独立业务，不属于本规则。

当前代码可确认：

- `limitSaleSign = 3` 时，根据原品 ES 的 `reject_yjj_to` 提取客户小类，生成活动品 `item_active_limit`。
- 自营、合营活动品使用普通客户大类映射，`limit_type = 1`。
- 三方活动品使用三方客户大类映射，`limit_type = 2`。
- `limitSaleSign = 1` 或 `2` 时，通过 `LIMIT_SALE_TO_ES` 重新计算限销 ES。
- `limitSaleSign = 0` 时更新活动品 ES，清除或重建活动客户限制展示。
- 只有 `0 -> 非0` 或 `非0 -> 0` 被当前代码识别为限销类型边界变化，并批量删除已有 `item_active_limit`。

活动品首次创建时，`ItemActiveLimitHandler` 在 `limitSaleSign = 3` 时新增 `item_active_limit`；活动品逻辑删除和物理删除都会直接删除该表记录。

## 适用范围

- 自营 `ACTIVE_CREATE` 的 `LIMIT_SALE` 和 `ITEM_CHANGE`。
- 三方 `THIRD_ACTIVE_CREATE` 的 `LIMIT_SALE` 和 `ITEM_CHANGE`。
- 活动客户限制表 `item_active_limit`。
- 活动品 ES 的专销、禁销、客户限制和营销扩展字段。

限购不适用本规则；限购的字段和生命周期见独立[限购业务规则](../../purchase-restriction/README.md)。

## 必要投影

- MySQL：`item_store_info_active.limit_sale_sign`。
- MySQL：对应活动扩展数据。
- MySQL：`item_active_limit`。
- ES：`only_market`、`reject_market`、`reject_yjj_to` 等当前消息实际维护的限销字段。
- RocketMQ：`LIMIT_SALE_TO_ES` 消费结果。
- Kafka：具名营销扩展和客户限制更新由 `JZZC_ITEM_ACTIVE_LIMIT` 发送；经 `LIMIT_SALE_TO_ES` 的普通限销投影另行核验。

`addItemActiveLimit` 成功返回或 `LIMIT_SALE` 消息消费结束，都不能单独证明 ES 已一致。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/dto/ActivityMQType.java`：`LIMIT_SALE(2)`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/self/service/impl/ItemStoreSelfCreateApiImpl.java`
  - `handleActivityStoreMapEntry`
  - `handleLimitAndSale`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/third/service/impl/ItemStoreThirdCreateApiImpl.java`
  - `handleActivityStoreMapEntry`
  - `handleLimitAndSale`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/notran/ItemActiveLimitHandler.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreInfoActiveMinApiImpl.java`
  - `addItemActiveLimit`
  - `updateBatchLimitEs`
  - `updateLimitEs`
  - `updateESItemStoreLimitSale`
- `jzt-item-consumer/src/main/resources/mapper/item/store/ItemActiveLimitMapper.xml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/ItemLimitSaleRocketService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemLimitSaleListener.java`

## 验证案例

- **Given** 原品 ES 禁销客户小类非空，自营活动组的 `limitSaleSign = 3`。
- **When** 新增活动品或消费 `LIMIT_SALE`。
- **Then** 活动品生成 `limit_type = 1` 的 `item_active_limit`，并通过 Kafka 更新活动品客户限销 ES。

- **Given** 相同条件但活动属于三方。
- **When** 三方链处理。
- **Then** 使用三方客户大类映射并生成 `limit_type = 2`，不能复用自营映射结果。

- **Given** 活动组由无限销切换为 `limitSaleSign = 1` 或 `2`。
- **When** `LIMIT_SALE` 消息处理。
- **Then** 更新活动关系标记，清理旧活动客户限制，并通过 `LIMIT_SALE_TO_ES` 更新全部活动品。

## 异常与补偿

- `handleLimitAndSale` 每批最多处理 500 条活动关系；必须确认分页游标推进并覆盖全部活动品。
- `addItemActiveLimit` 内部捕获异常后只记录日志，外层链路可能继续执行；需要同时检查 DB 和 Kafka。
- `ItemLimitSaleListener` 达到最大重试次数后只记录日志，没有统一自动补偿。
- 可重放原营销 `LIMIT_SALE` 消息；补偿后必须核验活动关系、`item_active_limit` 和 ES。

## 已知风险

1. 当前边界判断只识别 `0 <-> 非0`。`limitSaleSign = 3` 直接切换为 `1` 或 `2` 时，不会进入批量删除 `item_active_limit` 的分支，可能残留活动客户限制。
2. 重复消费 `limitSaleSign = 3` 时，`addItemActiveLimit` 使用普通 `insert`，当前代码未显示幂等键或先删后写，存在重复记录风险；未查物理唯一索引，不断言数据库一定允许重复。
3. `addItemActiveLimit` 从原品 ES `reject_yjj_to` 派生客户限制；原品 ES 缺失、格式异常或客户类型缓存不完整时直接不生成活动限制，但异常可能只体现在日志。
4. `limitSaleSign = 1` 和 `2` 的精确业务名称未在本轮代码证据中稳定区分。本规则只记录两者共用限销 ES 路径，不自行定义“专销”与“禁销”的数值对应关系。

## 来源与冲突

- 代码行为：活动标记、表写入、自营/三方映射和 ES 消息链已核验。
- 业务人员口径：限购与限销是完全不同的业务；本轮未提供 `1/2` 精确名称。
- 需求文档：本轮未发现覆盖非零标记互转和幂等要求的统一文档。
- 冲突：`1/2` 业务名称暂不下结论；其余未发现明确来源冲突。

## 维护信息

- 最后核验：2026-09-21（Codex增量源码审校；具体范围见本轮报告；未执行业务/运行验收）
- 关联规则：`MC-ACT-001`、`MC-SYNC-002`、`MC-CONS-001`
- 消息类型：`LIMIT_SALE(2)`
