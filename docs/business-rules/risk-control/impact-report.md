# risk-control 影响报告

扫描日期: 2026-06-22

---

## 扫描统计

| 维度 | 数量 |
|---|---|
| 源码路径（paths） | 5 |
| 核心符号（symbols） | 8 |
| 数据库表（tables） | 17 |
| MQ Topic（topics） | 6 |
| 入口（entrypoints） | 11 |

---

## 核心符号

| 符号 | 类型 | 职责 |
|---|---|---|
| `ItemRiskStrategyApiImpl`（cc + consumer） | Class | 风险品策略管理 |
| `SpecialControlledDrugStrategyApiImpl`（cc + consumer） | Class | 特管药品策略管理 |
| `ItemStoreForbidApi` | Interface | 不可售管理 |
| `ItemGosSaleRestblacklistApi` | Interface | ERP 销售黑名单 |
| `ItemStoreInfoServiceImpl.initSpecialControlDrug` | Method | 前台特控品初始化 |
| `ItemRiskStrategyListener` | Class | 风险策略 MQ 消费 |
| `SpecialControlProcessListener` | Class | 特管药品三源匹配消费 |
| `ItemBlackToNoShareStockListener` | Class | 黑名单联动库存共享 |

---

## 跨能力依赖

| 依赖能力 | 依赖方向 | 依赖内容 |
|---|---|---|
| shelf-status | → | 风控触发下架通过上下架能力执行 |
| sales-restriction | ↔ | 特管药品加入限销表 |
| front-query-operations | → | 特控品标记传递至前台展示过滤 |
| qualification-compliance | ← | 注册证不合规触发不可售 |
| integration-consistency | → | ES/Redis 同步基础设施 |
