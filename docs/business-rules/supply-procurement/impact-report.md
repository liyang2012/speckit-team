# supply-procurement 影响报告

扫描日期: 2026-06-22

---

## 扫描统计

| 维度 | 数量 |
|---|---|
| 源码路径（paths） | 4 |
| 核心符号（symbols） | 8 |
| 数据库表（tables） | 14 |
| MQ Topic（topics） | 7 |
| 入口（entrypoints） | 14 |

---

## 核心符号

| 符号 | 类型 | 职责 |
|---|---|---|
| `SupplyOrderGenerateApiImpl` | Class | 供应订单生成 |
| `SupplyAuditorApiImpl` | Class | 审核人配置与拆单 |
| `SupplyWarehouseApi` | Interface | 供应仓库管理 |
| `SupplyRejectApi` | Interface | 供货拒收 |
| `ItemStoreFreightStrategyApi` | Interface | 运费策略管理 |
| `ItemReturnPlanApi` | Interface | 退库计划 |
| `ItemReturnDetailApi` | Interface | 退库明细 |
| `SupplyOrderToErpListener` | Class | ERP 下单 MQ 消费 |

---

## 跨能力依赖

| 依赖能力 | 依赖方向 | 依赖内容 |
|---|---|---|
| inventory | → | 入库/出库触发库存变更 |
| price | → | 价格变更通知采购中心 |
| integration-consistency | → | MQ/ES 基础设施 |
| category-brand-tag | ← | 经营简码级审核人拆单 |
