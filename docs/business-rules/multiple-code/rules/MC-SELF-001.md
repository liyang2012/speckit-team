# MC-SELF-001 自营活动使用独立入口并固定 restrictSign

## 状态

有效。

## 规则

自营活动消息消费 `ACTIVE_CREATE`，由 `ItemStoreSelfCreateApiImpl` 处理；活动维度和商品维度处理前将店铺消息的 `restrictSign` 固定为 `1`。

## 适用范围

自营一品多码营销活动消息。

## 必要投影

自营活动品的限购复制分支必须使用 `restrictSign = 1` 进入后续处理。活动限销由 `limitSaleSign` 和 `MC-LIMIT-001` 定义，不能与本字段混用。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ItemStoreInfoActiveSelfCreateMQListener.java`：Topic 和 ConsumerGroup
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/self/service/impl/ItemStoreSelfCreateApiImpl.java`：`handleActivityDimension`、`handleItemDimension`

## 验证案例

- **Given** 自营消息中的 `storeDto.restrictSign` 为其他值。
- **When** 活动维度或商品维度处理。
- **Then** 进入后续 Handler 前值被覆盖为 `1`。

## 异常与补偿

不得用三方链验证结果替代自营链。若业务人员要求可配置该值，与当前硬编码冲突，必须停止修改并确认。

## 来源与冲突

- 代码行为：Topic 和硬编码值已核验。
- 业务人员口径：本轮未提供新增口径。
- 需求文档：未发现当前配置化要求。
- 冲突：未发现已知冲突。

## 维护信息

- 最后核验：2026-09-19（Codex逐项源码审校；历史审校保留于review.json；未执行业务/运行验收）
- 关联规则：`MC-THIRD-001`、`MC-RESTRICT-001`、`MC-LIMIT-001`
- Topic：`ACTIVE_CREATE`
