# front-query-operations 影响报告

扫描日期: 2026-06-22

---

## 扫描统计

| 维度 | 数量 |
|---|---|
| 源码路径（paths） | 8 |
| 核心符号（symbols） | 10 |
| 数据库表/索引（tables） | 6 |
| MQ Topic（topics） | 15 |
| 入口（entrypoints） | 23 |

---

## 源码路径

| 仓库 | 路径 | 扫描范围 |
|---|---|---|
| item-front-web | `YjjItemInfoController.java` | 商品详情/列表 HTTP 入口 |
| item-front-server | `ItemDetailInfoDubboImpl.java` | 商品详情 Dubbo |
| item-front-server | `ItemStoreInfoEsServerImpl.java` | ES 商品查询 |
| item-front-server | `ItemStoreInfoMergeServerImpl.java` | 三路并行聚合 |
| item-front-server | `ItemLimitSaleEsHandler.java` | 详情 ES + Redis 两级缓存 |
| jzt-item-consumer | `ItemLimitSaleEsHandler.java` (~1000 行) | 限销 Redis 缓存 consumer 副本 |
| jzt-item-cc | `ItemLimitSaleEsHandler.java` | 限销 Redis 缓存 cc 副本 |
| jzt-item-web | `YjjItemInfoController.java` | Web 层商品入口 |

---

## 核心符号

| 符号 | 类型 | 职责 |
|---|---|---|
| `YjjItemInfoController`（front-web） | Class | 商品详情/列表 HTTP |
| `ItemDetailInfoDubboImpl` | Class | 商品详情 Dubbo |
| `ItemStoreInfoEsServerImpl` | Class | ES 商品查询 |
| `ItemStoreInfoMergeServerImpl` | Class | 三路并行聚合（CompletableFuture） |
| `ItemLimitSaleEsHandler`（3 仓库） | Class | 限销 Redis 两级缓存 |
| `ItemSaleClassifyServiceImpl` | Class | 分类树前台构建 |
| `BrowseRecordsServiceImpl` | Class | 浏览记录 ES 索引 |
| `RunnableWrapper` | Class | SkyWalking trace 传播包装 |
| `ITEMS_KEY` | Redis Key | ES 数据 Redis 镜像缓存 |
| `ITEMS_LIMIT_KEY` | Redis Key | 限销数据 Redis 镜像缓存 |

---

## 数据库表/索引

| 名称 | 类型 | 关联规则 |
|---|---|---|
| ES 商品索引 (`es.itemStoreSearch.index`) | ES | FQ-DETAIL-001, FQ-CACHE-001 |
| ES 分类索引 (`es.itemSaleClassify.index`) | ES | FQ-CLASSIFY-001 |
| ES 浏览记录索引 (`es.itemBrowseRecords.index`) | ES | — |
| `sale_classify` | DB | FQ-CLASSIFY-001 |
| `sale_classify_jsp_ref` | DB | FQ-CLASSIFY-001 |
| `brand_classify` | DB | FQ-CLASSIFY-001 |

---

## 跨能力依赖

| 依赖能力 | 依赖方向 | 依赖内容 |
|---|---|---|
| price | ← | 消费和展示价格（不计算） |
| inventory | ← | 消费库存数据做展示 |
| purchase-restriction | ← | 消费限购步长 |
| sales-restriction | ← | 消费限销结果 |
| risk-control | ← | 消费特控品标记做展示过滤 |
| category-brand-tag | ← | 消费分类树 |
| integration-consistency | ← | 消费 ES/Redis 缓存数据 |
