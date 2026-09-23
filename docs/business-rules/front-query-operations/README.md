# 前台查询与商品运营（front-query-operations）

## 能力边界

本能力覆盖商品域中面向终端用户（PC端、APP端）的商品查询、展示、运营相关的全部业务规则。包括：

- **商品详情聚合**：PC/APP商品详情页多数据源并行加载与组装
- **ES商品查询**：JestClient(V1)/RestHighLevelClient(V2) 两级ES查询，V1→V2灰度切换
- **Redis两级缓存**：ES数据Redis镜像缓存（ITEMS_KEY / ITEMS_LIMIT_KEY），内存缓存（ConcurrentMap + RabbitMQ fanout同步）
- **分类树展示**：销售分类（平台级/店铺级）、品牌分类、经营简码分类的前台展示树构建
- **价格展示**：零售价、销售价、活动价、毛利率计算与展示
- **库存展示**：库存等级展示策略、跨区域发货备注、三方/合营库存差异处理
- **营销活动组装**：活动标签、活动价格、活动品售罄判定
- **访问频率控制**：PC/APP商品详情访问频率限制（日限+分钟限+滑块解锁）
- **商品关注与降价通知**：关注/取消关注、降价短信通知
- **证照下载**：电子首营(DZSY)下载、厂家证照邮件发送
- **批量采购**：Excel导入智能匹配、价格比较规则设置

### 排除边界

- 价格计算策略本身属于 `price` 能力（本能力仅消费和展示价格）
- 库存同步规则属于 `inventory` 能力（本能力仅消费库存数据做展示）
- 限购/限销规则判定属于 `purchase-restriction` / `sales-restriction` 能力（本能力仅展示结果）
- 关键词搜索排序属于搜索中心（jzt-item-web/jzt-item-cc ES搜索层），本能力从已解析的 itemStoreId 列表开始
- 风控特控品检测属于 `risk-control` 能力（本能力仅消费特控品标记做展示过滤）

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现前台商品详情或列表查询大面积慢查、缓存击穿或可售展示不一致时，升级至商品中心技术负责人`


责任核验（2026-09-19）：原登记团队未找到可核实的指派记录，保留在全库治理原始基线与责任核验清单；不将代理源码审校等同于团队责任确认。实际审校者见 review.json。
## 系统架构

```
搜索中心 (jzt-item-web/jzt-item-cc)
    │ (关键词搜索 → itemStoreId列表)
    ▼
item-front-web (BFF层)
    │ (HTTP Controller，无DB直连)
    │ Dubbo调用
    ▼
item-front-server (聚合层)
    │
    ├── ES查询层 (JestClient / ES8 V2)
    │   ├── ItemStoreInfoEsServerImpl → 商品ES索引
    │   ├── ItemSaleClassifyServiceImpl → 分类ES索引
    │   ├── ItemLimitSaleEsHandler → 详情ES + Redis两级缓存
    │   └── BrowseRecordsServiceImpl → 浏览记录ES索引
    │
    ├── 内存缓存层 (ConcurrentMap + @PostConstruct + MQ同步)
    │   ├── 门店标记、分公司信息、默认IO/OU
    │   ├── 门店价格类型配置
    │   ├── 客户价格策略
    │   ├── 合营加价策略
    │   ├── 客户证照参照表 (Guava Table)
    │   ├── 字典项
    │   └── 平台分类树
    │
    ├── Redis缓存层
    │   ├── ITEMS_KEY / ITEMS_LIMIT_KEY (ES数据镜像)
    │   ├── 门店→商品映射
    │   ├── 分类树、详情缓存
    │   └── 库存数据 (Lua脚本原子操作)
    │
    ├── 并行聚合层 (CompletableFuture)
    │   ├── futureOne: 库存 + 限购步长 + 有效期
    │   ├── futureTwo: 价格 (B2B/ZYT/开放平台)
    │   └── futureThree: 图片 + 截单时间 + 标签 + 分类
    │
    └── Dubbo输出 (31+接口)
```

## 系统入口

| 类型 | 入口 | 位置 |
|---|---|---|
| HTTP Controller | `YjjItemInfoController` (商品详情/列表) | item-front-web |
| HTTP Controller | `SaleClassifyController` (分类查询) | item-front-web |
| HTTP Controller | `JspClassifyController` (经营简码分类) | item-front-web |
| HTTP Controller | `ItemUserAttentionController` (关注收藏) | item-front-web |
| HTTP Controller | `SlipValidateController` (滑块验证) | item-front-web |
| HTTP Controller | `DownloadItemController` (证照下载) | item-front-web |
| HTTP Controller | `IntelligentProcurementController` (智能采购) | item-front-web |
| HTTP Controller | `InnerApiController` (内部API/诊所集成) | item-front-web |
| HTTP Controller | `OutApiController` (外部API/运费查询) | item-front-web |
| HTTP Controller | `ScheduleController` (定时任务入口) | item-front-web |
| Dubbo API | `ItemDetailInfoDubbo` (商品详情) | item-front-server |
| Dubbo API | `ItemStoreInfoEsDubbo` (ES商品查询) | item-front-server |
| Dubbo API | `ItemSaleClassifyDubbo` (分类树) | item-front-server |
| Dubbo API | `JspClassifyDubbo` (经营简码分类) | item-front-server |
| Dubbo API | `SalePriceDubbo` (销售价格) | item-front-server |
| Dubbo API | `ItemStorageDubbo` / `ItemStorageStrategyDubbo` (库存) | item-front-server |
| Dubbo API | `LimitSaleDubbo` (限销) | item-front-server |
| Dubbo API | `ItemRestrictDubbo` (限购步长) | item-front-server |
| Dubbo API | `CommonCacheDubbo` (缓存查询) | item-front-server |
| Dubbo API | `ItemBaseInfoDubbo` (标品信息) | item-front-server |
| Dubbo API | `PreSellDubbo` (预售) | item-front-server |
| Dubbo API | `PayOnlineConfigDubbo` (在线支付) | item-front-server |
| Dubbo API | `CustJspLicenseRefDubbo` (客户证照) | item-front-server |

## 核心数据表/索引

| 名称 | 类型 | 用途 |
|---|---|---|
| ES商品索引 (`es.itemStoreSearch.index`) | ES | 商品列表查询、详情数据 |
| ES分类索引 (`es.itemSaleClassify.index`) | ES | 销售分类树查询 |
| ES浏览记录索引 (`es.itemBrowseRecords.index`) | ES | 浏览历史分页查询 |
| `sale_classify` | DB | 销售分类树原始数据 |
| `sale_classify_jsp_ref` | DB | 商品-分类关联 |
| `brand_classify` | DB | 品牌分类 |

## 生命周期索引

| 生命周期 | 文件 |
|---|---|
| 商品详情多源聚合 | [lifecycle/item-detail-assembly.md](lifecycle/item-detail-assembly.md) |
| 查询缓存策略与频率控制 | [lifecycle/query-cache-strategy.md](lifecycle/query-cache-strategy.md) |

## 规则索引

| 规则编号 | 标题 | 文件 |
|---|---|---|
| FQ-DETAIL-001 | 商品详情多源并行聚合 | [rules/FQ-DETAIL-001.md](rules/FQ-DETAIL-001.md) |
| FQ-CACHE-001 | ES数据Redis两级缓存策略 | [rules/FQ-CACHE-001.md](rules/FQ-CACHE-001.md) |
| FQ-CLASSIFY-001 | 销售分类树递归构建与多级缓存 | [rules/FQ-CLASSIFY-001.md](rules/FQ-CLASSIFY-001.md) |
| FQ-RATE-001 | PC/APP访问频率控制与滑块解锁 | [rules/FQ-RATE-001.md](rules/FQ-RATE-001.md) |
| FQ-PRICE-001 | 前台价格展示与毛利率计算 | [rules/FQ-PRICE-001.md](rules/FQ-PRICE-001.md) |
| FQ-ACTIVE-001 | 活动标签与折扣价格组装 | [rules/FQ-ACTIVE-001.md](rules/FQ-ACTIVE-001.md) |

## MQ Topic 清单

| Topic | 方向 | 用途 |
|---|---|---|
| `item-front-server_browse-records-sync-beacon` | RocketMQ 生产 | 浏览记录同步至灯塔系统 |
| `core_item-front-server_third-storage-redis-sync-db` | RocketMQ 消费 | 三方库存Redis→DB同步 |
| `core_item-front-server_third-storage-db-sync-redis` | RocketMQ 消费 | 三方库存DB→Redis同步 |
| `item-cc_third_storage_change` | RocketMQ 消费 | 三方库存变更事件 |
| `core_item-front-server_hy-storage-redis-sync-db` | RocketMQ 消费 | 合营库存Redis→DB同步 |
| `core_item-front-server_hy-storage-db-sync-redis` | RocketMQ 消费 | 合营库存DB→Redis同步 |
| `jzzc-item-browse` | Kafka 生产 | 浏览记录写入ES |
| `item-front_download-item-topic` | RocketMQ 生产 | 商品下载任务 |
| `item_store_freight_stratery_to_redis_fanout_exchange` | RabbitMQ Fanout | 运费策略广播至Redis |
| `item_store_priceType_config_to_memory_fanout_exchange` | RabbitMQ Fanout | 价格类型配置广播至内存 |
| `item_store_flag_to_memory_fanout_exchange` | RabbitMQ Fanout | 门店标记广播至内存 |
| `item_branch_relation_cust_to_memory_fanout_exchange` | RabbitMQ Fanout | 分公司客户关系广播至内存 |
| `item_cust_price_strategy_to_memory_fanout_exchange` | RabbitMQ Fanout | 客户价格策略广播至内存 |
| `item_join_round_add_price_to_memory_fanout_exchange` | RabbitMQ Fanout | 合营四舍五入加价广播至内存 |
| `item_medical_store_black_setting_exchange` | RabbitMQ Fanout | 医保门店黑名单广播至内存 |
