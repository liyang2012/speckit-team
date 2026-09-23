# MC-SOLD-001 售罄和恢复只处理有效未删除活动品

## 状态

有效。

## 规则

售罄将活动品 `activeState` 设为 `1`，恢复设为 `0`。`activeState == 2` 或 `isDelete == 1` 的活动关系必须被舍弃，不能通过恢复消息重新激活。

## 适用范围

自营和三方 `SOLD_OUT`、`RECOVER_FROM_SOLD_OUT` 商品维度消息。

## 必要投影

有效活动品的状态 DB、相关缓存、ES 展示状态及营销结果消息。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/dto/ActivityMQType.java`：`SOLD_OUT`、`RECOVER_FROM_SOLD_OUT`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/self/service/impl/ItemStoreSelfCreateApiImpl.java`：`handleSoldOutOrRecover`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/third/service/impl/ItemStoreThirdCreateApiImpl.java`：`handleSoldOutOrRecover`

## 验证案例

- **Given** 同一原品有一个有效活动品和一个已逻辑删除活动品。
- **When** 发送恢复消息。
- **Then** 有效活动品恢复为 `0`，已删除活动品保持删除态且不进入 `handActive`。

## 异常与补偿

找不到关系时直接返回。局部投影失败按 `MC-CONS-001` 定位后使用指定投影重放。

## 来源与冲突

- 代码行为：状态值和过滤条件已核验。
- 业务人员口径：本轮未提供新增口径。
- 需求文档：未发现与状态过滤冲突的当前文档。
- 冲突：未发现已知冲突。

## 维护信息

- 最后核验：2026-09-19（Codex逐项源码审校；历史审校保留于review.json；未执行业务/运行验收）
- 关联规则：`MC-SYNC-002`、`MC-CONS-001`
- 证据仓库：`jzt-item-consumer`
