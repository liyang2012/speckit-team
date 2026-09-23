# engineering-support 影响报告

扫描日期: 2026-06-22

---

## 扫描统计

| 维度 | 数量 |
|---|---|
| 源码路径（paths） | 5 |
| 核心符号（symbols） | 8 |
| 配置文件（configs） | 5 仓库 bootstrap.yml + Nacos |
| 入口（entrypoints） | 5（SpringBoot 入口类） |

---

## 核心符号

| 符号 | 类型 | 职责 |
|---|---|---|
| `ThreadPoolInitialize`（web/cc/consumer） | Class | asyncExecutorPool + thirdItemThreadPool |
| `ExecutorPoolConfig`（consumer） | Class | logExecutor |
| `ThreadPoolUtil`（仅 web） | Class | TtlExecutors 包装 |
| `RunnableWrapper`（仅 front-server） | Class | SkyWalking trace 传播 |
| `Redisson`（5/5） | Config | 分布式锁集群 |
| `ItemBatchApplication` | Class | jzt-item-consumer 启动入口 |
| `AdapterApplication` | Class | jzt-item-web 启动入口 |
| `BaApplication` | Class | jzt-item-cc 启动入口 |

---

## 跨仓库一致性矩阵

| 基础设施 | web | cc | consumer | front-server | front-web |
|---|---|---|---|---|---|
| Redisson | ✅ | ✅ | ✅ | ✅ | ✅ |
| TLog | ✅ | ✅ | ✅ | ✅ | ✅ |
| Sentinel | ✅ | ✅ | ✅ | ✅ | ✅ |
| asyncExecutorPool | ✅ | ✅ | ✅ | — | — |
| thirdItemThreadPool | ✅ | ✅ | ✅ | — | — |
| TTL 包装 | ✅ | ❌ | ❌ | ❌ | ❌ |
| SkyWalking 包装 | ❌ | ❌ | ❌ | ✅ | ❌ |
| XXL-Job | ✅ | ✅ | ✅ | ❌ | ❌ |
| @RestControllerAdvice | ✅ | ❌ | ❌ | ❌ | ✅ |
| 读写分离 | ❌ | ✅ | ❌ | ✅ | ❌ |

---

## 跨能力依赖

| 依赖能力 | 依赖方向 | 依赖内容 |
|---|---|---|
| 所有 16 个能力 | → | 为所有能力提供线程池/锁/追踪/配置/定时任务基础设施 |
| integration-consistency | ↔ | MQ/ES/DataX 运行时依赖 |
