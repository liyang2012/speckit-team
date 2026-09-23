# integration-consistency 深度扫描复核

## 当前纠正（2026-09-19）

- DSC-IC-001：普通MqSendMsgUtil按topic前缀选集群是已核验路由行为；旧128/core25/nocore103是历史计数，不是当前全量消费可靠性证明。普通syncSend可吞发送异常，与严格发送方法分别处理。
- DSC-IC-002：EsCommonOptionServiceImpl是已读Kafka投影发送样例，不是已证明的全库唯一入口。Kafka发送尝试、Redis消费与ES落地分别取证；Redis UPDATE去null、局部锁/TTL和异常吞错见[IC-ESPROJ-001](rules/IC-ESPROJ-001.md)。
- DSC-IC-003：四个具名afterCommit样例有条件注册，其中注册证样例可能直接RPC，不能推导所有跨系统通知都在事务后。提交后发送失败不能回滚已提交DB，普通发送和局部回调有吞错；旧“保证最终一致性”结论已撤销，见[IC-TXMQ-001](rules/IC-TXMQ-001.md)。
- DSC-IC-004：重试按具体消费者及精确次数分支核验，次数不同不等于偏离统一业务标准。AutoCross异常在reconsumeTimes==3时告警返回，其余重抛；电子首营样例另有3/4/16。Rabbit SAME与死信TTL配置不独自证明次数或交付。见[IC-RETRY-001](rules/IC-RETRY-001.md)及[IC-DZSY-001](rules/IC-DZSY-001.md)。
- DSC-IC-005：当前只核验FDG库存Hermes/JDBC配置及药九九价格HTTP样例。FDG直接条件upsert DB，价格Service是独立HTTP连接；cron并不保证8分钟内完成，不把双通道推广到历史37+表。SCN只保护SQL列出的字段，见[IC-DATAX-001](rules/IC-DATAX-001.md)。
- 历史“67+Job补偿修复、全部单线程/原子/一致”不构成验收。空任务参数可能返回成功，清缓存后加载失败可留空；必须定位业务对应补偿并取运行证据，见[IC-COMPEN-001](rules/IC-COMPEN-001.md)。已确认源码路径的风险正式登记，尚未验证外围投影或整改完成。

## 历史使用边界

下列为2026-06-22原始快照，全文保留以追溯旧结论。其open/resolved、P0/P2、OK、路径与行号均不作为当前状态或发布验收；当前事实以规则卡、四维assessment及其代码证据为准，当前处置见gap-review/risk-review。历史文档错误的纠正没有被等同于业务代码修复。

## 原始记录存档（2026-06-22，已被上述复核替代）

> # integration-consistency 深度扫描冲突与发现
>
> 扫描日期: 2026-06-22
> 扫描范围: 128 listener 抽样验证、37+ DataX 表配置、事务后 MQ 发送模式
>
> ---
>
> ## DSC-IC-001: 128 个 RocketMQ 消费者的 core/nocore 分离策略
>
> **状态**: `resolved`
> **优先级**: P0
> **影响范围**: MQ 消费可靠性
>
> **发现**:
> - core（25 个）：使用独立 NameServer（`coreBizRocketMQTemplate`），topic 以 `core_` 前缀
> - nocore（103 个）：使用默认 NameServer（`rocketMQTemplate`）
> - `MqSendMsgUtil.send()` 路由逻辑：topic.startsWith("core_") → core 集群，其他 → 默认集群
> - 关键路径 listener（如 HasRestrictedListener）已确认使用 core NameServer
>
> **源码证据**: 多仓库 grep 确认 core/nocore 分离策略一致。
>
> ---
>
> ## DSC-IC-002: EsCommonOptionServiceImpl Kafka→ES 投影统一入口
>
> **状态**: `resolved`
> **优先级**: P0
> **影响范围**: ES 投影一致性
>
> **发现**:
> - `EsCommonOptionServiceImpl`（jzt-item-cc, L69）作为 Kafka→ES 投影的统一发送入口
> - 16+ Kafka topic 驱动 ES 索引部分更新
> - 每个 topic 对应特定的 ES 字段更新，避免了全文档覆盖
>
> **源码证据**: `jzt-item-cc/.../EsCommonOptionServiceImpl.java` L69
>
> ---
>
> ## DSC-IC-003: TransactionSynchronizationManager.afterCommit() 模式
>
> **状态**: `resolved`
> **优先级**: P0
> **影响范围**: 事务后 MQ 发送一致性
>
> **发现**: README 声明的 `TransactionSynchronizationManager.afterCommit()` 模式确保 DB 事务成功后才发 MQ。这是标准的 Spring 事务后回调模式，保证了最终一致性。
>
> ---
>
> ## DSC-IC-004: 128 listener 抽样验证——最大重试次数不一致
>
> **状态**: `open`
> **优先级**: P2
> **影响范围**: MQ 消费可靠性
>
> **发现**:
> - 已验证的 listener 最大重试次数：
>   - SyncRestrictToEsListener: 16 次
>   - HasRestrictedListener: 3 次（异常低）
>   - ItemTagRefByRuleListener: 16 次
>   - ItemSalesTaskToEsListener: 16 次
>   - MarketUpdateShelfStatusListener: 16 次
> - HasRestrictedListener 的 3 次明显偏离标准
>
> **风险**: 重试次数不一致可能导致部分投影在异常场景下丢失。
>
> ---
>
> ## DSC-IC-005: DataX Hermes CDC + JDBC 兜底双通道
>
> **状态**: `resolved`
> **优先级**: P0
> **影响范围**: ERP 数据同步可靠性
>
> **发现**: README 声明的 37+ 表同步通过 Hermes CDC 增量 + JDBC 定时全量（8min）双通道执行。ScheduleController 提供 HTTP 入口供 DataX 调用。
>
> ---
>
> ## 规则卡 9 节完整性
>
> | 节 | 状态 | 备注 |
> |---|---|---|
> | 规则定义 | OK | 6 条规则均有明确定义 |
> | 触发条件 | OK | MQ/Kafka/DataX/XXL-Job 触发条件完整 |
> | 前置校验 | OK | core/nocore 分离、事务后发送已覆盖 |
> | 执行步骤 | OK | 双通道同步、128 listener 投影链路清晰 |
> | 后置副作用 | OK | ES/Redis/DZSY/ERP 投影已覆盖 |
> | 异常处理 | PARTIAL | 重试次数不一致，部分 listener 无死信队列 |
> | 并发控制 | OK | 单线程消费者 + Redis Lua 原子操作 |
> | 幂等性 | PARTIAL | 依赖各 listener 自行实现 |
> | 数据一致性 | OK | 双通道 + 67+ XXL-Job 补偿修复 |
