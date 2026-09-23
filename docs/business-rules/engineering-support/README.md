# 工程与运行支撑（Engineering Support）

## 能力边界

工程与运行支撑覆盖 5 个 Java 仓库共享的基础设施和工程约定，为所有业务能力提供运行底座。

### 包含

| 子领域 | 范围 |
|---|---|
| 应用启动与配置管理 | SpringBoot 入口类、Nacos 配置中心、Profile 管理、@RefreshScope 动态刷新、共享配置 |
| 线程池与异步执行 | 三池模式（asyncExecutorPool / thirdItemThreadPool / logExecutor）、CompletableFuture 异步、ThreadPoolUtil 静态池 |
| 分布式锁 | Redisson 集群模式、RLock tryLock 约定、lockWatchdogTimeout |
| 分布式追踪 | TLog Dubbo/Feign/Web/MQ 全链路、Logback AspectLogbackEncoder、MQ trace ID 传播 |
| 定时任务 | XXL-Job 配置与 handler 分发（108 个 handler）、通用批处理 itemCommonJobHandler |
| 流控与熔断 | Sentinel 框架级集成（Dubbo 适配器 + Nacos 规则源）、RRateLimiter 频率控制 |
| 监控与可观测性 | SpringBoot Actuator + Prometheus + wotu-actuator、Dubbo 线程池指标 |
| 数据源与连接池 | HikariCP + baomidou dynamic-datasource、ClickHouse 独立数据源、Redis 双集群 |
| 日志 | Logback 多 profile（dev/prod/stress）、TLog 集成、结构化日志 |
| 全局异常处理 | @RestControllerAdvice（仅 web 层项目） |
| 构建 | Gradle 多模块、依赖管理 |

### 排除

| 排除项 | 归属 |
|---|---|
| MQ 消息的业务处理逻辑 | integration-consistency 或各业务能力域 |
| Dubbo API 的业务实现 | 各业务能力域 |
| ES/Redis 的业务投影规则 | integration-consistency |
| 具体业务的 XXL-Job handler 逻辑 | 各对应能力域（如 inventory、shelf-status） |

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现线程池耗尽、锁冲突、配置推送失败或中间件故障时，升级至商品中心技术负责人与基础架构运维组`


责任核验（2026-09-19）：原登记团队未找到可核实的指派记录，保留在全库治理原始基线与责任核验清单；不将代理源码审校等同于团队责任确认。实际审校者见 review.json。
## 系统入口

| 入口类型 | 类/文件 | 仓库 |
|---|---|---|
| SpringBoot 入口 | `ItemBatchApplication` | jzt-item-consumer |
| SpringBoot 入口 | `AdapterApplication` | jzt-item-web |
| SpringBoot 入口 | `BaApplication` | jzt-item-cc |
| SpringBoot 入口 | `ItemFrontServerApplication` | item-front-server |
| SpringBoot 入口 | `ItemFrontWebApplication` | item-front-web |

## 数据流架构

```
                        Nacos 配置中心
                  ┌──────────────────────┐
                  │ infrastructure.yml    │ (共享，refresh: false)
                  │ wotu-framework.yml    │ (共享，refresh: false)
                  │ app-name.yml          │ (应用独立，支持动态刷新)
                  └──────────┬───────────┘
                             │ bootstrap.yml 拉取
              ┌──────────────┼──────────────────┐
              ▼              ▼                  ▼
        ┌──────────┐  ┌──────────┐       ┌──────────────┐
        │ consumer  │  │ web/cc   │       │ front-server │
        │(batch)    │  │(web+dubbo│       │  /front-web  │
        └─────┬─────┘  └────┬─────┘       └──────┬───────┘
              │              │                    │
   ┌──────────┼──────────────┼────────────────────┼──────────┐
   │                    基础设施层                           │
   │                                                        │
   │ 线程池: asyncExecutorPool / thirdItemThreadPool /      │
   │         logExecutor / ThreadPoolUtil(static)            │
   │                                                        │
   │ 分布式锁: Redisson cluster (lockWatchdogTimeout=30s)   │
   │                                                        │
   │ 追踪: TLog (Dubbo+Feign+Web+MQ) + Logback MDC         │
   │                                                        │
   │ 监控: Actuator + Prometheus + wotu-actuator            │
   │                                                        │
   │ 流控: Sentinel (Dubbo adapter + Nacos datasource)      │
   │                                                        │
   │ 定时: XXL-Job (108 handlers: cc 70 + web 20 + 18)     │
   │                                                        │
   │ 数据源: HikariCP + dynamic-datasource + ClickHouse     │
   └────────────────────────────────────────────────────────┘
```

## 跨仓库一致性

| 基础设施 | 一致性 | 差异 |
|---|---|---|
| Redisson 配置 | 5/5 一致 | 无 |
| TLog logback 集成 | 5/5 一致 | 无 |
| Sentinel 依赖 | 5/5 一致 | 无代码级使用，纯框架级 |
| 线程池参数 | 4/5 一致 | item-front-web 仅有 RocketMQ 内联池 |
| TTL 传播 | 仅 jzt-item-web | ThreadPoolUtil 包装 TtlExecutors，其他仓库未包装 |
| SkyWalking trace | 仅 item-front-server | RunnableWrapper 包装异步任务 |
| @RestControllerAdvice | 仅 web 层 | jzt-item-web + item-front-web |
| XXL-Job | 3/5 配置 | front-server 和 front-web 未登记 XXL-Job 配置；front-server 另有 `@Scheduled` 缓存刷新声明，实际调度运行未验证 |
| 数据源读写分离 | 3/5 启用 | jzt-item-cc (master/read/write)、item-front-server (master/read/realWrite) |

## 规则索引

| 规则编号 | 规则名称 | 状态 |
|---|---|---|
| [ES-THREADPOOL-001](rules/ES-THREADPOOL-001.md) | 线程池三池模式与异步执行约定 | 有效 |
| [ES-REDISLOCK-001](rules/ES-REDISLOCK-001.md) | Redisson 分布式锁集群模式与 tryLock 约定 | 有效 |
| [ES-TLOG-001](rules/ES-TLOG-001.md) | TLog 分布式追踪全链路集成 | 有效 |
| [ES-NACOS-001](rules/ES-NACOS-001.md) | Nacos 配置中心集成与动态刷新 | 有效 |
| [ES-ACTUATOR-001](rules/ES-ACTUATOR-001.md) | SpringBoot Actuator 健康检查与 Prometheus 指标 | 有效 |
| [ES-SENTINEL-001](rules/ES-SENTINEL-001.md) | Sentinel 流控熔断框架级集成 | 有效 |

## 生命周期索引

| 生命周期 | 说明 |
|---|---|
| [应用启动与配置管理](lifecycle/app-startup-config.md) | SpringBoot + Nacos 配置中心启动序列与动态刷新机制 |
| [监控、可观测性与定时任务](lifecycle/monitoring-observability.md) | Actuator + TLog + XXL-Job + Sentinel 四层可观测性 |

> **阻塞备注（重生成 run qoder-regenerate-20260622，已解除）**
>
> ~~ItemStoreInfoApiImpl.java evidence_drift~~：人工确认业务行为无变化，baseline hash 已更新。
