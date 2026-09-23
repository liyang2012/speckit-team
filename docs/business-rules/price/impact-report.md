# price 跨能力影响报告

## 路径统计

| 维度 | 数量 |
|---|---|
| 扫描源文件路径 | 12 |
| 核验行数 | ~8,300 |
| Dubbo API 入口 | 12 |
| MQ Listener | 4 |
| DataX 配置 | 1 |

## 符号引用

| 符号 | 所属仓库 | 引用方向 |
|---|---|---|
| SalePriceDubboApi | jzt-item-cc | 被 shelf-status、multiple-code、front-query-operations 引用 |
| CustPriceStrategyApi | jzt-item-cc | 被 ItemStoreInfoApiImpl、ItemStorePriceApiImpl 引用 |
| ItemIndependentPricingApi | jzt-item-cc | 被 CustPriceStrategyApiImpl、ProdPriceStrategyApiImpl 引用 |
| ItemCostAccountingPriceApi | jzt-item-cc | 被 shelf-status 引用（核算成本价监控） |
| CommonCacheApi | jzt-item-cc | 兜底价缓存、价格类型配置缓存、客户策略内存缓存 |
| PriceSourceHighLevelApi | jzt-item-cc | ES 价格策略聚合查询 |

## 数据表依赖

| 表名 | 操作 | 所属能力 |
|---|---|---|
| item_cust_price_strategy | CRUD | price |
| item_cust_prod_price_strategy | CRUD | price |
| item_cust_prod_price_strategy_main | CRUD | price |
| store_bottom_price | CRUD | price |
| item_real_cost_account_price_record | R/insert | price |
| item_daily_price_range | CRUD（UPSERT） | price + multiple-code |
| item_hy_cust_prod_price_strategy | CRUD | price（合营特殊加价） |

## MQ Topic 依赖

| Topic | 方向 | 消费方 |
|---|---|---|
| COST_ACCOUNT_PRICE_SEND | 生产→消费 | CostAccountPriceSendListener（变更记录） |
| COSTACCOUNTINGPRICE_REAL_CHANGE_TOPIC | 生产→消费 | CostAccountingPriceRealChangeListener（下架+钉钉） |
| JZZC_ITEM_EXT (Kafka) | 生产→消费 | ES 同步（价格策略标记） |
| 客户价格策略 RocketMQ | 生产→消费 | CustPriceStrategyListener → ES |
| 商品客户价格策略 RocketMQ | 生产→消费 | CustProdPriceStrategyListener → ES |

## 跨能力依赖

| 依赖能力 | 方向 | 依赖内容 |
|---|---|---|
| multiple-code | 双向 | ItemDailyPriceRangeHandler（一品多码同步价格区间）；multiPleCodeSyncApi.syncItemDailyPriceRange |
| shelf-status | 输出 | CostAccountingPriceRealChangeListener 调用 updateShelfStatus 下架 |
| inventory | 输入 | 涨价监控 queryList 调用 itemStorageApi.selectItemStorageMap 填充库存 |
| product-master-data | 输入 | SalePriceDubboApiImpl 依赖 ItemStoreInfoEsApi 获取 ES 数据 |
| product-admission | 输入 | 申码成功后触发 PRICE-001 价格同步 |

## 入口清单

| 入口 | 类型 | 仓库 |
|---|---|---|
| SalePriceDubboApi | Dubbo | jzt-item-cc |
| ItemIndependentPricingApi | Dubbo | jzt-item-cc |
| CustPriceStrategyApi | Dubbo | jzt-item-cc |
| ProdPriceStrategyApi | Dubbo | jzt-item-cc |
| ProdPriceStrategyMainApi | Dubbo | jzt-item-cc |
| ItemStorePriceApi | Dubbo | jzt-item-cc |
| ItemStorePriceV2Api | Dubbo | jzt-item-cc |
| ItemOpenPriceStrategyApi | Dubbo | jzt-item-cc |
| OpenPlatformPriceApi | Dubbo | jzt-item-cc |
| ErpNewPriceApi | Dubbo | jzt-item-cc |
| ItemCostAccountPriceApi | Dubbo | jzt-item-cc |
| InitPriceStrategyApi | Dubbo | jzt-item-cc |
| ItemPriceTrustListener | MQ | jzt-item-consumer |
| CustPriceStrategyListener | MQ | jzt-item-consumer |
| CustProdPriceStrategyListener | MQ | jzt-item-consumer |
| ErpNewPriceStrategyListener | MQ | jzt-item-consumer |
| CostAccountPriceSendListener | MQ | jzt-item-consumer |
| CostAccountingPriceRealChangeListener | MQ | jzt-item-consumer |
| NewPriceSchema.yml | DataX | datax-item-erp |
