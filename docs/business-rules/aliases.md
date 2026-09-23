# 业务规则导航与别名索引

本文档把业务口径映射到当前已确认的代码入口、字段、消息、DataX 配置路径和推荐查询词。它属于 `business-wiki` 的导航层，用于缩小 GitNexus、源码和配置检索范围；不能直接作为业务规则结论来源。

维护原则：

- 业务词必须写成人平时会问的说法，例如“合营申码”。
- 每个已确认业务词至少绑定一个真实入口符号、接口、字段、消息或配置路径。
- 不确定的业务词只放入“待确认业务词”，不得硬写成已确认映射。
- 本索引只负责定位候选；规则卡、生命周期和验证矩阵仍必须以当前代码或配置复核结果为准。
- 修改 Java 源码导致索引过期时，在对应仓库执行 `gitnexus analyze --pdg`；单纯导航词修订不自动重扫代码或生成向量。
- 修改 DataX 映射后，至少用 `rg` 复核 repo、schema、datasource、listener 和路径是否仍存在。

## 使用方式

1. 先按业务词在本文档中定位所属能力、涉及仓库和候选入口。
2. Java 跨仓链路优先用 `repo="@item-domain"` 查询，再对具体符号执行 `context` 或 `impact`。
3. DataX 链路先用本文档路径定位配置，再继续追 `load: service`、Kafka、RabbitMQ、ES 或 Redis 的真实下游。
4. 打开源码或 YAML 复核条件、字段、顺序、异常和补偿后，才能把事实写入规则卡、生命周期和验证矩阵。

## 业务能力映射

| 业务词组 | 归属业务能力 | 当前状态 | 主要仓库 |
|---|---|---|---|
| 申码、合营申码、合营首营申请、合营快速申码、自动跨店申码 | 商品准入与申码 | 已确认导航 | `jzt-item-web`、`jzt-item-cc`、`jzt-item-consumer` |
| 三方申码、三方商品创建申码、三方失败重提、三方申码库存/价格同步 | 商品准入与申码 | 已确认导航 | `jzt-item-web`、`jzt-item-cc`、`jzt-item-consumer` |
| 一品多码、活动品、裂变品、复制品 | 一品多码 | 已确认导航，限一品多码语境 | `jzt-item-consumer` |
| 营销活动商品仅调价、活动商品、活动价格与供应商隐藏局部更新、活动搜索轻量刷新 | 一品多码 | 仅调价入口见 MC-ACT-001；不将所有价格或展示状态归入本能力 | `jzt-item-consumer` |
| 搜索中心标品查询、YJJ 标品聚合、按商品名品牌查标品、门店商品关联 YJJ 查询、批量新品标品查询 | 标品与商品主数据 | 已确认导航 | `jzt-item-cc` |
| 商品详情、前台详情页、前台商品查询、前台价格展示、前台价格库存展示、毛利率、前台限销规则 | 前台查询与商品运营 | 已确认导航，入口见FQ规则 | `item-front-server`、`item-front-web` |
| 事务提交、事务提交后发消息、事务消息、商品增量同步、价格库存同步、三方库存同步、ERP 商品同步 | 集成与数据一致性 | 已确认导航 | `datax-item-yjj`、`datax-item-erp` |
| 医保配置、医保价、医保价格、医保分类、医保区域、医保店铺黑名单 | 医保 | 已确认导航 | `jzt-item-web`、`jzt-item-cc`、`jzt-item-consumer`、`item-front-server` |
| 上下架、下架、申请上架、上架前校验、自动上架、自动下架、不可上架原因、单日下架上限、核算成本价上架校验 | 上下架与可售状态 | 已确认导航 | `jzt-item-web`、`jzt-item-cc`、`jzt-item-consumer` |
| 商品池、众采后台商品池、店铺后台商品池、全量商品池、自营商品池、合营商品池、商品池导出、商品池Tab统计 | 商品池 | 已确认导航 | `jzt-item-web`、`jzt-item-cc` |
| 价格、价格同步、独立定价、最终售价、兜底价、价格托管、客户定价策略、核算成本价、环形加价、售价低于成本自动下架、价格变更审核 | 价格 | 已确认导航，词组源自规则卡 | `jzt-item-cc`、`jzt-item-web`、`jzt-item-consumer`、`datax-item-erp` |
| 库存、库存同步、三级库存展示、库存不共享、预占库存清理、库存等级、预售库存扣减 | 库存 | 已确认导航，词组源自规则卡 | `jzt-item-cc`、`jzt-item-web`、`jzt-item-consumer` |
| 限购、限购审核、限购渠道、限购客户、购买额度、起订量、最小可售单位、包装步长、三方限购 | 限购 | 已确认导航，词组源自规则卡 | `jzt-item-cc`、`jzt-item-web`、`jzt-item-consumer`、`item-front-server`、`item-front-web` |
| 限销、限销校验、限销白名单、禁销、专销、不可见不可买、可见不可买、渠道限销、内码限销、活动品禁销 | 限销 | 已确认导航，词组源自规则卡 | `jzt-item-cc`、`jzt-item-web`、`jzt-item-consumer` |
| ERP销售黑名单、不可售管理、风险品策略、特管药品、三源匹配、不可见不可买、可见不可买、出库限制、合营加价黑名单 | 风控与特殊商品 | 已确认导航，词组源自规则卡 | `jzt-item-cc`、`jzt-item-consumer`、`item-front-server` |
| 品牌停用级联、动态标签圈选、标签分类限制、字典、字典缓存、经营简码准入、挂网分类、标签生命周期 | 分类、品牌与标签 | 已确认导航，词组源自规则卡 | `jzt-item-cc`、`jzt-item-consumer`、`item-front-server` |
| 线程池、线程池约定、分布式锁、配置中心动态刷新、流控熔断、健康检查、链路追踪 | 工程与运行支撑 | 已确认导航，词组源自规则卡 | `jzt-item-cc`、`jzt-item-web`、`jzt-item-consumer`、`item-front-server`、`item-front-web` |
| 注册证检测、批准文号比对、电子首营证照、追溯码、中西成药追溯码、药品追溯码、效期同步、多仓效期 | 资质证照与合规 | 已确认导航，词组源自规则卡 | `jzt-item-cc`、`jzt-item-web`、`jzt-item-consumer` |
| 运费策略、供货拒收、退库审核、审核人拆单、供应仓库准入、供应商黑名单、采购中心 | 供应、采购与履约 | 已确认导航，词组源自规则卡；采购消息不等于外部交付 | `jzt-item-cc`、`jzt-item-consumer` |
| 商品变更审核、变更状态锁定、审核后置操作、经营范围审核配置、敏感词驳回、变更日志过滤 | 商品变更与审核 | 已确认导航，词组源自规则卡 | `jzt-item-cc`、`jzt-item-web` |

## 一品多码活动品

2026-09-21 增量导航：自营商品裂变 `isDuplicate=2` 使用 `ProductFissionController` → `ProductFissionService` → `core_item-web_product-fission-create` → `ProductFissionCreateMQListener` → `ProductFissionCreateService`，规则见 `MC-ENTRY-001`、`MC-SYNC-002`。历史口语“裂变品”也用于 type1 营销活动品，查询时须区分入口和类型。按活动类型反查原品的 DB 接口为 `batchGetOriginalItemStoreIdDB`，不等同于旧 Redis 单值反查。


### 业务别名

- 活动品（Wiki 标准术语）
- 裂变品
- 复制品

### 业务含义与边界

在一品多码语境中，上述称呼指向为活动建立或维护的门店商品投影，标识为 `activeItemStoreId`。事实入口见 [一品多码术语与对象](multiple-code/README.md#术语与对象)，创建生命周期见 [活动创建](multiple-code/lifecycle/activity-create.md)。这组别名仅用于该语境，不据此推断其他业务中的同名对象。

营销创建结果消息中的 `newItemStoreId` 承载活动品 ID，注释称“新商品ID（复制品商品ID）”；同一结果消息的 `itemStoreId` 承载原品 ID。`newItemStoreId` 是该消息的字段名称，不作为全局业务别名。

营销活动商品仅调价、活动价格与供应商隐藏局部更新、活动搜索轻量刷新，导航到 [MC-ACT-001 字段合同](multiple-code/rules/MC-ACT-001.md#仅调价字段合同) 与 [活动更新](multiple-code/lifecycle/activity-update.md)，对应 `PRICE_ONLY` → `handlePriceOnly` → `updateESItemStorePriceOnly`。这里的展示状态具体指供应商隐藏 `isHideStore`；不涵盖普通价格审核、托管、上下架或禁销。2026-09-22 已核对消费侧源码，营销生产者与实际搜索效果未验证。

### 核心入口和数据

| 符号或字段 | 路径 | 说明 |
|---|---|---|
| `UpdateItemStatusListener#addActiveItemStoreIds` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/UpdateItemStatusListener.java` | 注释为“裂变品同步处理”，按原品 ID 查询活动关系并提取 `activeItemStoreId` |
| `ItemStoreInfoActiveCreateResultMQDTO.newItemStoreId` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/mq/dto/ItemStoreInfoActiveCreateResultMQDTO.java` | 字段注释明确称“复制品商品ID” |
| `ItemStoreSelfCreateApiImpl#sendResultMQ` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/self/service/impl/ItemStoreSelfCreateApiImpl.java` | 将 `activeItemStoreId` 写入结果消息的 `newItemStoreId`，将 `originalItemStoreId` 写入 `itemStoreId` |

核验记录：2026-09-10，通过 GitNexus group 查询及当前源码核对上述称呼与字段映射；本次核验仅覆盖别名关系。

### 推荐查询词

```text
一品多码 活动品 裂变品 复制品 activeItemStoreId newItemStoreId addActiveItemStoreIds sendResultMQ
营销活动商品 仅调价 供应商隐藏 PRICE_ONLY handlePriceOnly updateESItemStorePriceOnly min_activity_price max_activity_price is_hide_store
```

## 搜索中心标品双表查询

### 业务别名

- 搜索中心标品查询
- YJJ 标品聚合
- 本地标品和九州通标品合并
- 按商品名品牌查标品
- selectItemBase4Search

### 核心入口和数据

| 符号或数据 | 路径 | 说明 |
|---|---|---|
| `ItemOutApi#selectItemBase4Search` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/outapi/ItemOutApi.java` | 提供给搜索中心的 Dubbo 接口 |
| `ItemStoreInfoV2ApiImpl#selectItemBase4Search` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/v2/service/ItemStoreInfoV2ApiImpl.java` | 本地标品优先、YJJ 随后追加的字段聚合 |
| `ItemBaseInfoMapper#selectYjjItemBase4Search` | `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/base/mapper/ItemBaseInfoMapper.java` | YJJ 标品内部查询入口 |
| `item_base_info` | `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/base/ItemBaseInfoMapper.xml` | 本地标品来源，也是 YJJ 身份关联来源 |
| `item_base_info_yjj` | `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/base/ItemBaseInfoMapper.xml` | YJJ 描述字段来源；先查 YJJ，再按 `yjj_info_id` 查询未删除本地绑定，绑定查询不要求默认版本 |
| `item_store_forbid_record` | `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/base/ItemBaseInfoMapper.xml` | 按关联本地 item_id 计算禁销状态 |
| `ItemStoreInfoMapper#existsPutOnByBaseNos` | `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemStoreInfoMapper.xml` | 使用双路合并后的 baseNo 判断药九九渠道上架状态 |

### 推荐查询词

```text
搜索中心 标品 YJJ 双表 selectItemBase4Search selectYjjItemBase4Search item_base_info_yjj yjj_info_id existsPutOnByBaseNos
```

## 门店商品关联 YJJ 标品批量查询

### 业务别名

- 门店商品关联 YJJ 查询
- 批量新品标品查询
- 上架商品查厂家规格和新品标品
- 商品中心查询新品标品
- queryItemStoreYjjBaseInfoByItemStoreIds

### 核心入口和数据

| 符号或数据 | 路径 | 说明 |
|---|---|---|
| `ItemOutApi#queryItemStoreYjjBaseInfoByItemStoreIds` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/outapi/ItemOutApi.java` | 最多 100 个门店商品 ID 的批量 Dubbo 合同 |
| `ItemStoreInfoV2ApiImpl#queryItemStoreYjjBaseInfoCO` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/v2/service/ItemStoreInfoV2ApiImpl.java` | 参数校验、首次顺序去重，分开查询门店商品、本地标品和 YJJ 后在 Java 中组装；未命中省略，不筛选上下架状态 |
| `YjjBaseInfoMapper#selectYjjBasicByIds` | `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/yjj/mapper/YjjBaseInfoMapper.java` | 按 YJJ ID 批量读取有效记录；与门店商品、本地标品分开查询 |
| `item_store_info` | `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemStoreInfoMapper.xml` | `selectStoreBasicByItemStoreIds` 读取有效门店商品及厂家、规格；不筛选上下架状态 |
| `item_base_info` | `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/base/ItemBaseInfoMapper.xml` | `selectBaseInfoForYjjQuery` 按 item_id 查询本地标品并提供 yjj_info_id 关联桥梁 |
| `item_base_info_yjj` | `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/yjj/YjjBaseInfoMapper.xml` | `selectYjjBasicByIds` 提供有效 YJJ 业务字段；当前扁平响应 DTO 不含审计人和审计时间字段 |

### 推荐查询词

```text
门店商品 YJJ 新品标品 批量厂家规格 queryItemStoreYjjBaseInfoByItemStoreIds queryItemStoreYjjBaseInfoCO selectStoreBasicByItemStoreIds selectBaseInfoForYjjQuery selectYjjBasicByIds item_store_info item_id yjj_info_id
```

## 限购 runtime 刷新与补偿

### 业务别名

- 新限购明细 runtime 刷新
- 限购位图全量重建
- 限购位图增量补偿
- 按商品修复限购 runtime

### 核心入口和消息

| 符号或 Topic | 路径 | 说明 |
|---|---|---|
| `itemRestrictRecordRuntimeRefreshJobHandler` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/xxljob/handle/XxlJobHandler.java` | 发送新限购明细 runtime 全量刷新广播 |
| `itemRestrictRecordRuntimeIncrementRefreshByItemStoreIdsJobHandler` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/xxljob/handle/XxlJobHandler.java` | 按逗号分隔商品 ID 查询明细并分批重发增量广播 |
| `ItemRestrictRecordRuntimeRefreshListener` | `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/consumer/ItemRestrictRecordRuntimeRefreshListener.java` | 核心 RocketMQ 广播消费者，每个前台实例执行全量构建 |
| `ItemRestrictRecordRuntimeIncrementRefreshListener` | `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/common/rocketmq/consumer/ItemRestrictRecordRuntimeIncrementRefreshListener.java` | 核心 RocketMQ 广播消费者，按明细 ID 执行增量刷新 |
| `ITEM_RESTRICT_RECORD_RUNTIME_REFRESH` | `core_item-front-server_item-restrict-record-runtime-refresh` | 新限购明细 runtime 全量刷新 Topic |
| `ITEM_RESTRICT_RECORD_RUNTIME_INCREMENT_REFRESH` | `core_item-front-server_item-restrict-record-runtime-increment-refresh` | 新限购明细 runtime 增量刷新 Topic |

### 推荐查询词

```text
限购 runtime 位图 全量刷新 增量补偿 itemRestrictRecordRuntimeRefreshJobHandler itemRestrictRecordRuntimeIncrementRefreshByItemStoreIdsJobHandler ITEM_RESTRICT_RECORD_RUNTIME_REFRESH
```

## 合营申码

### 业务别名

- 合营申码
- 合营商品申码
- 合营首营申请
- 合营商品首营
- 单品合营申码
- 合营快速申码
- 合营行业库匹配
- 合营电子首营
- 合营 ERP 申码
- 新品合营申码
- 非新品合营申码
- 自动跨店申码
- 指定店铺跨店申码
- 申码站内信
- 首营申请 SMS

### 业务含义

合营商户发起商品申码或首营申请的业务链路，包含单品提交、快速申码预检、行业库匹配、电子首营 / ERP 分流，以及申码完成后的消息通知和跨店申码后置处理。

### 相关仓库

| 仓库 | 角色 | GitNexus repo |
|---|---|---|
| `item2/jzt-item-web` | 页面接口、Web 侧校验、合营中心信息补齐、Dubbo 调用网关 | `jzt-item-web` |
| `item2/jzt-item-cc` | 申码保存、`applyType` 分流、ERP / 电子首营推送、Mapper 查询 | `jzt-item-cc` |
| `jzt-item-consumer` | 申码后置 MQ、电子首营异步推送、短信 / 站内信、自动跨店申码 | `jzt-item-consumer` |

### 跨仓主入口

| 层级 | 符号 | 路径 | 说明 |
|---|---|---|---|
| Controller | `ItemSalesApplyController#saveItemSalesApply` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemSalesApplyController.java` | `POST /saveSalesApply`，合营商品申码页面提交入口 |
| App Service | `ItemSalesApplyService#saveItemSalesApply` | `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemSalesApplyService.java` | Web service 转发入口 |
| Remote Client | `ItemSalesApplyDubboApiClient#saveItemSalesApply` | `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/store/remote/ItemSalesApplyDubboApiClient.java` | 查询合营中心，补齐采购员、分公司、商户类型、客户类型等信息 |
| Dubbo API | `ItemSalesApplyApi#saveSalesApply` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/salesapply/api/ItemSalesApplyApi.java` | 合营申码保存 Dubbo API |
| Dubbo Impl | `ItemSalesApplyApiImpl#saveSalesApply` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java` | 申码保存和 `applyType` 分流核心实现 |

### 预检、匹配和分流入口

| 接口或符号 | 路径 | 说明 |
|---|---|---|
| `POST /getApplyForFastApply` / `ItemSalesApplyController#getApplyForFastApply` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemSalesApplyController.java` | 查询当前新品申码是否符合快速申码 |
| `POST /getItemStoreInfoByMatchingIndustry` / `ItemSalesApplyController#getItemStoreInfoByMatchingIndustry` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemSalesApplyController.java` | 根据行业库返回信息查询最新一条 `itemId` 和模板商品数据 |
| `POST /queryMatchingIndustryLibraries` / `ItemSalesApplyController#queryMatchingIndustryLibraries` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemSalesApplyController.java` | 对接数据中台行业库匹配，已标记 `@Deprecated(since = "20260526")` |
| `ItemSalesApplyDubboApiClient#getApplyForFastApply` | `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/store/remote/ItemSalesApplyDubboApiClient.java` | 快速申码 Dubbo 网关 |
| `ItemSalesApplyDubboApiClient#getItemStoreInfoByMatchingIndustry` | `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/store/remote/ItemSalesApplyDubboApiClient.java` | 行业库匹配查询 Dubbo 网关 |
| `ItemSalesApplyApiImpl#getApplyForFastApply` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java` | 快速申码判断 |
| `ItemSalesApplyApiImpl#getItemStoreInfoByMatchingIndustry` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java` | 行业库匹配后查询商品信息 |
| `ItemSalesApplyApiImpl#queryMatchingIndustryLibraries` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java` | 行业库匹配实现 |
| `ItemBaseInfoMapper.xml#getItemStoreInfoByMatchingIndustry` | `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/base/ItemBaseInfoMapper.xml` | 行业库匹配对应 SQL |
| `ItemStoreInfoMapper.xml#getItemStoreIdInfo` | `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemStoreInfoMapper.xml` | 合营 / 三方类型拆分和商品查询 SQL |
| `ItemSalesApplyMapper.xml` | `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/salesapply/ItemSalesApplyMapper.xml` | 申码申请表 `apply_type` 保存和查询 |

### 后置链路和 MQ 入口

| 符号 | 路径 | 说明 |
|---|---|---|
| `AutoCrossStoreApplyListener#messageHandle` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/AutoCrossStoreApplyListener.java` | 自动跨店申码 MQ 消费入口 |
| `ItemSalesApplyService#crossStoreSalesApply` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemSalesApplyService.java` | 自动 / 指定店铺跨店申码服务入口 |
| `ItemSalesApplyDubboApiClient#crossStoreSalesApply` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/remote/ItemSalesApplyDubboApiClient.java` | consumer 侧跨店申码 Dubbo 网关 |
| `ItemSalesApplyDubboApiClient#getStoreIdsBySupplierId` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/remote/ItemSalesApplyDubboApiClient.java` | 查询合营商户建采店铺 |
| `ItemSalesApplyDubboApiClient#getAlreadyCrossSalesApplyStoreIs` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/remote/ItemSalesApplyDubboApiClient.java` | 查询已经跨店申码过的店铺 |
| `ItemSalesApplyDubboApiClient#updateCrossSalesApplyTag` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/remote/ItemSalesApplyDubboApiClient.java` | 更新自动跨店申码标记 |
| `SalesApplyToSYListener#onMessage` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SalesApplyToSYListener.java` | 异步发送首营商品基本码到电子首营 |
| `ItemSalesApplyDubboApiClient#sendBaseNoToSY` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/remote/ItemSalesApplyDubboApiClient.java` | 调用 cc 侧接口推送基本码到电子首营 |
| `SalesApplyMessageListener#onMessage` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SalesApplyMessageListener.java` | 异步发送首营申请 SMS / 站内信 |
| `ItemSalesApplyDubboApiClient#sendMessage` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/remote/ItemSalesApplyDubboApiClient.java` | 发送首营申请消息 |

### 关键字段和分流规则

| 字段或常量 | 含义 | 相关位置 |
|---|---|---|
| `businessModel = 2` | 合营经营类型 | `ItemSalesApplyApiImpl#saveSalesApply` |
| `applyType = 1` | 新品申码；正式提交后 authType=0/1 发电子首营 MQ，=2 同步手动签署，为空不推送 | `ItemSalesApplyApiImpl#saveSalesApply` |
| `applyType = 2` | 非新品申码，提交后走 ERP 推送 | `ItemSalesApplyApiImpl#saveSalesApply` |
| `operationType = 2` | 提交申请，不是暂存 | `ItemSalesApplyController#saveItemSalesApply`、`ItemSalesApplyApiImpl#saveSalesApply` |
| `supplierId` | 合营商户 ID | Web 入参、合营中心查询、电子首营 token 查询、跨店申码 |
| `storeId` | 店铺 ID | Web 入参、合营中心查询、电子首营企业信息查询、自动跨店排除原店铺 |
| `applyId` | 申码申请 ID | 跨店申码、消息通知 |
| `applyStoreId` | 指定跨店申码店铺 ID | 指定店铺跨店申码 |
| `source` | 跨店申码来源 | `ItemSalesApplyService#crossStoreSalesApply` |
| `templateCode` | 首营消息模板编码 | `SalesApplyMessageListener#onMessage` |
| `is_stock` / `isStock` | 是否购进 | `ItemStoreInfoMapper.xml#getItemStoreIdInfo` |
| `is_erp_sale` | 是否 ERP 可售 | `ItemBaseInfoMapper.xml#getItemStoreInfoByMatchingIndustry`、`ItemStoreInfoMapper.xml#getItemStoreIdInfo` |

### 推荐查询词

```text
合营申码 saveItemSalesApply saveSalesApply ItemSalesApplyApiImpl applyType authType saleApplyToDZSY businessModel supplierId storeId
```

```text
合营快速申码 getApplyForFastApply getItemStoreInfoByMatchingIndustry queryMatchingIndustryLibraries ItemBaseInfoMapper ItemStoreInfoMapper
```

```text
合营跨店申码 AutoCrossStoreApplyListener crossStoreSalesApply supplierId applyId storeIds updateCrossSalesApplyTag
```

```text
合营电子首营异步推送 SalesApplyToSYListener sendBaseNoToSY getDZSYToken
```

```text
申码站内信 SalesApplyMessageListener sendMessage templateCode
```

## 三方申码

### 业务别名

- 三方申码
- 三方商品申码
- 三方首营申请
- 三方店铺首营申请
- 三方商品创建申码
- 三方批量申码
- 三方快速检索
- 三方行业库匹配
- 三方一键匹配
- 三方开放平台商品创建
- 三方商品创建同步
- 三方申码失败重提
- 三方未申码库存触发
- 三方申码库存同步
- 三方申码价格同步

### 业务含义

三方店铺商品进入商品中心后的申码 / 首营申请链路，包含后台批量导入、标品 / 行业库匹配、开放平台商品创建同步、失败申码重提、数药通对码，以及申码成功后的库存和价格同步。

### 相关仓库

| 仓库 | 角色 | GitNexus repo |
|---|---|---|
| `item2/jzt-item-web` | 三方申码页面接口、Excel 导入、一键匹配、开放平台手动同步入口、Dubbo 调用网关 | `jzt-item-web` |
| `item2/jzt-item-cc` | 三方申码保存、标品 / 行业库匹配、开放平台创建、失败重提、库存 / 价格同步生产者 | `jzt-item-cc` |
| `jzt-item-consumer` | 三方商品创建 MQ 消费、开放平台商品创建后置、失败重提消费、库存同步触发 | `jzt-item-consumer` |

### 页面和开放平台入口

| 层级 | 符号 | 路径 | 说明 |
|---|---|---|---|
| Controller | `ItemThirdSalesApplyController` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdSalesApplyController.java` | `/item/third/salesApply`，首营申请-三方店铺页面入口 |
| Controller | `ItemSalesApplyToSfController` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemSalesApplyToSfController.java` | `/item/salesApplyToSf`，首营申请-三方店铺页面入口 |
| Open API | `OpenPlatformController#createThirdGoods` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/common/open/controller/OpenPlatformController.java` | `/sync/createThirdGoods`，开放平台三方商品创建新流程手动同步 |
| Open API | `OpenPlatformController#syncThirdStorage` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/common/open/controller/OpenPlatformController.java` | `/sync/thirdCreate`，开放平台同步精灵三方商品创建 |
| App Service | `ItemSalesApplyToThirdService#createThirdGoodsSalesApply` | `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdService.java` | 开放平台同步商品信息后，首营申请表新增待申码处理 |
| App Service | `ItemSalesApplyToThirdService#createThirdGoods` | `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdService.java` | 创建三方商品申码 |
| Remote Client | `ItemSalesApplyToThirdDubboApiClient#createThirdGoodsSalesApply` | `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/third/salesapply/remote/ItemSalesApplyToThirdDubboApiClient.java` | 三方商品原表 / 待申码 Dubbo 网关 |
| Remote Client | `ItemSalesApplyToThirdDubboApiClient#createThirdGoods` | `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/third/salesapply/remote/ItemSalesApplyToThirdDubboApiClient.java` | 三方商品申码 Dubbo 网关 |

### 批量导入、匹配和重提入口

| 接口或符号 | 路径 | 说明 |
|---|---|---|
| `ItemThirdSalesApplyController#uploadSfExcel` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdSalesApplyController.java` | 三方申码 Excel 导入 |
| `ItemThirdSalesApplyController#matchingItemStore` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdSalesApplyController.java` | 三方商品列表匹配 |
| `ItemThirdSalesApplyController#oneClickMatchingUploadExcel` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdSalesApplyController.java` | 三方申码一键匹配上传 |
| `ItemThirdSalesApplyController#retrySalesApplyFailInfo` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdSalesApplyController.java` | 三方申码失败数据重提 |
| `ItemSalesApplyToSfController#uploadSfExcel` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemSalesApplyToSfController.java` | 三方申码 Excel 导入 |
| `ItemSalesApplyToSfController#matchingItemStore` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemSalesApplyToSfController.java` | 三方商品列表匹配 |
| `ItemSalesApplyToSfController#oneClickMatchingUploadExcel` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemSalesApplyToSfController.java` | 三方申码一键匹配上传 |
| `ItemSalesApplyToSfController#retrySalesApplyFailInfo` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemSalesApplyToSfController.java` | 三方申码失败数据重提 |
| `ItemSalesApplyToSfService#retrySalesApplyFailInfo` | `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemSalesApplyToSfService.java` | 三方申码失败数据投递重提 MQ |
| `RetrySalesApplyFailToCommitRocketService#send` | `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/common/rocketmq/consumer/core/RetrySalesApplyFailToCommitRocketService.java` | 投递三方申码失败重提 MQ |

### CC 侧核心实现

| 符号 | 路径 | 说明 |
|---|---|---|
| `ItemSalesApplyToThirdApi#createThirdGoods` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/third/salesapply/api/ItemSalesApplyToThirdApi.java` | 三方商品创建申码 Dubbo API |
| `ItemSalesApplyToThirdApi#createThirdGoodsOriginal` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/third/salesapply/api/ItemSalesApplyToThirdApi.java` | 开放平台同步商品信息后，新增原表 / 待申码处理 API |
| `ItemSalesApplyToThirdApiImpl#createThirdGoodsOriginal` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java` | 创建三方商品原表 / 待申码处理 |
| `ItemSalesApplyToThirdApiImpl#createThirdGoods` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java` | 写入首营申请表并发送数药通对码 MQ |
| `ItemSalesApplyToThirdApiImpl#filterExistErpNo` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java` | 过滤申码表和商品表已存在的 `erpNo` |
| `ItemSalesApplyToSfApi#retrySalesApplyFail` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/salesapply/api/ItemSalesApplyToSfApi.java` | 三方申码失败数据重提 API |
| `ItemSalesApplyToSfApi#saveBatchItemSalesApply` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/salesapply/api/ItemSalesApplyToSfApi.java` | 三方批量申码保存 API |
| `ItemSalesApplyToSfApiImpl#getThirdItemInfoV2` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyToSfApiImpl.java` | 三方商品主数据匹配和商品匹配 |
| `ItemSalesApplyToSfApiImpl#retrySalesApplyFail` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyToSfApiImpl.java` | 三方申码失败数据批量重提 |
| `ItemSalesApplyToSfApiImpl#filterExistErpNo` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyToSfApiImpl.java` | 三方申码重复数据过滤 |
| `ItemSearchThirdStoreInfoApi#matchingItemStore` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/third/store/api/ItemSearchThirdStoreInfoApi.java` | 三方店铺商品匹配 API |
| `ItemSearchThirdStoreInfoApiImpl#matchingItemStore` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/store/service/ItemSearchThirdStoreInfoApiImpl.java` | 三方店铺商品匹配实现 |
| `ItemBaseInfoDubboApi#matchItemInfoByItemId` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/base/api/ItemBaseInfoDubboApi.java` | 三方申码按标品 ID 查询标品 / 商品信息 |
| `ErpCenterWebApi#selectRetrieveProducts` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/erpcenterwebapi/ErpCenterWebApi.java` | 三方申码快速检索批准文号 |
| `ErpCenterWebApiImp#selectRetrieveProducts` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/erpcenterwebapi/ErpCenterWebApiImp.java` | 三方申码快速检索实现 |
| `ItemSalesApplyApiImpl#queryMatchingIndustryLibraries` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java` | 三方申码标品列表为空时查询大数据行业库 |
| `ItemApplySendOpenStorageRocketService#send` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/producer/ItemApplySendOpenStorageRocketService.java` | 三方申码成功后库存同步 MQ |
| `ItemApplySendOpenPriceRocketService#send` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/producer/ItemApplySendOpenPriceRocketService.java` | 价格同步标识请求；当前已确认触发条件见 PRICE-001 |

### Consumer 后置链路

| 符号 | 路径 | 说明 |
|---|---|---|
| `ThirdItemCreateListener` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ThirdItemCreateListener.java` | 三方商品创建同步 RocketMQ 入口 |
| `ItemSalesApplyToThirdService#createThirdGoodsSalesApply` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/third/salesapply/service/ItemSalesApplyToThirdService.java` | 创建三方商品原表 / 待申码处理 |
| `ItemSalesApplyToThirdService#createThirdGoods` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/third/salesapply/service/ItemSalesApplyToThirdService.java` | 创建三方商品申码并对码 |
| `ItemSalesApplyToThirdDubboApiClient#createThirdGoodsSalesApply` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/third/salesapply/remote/ItemSalesApplyToThirdDubboApiClient.java` | 三方商品原表 / 待申码 Dubbo 网关 |
| `ItemSalesApplyToThirdDubboApiClient#createThirdGoods` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/third/salesapply/remote/ItemSalesApplyToThirdDubboApiClient.java` | 三方商品申码 Dubbo 网关 |
| `RetrySalesApplyFailToCommitListener` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/RetrySalesApplyFailToCommitListener.java` | 三方申码失败重提消费入口 |
| `ItemSalesApplyToSfApiImpl#retrySalesApplyFail` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/salesapply/service/ItemSalesApplyToSfApiImpl.java` | 三方申码失败数据重提实现 |
| `ThirdItemCreateAfterStorageSyncHandler` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/mq/handler/web/ThirdItemCreateAfterStorageSyncHandler.java` | 三方未申码商品库存同步后触发创建 |
| `ItemThirdStoreOriginalInfoApiImpl` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/third/salesapply/api/impl/ItemThirdStoreOriginalInfoApiImpl.java` | 三方原始商品 / 待申码数据处理 |
| `ItemApplySendOpenStorageRocketService#send` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/ItemApplySendOpenStorageRocketService.java` | 三方申码成功后库存同步 MQ |
| `ItemApplySendOpenPriceRocketService#send` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/ItemApplySendOpenPriceRocketService.java` | 价格同步标识请求；当前已确认触发条件见 PRICE-001 |

### 关键字段

| 字段或常量 | 含义 | 相关链路 |
|---|---|---|
| `thirdStoreId` | 三方店铺 ID | 开放平台创建、MQ 创建、匹配和过滤 |
| `storeId` | 店铺 ID | 页面导入、匹配、失败重提 |
| `erpNo` | 三方商品编码 | 重复过滤、商品创建、申码表写入 |
| `callWay` | 调用来源，决定是否先新增待申码还是直接对码 | `OpenPlatformController#createThirdGoods`、`ThirdItemCreateListener`、`ItemSalesApplyToThirdApiImpl#createThirdGoods` |
| `applyWayTypeEnum` | 申码创建方式 | `ItemSalesApplyToThirdApiImpl#createThirdGoods`、`ItemSalesApplyToThirdService#createThirdGoods` |
| `BusinessModelEnum.THIRD_PARTY` | 三方经营类型 | `ItemSalesApplyToSfApiImpl#getThirdItemInfoV2` |
| `msgIndex` | 消息批次 / 追踪标识 | 三方商品创建同步日志和异常定位 |

### 推荐查询词

```text
三方申码 ItemThirdSalesApplyController ItemSalesApplyToSfController uploadSfExcel matchingItemStore oneClickMatchingUploadExcel
```

```text
三方开放平台商品创建 OpenPlatformController createThirdGoods ItemSalesApplyToThirdDubboApiClient thirdStoreId callWay
```

```text
三方申码 ItemSalesApplyToThirdApiImpl createThirdGoods filterExistErpNo getThirdItemInfoV2 matchItemInfoByItemId thirdStoreId erpNo callWay
```

```text
三方申码失败重提 RetrySalesApplyFailToCommitListener ItemSalesApplyToSfApiImpl retrySalesApplyFail saveBatchItemSalesApply MatchingIndustryLibrariesEvent
```

```text
三方未申码库存触发 ThirdItemCreateAfterStorageSyncHandler ItemThirdStoreOriginalInfoApiImpl ItemApplySendOpenStorageRocketService
```

## 前台查询与商品运营入口及待确认范围

当前已定位 PC 详情、基础详情缓存读取及价格/库存加载入口，范围以 FQ-DETAIL-001、FQ-CACHE-001、FQ-PRICE-001 为准；其他列表、APP、搜索、下单及取消链路仍须分别定位和复核。入口已定位不表示完整业务覆盖或运行结果已验证。

### 仓库定位

| 仓库 | 当前定位 |
|---|---|
| `item-front/item-front-server` | 前台服务侧项目，承接前台商品查询、价格库存展示、限销规则、对外 Dubbo client / service 接口等链路 |
| `item-front/item-front-web` | 前台 Web 接口项目，承接前台页面接口、登录态 / 权限、前台商品查询展示字段和对后端服务的调用 |

### 业务词与当前定位范围

| 业务词 | 仓库 | 状态 |
|---|---|---|
| 前台商品查询 | `item-front-server`、`item-front-web` | 已定位 PC 详情 `ItemStoreInfoMergeServerImpl#loadItemInfo`、`StoreServiceImpl#pcDetailInfo`（FQ-DETAIL-001）；其他查询场景分别复核 |
| 前台商品详情 | `item-front-server`、`item-front-web` | PC 详情见 FQ-DETAIL-001；V1/V2 `ItemLimitSaleEsHandler#getItemDetailFromEs` / `ItemLimitSaleEsV2Handler#getItemDetailFromEs` 基础详情缓存读取见 FQ-CACHE-001 |
| 前台价格展示 | `item-front-server`、`item-front-web` | 已定位 `loadItemInfo` 的价格加载及 `StoreServiceImpl#getGrossProfitInfoDetail` 毛利计算入口（FQ-DETAIL-001、FQ-PRICE-001）；价格策略全链路及运行结果另行核验 |
| 前台库存展示 | `item-front-server`、`item-front-web` | 已定位 `loadItemInfo` 的库存加载入口（FQ-DETAIL-001）；库存规则与实际展示值另行核验 |
| 前台限销规则 | `item-front-server` | 已定位详情处理器的基础详情缓存读取（FQ-CACHE-001）；完整限销门禁仍待单独复核 |
| 前台搜索筛选 | `item-front-web` | 待定位真实入口 |
| 前台下单商品校验 | `item-front-web` | 待定位真实入口 |
| 合营下单 | `item-front-server` | 待定位真实入口 |
| 合营取消订单 | `item-front-server` | 待定位真实入口 |

### 推荐查询词

```text
前台商品详情 PC详情 ItemStoreInfoMergeServerImpl loadItemInfo StoreServiceImpl pcDetailInfo ItemLimitSaleEsHandler ItemLimitSaleEsV2Handler getItemDetailFromEs 价格加载 库存加载
```

### 新增映射模板

| 项 | 写法 |
|---|---|
| 业务词 | 用户常问说法，例如“前台商品详情” |
| 本仓角色 | 本仓在该业务里的职责 |
| 入口符号 | `Class#method`、接口路径、DTO、字段或配置路径 |
| 关键查询词 | 业务词 + 类名 + 方法名 + 字段名 |

## DataX 商品同步

### DataX 仓库定位

| 仓库 | 当前定位 |
|---|---|
| `datax-item-yjj` | 商品域 DataX / Data-Sync 配置仓，主要维护 `product/jzzc-prod-ali/realtime` 下的增量同步链路 |
| `datax-item-erp` | 商品域 DataX / Data-Sync 多环境配置仓，维护 ERP 侧商品数据到商品中心、开放表、ES / Redis / MQ 等目标的同步链路，按 `initdata` 和 `realtime` 拆分 |

### 药九九商品增量同步

| 业务词 | 路径 | 说明 |
|---|---|---|
| 商品增量同步 | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/node-item-*.yml` | 各环境 item 节点装配 |
| datasource 定义 | `datax-item-yjj/product/jzzc-prod-ali/realtime/DataSource-public-*.yml` | 各环境 datasource 定义 |
| 门店商品同步 | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/base/item/storeinfo` | 门店商品、扩展字段、ES 投影、价格类型、标签标记 |
| 商品基础资料同步 | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/base/item/baseinfo` | 商品基础资料同步 |
| 停售上下架同步 | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/base/item/stopsale` | 停售、上下架、限销、自动上下架响应 |
| 门店组织同步 | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/base/store` | 门店组织、默认组织、门店赠品标记 |
| 核算成本价同步 | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/base/sharecostaccounting` | 核算成本价到新 ES |

### 药九九价格库存同步

| 业务词 | 路径 | 说明 |
|---|---|---|
| 客户级别价格到 Redis | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/price/custLevelPrice` | 客户级别价格到 Redis |
| 商品级别价格到 Redis | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/price/merchandiseLevelPrice` | 商品级别价格到 Redis |
| 价格策略到 ES | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/price/priceStrategyToES` | 客户价格策略 / 商品价格策略到 ES |
| 库存同步 | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/storage` | 库存等级、保有量等库存同步 |
| 库存等级同步 | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/storageGrade` | 库存等级落库与 ES |
| 自营库存到 Redis | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/storageToRedis` | 自营库存到 Redis |
| JZZC ERP 库存批号同步 | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/syncJzzcErp` | 回写 / 同步 JZZC ERP 库存批号 |
| 三方库存同步 | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/thirdStorage` | 第三方库存同步 |
| 预售同步 | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/presell` | 预售同步 |
| 销售分类到 ES | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/saleclassify` | 销售分类到 ES |

### ERP 商品全量和增量同步

| 业务词 | 路径 | 说明 |
|---|---|---|
| 全量 datasource | `datax-item-erp/product/jzzc-prod-ali/initdata/DataSource-public-product.yml` | 生产全量 datasource 定义 |
| 增量 datasource | `datax-item-erp/product/jzzc-prod-ali/realtime/DataSource-public-product.yml` | 生产增量 datasource 定义 |
| 全量 item 节点 | `datax-item-erp/product/jzzc-prod-ali/initdata/item-prod/node-item.yml` | 全量 item 节点装配 |
| 增量 item 节点 | `datax-item-erp/product/jzzc-prod-ali/realtime/item/node-item.yml` | 增量 item 节点装配 |
| 门店商品同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/base/item/storeinfo` | 门店商品主链路、扩展字段、ES 投影、价格类型 |
| 商品基础资料同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/base/item/baseinfo` | 商品基础资料同步 |
| 停售上下架同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/base/item/stopsale` | 停售、上下架、限销 |
| 门店组织同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/base/store` | 门店与组织信息 |
| 开放表全量链路 | `datax-item-erp/product/jzzc-prod-ali/initdata/item-prod/open` | 开放表、`OPENDB.JZZC_STORE_ITEM` 等派生层 |
| 开放表增量链路 | `datax-item-erp/product/jzzc-prod-ali/realtime/item/open` | 开放表、`OPENDB.JZZC_STORE_ITEM` 等派生层 |
| 下游监听检查 | `datax-item-erp/product/jzzc-prod-ali/realtime/item` | 修改 `OPENDB.JZZC_STORE_ITEM` 后搜索下游 listener |

### ERP 价格库存同步

| 业务词 | 路径 | 说明 |
|---|---|---|
| 客户级别价格同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/price/custLevelPrice` | 客户级别价格同步 / Redis |
| 商品级别价格同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/price/merchandiseLevelPrice` | 商品级别价格同步 / Redis |
| 价格策略到 ES | `datax-item-erp/product/jzzc-prod-ali/*/item*/price/priceStrategyToES` | 价格策略到 ES |
| ERP 新价格 | `datax-item-erp/product/jzzc-prod-ali/*/item*/erpNewPrice` | ERP 新价格、客户黑名单、价格客户类型 |
| ERP 库存同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/storage` | ERP 库存、仓库库存、批号库存、仓库分仓 schema |
| 库存等级同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/storageGrade` | 库存等级落库 / ES |
| 自营库存到 Redis | `datax-item-erp/product/jzzc-prod-ali/*/item*/storageToRedis` | 自营库存 / 成本价到 Redis |
| JZZC ERP 库存批号同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/syncJzzcErp` | JZZC ERP 库存批号同步 |
| 核算成本价到 ES | `datax-item-erp/product/jzzc-prod-ali/*/item*/base/sharecostaccounting` | 核算成本价到 ES |

### ERP 资质和定时同步

| 业务词 | 路径 | 说明 |
|---|---|---|
| 资质同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/custjsplicense` | 资质字段和前台详情 / 开放平台消费 |
| 委托方同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/erpConsigner` | ERP 委托方同步 |
| 质检报告同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/qualityreport` | 质检报告同步 |
| 定时修复同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/itemSchedule` | 定时 / 修复类同步任务 |

### DataX 推荐查询词

```text
商品增量同步 node-item DataSource-public storeinfo baseinfo stopsale
```

```text
价格库存同步 custLevelPrice merchandiseLevelPrice priceStrategyToES storageGrade storageToRedis
```

```text
三方库存同步 thirdStorage presell saleclassify
```

```text
ERP 商品同步 initdata realtime node-item storeinfo baseinfo OPENDB.JZZC_STORE_ITEM
```

```text
ERP 库存同步 storage MerchandiseStorageLotno warehouse lotno storageToRedis syncJzzcErp
```

```text
ERP 价格同步 custLevelPrice merchandiseLevelPrice priceStrategyToES erpNewPrice sharecostaccounting
```

## 医保配置与黑名单

### 业务别名

- 医保配置
- 医保价、医保分类（甲类/乙类）
- 医保区域、生效地区
- 国家医保、平台地方医保、店铺地方医保
- 医保店铺黑名单
- medical insurance

### 核心入口和数据

| 符号或数据 | 路径 | 说明 |
|---|---|---|
| `ItemMedicalInsuranceSettingController` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/medicalInsurance/controller/ItemMedicalInsuranceSettingController.java` | Web 入口：导入/覆盖导入/差量保存/删除/查询/缓存设置 |
| `ItemMedicalInsuranceSettingApiImpl` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/medicalInsurance/service/ItemMedicalInsuranceSettingApiImpl.java` | CC 侧保存/删除/缓存/定时补偿实现 |
| `ItemMedicalStoreBlackSettingApiImpl` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/medicalInsurance/service/ItemMedicalStoreBlackSettingApiImpl.java` | 医保店铺黑名单保存与 FANOUT 广播 |
| `ItemMedicalRedisAndEsListener` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemMedicalRedisAndEsListener.java` | 消费 `item-cc_medical_info_to_redis_and_es` 写 Redis 并转发 |
| `ItemMedicalAreaListener` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemMedicalAreaListener.java` | 消费 `item-cc_medical_area_to_es` 发 Kafka 更新 ES |
| `ItemStoreInfoMergeServerImpl#fillMedicalInsurancePrice` | `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/store/service/impl/ItemStoreInfoMergeServerImpl.java` | 前台医保价展示与黑名单过滤 |
| `ItemMedicalStoreBlackSettingToLocalHandler` | `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/application/mq/handler/ItemMedicalStoreBlackSettingToLocalHandler.java` | 黑名单广播消费与前台内存加载 |
| `item_medical_insurance_setting` | `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/medicalInsurance/ItemMedicalInsuranceSettingMapper.xml` | 医保配置表（三级类型、医保价、分类、生效地区） |
| `item_medical_store_black_setting` | `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/medicalInsurance/ItemMedicalStoreBlackSettingMapper.xml` | 医保店铺黑名单表 |
| `item-cc_medical_info_to_redis_and_es` | RocketMQ topic | 医保信息写入缓存和 ES |
| `item-cc_medical_area_to_es` | RocketMQ topic | 医保区域同步至 ES |
| `KafkaTopic.JZZC_ITEM_YIBAO` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/kafka/KafkaTopic.java` | 医保区域字段写入商品搜索 ES 的 Kafka topic |
| `item_medical_store_black_setting_exchange` | RabbitMQ FANOUT | 黑名单变化广播 |
| `MEDICAL_INSURANCE_SETTING_CACHE` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/base/constant/RedisKeyConstants.java` | 医保配置缓存 key 前缀 |
| `initMedicalInsuranceCacheJobHandler` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/xxljob/handler/XxlJobHandler.java` | 全量遍历后逐条发送区域 MQ，后续进入 ES 投影链路；本入口不证明 Redis 重建（MED-005） |
| `batchSendMedicalInsuranceByTimeJobHandler` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/xxljob/handler/XxlJobHandler.java` | 按时间范围重发医保缓存/区域事件；分组完整性、消息交付和实际投影结果另行核验（MED-005、MED-006） |

### 推荐查询词

```text
医保配置 医保价 甲类 乙类 医保区域 item_medical_insurance_setting 医保黑名单 item_medical_store_black_setting initMedicalInsuranceCacheJobHandler batchSendMedicalInsuranceByTimeJobHandler
```

```text
medical insurance item-cc_medical_info_to_redis_and_es item-cc_medical_area_to_es JZZC_ITEM_YIBAO yibaoBaseArea yibaoStoreBaseArea yibaoItemArea
```

## 上下架与可售状态

### 业务别名

- 门店商品上下架
- 自动上架、自动下架
- 90日无库存自动上下架、缺货自动上架
- 取消指定人员开票自动上架
- 店铺开闭店与核心证照实时上架门禁
- 自营商品销售价低于核算成本价上架校验
- 自动上架失败日志记录
- 单日下架上限控制
- 不可上架原因（cannot-put-on reason）
- 渠道上下架状态独立维护与主表聚合

### 核心入口和数据

| 符号或数据 | 路径 | 说明 |
|---|---|---|
| `ItemStoreInfoApi#updateShelfStatus` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/store/api/ItemStoreInfoApi.java` | 已弃用的兼容委派入口；推荐 checkAndUpdateShelfStatus，B2B 上架先执行 V2 校验；实际写入方法无整体事务保证（SS-SHELF-001） |
| `ItemStoreInfoApiImpl#putOnCheckCommon` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java` | 上架公共前置校验（证照门禁、自营成本价校验） |
| `ItemStopSaleApiImpl#updateStatusByStopReason` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStopSaleApiImpl.java` | 自动上下架恢复（缺货/取消指定人员）与成本价失败日志记录 |
| `AssignpersonAutoShelfStatusListener` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/AssignpersonAutoShelfStatusListener.java` | 取消指定人员开票自动上架 MQ 消费（含前置成本价过滤与失败日志） |
| `StoreOpenAndCoreLicenseValidator` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/util/StoreOpenAndCoreLicenseValidator.java` | 店铺开闭店与核心证照缺失/注销实时门禁 |
| `ItemPriceCostaccountingRealApi` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/pricestrategy/api/ItemPriceCostaccountingRealApi.java` | 本级与上级核算成本价批量比对 RPC 接口 |
| `ItemOperationThirdStoreInfoApiImpl#checkTakeDownLog` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/store/service/ItemOperationThirdStoreInfoApiImpl.java` | 单日下架上限控制与去重计数 |
| `item_store_info_channel_status` | DB 表 | 渠道级上下架状态权威表（B2B、智药通） |
| `item_change_log` | DB 表 | 商品变更日志表（changeType=19 自动上架，changeType=29 自动下架）；自动上架失败仅构造并发送 Kafka 日志事件，本路径不写该表（SS-SHELF-008） |
| `KafkaTopic.JZZC_ITEM_SHELFSTATUS` | Kafka topic | 上下架状态同步 ES |

### 推荐查询词

```text
上下架 自动上架 自动下架 updateShelfStatus checkAndUpdateShelfStatus putOnCheck putOnCheckV2 putOnCheckV3 putOnCheckCommon 核算成本价 自动上架失败 核心证照门禁 item_store_info_channel_status StopReasonEnum
```

## 商品池（众采后台与店铺后台）

### 业务别名

- 商品池
- 众采后台商品池、众采商品池
- 店铺后台商品池、店铺商品池
- 全量商品池、自营商品池、合营商品池、三方商品池
- 商品池导出、众采后台商品池导出
- 商品池 Tab 数量统计、商品池计数
- 店铺商品池列表页面查询

### 业务含义与边界

商品池是门店商品（`item_store_info`）在管理后台面向运营、商户及供应商的聚合呈现与管理视图：
1. **众采后台**：平台统揽视角，支持跨店铺聚合查询全量商品池、自营商品池（`businessModel=1`）、合营商品池（`businessModel=2`），并支持基于 ES V2 引擎的查询与游标导出；
2. **店铺后台**：按请求中的 `storeId` / `supplierId` 等参数筛选；当前列明入口不能证明登录身份到筛选范围的强制绑定，权限边界待运行与外部框架核验；
3. **Tab 视角**：包含已上架、待上架、库存预警、未动销、首营审核中、临期、缺货等动态过滤。

### 核心入口和数据

| 符号或数据 | 路径 | 说明 |
|---|---|---|
| `ItemStoreInfoController#findItemStoreList` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoController.java` | 众采/店铺商品池列表主入口（含 Tab 互斥拦截与多源组装；不以参数筛选证明身份隔离） |
| `ItemStoreInfoController#findItemPoolCount` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoController.java` | 商品池已上架/待上架/首营审核中 Tab 数量查询 Web 入口（结果时效未运行核验） |
| `ItemStoreInfoController#jzzcDownload` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoController.java` | 任务中心众采后台商品池导出 |
| `ItemStoreInfoController#downloadCheck` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoController.java` | 店铺商品池导出独立预检（默认上限 10,000；不能证明导出入口强制调用） |
| `ItemStoreInfoController#getHeaders` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoController.java` | 导出表头组装，NO_TAB 维度移除导出渠道列，不等于过滤智药通商品行 |
| `ItemStoreInfoV2Controller#findItemStoreList` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoV2Controller.java` | 众采商品池 V2 列表查询（ES 引擎） |
| `ItemStoreInfoV2Controller#downloadExcel` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoV2Controller.java` | 众采商品池 V2 导出（基于 searchAfter 游标） |
| `ItemThirdStoreInfoController#thirdFindItemStoreList` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdStoreInfoController.java` | 三方店铺商品池列表入口 |
| `ItemStoreInfoApi#findItemPoolCount` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/store/api/ItemStoreInfoApi.java` | 商品池 Tab 数量统计 Dubbo 合同 |
| `ItemStoreInfoApiImpl#findItemPoolCount` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java` | 底层商品池已上架与待上架数量查询实现 |
| `item_store_info` | DB 物理表 | 门店商品核心主表 |

### 推荐查询词

```text
商品池 众采商品池 店铺商品池 全量商品池 自营商品池 合营商品池 ItemStoreInfoController findItemStoreList findItemPoolCount ItemStoreInfoV2Controller ItemThirdStoreInfoController thirdFindItemStoreList jzzcDownload
```


## v3.7.0 范围词复核

“申码”“限购”“限销”用作原问题的能力范围提示，不从扩展词推断原始意图。“事务提交/事务提交后发消息”导航至 `IC-TXMQ-001` 的 afterCommit 机制及具体调用方；是否注册回调、消息是否发出和投影是否完成必须分别核验。

限销活动品客户大类/小类见 `SR-LIMIT-006`：`ItemActiveLimitApiImpl#convertBigToSmallCategories` 展开的是客户类型，不是商品分类。
