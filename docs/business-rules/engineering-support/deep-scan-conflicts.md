# engineering-support 深度扫描复核

## 当前纠正（2026-09-19）

- DSC-ES-001：已读的是五份具名线程池配置/工具样例。Consumer ThreadPoolInitialize中有thirdItemThreadPool与asyncExecutorPool，CC ExecutorPoolConfig定义logExecutor；不能由旧grep汇总推出五仓统一三池职责或全部@Async调用。具体参数和拒绝策略见[ES-THREADPOOL-001](rules/ES-THREADPOOL-001.md)。
- DSC-ES-002/003：Web ThreadPoolUtil使用TtlExecutors、CC同名工具没有该包装，front-server AsyncUtil在提交前包装RunnableWrapper。结论仅限这些文件；“只有某仓包装”“其他仓全部丢上下文/trace”未做全库调用和运行证明，不作为现存已确认缺陷。相关边界保留为deferred Gap，待按实际调用测试。
- DSC-ES-004：当前声明证据是Consumer、Web、CC、front-server四份RedissonConfig，不能继续写5/5完全一致；两处锁调用的等待/租期、异常和解锁条件分别维护，见[ES-REDISLOCK-001](rules/ES-REDISLOCK-001.md)。锁不证明跨DB/ES/Redis一致。
- 历史“9节完整性”表不是当前全库验收。Nacos内容/容错、内部starter、监控与trace生效需配置或运行证据；六卡已收窄为具名样例。本能力当前没有confirmed代码缺陷，risk-review为空并不代表所有运行风险已排除。

## 历史使用边界

下列为2026-06-22原始快照，全文保留以追溯旧结论。其open/resolved、P0/P2、OK、路径与行号均不作为当前状态或发布验收；当前事实以规则卡、四维assessment及其代码证据为准，当前处置见gap-review/risk-review。历史文档错误的纠正没有被等同于业务代码修复。

## 原始记录存档（2026-06-22，已被上述复核替代）

> # engineering-support 深度扫描冲突与发现
>
> 扫描日期: 2026-06-22
> 扫描范围: 基础设施层跨仓差异（线程池/锁/追踪）
>
> ---
>
> ## DSC-ES-001: 线程池三池模式跨仓分布
>
> **状态**: `resolved`
> **优先级**: P0
> **影响范围**: 异步执行一致性
>
> **发现**:
> - `asyncExecutorPool`：jzt-item-web（ThreadPoolInitialize L33）+ jzt-item-cc（L31）+ jzt-item-consumer（L31）
> - `thirdItemThreadPool`：jzt-item-web（L21）+ jzt-item-cc（L19）+ jzt-item-consumer（L19）
> - `logExecutor`：jzt-item-consumer（ExecutorPoolConfig L14）
> - `@Async` 使用确认：asyncExecutorPool（ZipUploadServiceImpl, ItemValidityApiImpl, ItemStoreInfoEsApiImpl, ItemStoreForbidApiImpl）, thirdItemThreadPool（ThirdItemAsyncService, ItemChangeLogAsyncService）, logExecutor（SpecialControlledDrugStrategyLogServiceImpl）
>
> **源码证据**: 多仓库 grep 确认 25+ 匹配。
>
> ---
>
> ## DSC-ES-002: TTL 传播仅 jzt-item-web 包装
>
> **状态**: `open`
> **优先级**: P2
> **影响范围**: 跨线程上下文传播
>
> **发现**:
> - `ThreadPoolUtil` 包装 `TtlExecutors` 仅在 jzt-item-web 中
> - 其他仓库（jzt-item-cc、jzt-item-consumer）使用原始线程池，未包装 TTL
> - 可能导致跨线程场景下 ThreadLocal 变量丢失
>
> **源码证据**: README 跨仓库一致性表。
>
> ---
>
> ## DSC-ES-003: SkyWalking trace 仅 item-front-server 包装
>
> **状态**: `open`
> **优先级**: P2
> **影响范围**: 分布式追踪完整性
>
> **发现**:
> - `RunnableWrapper` 仅在 item-front-server 中使用（`ItemStoreInfoMergeServerImpl`）
> - 其他仓库的异步任务未包装 SkyWalking trace
> - 可能导致跨线程追踪链路断裂
>
> **源码证据**: grep 确认 `RunnableWrapper` 仅在 item-front-server 出现。
>
> ---
>
> ## DSC-ES-004: Redisson 配置 5/5 一致
>
> **状态**: `resolved`
> **优先级**: P0
> **影响范围**: 分布式锁一致性
>
> **发现**: 5 个仓库的 Redisson 配置完全一致，lockWatchdogTimeout=30s，使用集群模式。
>
> ---
>
> ## 规则卡 9 节完整性
>
> | 节 | 状态 | 备注 |
> |---|---|---|
> | 规则定义 | OK | 6 条规则均有明确定义 |
> | 触发条件 | OK | 基础设施触发条件完整 |
> | 前置校验 | OK | 配置中心/锁/追踪前置已覆盖 |
> | 执行步骤 | OK | 启动序列/线程池/锁执行链路清晰 |
> | 后置副作用 | OK | 监控/日志/定时任务已覆盖 |
> | 异常处理 | OK | 全局异常处理（@RestControllerAdvice）已覆盖 |
> | 并发控制 | OK | Redisson + 三池模式 |
> | 幂等性 | OK | 基础设施层不涉及业务幂等 |
> | 数据一致性 | PARTIAL | TTL/SkyWalking 跨仓差异 |
