# PR-SYNC-001 限购投影与修复完成条件

## 状态

有效，但异步修复入口和独立客户关系 API 存在当前代码风险。最后核验：2026-06-24。

## 规则

限购变更或修复完成必须以本次涉及的 MySQL、订单 Redis、商品 ES、`hasRestricted` 和活动品投影最终一致为准。消息发送成功、异步方法返回或 XXL-Job 执行结束都不能单独证明修复完成。

当前修复入口包括：

- `/schedule/initRestrictIdToEsByItemStoreId`：按传入商品逐个发送限购 ES 同步消息。
- `ItemStoreInfoApi#syncRestrictIdToEs` 与 `SyncTaskApiImpl#syncRestrictToEs`：均按分页查询并逐商品发送限购 ES 同步消息；两个方法都异步执行，且捕获异常后只记录日志。
- `initHasRestrictedHandler`：扫描存在数量或次数额度的限购记录，将 `has_restricted` 置为 `1` 并发送 Kafka ES 更新。

`initHasRestrictedHandler` 只补写正向标记，不扫描或清理已经不具备额度条件但仍为 `1` 的记录，因此不是完整双向对账。

## 适用范围

- 包含：正常变更后的投影、MQ 重试、按商品 ES 重发、全量 ES 重发、`hasRestricted` 初始化。
- 排除：订单系统内部 Redis 消费实现和 ES 集群最终写入实现，当前工作区只能核验发送合同。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| MySQL | 主表、客户关系、变更记录和 `has_restricted` 与当前规则一致 |
| 订单 Redis | 日周月数量和次数与主表一致；删除场景已清理 |
| 商品 ES | 额度、范围、客户关系标记、客户集合、步长和 `hasRestricted` 正确 |
| 活动品投影 | 需要继承限购的活动品 DB、Redis 和 ES 与原品规则一致 |
| 修复记录 | 保留入口、商品 ID、消息 ID、失败批次和回查结果 |

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/common/schedule/controller/ScheduleController.java`
  - `initRestrictIdToEsByItemStoreId`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java`
  - `syncRestrictIdToEs`
  - `syncRestrictIdToEsByItemStoreId`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/SyncTaskApiImpl.java`
  - `syncRestrictToEs`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/xxljob/handler/XxlJobHandler.java`
  - `initHasRestrictedHandler`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`
  - `initHasRestricted`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictMapper.xml`
  - `selectAllItemRestrictItemStoreIds`
  - `selectAllItemRestrictItemStoreIdsCount`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictCustApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SaveItemRestrictCustRelationListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/HasRestrictedListener.java`

## 验证案例

- **前提**：单个商品 ES 限购字段错误，DB 数据正确。
- **动作**：调用按商品 ES 修复入口。
- **结果**：消息消费后 ES 与 DB 一致，并保留消息和回查证据。

- **前提**：历史额度记录的 `has_restricted=0`。
- **动作**：执行 `initHasRestrictedHandler`。
- **结果**：符合额度过滤条件的记录更新为 `1`，ES 标记同步为 `1`。

- **前提**：某记录额度已清空但 `has_restricted=1`。
- **动作**：执行 `initHasRestrictedHandler`。
- **结果**：当前任务不会将其清零，必须使用正常变更消息或专项修复完成对账。

## 异常与补偿

- `SyncTaskApiImpl#syncRestrictToEs` 捕获异常后只记录日志，不向调用方传播失败；需要根据日志和实际 ES 回查识别未完成批次。
- MQ 消费达到最大重试次数后只记录日志，需要重放并核验目标投影。
- 独立 `ItemRestrictCustApiImpl` 直接增删改客户关系时，不写客户变更记录，也不触发 ES 同步。工作区内未发现调用方，外部调用情况标记为 `未验证`；若实际使用，必须补做变更记录和 ES 对账。

## 当前代码风险

1. 全量 ES 重发是异步方法，且内部异常被吞掉，调用成功不代表全量完成。
2. `initHasRestrictedHandler` 只设置 `1`，不能清理错误的历史 `1`。
3. 按商品修复接口的名称和注释写“全量”，实际只处理请求中的商品列表。
4. 独立客户关系 Dubbo API 可绕过主限购保存链路及其变更记录、ES 同步和活动品投影。
5. 当前工作区无法验证订单 Redis 和 ES 集群最终消费结果，必须保留为运行时观察点。

## 来源与冲突

- 代码行为：修复入口、过滤条件、异常处理和消息发送已按当前源码核验。
- 业务人员口径：本轮未提供修复 SLA 或允许遗漏的投影范围。
- 需求或设计文档：本轮未发现统一修复手册。
- 冲突：无明确来源冲突。

## 维护信息

- 最后核验：2026-06-24
- 关联规则：`PR-QUOTA-001`、`PR-STEP-001`、`MC-RESTRICT-001`
- 关联需求：无
