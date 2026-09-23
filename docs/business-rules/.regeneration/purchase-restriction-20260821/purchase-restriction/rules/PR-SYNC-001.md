# PR-SYNC-001 限购投影与修复完成条件

## 状态

有效。旧 ES/Redis 投影与新明细 runtime 链路已按 2026-08-21 当前代码全量复核：新明细增删入口的事务与增量刷新缺口已修复，订单 Redis 同步统一收敛到 `HasRestrictedListener` 聚合链路，新增导单系数同步 ERP 限购消费者与旧表→新明细初始化/清理任务。

## 规则

限购变更或修复完成必须以本次涉及的旧 MySQL/订单 Redis/商品 ES/`hasRestricted`、新 `item_restrict_record`/前台 runtime 和活动品投影最终一致为准。消息发送成功、异步方法返回或 XXL-Job 执行结束都不能单独证明修复完成。

当前修复入口包括：

- `/schedule/initRestrictIdToEsByItemStoreId`：按传入商品逐个发送限购 ES 同步消息。
- `ItemStoreInfoApi#syncRestrictIdToEs` 与 `SyncTaskApiImpl#syncRestrictToEs`：均按分页查询并逐商品发送限购 ES 同步消息；两个方法都异步执行，且捕获异常后只记录日志。
- `initHasRestrictedHandler`：扫描存在数量或次数额度的限购记录，将 `has_restricted` 置为 `1` 并发送 Kafka ES 更新。
- `ItemRestrictApiImpl#repairItemHasRestrictedJobHandler`（`jzt-item-consumer`）：按 `itemStoreId` 游标分页（1000/页，最多 1000 页）扫描 ES 中 `has_restricted=1` 的商品并重发 ES 更新。
- `ItemRestrictApiImpl#syncEsItemHasRestrictedJobHandler`（`jzt-item-consumer`）：按 `restrictId` 游标分页扫描旧主表额度记录，重算 `hasRestricted` 并重发 ES 更新。

`initHasRestrictedHandler` 只补写正向标记，不扫描或清理已经不具备额度条件但仍为 `1` 的记录，因此不是完整双向对账。

新明细路径由 `ItemRestrictRecordApiImpl` 维护：

- `batchAddRestrictRecord()` 当前有 `@Transactional(rollbackFor = Exception.class)`，删旧、插新、写日志在同一数据库事务内，事务提交后（`afterCommit`）再发送 ES 日志、裂变品、主表 ES 和 runtime 增量刷新。
- `batchDeleteRestrictRecord()` 逻辑删除 DB 后立即发送 runtime 增量刷新（`syncRoaringBitmap`，source="店铺清除限购规则"）、裂变品和主表 ES 同步。
- `erpBatchAddRestrictRecord(dtoList, isInit)`：ERP 同步入口，仅处理自营商品，`isInit=0` 时才发送 runtime 增量刷新（初始化数据靠服务重启加载内存）。
- `initItemRestrictRecordJobHandler`：旧 `item_restrict` 主表初始化到 `item_restrict_record` 明细（Redis key `INIT_ITEM_RESTRICT_RECORD_JOB_HANDLER` 防重，主键游标分页 500/页；按区域类型/客户标签/客户单位拆分记录，空条件生成一条全客户记录；初始化不发送 MQ，靠前台重启加载 runtime）。
- `delItemRestrictRecordJobHandler(days)`：定时物理删除 `is_delete=1` 且 `update_time` 早于 N 天的明细（先统计总数，再按主键游标分页 500/页删除）。

导单系数联动链路（新增）：

- `ItemRatioApiImpl` 在导单系数变化时发送 `ITEM_RATIO_SYNC_ERP_RESTRICT_RECORD` 事件。
- `ItemRatioSyncErpRestrictRecordListener`（`jzt-item-consumer`）消费后查询 `source=1`（ERP 同步）的明细，按 `orderCount × beforeItemRatio` 还原 ERP 数量、再 `÷ itemRatio`（FLOOR 向下取整）换算新数量，先删后插（每批 1000），随后发送 runtime 增量刷新、裂变品和主表 ES 同步。原 `ItemRestrictRecordMainListener` 已删除，其职责并入该消费者和 `HasRestrictedListener`。

订单 Redis 同步已统一收敛：CC 侧 `ItemRestrictApiImpl` 不再在事务内直接调用 `syncRestrictOrder`；`addItemRestrict`、批量更新、`deleteRestrictByIds` 与 `ItemRestrictRecordApiImpl` 的增删入口都在事务提交后发送 `HasRestrictedSyncEvent`，由 `HasRestrictedListener` 从 `item_restrict_record` 聚合最小值回写旧主表后统一调用 `syncRestrictOrder` 同步订单 Redis。

新明细 runtime 的当前补偿入口位于 `jzt-item-consumer`：

- `itemRestrictRecordRuntimeRefreshJobHandler`：发送全量刷新广播，由每个 `item-front-server` 实例执行 `fullBuild()`。
- `itemRestrictRecordRuntimeIncrementRefreshByItemStoreIdsJobHandler`：接收逗号分隔的商品 ID，查询关联的 `restrict_record_id`，按每批最多 1000 条重发增量广播；查询不排除逻辑删除记录，由前台按 DB 当前状态决定新增或移除 `recordMap`。

全量和增量监听器均使用 `BROADCASTING`，并显式通过 `rocketmq.core.name-server` 属性连接核心 RocketMQ；生产端和消费端 Topic 必须分别保持为 `core_item-front-server_item-restrict-record-runtime-refresh` 和 `core_item-front-server_item-restrict-record-runtime-increment-refresh`。任一实例没有接入同一核心 broker、没有收到广播或刷新失败，都不能判定 runtime 已收敛。

## 适用范围

- 包含：正常变更后的投影、MQ 重试、按商品 ES 重发、全量 ES 重发、`hasRestricted` 初始化与修复、新明细 runtime 全量刷新和按商品增量补偿、旧主表初始化到新明细、已删除明细定时物理清理、导单系数变化引发的 ERP 限购数量重算。
- 排除：订单系统内部 Redis 消费实现和 ES 集群最终写入实现，当前工作区只能核验发送合同。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| MySQL | 旧主表、客户关系、变更记录、新 `item_restrict_record` 和 `has_restricted` 与当前规则一致 |
| 订单 Redis | 日周月数量和次数与主表一致；删除场景已清理 |
| 商品 ES | 额度、范围、客户关系标记、客户集合、步长和 `hasRestricted` 正确 |
| 活动品投影 | 需要继承限购的活动品 DB、Redis 和 ES 与原品规则一致 |
| 前台 runtime | 新明细路径启用时，每个实例的 recordMap/bitmap 与 `item_restrict_record` 当前有效行一致 |
| MQ 路由 | runtime 生产端与全量/增量消费者使用相同核心 broker 和 Topic；广播覆盖全部前台实例 |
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
  - `addItemRestrict`、批量更新与 `deleteRestrictByIds` 的 `afterCommit`（统一发送 `HasRestrictedSyncEvent`）
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemRestrictMapper.xml`
  - `selectAllItemRestrictItemStoreIds`
  - `selectAllItemRestrictItemStoreIdsCount`
  - `countAllRestrict`
  - `getAllRestrictListByPage`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictCustApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java`
  - `batchAddRestrictRecord`
  - `batchDeleteRestrictRecord`
  - `erpBatchAddRestrictRecord`
  - `initItemRestrictRecordJobHandler`
  - `delItemRestrictRecordJobHandler`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/runtime/RestrictRecordRuntimeBuilder.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/config/Topics.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/consumer/ItemRestrictRecordRuntimeRefreshListener.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/consumer/ItemRestrictRecordRuntimeIncrementRefreshListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/xxljob/handle/XxlJobHandler.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/ItemRestrictRecordRuntimeRefreshRocketService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemRestrictRecordRuntimeRefreshService.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemRestrictApiImpl.java`
  - `repairItemHasRestrictedJobHandler`
  - `syncEsItemHasRestrictedJobHandler`
  - `syncRestrictOrder`
- `jzt-item-consumer/src/main/resources/mapper/store/ItemRestrictRecordMapper.xml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SaveItemRestrictCustRelationListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemRatioSyncErpRestrictRecordListener.java`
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
- **结果**：当前任务不会将其清零，必须使用正常变更消息或专项修复（如 `syncEsItemHasRestrictedJobHandler` / `repairItemHasRestrictedJobHandler` 重算后重发）完成对账。

- **前提**：已知一批商品的 runtime 明细可能漂移。
- **动作**：向 `itemRestrictRecordRuntimeIncrementRefreshByItemStoreIdsJobHandler` 传入商品 ID。
- **结果**：任务按关联明细 ID 分批发送核心 RocketMQ 增量广播，每个前台实例按 DB 当前状态收敛并保留消息与实例级回查证据。

- **前提**：需要重建全部前台 runtime。
- **动作**：执行 `itemRestrictRecordRuntimeRefreshJobHandler`。
- **结果**：全量广播通过核心 RocketMQ 到达每个前台实例并完成 `fullBuild()`；仅 Job 成功或生产端发送成功不能作为完成证据。

- **前提**：新明细接口（`/item/restrictRecord`）新增或编辑规则。
- **动作**：调用 `batchAddRestrictRecord`。
- **结果**：删旧、插新、日志在同一事务内完成；`afterCommit` 后 ES 日志、裂变品、主表 ES 和 runtime 增量刷新按序发送；事务回滚时 DB 写入与消息均不产生部分状态。

- **前提**：新明细接口删除规则。
- **动作**：调用 `batchDeleteRestrictRecord`。
- **结果**：DB 逻辑删除并自动发送 runtime 增量刷新、裂变品和主表 ES 同步；每个前台实例按 DB 当前状态移除旧 ID。

- **前提**：导单系数从旧值变为新值。
- **动作**：`ItemRatioApiImpl` 发送 `ITEM_RATIO_SYNC_ERP_RESTRICT_RECORD`。
- **结果**：`ItemRatioSyncErpRestrictRecordListener` 按 `×beforeItemRatio ÷ itemRatio`（FLOOR）重算 ERP 来源明细的 `orderCount`，先删后插后同步 runtime、裂变品和主表 ES；回查 DB 与各投影一致。

- **前提**：旧主表存在历史额度限购，新明细表为空。
- **动作**：执行 `initItemRestrictRecordJobHandler`。
- **结果**：旧主表按区域类型/客户标签/客户单位拆分写入新明细；初始化不发送 MQ，前台实例重启后从 DB 全量加载；任务结束后回查新明细行数与主表脏数据统计。

## 异常与补偿

- `SyncTaskApiImpl#syncRestrictToEs` 捕获异常后只记录日志，不向调用方传播失败；需要根据日志和实际 ES 回查识别未完成批次。
- MQ 消费达到最大重试次数后只记录日志，需要重放并核验目标投影。
- 独立 `ItemRestrictCustApiImpl` 直接增删改客户关系时，不写客户变更记录，也不触发 ES 同步。工作区内未发现调用方，外部调用情况标记为 `未验证`；若实际使用，必须补做变更记录和 ES 对账。
- `batchAddRestrictRecord()` 有事务保护，但 `afterCommit` 中的消息发送失败不回滚 DB；返回成功但 ES 日志/裂变品/主表 ES/runtime 消息缺失时，需按消息类型逐项补偿。
- `batchDeleteRestrictRecord()` 已自动发送 runtime 增量刷新，但消费失败或实例未接入核心 broker 时仍需重放或全量重建，并逐实例核验。
- runtime 增量刷新会直接修改已发布 snapshot 中的共享 Bitmap，`buildLock` 不约束前台查询线程。查询异常时会回退 DB，但静默漏命中不会触发即时 fallback；此类不一致主要依赖启动或定时全量重建修复。
- runtime 全量/增量消费者依赖 `rocketmq.core.name-server`。配置缺失、指向非核心 broker 或实例未收到广播时，必须先修正路由并重放消息，再逐实例回查 runtime。
- `initItemRestrictRecordJobHandler` 使用 Redis key 防重，异常中断后必须手动删除 `INIT_ITEM_RESTRICT_RECORD_JOB_HANDLER` 才能重跑；重跑前需评估已插入明细是否重复。
- 导单系数同步消费者先删后插，消费失败重试时需确认不会重复插入；无 `beforeItemRatio` 或 `itemRatio<=0` 时按原数量处理，需按事件字段回查换算结果。

## 当前代码风险

1. 全量 ES 重发是异步方法，且内部异常被吞掉，调用成功不代表全量完成。
2. `initHasRestrictedHandler` 只设置 `1`，不能清理错误的历史 `1`。
3. 按商品修复接口的名称和注释写“全量”，实际只处理请求中的商品列表。
4. 独立客户关系 Dubbo API 可绕过主限购保存链路及其变更记录、ES 同步和活动品投影。
5. 当前工作区无法验证订单 Redis 和 ES 集群最终消费结果，必须保留为运行时观察点。
6. 共享 Bitmap 存在增量写与前台无锁读并发冲突；已有 DB fallback 和全量重建补救，但补救生效前仍可能异常或静默漏命中，当前标记为后续处理。
7. `afterCommit` 消息发送失败不回滚 DB，需靠补偿任务或人工回查收敛各投影。
8. `initItemRestrictRecordJobHandler` 的 Redis 防重 key 与任务执行无原子绑定，任务中途失败后需人工清理 key 才能重跑。
9. `delItemRestrictRecordJobHandler` 物理删除仅按 `update_time` 与天数过滤，业务上是否可安全物理删除需按保留期确认。

## 来源与冲突

- 代码行为：旧投影修复入口、新明细维护/runtime 刷新、导单系数同步 ERP 链路、初始化与清理任务、过滤条件、异常处理和消息发送已按当前源码核验。
- 业务人员口径：本轮未提供修复 SLA 或允许遗漏的投影范围。
- 需求或设计文档：本轮未发现统一修复手册。
- 冲突：无明确来源冲突。

## 维护信息

- 最后核验：2026-08-21
- 关联规则：`PR-QUOTA-001`、`PR-STEP-001`、`PR-THIRD-001`、`MC-RESTRICT-001`
- 关联需求：无
