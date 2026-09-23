# integration-consistency 影响报告

扫描日期: 2026-06-22

---

## 扫描统计

| 维度 | 数量 |
|---|---|
| 源码路径（paths） | 6 |
| 核心符号（symbols） | 8 |
| 数据库表（tables） | 37+（DataX 同步表） |
| MQ Topic（topics） | 168+（128 RocketMQ + 40 RabbitMQ） |
| 入口（entrypoints） | 10+ |

---

## 核心符号

| 符号 | 类型 | 职责 |
|---|---|---|
| `EsCommonOptionServiceImpl` | Class | Kafka→ES 投影统一发送 |
| `MqSendMsgUtil` | Class | MQ 发送路由（core/nocore） |
| `TransactionSynchronizationManager.afterCommit` | Spring | 事务后 MQ 发送 |
| `ScheduleController` | Class | DataX HTTP 服务入口 |
| `OutApiController` | Class | ERP AMS 回调 |
| `HysKafkaConsumer` | Class | HYS 限销 Kafka 消费 |
| `itemCommonJobHandler` | XXL-Job | 通用批处理 handler |
| `XxlJobHandler` | Class | 67+ XXL-Job handler 分发 |

---

## 跨能力依赖

| 依赖能力 | 依赖方向 | 依赖内容 |
|---|---|---|
| 所有 16 个能力 | ↔ | 为所有能力提供 MQ/ES/Redis/DataX 基础设施 |
| engineering-support | ← | 线程池、分布式锁、追踪基础设施 |
| front-query-operations | → | ES/Redis 缓存写入和维护 |
