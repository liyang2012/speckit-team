# MC-CONS-001 消息发送成功不代表处理完成，须核验DB、Redis、ES等必要投影一致

## 状态

有效。

## 规则

一品多码处理完成必须以当前规则声明的必要投影全部一致为准。方法返回、Listener 无异常、XXL-Job 成功或结果消息已发送，都不能单独证明生命周期完成。

当前源码中，`handActive` 可因原品不存在直接返回 `true` 而未执行事务；带已有活动品 ID 的更新或恢复仍可能发送营销结果。Listener 重试耗尽也不能证明没有数据变化：此前尝试可能已完成部分写入。应按输入操作和实际残缺投影选择补偿；`fixSyncActiveInfo` 不能替代营销创建或删除消息重放。

## 适用范围

活动创建、更新、原品同步、售罄恢复、逻辑删除、物理删除和补偿。

## 必要投影

自营 type2 创建以商品、关系、价格规则的 DB 事务提交作为创建成功点；这不改变本规则的全链路完成标准。后置 noTran/Redis/ES 共用 catch，逃出异常时跳过剩余阶段并记录日志；消息重投命中有效规则即返回，不会恢复这些阶段。该入口不发送营销或订单创建结果。专属删除同样在 DB 提交后分别尝试 Redis SREM 与 Kafka 下线通知，失败不回滚已提交 DB；必须分别回查投影。

按场景选择并明确记录：

- MySQL 活动关系、门店商品和扩展数据。
- Redis 原品活动关系及业务缓存。
- ES 搜索、分类、平台分类和销售文档。
- Kafka/RocketMQ 下游消息。
- 营销、订单和三方外围结果。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ProductFissionCreateService.java`：DB 创建成功与后续投影边界
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/fission/service/ProductFissionDeleteProjectionService.java`：删除提交后各投影独立捕获异常

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/self/service/impl/ItemStoreSelfCreateApiImpl.java`：`handActive`、`sendResultMQ`、`sendResultMQToOrder`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/third/service/impl/ItemStoreThirdCreateApiImpl.java`：同名方法
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/xxljob/handle/XxlJobHandler.java`：各补偿 Job 的异常边界
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/ItemStoreCreateApiImpl.java`：投影集合由 `types` 决定

## 验证案例

- **Given** 事务段成功，但 ES Handler 抛出异常。
- **When** `handActive` 记录非事务调用链错误并返回 `true`。
- **Then** 任务判定为“事务成功、ES 待补偿”，不能标记为全链路完成；补偿后重新核验 ES 才能结束。

## 异常与补偿

先确定缺失投影，再选择 `fixSyncActiveInfo`、Redis 关系修复、删除重放或专用历史修复。补偿结束后必须重复同一验证案例的 Then 检查。

## 来源与冲突

- 代码行为：异常边界和消息发送异常处理已核验。
- 业务人员口径：已确认生命周期终点包含补偿和所有下游投影。
- 需求文档：单个需求可能只覆盖部分投影，不得缩小本规则。
- 冲突：未发现已知冲突。

## 维护信息

- 最后核验：2026-09-22（Codex发布前增量源码审校；复核记录见 [发布收敛记录](../../../experiments/multiple-code-understanding/release-closure/README.md)；未执行真实中间件验收）
- 关联规则：本目录全部规则
- 验证入口：`verification/lifecycle-cases.md`
