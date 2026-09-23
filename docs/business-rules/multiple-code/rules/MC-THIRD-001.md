# MC-THIRD-001 三方活动使用独立入口并固定 restrictSign

## 状态

有效。

## 规则

三方活动消息消费 `THIRD_ACTIVE_CREATE`，由 `ItemStoreThirdCreateApiImpl` 处理；活动维度和商品维度处理前将店铺消息的 `restrictSign` 固定为 `0`。

## 适用范围

三方一品多码营销活动消息。

## 必要投影

三方活动品的限购隔离分支必须使用 `restrictSign = 0` 进入后续处理。活动限销由 `limitSaleSign` 和 `MC-LIMIT-001` 定义，不能与本字段混用。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ItemStoreInfoActiveThirdCreateMQListener.java`：Topic 和 ConsumerGroup
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/third/service/impl/ItemStoreThirdCreateApiImpl.java`：`handleActivityDimension`、`handleItemDimension`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreCreateApiImpl.java`：三方主表或扩展表投影后的基础信息同步条件

## 验证案例

- **Given** 三方消息中的 `storeDto.restrictSign` 为其他值。
- **When** 活动维度或商品维度处理。
- **Then** 进入后续 Handler 前值被覆盖为 `0`。

## 异常与补偿

不得用自营链验证结果替代三方链。包含主表或扩展表原品投影时，还需核验三方基础信息同步消息。

## 来源与冲突

- 代码行为：Topic、硬编码值和三方后续消息条件已核验。
- 业务人员口径：本轮未提供新增口径。
- 需求文档：未发现当前配置化要求。
- 冲突：未发现已知冲突。

## 维护信息

- 最后核验：2026-09-19（Codex逐项源码审校；历史审校保留于review.json；未执行业务/运行验收）
- 关联规则：`MC-SELF-001`、`MC-SYNC-001`、`MC-RESTRICT-001`、`MC-LIMIT-001`
- Topic：`THIRD_ACTIVE_CREATE`
