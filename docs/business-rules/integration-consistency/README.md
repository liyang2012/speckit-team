# 集成与数据一致性（integration-consistency）

## 能力边界

本能力记录六张规则卡中具名入口的源码与配置事实，覆盖事务后回调、Kafka 发送与 Redis 消费、DataX 样例、重试、电子首营和任务适配。它不是全部消费者、同步表或补偿任务的完整清单。

- **事务后回调**：核验价格、库存、活动标签和证照样例的注册条件及发送边界；回调可以发送 MQ 或调用 RPC，提交后失败不回滚已提交 DB。
- **投影维护**：核验 Kafka 更新事件生产与本地 Redis 合并消费；ES 消费器、Logstash 落盘和实际监听状态未验证。
- **DataX 配置**：核验 ERP realtime 的 FDG 库存双通道和药九九商品级价格 Service 两个样例；它们属于独立链路。
- **重试与死信**：按消费者区分精确次数分支、吞错和框架配置，不设统一“最多 16 次”保证。
- **电子首营**：核验具名申请、证照与回传入口的分流，外部服务返回及实际交付另行确认。
- **补偿与刷新**：核验具名 XXL-Job 适配方法、处理类型枚举和定时缓存刷新；任务声明或成功返回不证明补偿完成。

### 排除边界

- 各业务能力内部的 DB 和 Dubbo 业务逻辑由对应能力维护；前台缓存读取属于 `front-query-operations`。
- 其他消费者、DataX 表、定时任务和外部域调用只作为后续定位候选，不由样例审校推定已覆盖。
- 本轮不连接中间件、不执行同步或补偿；环境实际值、并发、投递、调度、延迟和最终一致性均未运行验证。

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现 DataX 同步中断、Hermes CDC 积压、跨库事务不一致或 ES 延迟时，升级至商品中心技术负责人与数据团队`


责任核验（2026-09-19）：原登记团队未找到可核实的指派记录，保留在全库治理原始基线与责任核验清单；不将代理源码审校等同于团队责任确认。实际审校者见 review.json。
## 数据流架构

下列是相互独立的源码/配置样例，不表示统一执行顺序或全域交付保证。

```text
具名事务入口 -> 按各自条件注册 afterCommit -> MQ 或 RPC 调用
                                                -> 外围处理未验证

Kafka 更新事件生产 -> 外部 ES 消费/落盘（未验证）
KafkaToRedisConsumer -> 索引/版本门禁 -> RedisConsumerSave 局部合并或删除

ERP FDG 库存：Hermes 或 JDBC 定时触发 -> Repo 回查 -> item_warehouse_storage
药九九商品级价格：独立 schema/Service -> ScheduleController -> PriceSyncToRedisService

具名 XXL-Job/定时刷新 -> 参数与初始化门禁 -> 业务委托或清空再加载
                                            -> 实际调度与恢复效果未验证
```

FDG 样例声明 JDBC cron 为 `1 */8 * * * * *`；调度间隔不是执行完成时限，不保证 Hermes 延迟后 8 分钟内完成兜底。两条 DataX 链路的具体证据见 IC-DATAX-001。

## 系统入口

| 类型 | 当前具名入口 | 规则与范围 |
|---|---|---|
| MQ 生产 | CC `MqSendMsgUtil` 及规则列出的事务调用方 | IC-TXMQ-001；发送器不统一注册事务回调 |
| Kafka / Redis | `EsCommonOptionServiceImpl`、`KafkaToRedisConsumer`、`RedisConsumerSave` | IC-ESPROJ-001；发送和本地消费边界 |
| 重试 / 死信 | `AutoCrossStoreApplyListener`、`ItemValidityIncrementRetryHandler`、`HysKafkaConsumer` | IC-RETRY-001；按入口核验 |
| DataX / HTTP | FDG schema/Repo、商品级价格 schema、`ScheduleController` | IC-DATAX-001；两个独立样例 |
| 电子首营 | `ItemSalesApplyApiImpl`、`JzzcLicenseValidityListener` 及具名回传消费者 | IC-DZSY-001；分流与外部边界 |
| 任务 / 缓存 | Consumer `XxlJobHandler#itemCommonJobHandler`、CC 医保初始化适配、`CommonMemoryCacheApiImpl#jobTaxClassifyMemoryList` | IC-COMPEN-001；不据入口存在认定恢复完成 |

## MQ消息路由

CC `MqSendMsgUtil#getRocketMqTemplate` 按 Topic 的 `core_` 前缀选择注入的 `coreBizRocketMQTemplate`，其余选择 `rocketMQTemplate`。这是生产端模板选择；实际 NameServer、监听启用和集群投递须核验部署配置，不能由消费者包名推断。

普通 `syncSend` 捕获发送异常并记录；`syncSendStrict` 有独立的失败处理。该工具不负责统一注册 `afterCommit`，更不能保证消息与 DB 最终一致。

消费者重试以具体实现为准：AutoCrossStoreApplyListener 的异常分支在次数恰为 3 时返回，JzzcLicenseValidityListener 为 4，SalesApplyRejectedFromDzsyListener 为 16；其他次数仍可能抛出。RabbitMQ SAME 配置和死信 TTL 也不构成无限重试或固定完成时限的证明。

## 生命周期索引

| 生命周期文档 | 说明 |
|---|---|
| [datax-erp-dzsy-integration.md](lifecycle/datax-erp-dzsy-integration.md) | FDG 库存、商品级价格和电子首营具名入口导航；独立链路分别核验 |
| [mq-projection-pipeline.md](lifecycle/mq-projection-pipeline.md) | 局部事务回调、Kafka/Redis 投影、重试与任务边界 |

## 规则索引

| 规则编号 | 标题 | 文件 |
|---|---|---|
| IC-TXMQ-001 | 局部事务后回调与发送失败边界 | [rules/IC-TXMQ-001.md](rules/IC-TXMQ-001.md) |
| IC-ESPROJ-001 | Kafka ES 更新事件发送与 Redis 合并消费边界 | [rules/IC-ESPROJ-001.md](rules/IC-ESPROJ-001.md) |
| IC-DATAX-001 | FDG库存双通道配置、SCN字段保护与Service样例 | [rules/IC-DATAX-001.md](rules/IC-DATAX-001.md) |
| IC-RETRY-001 | 按消费者区分重试、阈值吞错与死信配置 | [rules/IC-RETRY-001.md](rules/IC-RETRY-001.md) |
| IC-DZSY-001 | 电子首营按入口分流与双向回传边界 | [rules/IC-DZSY-001.md](rules/IC-DZSY-001.md) |
| IC-COMPEN-001 | XXL-Job 修复任务适配与定时缓存刷新边界 | [rules/IC-COMPEN-001.md](rules/IC-COMPEN-001.md) |

## Kafka Topic 候选导航（未逐项审校）

下表保留既有检索线索，不计作本轮完整 Topic 覆盖；生产者、目标字段、配置加载和实际投影需逐项打开源码确认。已审范围以 IC-ESPROJ-001 及相应业务能力规则为准。

| Topic | ES目标字段 | 生产者 |
|---|---|---|
| `jzzc-item-picture` | 商品图片 | ItemPicSyncListener |
| `jzzc-item-base` | 标品基础信息 | ItemBaseInfoSyncEsListener |
| `jzzc-item-costaccounting` | 成本核算价 | CostAccounting listeners |
| `jzzc-item-shelfstatus` | 上下架状态 | Shelf status listeners |
| `jzzc-item-restrict` | 限购信息 | SyncRestrictToEsListener |
| `jzzc-item-limit` | 限销数据 | ItemLimitSaleListener |
| `jzzc-item-ext` | 扩展字段 | PurchaseRecommendTagListener |
| `jzzc-item-activity-tag` | 活动标签 | Activity tag listeners |
| `jzzc-item-classify-es7` | 分类信息 | ItemClassifyEditListener |
| `jzzc-item-prod-name-es7` | ERP品名 | ItemSyncProdNameListener |
| `jzzc-search-storage-grade` | 库存等级 | Storage grade listeners |
| `jzzc-item-bottomprice` | 底价 | Price listeners |
| `jzzc-item-yibao` | 医保信息 | Medical listeners |
| `jzzc-item-tag` | 商品标签 | Tag listeners |
| `jzzc-item-hys-limit` | 好药师限销 | HysLimitSaleToESListener |
| `jzzc-item-active-limit` | 活动限销 | ItemLimitSaleActiveListener |

## DataX 已审样例

| 链路 | 配置与目标 | 当前边界 |
|---|---|---|
| ERP FDG 库存 | `merchandiseStorageWarehouseSchemaFDG.yml` 经 `merchandiseStorageRepo.yml` 写 `item_warehouse_storage` | Hermes/JDBC 触发；SQL 的 SCN 条件只保护列出的三个更新字段，物理键与并发未验证 |
| 药九九商品级价格 | `SyncMerchandiseLevelPriceToRedisSchema.yml` 经 Service HTTP 调用 `/job/jzt/item/merchandiseLevel/toRedis` | 独立价格链路；配置存在不证明线上加载或 Redis 已更新 |

其他同步表、initdata、Oracle 回写或外围数据流另行定位，不把上述样例扩展为全部 DataX 范围。

## 当前证据与完成边界

2026-09-20 仅按现有已审规则与必要当前源码修正本页导航；规则审校日期分别保留在规则卡和 review.json。版本基线见 [.wiki-state.json](.wiki-state.json)，待执行业务场景见 [生命周期验证矩阵](verification/lifecycle-cases.md)。

源码调用、配置声明、任务返回、消息发送和最终交付分别核验。跨系统完成须取得各投影及外围系统的实际证据；本页不认定运行验收通过。
