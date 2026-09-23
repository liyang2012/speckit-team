# MC-ACT-002 handActive返回后按场景尝试发送结果消息

## 状态

有效，但必须与 `MC-CONS-001` 联合判断完成状态。

## 规则

新增或更新活动品时，`handActive` 返回 `true` 后尝试发送营销结果消息；新增活动品还尝试发送订单结果消息。两个发送方法都会检查 `activeItemStoreId` 非空，缺失时仅记录日志并返回。

`true` 不保证执行过事务段：非 `DELETE/PHYSICAL_DEL` 操作在原品主表查询不到时，会跳过全部四阶段并直接返回 `true`。新增上下文的活动品 ID 为空，因此不会发送结果；更新或售罄恢复上下文已带活动品 ID 时，仍可能发送营销结果。正常进入事务段的路径上，事务异常返回 `false`；后三段异常被捕获后仍返回 `true`。

## 适用范围

自营和三方商品新增、更新、售罄恢复。活动整体删除不发送这两类结果消息。

## 必要投影

- 活动品 ID 已生成或已存在。
- 营销结果 MQ。
- 新增活动品的订单结果 MQ。
- DB、Redis、ES 的最终一致性由 `MC-CONS-001` 另行验证。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/self/service/impl/ItemStoreSelfCreateApiImpl.java`：`handleItemChange`、`sendResultMQ`、`sendResultMQToOrder`、`handActive`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/third/service/impl/ItemStoreThirdCreateApiImpl.java`：同名方法
- 两个 `handActive` 对非事务异常仅记录日志后返回 `true`

## 验证案例

- **Given** 一个不存在活动关系的原品和合法新增消息。
- **When** 事务处理成功并创建活动品 ID。
- **Then** 发送营销结果和订单结果；同时继续核验非事务、Redis 和 ES，而不能只以消息发送判定完成。

## 异常与补偿

结果消息发送异常被内部捕获并记录，不会回滚活动品。需要根据日志和下游消费结果补发或人工修复；当前没有统一结果消息补偿入口。

## 来源与冲突

- 代码行为：结果发送条件及异常捕获已核验。
- 业务人员口径：本轮未提供新增口径。
- 需求文档：未发现覆盖全部失败语义的统一文档。
- 冲突：无已知冲突；“结果消息成功即全链路成功”的说法与代码不符。

## 维护信息

- 最后核验：2026-09-19（Codex逐项源码审校；历史审校保留于review.json；未执行业务/运行验收）
- 关联规则：`MC-SYNC-002`、`MC-CONS-001`
- 证据仓库：`jzt-item-consumer`
