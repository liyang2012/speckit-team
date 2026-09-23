# inventory 反向影响索引报告

- schema_version: 1
- wiki_revision: 5
- paths: 12
- symbols: 35
- tables: 18
- topics: 8
- entrypoints: 10
- external_rules: 0
- unmapped_signals: 0

## 未映射信号

- 无。

## 跨能力规则依赖

- 无。

## 跨能力数据依赖

| 依赖方向 | 本能力组件 | 外部能力 | 依赖类型 |
|---|---|---|---|
| 入向 | `ItemAmsStorageSyncEventHandler` ← Kafka/AMS | ERP 系统 | Kafka 消费 |
| 出向 | `item-cc_storage_to_redis` MQ → Redis | 缓存层 | MQ 消息 |
| 入向 | `item_jzzcerp_storage_price` ← 未知入口 | 电商 ERP 系统 | DataX/Kafka 同步 |
| 出向 | 库存变化触发自动下架 | shelf-status | 业务事件 |
| 双向 | 库存共享策略 | 限销能力 | 禁止共享判定 |
