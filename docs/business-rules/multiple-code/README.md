# 一品多码业务规则

本目录是一品多码业务能力的事实入口。它描述当前代码实际执行的规则、必要投影、失败补偿和验证口径，不替代 GitNexus 调用图，也不替代单次需求 Spec。

2026-09-12 状态更新：16 条规则均已记录结构化源码审校；两条删除规则的历史口径已在当天修正并进入 revision 30。当前已接受 revision 与快照日期见 [版本基线](.wiki-state.json)，逐条语义核验日期见 [审校状态](review.json)。9 月 11 日“14 条完成、2 条待确认、尚未发布”是历史状态，后续处理见 [审校记录](semantic-review-2026-09-11.md#2026-09-12-后续处理)。源码审校与本地发布不代表 Redis、DB、ES、MQ 或外围投影已通过运行验收。

## 强制规则

证据优先级：

1. 当前代码行为
2. 业务人员口径
3. 需求文档

任意来源冲突时，Agent 必须停止修改，列出各来源结论、代码或文档证据、影响范围以及待确认问题。未经确认不得自行融合口径。

修改一品多码相关行为时，必须：

1. 修改前识别受影响规则编号。
2. 用 GitNexus 和源码重新核验代码行为。
3. 同步更新规则卡片和验证案例。
4. 验证事务数据、非事务数据、Redis、ES、消息通知及补偿结果。

## 能力边界

**包含**

- 原品与活动品关系的建立、维护和清理
- 活动品创建（Create）、更新（Update）、删除（Delete）、恢复（Recover）及物理删除（PhysicalDel）的完整生命周期
- 原品资料变更向活动品的多维度投影同步
- 限购规则向活动品的复制或同步（旧限购 DB、新限购明细与 front runtime、ES、订单 Redis 四投影）
- 活动限销（`LIMIT_SALE`）的维护与 ES 投影
- 活动客户限制（`item_active_limit`）的维护
- Handler 责任链（事务/非事务/Redis/ES 四阶段）的设计与执行
- 补偿修复（`fixSyncActiveInfo`、`refreshRedisActiveRelation`、定时清理 Job）

**不包含**

- 限购源规则定义（独立能力：[限购业务规则](../purchase-restriction/README.md)）
- 限销源规则定义
- 上下架源规则定义
- 库存和价格源规则定义
- 营销系统活动定义本身

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现活动品派生错误、营销价格穿透或多码状态不一致时，升级至商品中心技术负责人与营销业务负责人`


责任核验（2026-09-19）：原登记团队未找到可核实的指派记录，保留在全库治理原始基线与责任核验清单；不将代理源码审校等同于团队责任确认。实际审校者见 review.json。
## 术语与对象

| 术语 | 当前含义 | 适用范围 |
|---|---|---|
| 原品 | 营销活动生成活动品时所引用的门店商品，标识为 `originalItemStoreId` | 所有经营模式 |
| 活动品（裂变品、复制品） | 为活动建立或维护的门店商品投影，标识为 `activeItemStoreId`；营销创建结果消息使用 `newItemStoreId` 承载该 ID | 所有经营模式，别名仅限一品多码语境 |
| 自营商品裂变品 | `isDuplicate=2`、`activeType=0`，复用活动关系与处理链，但使用独立创建/规则/删除入口；不得把所有口语“裂变品”都解释为 type2 | 自营 |
| 活动关系 | `item_store_info_active` 等表中维护的原品、活动品、活动 ID、活动类型关系 | 全局 |
| 营销活动消息 | 来自 `ACTIVE_CREATE` 或 `THIRD_ACTIVE_CREATE` 的活动创建、更新、售罄、恢复或删除消息 | MQ 入口 |
| `insertItemStoreId` | 名称保留自历史合同；其中每个 `itemStoreId` 永远是原品门店商品 ID，不是活动品 ID | 全局 |
| 原品变更投影 | 原品资料变化后，通过 `ITEM_AGG_MULTIPLE_CODE_TOPIC` 将指定维度同步到活动品 | 原品变更 |
| 限购投影 | 独立限购规则向活动品复制或同步的 DB、Redis 和 ES 结果 | 限购继承 |
| 活动限销 | 营销 `LIMIT_SALE` 维护的活动关系标记、活动客户限制和 ES 限销投影；与限购是不同业务 | 营销限销 |
| 必要投影 | 某条规则判定完成时必须一致的 DB、Redis、ES、Kafka、RocketMQ 或外围结果集合 | 全局 |
| 补偿 | 正常链路失败或历史数据缺失后，通过重放、修复 Job 或清理 Job 恢复目标状态 | 异常路径 |
| `restrictSign` | 限购复制标记：0=不复制不同步，1=复制并同步，3=复制不同步 | 活动品创建 |
| `limitSaleSign` | 限销标记：0=无限销，1/2=同步原品限销，3=独立活动限销（特药） | 活动品限销 |
| `activeState` | 活动状态：0=正常，1=售罄/禁用，2=已删除 | 活动关系 |
| `BusinessModel` | 经营模式：1=自营，2=合营，3=三方 | 全局 |

术语核验：2026-09-10 已核对“活动品、裂变品、复制品”对应关系；源码入口和字段证据见 [活动品业务别名](../aliases.md#一品多码活动品)。该日期仅表示术语核验，不更新其他业务规则的核验日期。

## 生命周期地图

```text
营销活动定义
  -> ACTIVE_CREATE / THIRD_ACTIVE_CREATE
  -> ActivityMQType 位掩码分流
  -> 创建 / 更新 / 售罄恢复 / 删除
  -> handActive 四阶段处理
  -> tran -> noTran -> redis -> es
  -> 营销结果消息 / 新增时订单结果消息

原品资料变化
  -> MultipleCodeSyncApiImpl.syncXxx
  -> ITEM_AGG_MULTIPLE_CODE_TOPIC
  -> AggMultiPleCodeListener
  -> ItemStoreCreateApiImpl.aggMultiPleCodeHandle（反射调度）
  -> ActiveHandleTypeEnum 对应投影方法
  -> DB / Redis / ES / Kafka / 三方基础信息消息

异常或历史缺失
  -> fixSyncActiveInfo / refreshRedisActiveRelation
  -> autoDeleteActive / autoPhysicalDeleteActive
  -> handleItemStoreInfoActiveExt / initMultipleCode
  -> 重新核验必要投影
```

生命周期终点以相关规则声明的必要投影在正常处理或补偿后全部一致为准。自营商品裂变接口将 DB 事务提交定义为创建成功；这与全链路投影一致是两个结论，消息重投命中有效规则不会自动恢复后置阶段。

## MQ 商品 ID 不变量

- `ItemStoreInfoActiveCreateStoreMQDTO.insertItemStoreId[].itemStoreId` 永远表示 `originalItemStoreId`。
- 创建场景由消费侧生成新的 `activeItemStoreId`；更新场景由消费侧查询活动关系得到已有 `activeItemStoreId`。
- `PRICE_ONLY(256)` 也不例外：消息输入是原品 ID，Kafka ES 局部更新的 `es_id` 必须是映射后的活动品 ID。
- 任何把 `insertItemStoreId[].itemStoreId` 直接作为活动品 ID 或 ES `es_id` 的实现、测试数据或文档都属于口径错误。

## 自营与三方差异

两条营销活动链结构基本同构，但以下规则不能合并：

| 差异点 | 自营 (`ItemStoreSelfCreateApiImpl`) | 三方 (`ItemStoreThirdCreateApiImpl`) |
|---|---|---|
| MQ Topic | `ACTIVE_CREATE` (`self-activity-item-info-update`) | `THIRD_ACTIVE_CREATE` (`third-activity-item-info-update`) |
| `businessModel` | `SELF_OPERATED` = **1** | `THIRD_PARTY` = **3** |
| `restrictSign` | 固定设为 **1**（复制并同步限购） | 固定设为 **0**（不复制不同步限购） |
| `addItemActiveLimit` 参数 | 第三个参数传 **1** | 第三个参数传 **3** |
| 结果消息日志级别 | `log.error` | `log.warn` |

两条链必须分别验证，不能用其中一条的结果代表另一条。

## 架构设计与核心组件

### Handler 责任链模式

活动品处理由 `ConcreteHandlerConfig` 在 `@PostConstruct` 时构建四条固定责任链。基类 `Handler` 持有 `next` 指针，`process()` 方法根据 `ActiveCreateTypeEnum`（NEW/UPDATE/DELETE/RECOVER/PHYSICAL_DEL）分发到对应抽象方法；当前调用正常返回且 next 非空时才进入下一个 Handler，异常不会由基类兜底。

`MultipleCodeHandleService` 暴露四个入口方法触发四条链，外加 `esPrice()` 独立触发价格局部更新 Handler。

### 四阶段执行顺序

```text
1. tran(qo, commonQO)    -- @Transactional，失败则 handActive 返回 false，后续不执行
2. noTran(qo, commonQO)  -- 无事务，与后两段共用一个外层 try/catch
3. redis(qo, commonQO)   -- 仅在 noTran 没有异常逃出时进入
4. es(qo, commonQO)      -- 仅在 noTran、redis 都没有异常逃出时进入
```

多数具体 Handler 会自行 catch-then-log 并继续责任链；但基类 `Handler.process()` 不捕获异常。任一异常逃出具体 Handler 后，会跳过当前责任链余下 Handler；若异常继续逃出 `noTran` 或 `redis`，还会跳过后续阶段。`handActive` 最终仍可能返回 `true`，因此必须按实际落点核验残缺投影。

### 事务链（9 个 Handler）

| 序号 | Handler | 操作表 | 核心逻辑 | 条件跳过 |
|---|---|---|---|---|
| 1 | `ItemStoreInfoHandler` | `item_store_info` | create：克隆原品主表，空类型归一为 `isDuplicate=1`，自营商品裂变为 `2`（特价活动品 `activeType=10` 清空渠道并置为待上架 `WAIT_PUT_ON`）。update/physicalDel：查 DB 回写 `storeId`/`businessModel` 到 QO。三方品生成雪花 ID 作为 `ioId` | 无 |
| 2 | `ItemStoreChineseDrugRatioHandler` | 中药比例表 | create/update/physicalDel 委托 MinApi | 无 |
| 3 | `ItemStoreInfoActiveHandler` | `item_store_info_active` + `item_store_info_active_del` | create：插入关系表。physicalDel：先写删除备份表再物理删除（审计保护） | 无 |
| 4 | `ItemStoreInfoExtHandler` | `item_store_info_ext` | create/update：复制原品扩展。physicalDel：物理删除扩展 | delete/recover 空实现 |
| 5 | `ItemStorePriceActiveRuleHandler` | `item_store_price_active_rule` | create：仅 type2 写入有效价格规则，失败抛异常；physicalDel：按活动品 ID 物理删除，异常抛出 | type1 create 跳过；update/delete/recover 空实现 |
| 6 | `ItemStoreChannelStatusAndStopSaleLogHandler` | 渠道状态 + 停售日志 | create：复制渠道状态。physicalDel：物理删除 | update/delete/recover 空实现 |
| 7 | `ItemOnOffShelfInfoHandler` | 上下架信息 | create：仅复制原品上下架记录；自动上架门禁由非事务链末尾 `ItemAutoOnShelftHandler` 执行。physicalDel：物理删除 | update/delete/recover 空实现 |
| 8 | `RedisItemStoreInfoActiveRelationHandler` | Redis | create/update：SADD 正向关系 + SET 反向关系。delete：尝试 SREM 正向关系。physicalDel：SET 删除标记 key | commonQO 或 ID 为空时跳过。**嵌在事务链中，DB 回滚时 Redis 不回滚；创建经过GenericFastJsonRedisSerializer后与raw SREM的双层序列化一致；实际移除数未检查，异常被捕获** |
| 9 | `ItemStoreInfoActiveExtendHandler` | `item_store_info_active_extend` | create：插入商圈扩展。update：更新商圈扩展。physicalDel：物理删除 | delete/recover 空实现 |

**关键特征**：事务链中 `ItemStoreInfoHandler` 通过修改 QO 对象传递 `storeId`/`businessModel` 等状态，后续 Handler 依赖这些值。`RedisItemStoreInfoActiveRelationHandler` 虽操作 Redis，但被配置在事务链中（第 8 位），DB 事务回滚时 Redis 操作不回滚。

### 非事务链（16 个 Handler）

多数非事务 Handler 在自身业务调用处 catch-then-log，因此局部失败通常不中断后续 Handler；但基类没有统一兜底，仍须以具体 Handler 是否捕获为准。

| 序号 | Handler | 操作表 | 条件跳过 |
|---|---|---|---|
| 1 | `ItemStoreSaleAreaDetailHandler` | `item_store_sale_area_detail` | `saleAreaSign == null` 或 `== 0` 时跳过 |
| 2 | `ItemStorageHandler` | `item_storage` | **自营和合营跳过**（仅三方执行） |
| 3 | `ItemStorageGradeHandler` | `item_storage_grade` | 无条件（原 businessModel 判断已注释） |
| 4 | `ItemStorePriceHandler` | `item_store_price` | **自营和合营跳过**（仅三方执行） |
| 5 | `ItemMedicalInsuranceSettingHandler` | `item_medical_insurance_setting` | 无 |
| 6 | `ItemStoreSaleClassifyRefHandler` | `item_store_sale_classify_ref` | 无 |
| 7 | `ItemStoreFileHandler` | `item_store_file` | 无 |
| 8 | `MultipleItemBrandRefHandler` | `item_brand_ref` | 无 |
| 9 | `ItemRestrictHandler` | `item_restrict` + `item_restrict_cust` + `item_restrict_record` | create：仅 `restrictSign == 1` 或 `== 3` 时执行 |
| 10 | `ItemForbidRecordHandler` | `item_store_forbid_record` | 无 |
| 11 | `ItemOutBoundLimitHandler` | `item_outbound_limit` | 无 |
| 12 | `ItemBackLimitHandler` | `item_back_limit` | 无 |
| 13 | `ItemCannotPutonReasonNoTranHandler` | `item_cannot_puton_reason` | 无 |
| 14 | `ItemDailyPriceRangeHandler` | `item_daily_price_range` | 无 |
| 15 | `ItemActiveLimitHandler` | `item_active_limit` | create：仅 `limitSaleSign == 3` 时执行。update：仅 `limitSaleSign == 3` 且 `isRestrict != 1` 时执行。**直接使用 Mapper 而非全部通过 MinApi** |
| 16 | `ItemAutoOnShelftHandler` | 活动品上下架相关投影 | 仅 create 调用 `autoOnShelf`；三方或特价活动品执行原品门禁，异常捕获后继续后续阶段；update/delete/recover/physicalDel 为空 |

### Redis 链（2 个 Handler）

| 序号 | Handler | 核心逻辑 |
|---|---|---|
| 1 | `RedisItemStoreInfoActiveCreateHandler` | NEW/UPDATE/DELETE 统一执行 5 个 Redis 刷新：禁售记录、限购、价格、库存、医保。每步独立 try-catch |
| 2 | `RedisItemCannotReasonHandler` | 刷新/删除不可上架原因缓存 |

### ES 链（4 个 Handler）

| 序号 | Handler | 核心逻辑 |
|---|---|---|
| 1 | `EsItemStoreSearchHandler` | 搜索索引。physicalDel 先备份再删除 |
| 2 | `EsItemStoreCategoryHandler` | 门店分类索引 |
| 3 | `EsItemPlatformCategoryHandler` | 平台分类索引 |
| 4 | `EsItemSalesHandler` | 销售时间字段 |

### 独立 Handler

| Handler | 调用方式 | 逻辑 |
|---|---|---|
| `EsItemStorePriceOnlyHandler` | `MultipleCodeHandleService.esPrice()` | 仅 UPDATE 时有逻辑，用于 `PRICE_ONLY(256)` 场景的 ES 价格局部更新。无 try-catch，异常直接传播 |

## 数据模型与存储

### 核心数据表

#### `item_store_info_active` -- 活动品关系主表

| 字段 | 类型 | 说明 |
|---|---|---|
| `info_active_id` | BIGINT (PK) | 自增主键 |
| `active_id` | BIGINT | 活动 ID（营销侧分配） |
| `active_name` | VARCHAR | 活动名称 |
| `active_type` | INT | 活动类型 |
| `active_state` | INT | 0=正常，1=售罄/禁用，2=已删除 |
| `active_start_date` | DATE | 活动开始日期 |
| `active_end_date` | DATE | 活动结束日期 |
| `active_start_time` | VARCHAR | 日内开始时间（HH:mm，可空） |
| `active_end_time` | VARCHAR | 日内结束时间（HH:mm，可空） |
| `limit_sale_sign` | TINYINT | 限销标记：0=不复制，1/2=同步原品，3=独立 |
| `sale_area_sign` | TINYINT | 商圈标记：0=不复制，1=同步原品 |
| `original_item_store_id` | BIGINT | 原品商品 ID |
| `active_item_store_id` | BIGINT | 活动品商品 ID |
| `active_timestamp` | BIGINT | 营销更新时间戳 |
| `activity_label_item_id` | VARCHAR | 营销标识 ID |
| `store_id` | BIGINT | 店铺 ID |
| `group_id` | VARCHAR | 分组 ID（consumer 侧扩展，CC 侧无此字段） |

#### `item_store_info_active_del` -- 活动品关系删除备份表

结构与主表几乎一致，额外增加 `del_time`（删除时间）和 `group_id`。物理删除时先从主表归档到此表，再执行物理删除（审计保护）。

#### `item_store_info_active_ext` -- 活动扩展属性表（EAV 模式）

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | BIGINT (PK) | 自增主键 |
| `active_id` | BIGINT | 活动 ID |
| `active_type` | INT | 活动类型 |
| `type` | INT | 属性类型：1=专销，2=禁销，3=商圈区域 |
| `value` | VARCHAR | 具体值 |

#### `item_store_info_active_extend` -- 活动品商圈扩展表

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | BIGINT (PK) | 自增主键 |
| `active_id` | BIGINT | 活动 ID |
| `active_type` | INT | 活动类型 |
| `area` | VARCHAR | 区域（逗号分隔） |
| `item_store_id` | BIGINT | 活动品商品 ID |
| `original_item_store_id` | BIGINT | 原品商品 ID |

### 活动品投影涉及的关联表

活动品创建时从原品复制或同步的关联表（由 Handler 链处理）：

| 表名 | Handler | 说明 |
|---|---|---|
| `item_store_info` | `ItemStoreInfoHandler` | 门店商品主表（克隆） |
| `item_store_info_ext` | `ItemStoreInfoExtHandler` | 门店商品扩展表 |
| `item_store_channel_status` | `ItemStoreChannelStatusAndStopSaleLogHandler` | 渠道上下架状态 |
| `item_on_off_shelf_info` | `ItemOnOffShelfInfoHandler` | 上下架信息 |
| `item_store_sale_area_detail` | `ItemStoreSaleAreaDetailHandler` | 商圈明细 |
| `item_storage` | `ItemStorageHandler` | 库存（仅三方） |
| `item_storage_grade` | `ItemStorageGradeHandler` | 库存等级 |
| `item_store_price` | `ItemStorePriceHandler` | 门店价格（仅三方） |
| `item_medical_insurance_setting` | `ItemMedicalInsuranceSettingHandler` | 医保设置 |
| `item_store_sale_classify_ref` | `ItemStoreSaleClassifyRefHandler` | 销售分类关联 |
| `item_store_file` | `ItemStoreFileHandler` | 门店文件 |
| `item_brand_ref` | `MultipleItemBrandRefHandler` | 品牌关联 |
| `item_restrict` + `item_restrict_cust` | `ItemRestrictHandler` | 限购（按 restrictSign） |
| `item_store_forbid_record` | `ItemForbidRecordHandler` | 禁售记录 |
| `item_outbound_limit` | `ItemOutBoundLimitHandler` | 出库限制 |
| `item_back_limit` | `ItemBackLimitHandler` | 退货限制 |
| `item_cannot_puton_reason` | `ItemCannotPutonReasonNoTranHandler` | 不可上架原因 |
| `item_daily_price_range` | `ItemDailyPriceRangeHandler` | 每日价格区间 |
| `item_active_limit` | `ItemActiveLimitHandler` | 活动客户限制（limitSaleSign=3） |

### Redis Key 设计

| Key 模式 | 类型 | 内容 | Handler |
|---|---|---|---|
| `cache:ITEM:ITEM_ORIGINAL_ACTIVE_RELATION:` + originalItemStoreId | Set | JSON 序列化的 `ItemOriginalActiveRelationRedisDTO` 集合（含 activeId、activeType、activeItemStoreId） | `RedisItemStoreInfoActiveRelationHandler` |
| `cache:ITEM:ITEM_ACTIVE_ORIGINAL_RELATION:` + activeItemStoreId | String | 原品 ID（Long） | `RedisItemStoreInfoActiveRelationHandler` |
| `cache:ITEM:ITEM_ACTIVE_DEL:` + activeItemStoreId | String | 物理删除时记录 originalItemStoreId | `RedisItemStoreInfoActiveRelationHandler` |

Redis 链 Handler 额外刷新的缓存（Key 由各业务模块定义）：禁售记录、限购、价格、库存、医保设置、不可上架原因。

### MQ Topic 映射

#### RocketMQ（调度与业务消息）

| Topic | Consumer Group | Listener | 职责 |
|---|---|---|---|
| `self-activity-item-info-update` | 同名 | `ItemStoreInfoActiveSelfCreateMQListener` | 自营活动品入口 |
| `third-activity-item-info-update` | 同名 | `ItemStoreInfoActiveThirdCreateMQListener` | 三方活动品入口 |
| `item_agg_multiple_code` | 同名 | `AggMultiPleCodeListener` | 聚合投影调度（反射分发） |
| `item_limit_sale_to_es` | 同名 | `ItemLimitSaleListener` | 限销数据同步到 ES |
| `item_active_limit_sale_to_es` | 同名 | `ItemLimitSaleActiveListener` | 活动品限销同步到 ES |
| `item_sync_restrict_to_es` | 同名 | `SyncRestrictToEsListener` | 限购信息同步到 ES |
| `core_item_has_restricted_send` | 同名 | `HasRestrictedListener` | 更新"是否有限购"标记 |

#### Kafka（ES 写入管道）

| Topic | 用途 |
|---|---|
| `jzzc-item-limit` | 原品限销数据写 ES |
| `jzzc-item-active-limit` | 活动品限销数据写 ES |
| `jzzc-item-restrict` | 限购数据和"是否有限购"标记写 ES |

### ActivityMQType 位掩码

| 枚举值 | 位值 | 维度 | 含义 |
|---|---|---|---|
| `MAIN_INFO` | 1 | ACTIVITY | 主活动信息变更 |
| `LIMIT_SALE` | 2 | ACTIVITY | 限销规则变更 |
| `SALE_AREA` | 4 | ACTIVITY | 商圈规则变更 |
| `ITEM_CHANGE` | 8 | ITEM | 商品变化 |
| `SOLD_OUT` | 16 | ITEM | 商品售罄 |
| `RECOVER_FROM_SOLD_OUT` | 32 | ITEM | 售罄恢复 |
| `DELETE_ACTIVITY` | 64 | DELETE | 逻辑删除 |
| `PHYSICAL_DELETE_ACTIVITY` | 128 | DELETE | 物理删除 |
| `PRICE_ONLY` | 256 | ITEM | 仅更新 ES 价格 |

分流优先级：DELETE > PRICE_ONLY > ACTIVITY_CHANGE / ITEM_CHANGE（后两者可在同一消息中组合执行）。

## 系统入口与职责

| 入口类型 | 仓库 | 入口 | 核心处理 |
|---|---|---|---|
| 自营商品裂变写入 | `jzt-item-web` → `jzt-item-consumer` | `/item/store/fission/create` → `core_item-web_product-fission-create` | `ProductFissionCreateService#create`，见 `MC-SYNC-002` |
| 按活动类型反查原品 | `jzt-item-cc` | `batchGetOriginalItemStoreIdDB` | 只读关系表，不过滤删除态，见 `MC-ENTRY-001` |
| 自营营销活动写入 | `jzt-item-consumer` | `Topics.ACTIVE_CREATE` | `ItemStoreInfoActiveSelfCreateMQListener` -> `ItemStoreSelfCreateApiImpl` |
| 三方营销活动写入 | `jzt-item-consumer` | `Topics.THIRD_ACTIVE_CREATE` | `ItemStoreInfoActiveThirdCreateMQListener` -> `ItemStoreThirdCreateApiImpl` |
| 原品变更投影（Dubbo） | `jzt-item-cc` | `MultiPleCodeSyncApi.syncXxx` | `MultipleCodeSyncApiImpl`（Dubbo 对外入口） |
| 原品变更投影（本地） | `jzt-item-consumer` | `MultipleCodeSyncApiImpl.syncXxx` | 组装 `ActiveHandleTypeEnum` 列表并发送聚合消息 |
| 聚合消息消费 | `jzt-item-consumer` | `ITEM_AGG_MULTIPLE_CODE_TOPIC` | `AggMultiPleCodeListener` -> `ItemStoreCreateApiImpl.aggMultiPleCodeHandle`（反射调度） |
| 关系查询（Dubbo） | `jzt-item-cc` | `ItemStoreInfoActiveMinApi`、`ItemStoreInfoActiveCommonApi` | Redis 查询原品到活动品、活动品到原品关系 |
| 关系查询（本地） | `jzt-item-consumer` | `ItemStoreInfoActiveMinApiImpl` | 同上，加 DB 查询和补偿执行 |
| 前台关系查询（本地只读） | `item-front-server` | `ItemStoreInfoActiveCommonService` | 直接读取 `ITEM_ACTIVE_ORIGINAL_RELATION`，支持单个和批量活动品反查原品，不触发写入或补偿 |
| 显式修复 | `jzt-item-consumer` | `fixSyncActiveInfo` | 按声明类型重放投影 |
| Redis 关系修复 | `jzt-item-consumer` | `refreshRedisActiveRelation` | 从 DB 重建 Redis 关系集合 |
| 定时过期清理 | `jzt-item-consumer` | `autoDeleteActiveJobHandler` | 过期活动发 `DELETE_ACTIVITY(64)` 消息 |
| 定时物理清理 | `jzt-item-consumer` | `autoPhysicalDeleteActiveJobHandler` | 达到保留期的已删除活动发 `PHYSICAL_DELETE_ACTIVITY(128)` 消息 |
| 初始化补齐 | `jzt-item-consumer` | `initMultipleCode` | 补齐 `storeId`、`activeId`、`isDuplicate` |

同名实现必须按仓库区分：

- `jzt-item-cc` 的 `MultipleCodeSyncApiImpl`、`ItemStoreInfoActiveMinApiImpl` 和 `ItemStoreInfoActiveCommonApiImpl` 是 `@DubboService` 对外入口。
- `jzt-item-consumer` 的同名服务承担本地投影组装、关系读写和补偿执行。
- `jzt-item-cc` 的 `ItemStoreCreateApiImpl` 已废弃（`@Deprecated(since="20260209")`），方法为空；聚合消息的实际反射调度位于 `jzt-item-consumer` 的 `ItemStoreCreateApiImpl`。

## 生命周期文档

- [活动创建](lifecycle/activity-create.md)
- [活动更新](lifecycle/activity-update.md)
- [限购活动品投影](lifecycle/restriction-projection.md)
- [原品变更投影](lifecycle/original-sync.md)
- [售罄与恢复](lifecycle/sold-out-recovery.md)
- [活动删除](lifecycle/activity-delete.md)
- [补偿与最终一致](lifecycle/compensation.md)

## 规则索引

| 规则 | 含义 | 状态 |
|---|---|---|
| [MC-ACT-001](rules/MC-ACT-001.md) | 营销活动消息按 `ActivityMQType` 分流 | 有效 |
| [MC-ACT-002](rules/MC-ACT-002.md) | 事务段成功后按场景发送结果消息 | 有效 |
| [MC-ENTRY-001](rules/MC-ENTRY-001.md) | 写入、查询和补偿入口按仓库职责分层 | 有效 |
| [MC-SYNC-001](rules/MC-SYNC-001.md) | 原品变更按声明的投影类型同步有效活动品 | 有效 |
| [MC-SYNC-002](rules/MC-SYNC-002.md) | 活动品处理保持四阶段顺序 | 有效 |
| [MC-RESTRICT-001](rules/MC-RESTRICT-001.md) | 独立限购规则按经营类型投影到活动品 | 有效 |
| [MC-LIMIT-001](rules/MC-LIMIT-001.md) | 一品多码按营销 LIMIT_SALE 维护活动品限销投影 | 有效 |
| [MC-SOLD-001](rules/MC-SOLD-001.md) | 售罄和恢复只处理有效、未删除活动品 | 有效 |
| [MC-DEL-001](rules/MC-DEL-001.md) | 逻辑删除分批走正常删除处理链 | 有效 |
| [MC-DEL-002](rules/MC-DEL-002.md) | 物理删除与逻辑删除使用不同消息类型和处理类型 | 有效 |
| [MC-SELF-001](rules/MC-SELF-001.md) | 自营入口和 `restrictSign` 规则 | 有效 |
| [MC-THIRD-001](rules/MC-THIRD-001.md) | 三方入口和 `restrictSign` 规则 | 有效 |
| [MC-SHELF-001](rules/MC-SHELF-001.md) | 三方活动品继承原品上架校验结果 | 有效 |
| [MC-COMP-001](rules/MC-COMP-001.md) | 指定投影能力可通过 `fixSyncActiveInfo` 重放 | 有效 |
| [MC-COMP-002](rules/MC-COMP-002.md) | Redis 原品活动品关系可显式重建 | 有效 |
| [MC-CONS-001](rules/MC-CONS-001.md) | 最终完成以必要投影一致为准 | 有效 |

完整场景见[生命周期验证矩阵](verification/lifecycle-cases.md)。

## 关键代码索引

### 核心入口类

| 类 | 路径 | 职责 |
|---|---|---|
| `ItemStoreSelfCreateApiImpl` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/self/service/impl/` | 自营活动品创建/更新/删除/售罄/恢复全流程 |
| `ItemStoreThirdCreateApiImpl` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/third/service/impl/` | 三方活动品全流程（结构同自营，差异见"自营与三方差异"） |
| `ItemStoreInfoActiveMinApiImpl` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/` | 核心操作实现（~4100 行），覆盖 DB/Redis/ES 全生命周期 |
| `MultipleCodeSyncApiImpl` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/` | 原品变更投影组装（syncXxx 方法） |
| `ItemStoreCreateApiImpl` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/service/impl/` | 聚合消息反射调度（`aggMultiPleCodeHandle`） |
| `MultipleCodeHandleService` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/` | Handler 链入口（tran/noTran/redis/es/esPrice） |
| `ConcreteHandlerConfig` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/` | Handler 链构建（@PostConstruct 初始化 4 条链） |
| `Handler` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/multiplecode/handle/` | Handler 抽象基类（process 分发 + next 链传递） |

### Dubbo 对外入口（jzt-item-cc）

| 类 | 路径 | 状态 |
|---|---|---|
| `MultipleCodeSyncApiImpl` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/multiplecode/` | 活跃 |
| `ItemStoreInfoActiveMinApiImpl` | 同上 | 活跃 |
| `ItemStoreInfoActiveCommonApiImpl` | 同上 | 活跃 |
| `ItemStoreCreateApiImpl` | 同上 | **已废弃**（since 20260209），方法为空 |

### MQ Listener

| 类 | 路径 | Topic |
|---|---|---|
| `ItemStoreInfoActiveSelfCreateMQListener` | `jzt-item-consumer/.../rocketmq/consumer/core/` | 自营活动品 |
| `ItemStoreInfoActiveThirdCreateMQListener` | 同上 | 三方活动品 |
| `AggMultiPleCodeListener` | `jzt-item-consumer/.../rocketmq/consumer/nocore/` | 聚合投影 |
| `ItemLimitSaleListener` | 同上 | 限销 -> ES |
| `ItemLimitSaleActiveListener` | 同上 | 活动限销 -> ES |
| `SyncRestrictToEsListener` | 同上 | 限购 -> ES |
| `HasRestrictedListener` | 同上 | 是否有限购标记 |

### 核心枚举

| 枚举 | 路径 | 用途 |
|---|---|---|
| `ActivityMQType` | `jzt-item-consumer/.../multiplecode/dto/` | MQ 消息类型位掩码（9 个值） |
| `ActiveCreateTypeEnum` | 同上 | Handler 操作类型（NEW/UPDATE/DELETE/RECOVER/PHYSICAL_DEL） |
| `ActiveHandleTypeEnum` | `item2/jzt-item-cc/jzt-item-client/.../multiplecode/dto/` | 反射调度枚举（28 个值），跨仓共享 |
| `BusinessModelEnum` | `jzt-item-consumer/.../enums/` | 经营模式（SELF=1/JOINTLY=2/THIRD=3） |

## 任务理解卡

涉及一品多码的修改前必须填写：

```text
业务能力：一品多码
生命周期阶段：
触发入口：
适用规则：
影响仓库：
影响投影：
必须保持的业务不变量：
失败与补偿入口：
验证案例：
来源冲突检查：
```

存在空项、只写"见代码"或发现来源冲突时，不得进入修改。

## GitNexus 查询建议

- group：`repo="@item-domain"`
- 单仓：`repo="jzt-item-consumer"`
- 推荐查询：`一品多码 活动品 创建 修改 删除 售罄 恢复`
- 推荐符号：`ItemStoreSelfCreateApiImpl`、`ItemStoreThirdCreateApiImpl`、`MultipleCodeSyncApiImpl`、`ItemStoreInfoActiveMinApiImpl`、`ItemStoreInfoActiveCommonApiImpl`、`ItemStoreCreateApiImpl`

## 2026-09-21 增量更新

新增自营商品裂变入口、共享事务链第 5 位价格规则 Handler、物理删除规则清理及 DB 按活动类型反查原品入口。源码与既有完成记录的差异见 [本轮复核记录](semantic-review-2026-09-21.md)；当前是否已发布以该记录及 `.wiki-state.json` 为准，不能仅根据本页变化认定发布成功。

## 当前证据边界

Wiki 版本和仓库 commit 基线见 [.wiki-state.json](.wiki-state.json)。

基础生命周期规则于 2026-06-09 按 `jzt-item-consumer` 当前代码核验；限购活动品投影于 2026-06-10 结合 `jzt-item-consumer` 和 `jzt-item-cc` 当前代码补充核验。2026-06-16 全量深度重新梳理，补充了 Handler 链逐 Handler 分析、数据模型四表结构、Redis Key 设计、MQ Topic 映射、自营/三方差异对比和关键代码索引。

### 阻塞备注（Run qoder-regenerate-20260622，已解除）

~~PR-QUOTA-001 / PR-STEP-001 external_baseline_missing~~：外部规则基线已确认。

# 持续补充待办

### 开放待办

- [ ] **[open]** **[P1]** 各 Handler 字段级读写字段清单已完成初步梳理（见 deep-scan-conflicts.md），但 `ItemStoreInfoActiveMinApiImpl`（~4100 行）内部 SQL 级字段映射尚未逐条列出。下一步：结合 Mapper XML 逐 SQL 提取字段列表。
- [ ] **[open]** **[P1]** MQ 幂等与乱序：`activeTimestamp` 校验已被注释（自营和三方 Listener 均如此），当前幂等依赖 ORDERLY 消费 + DB UPSERT 语义。需业务确认：是否需要在应用层恢复时间戳校验以防止乱序覆盖。证据：`ItemStoreInfoActiveSelfCreateMQListener` L62-66、`ItemStoreInfoActiveThirdCreateMQListener` L62-66。
- [ ] **[open]** **[P2]** 外围营销和订单系统对 `sendResultMQ`/`sendResultMQToOrder` 结果消息的消费方字段依赖未追踪到。Topic：`ItemStoreInfoActiveCreateResultRocketService`、`ItemStoreInfoActiveCreateResultToOrderService`。需跨仓追踪消费方。

### 已确认风险（confirmed-risk）

- CONF-002：type2 渠道待上架及渠道原因清理已修复；主表初始原因及DataX/Kafka到ES的运行结果仍待核验，见 `MC-SHELF-001`、`MC-V-065`。
- CONF-003：聚合扩展null QO缺陷已修复，补建使用目标主表身份，6项专项隔离测试通过、运行验收未执行，见 `MC-SYNC-001`、`MC-V-066`。

两项已由用户确认按当前源码记录并保留待办；未实施业务修复，责任人尚未指派。

### 已处置记录

| 原待办 | 处置状态 | 处置说明 |
|---|---|---|
| 三方日志前缀错误 | **resolved** | 已修复，4 处日志前缀已全部统一为“一品多码-三方-” |
| Redis/DB 事务不一致 | **dismissed** | 设计如此，Redis/DB 不一致时根据日志人工处理，补偿入口 `refreshRedisActiveRelation` 可从 DB 重建 Redis |
| 各 Handler 的精确读写字段 | **resolved** (初步) | 本次扫描完成 30 个 Handler 的操作矩阵分析（tran 7 + notran 15 + redis 3 + es 5），见 deep-scan-conflicts.md Handler 操作矩阵节。MinApiImpl 内部 SQL 级字段尚待细化。 |
| MQ 幂等与乱序行为 | **resolved** (初步) | 已确认：(1) 两个创建 Listener 使用 ORDERLY 消费；(2) activeTimestamp 校验已注释；(3) DB 层通过 getListWithDeleteByOriginalItemStoreIds 查询区分新增/更新，提供隐式幂等；(4) 超过 MAX_RETRY_TIMES 后仅日志不重试。 |
| `1/2` 业务名称未确定 | **dismissed** | 专销(1)与禁销(2)的数值对应关系已在 `getLimit()` 方法中通过 `blackOrWhite` 字段区分（1=黑名单/reject, 2=白名单/only），属于命名确认而非代码 gap。证据：`ItemStoreThirdCreateApiImpl.getLimit()` L487-517。 |


2026-08-27 增量复核（revision 20）：对比基线 commit 核验 15 条规则证据文件，发现 39 条漂移。主要变更：
- **MC-RESTRICT-001**（V1048248）：同一商品支持多条限购数量限制/同步ERP限购（`item_restrict_record` 多条明细、分批广播），规则卡已于 2026-08-24 人工更新
- **MC-DEL-002**（Y1073144）：物理删除新增清理活动品价格/库存/医保三类 Redis 投影，规则卡已于 2026-08-24 人工更新
- **MC-SHELF-001**：三方活动品创建继承原品上架校验结果，规则卡已于 2026-08-12 人工更新
- **MC-LIMIT-001**（Y1071266）：限销 Listener 慢 SQL 优化（分批100条查询），过滤 limitType 空值防空指针；业务规则不变
- **MC-ACT-001/002、MC-CONS-001、MC-DEL-001 等**（V1048248）：createQO/updateQO 新增 isRestrict=0，配合限购表初始化；业务流程不变
- **多文件共享漂移**（Y1068611 ES8）：XxlJobHandler、主流程类因 ES8 依赖注入共同漂移；一品多码核心逻辑不变

2026-09-04 增量复核（revision 21）：对比基线 commit 核验 16 条规则证据文件。主要变更：
- **MC-SHELF-001**（需求 1069746 特价一品多码-自营、V1054003 店铺核心证照校验）：特价活动品（`activeType=10`）在 `createDBStoreInfo` 清空渠道并置为待上架，在非事务链末尾 `ItemAutoOnShelftHandler#create` 调用 `autoOnShelf`，与三方品同样进行原品上架门禁校验（自营特价调用 `putOnCheckV2`，三方品调用 `thirdPutOnCheckV2`），通过则请求上架（`PUT_ON`），validIds为空则请求下架（`TAKE_DOWN`，原因 `MANUAL_OTHER_STOP`）；更新响应未核验，不能据此确认最终状态；规则卡及验证案例 `MC-V-044` 已更新。
- **多文件共享漂移**（首推标签 V1065751、核心证照门禁 V1054003 等）：`XxlJobHandler` 新增首推刷新 Job、`SaleApiClient` 增加日志、`ItemCheckThirdStoreInfoApiImpl` / `ItemStoreInfoApiImpl` 自动填充 `storeId`；一品多码相关规则自身业务不变量与核心链路保持稳定。

2026-09-11 定向纠错：9 月 9 日提交 `ea02efece` 已包含在 revision 27 基线中，但旧正文遗漏了自动上架拆分。本次修正 `MC-SHELF-001`、`MC-SYNC-002`、创建生命周期和验证矩阵：事务链仅复制上下架记录，非事务链第 16 位 `ItemAutoOnShelftHandler` 执行 `autoOnShelf`，局部异常不回滚已完成事务。上述历史复核记录不代表当前调用位置；本次仅核验此变更范围。指纹一致和发布通过不等于逐句语义审校。
