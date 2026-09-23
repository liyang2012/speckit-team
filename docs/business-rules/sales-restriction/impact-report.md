# sales-restriction 跨能力影响报告

## 路径统计

| 维度 | 数量 |
|---|---|
| 扫描源文件路径 | 8 |
| 核验行数 | ~2,800 |
| HTTP 入口 | 5 |
| Dubbo API 入口 | 4 |
| MQ Listener | 1 |

## 符号引用

| 符号 | 所属仓库 | 引用方向 |
|---|---|---|
| ItemRestrictApi | jzt-item-cc | 被 item-front-server、订单系统引用 |
| ItemOutBoundLimitApi | jzt-item-cc | 被 jzt-item-web、item-front-server 引用 |
| ItemBackLimitApi | jzt-item-consumer | 仅内部使用（ES 构建、一品多码） |
| ItemStoreLimitSaleApi | jzt-item-cc | 限销核心，被 item-front-server 引用 |
| ItemLimitSaleEsHandler | jzt-item-consumer | 运行时限销校验 |

## 数据表依赖

| 表名 | 操作 | 所属能力 |
|---|---|---|
| item_store_limit_sale | CRUD + MQ | sales-restriction |
| item_bloc_limit_sale | CRUD | sales-restriction |
| item_hys_pharmacist_limit_sale | CRUD | sales-restriction |
| item_active_limit | CRUD | sales-restriction |
| item_restrict | CRUD + MQ | sales-restriction |
| item_restrict_cust | CRUD | sales-restriction |
| item_outbound_limit | CRUD + MQ | sales-restriction |
| item_back_limit | R/insert + MQ | sales-restriction |
| item_store_forbid | CRUD | sales-restriction |

## MQ Topic 依赖

| Topic | 方向 | 消费方 |
|---|---|---|
| item-cc_limit_sale_to_es | 生产→消费 | ItemLimitSaleListener → ES 字段构建 |
| 限购同步 RocketMQ | 生产→消费 | ES 限购字段更新 |
| 出库限制 RocketMQ | 生产→消费 | ES 出库标志更新 |
| 禁退品种 RocketMQ | 生产→消费 | ES 禁退标志更新 |
| 是否有限购 RocketMQ | 生产→消费 | ES hasRestricted 标志 |

## 跨能力依赖

| 依赖能力 | 方向 | 依赖内容 |
|---|---|---|
| multiple-code | 输出 | 限购/出库/禁退均通过 multiPleCodeSyncApi 同步活动品 |
| shelf-status | 关联 | 限销触发 effectiveStatus(2/7)，影响商品可售状态 |
| product-change-audit | 输入 | 限购变更通过 addExamine 触发审核流程 |

## 入口清单

| 入口 | 类型 | 仓库 |
|---|---|---|
| POST /item/limitSale/batchSave | HTTP | jzt-item-web |
| POST /item/limitSale/batchDel | HTTP | jzt-item-web |
| POST /item/bloc/insertOrUpdate | HTTP | jzt-item-web |
| POST /item/hys/syncHysLimitSaleToDB | HTTP | jzt-item-web |
| POST /item/active/limit/addOrUpdate | HTTP | jzt-item-web |
| POST /item/outBoundLimit/batchSave | HTTP | jzt-item-web |
| POST /item/outBoundLimit/batchDel | HTTP | jzt-item-web |
| ItemRestrictApi | Dubbo | jzt-item-cc |
| ItemOutBoundLimitApi | Dubbo | jzt-item-cc |
| ItemStoreLimitSaleApi | Dubbo | jzt-item-cc |
| ItemLimitSaleEsHandler | 内部 | jzt-item-consumer |
| ItemBackLimitApi | 内部 | jzt-item-consumer |
