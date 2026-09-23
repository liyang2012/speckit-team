# PR-QUOTA-001 购买额度与适用客户范围

## 状态

有效，当前存在旧表与新明细表双读路径，客户匹配、删除清理和下游投影仍有代码风险。2026-08-21 按当前代码全量复核：`hasRestricted` 判定与订单 Redis 同步已统一收敛到 `HasRestrictedListener` 聚合链路，ES 客户关系投影来源已从 `item_restrict_cust` 切换到 `item_restrict_record`，ERP 来源明细引入导单系数换算。

## 规则

购买额度当前存在两套数据来源：旧 `item_restrict` 聚合记录和新 `item_restrict_record` 规则明细。两套表使用相同的日/周/月/单笔额度字段：

| 周期 | 最大数量 | 最大次数 |
|---|---|---|
| 日 | `day_count` | `day_times` |
| 周 | `week_count` | `week_times` |
| 月 | `month_count` | `month_times` |
| 单笔订单 | `order_count` | 无 |

旧路径的前台适用范围判定为：

```text
无区域、客户类型、指定客户和客户标签
  -> 对全部客户生效

否则：
  (区域与客户类型组合命中)
  OR 指定客户命中
  OR 客户标签有交集
```

区域和客户类型组合遵循：

- 两者都配置时必须同时命中。
- 只配置一个时只校验已配置项。
- 前台区域集合包含 `01` 时视为全国命中。

指定客户来自 `item_restrict_cust`。客户标签按逗号拆分后，只要存在交集即命中。

新路径由配置开关控制：CC 使用 `versionFlag.itemRestrictRecordVersionFlag`，`item-front-server` 使用独立的 `versionFlag.itemRestrictRecordBitmapVersionFlag`，代码默认值均为 `false`，实际环境值未在仓库内验证。开关开启后：

- 额度与客户范围从 `item_restrict_record` 读取；指定客户按 `cust_id` 精确查询，区域/客户类型和标签按 `restrict_type` 分支匹配。
- 同一商品命中多条明细时，`ItemRestrictRecordAggregator` 对每个额度维度取非空最小值。
- `item-front-server` 优先从本机 RoaringBitmap runtime 缩小候选，runtime 未初始化或查询异常时回退数据库。
- `startNum` 和 `minUnit` 仍从旧 `item_restrict` 补入，因此新额度明细不替代旧步长来源。

新旧开关是两个独立配置，不能根据 CC 已切换推断前台也已切换；环境切换状态必须从 Nacos 和运行日志确认。

`hasRestricted` 的当前判定链：`HasRestrictedListener` 消费 `HasRestrictedSyncEvent` 后，从 `item_restrict_record` 查询该商品的全部明细，对日/周/月数量与次数、单笔数量 7 个维度取**非空最小值**，任一度量维度非空即 `hasRestricted=1`，并将聚合结果（额度取最小值、区域/客户类型/标签取第一条记录的非空字段）`batchInsertOrUpdate` 回写旧主表 `item_restrict`。仅配置 `startNum`、`minUnit`、区域、客户类型、指定客户或客户标签，不会单独将 `hasRestricted` 置为 `1`。

ES 客户关系投影来源已切换：`SyncRestrictToEsListener` 不再按 `restrictId` 从 `item_restrict_cust` 查客户，而是按 `itemStoreId` 从 `item_restrict_record` 的 `getRestrictCustInfoByItemStoreId` 聚合客户关系。少于 500 条写入 `custIds`，至少 500 条只写 `isCustRef=true`。

ERP 来源明细：`dataXBatchAddRestrict`（Web）从 DataX 数据提取 ERP 销售限制（`LIMSELLTYPECODE` 为 LS001/LS003 且 `LIMITSELLQTY>0`），构造 `source=1` 的 `item_restrict_record` 明细，由 CC `erpBatchAddRestrictRecord` 写入（仅自营商品）。写入时按导单系数换算：`orderCount = ERP限购数量 ÷ itemRatio`（保留整数，向下取整）。导单系数变化时由 `ItemRatioSyncErpRestrictRecordListener` 按 `×beforeItemRatio ÷ itemRatio` 重算 ERP 来源明细。

维护入口变化：自营、合营的限购新增已迁移到新明细接口 `/item/restrictRecord`（`ItemRestrictRecordController`），旧 `ItemRestrictController#addItemRestrict` 仅保留三方场景（非三方返回"自营、合营请使用新的限购新增接口"）。新明细接口不经过审核流程，直接执行增删。

## 适用范围

- 自营、合营和三方门店商品的额度限购。
- 商品中心查询、维护、批量导入和删除。
- 标准前台商品查询和订单侧日周月限制。
- 指定客户关系少于 500 条和至少 500 条两种 ES 查询路径。

起订量和最小可售单位的计算不由本规则定义，见 `PR-STEP-001`。
购物中心和批量采购的独立消费语义见 `PR-CHANNEL-001`。

## 必要投影

- MySQL：`item_restrict` 额度和适用范围。
- MySQL：新路径的 `item_restrict_record` 规则明细。
- MySQL：`item_restrict_cust` 指定客户关系。
- MySQL：`item_restrict_cust_change_record` 客户增删历史。
- 订单侧 Redis：日、周、月最大数量和次数。
- ES：额度、区域、客户类型、客户标签、客户关系标记和客户集合。
- MySQL/ES：`hasRestricted`。
- 一品多码：需要继承限购的活动品投影。
- 前台 runtime：新路径启用时，明细 ID 对应的本机记录和 bitmap 与 DB 当前有效记录一致。

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java`
  - `addItemRestrict`（仅三方场景；自营/合营迁移至新接口）
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictRecordController.java`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordService.java`
  - `dataXBatchAddRestrict`
  - `dataXBatchDelRestrict`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdRestrictController.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`
  - `addExamine`
  - `addItemRestrict`
  - `batchUpdateItemRestrictAndCust`
  - `batchUpdateItemRestrictAll`
  - `deleteRestrictByIds`
  - `fillHasRestricted`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictRecordApiImpl.java`
  - `batchAddRestrictRecord`
  - `erpBatchAddRestrictRecord`
  - `getRecordInfo`
  - `getThirdRecordInfoByItemStoreId`
  - `fillRestrictRecordDTOList`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictV2ApiService.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/restrict/ItemRestrictRecordMatcher.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/restrict/ItemRestrictRecordAggregator.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictServiceImpl.java`
  - `findRestrictByItemStoreIds`
  - `multiFindRestrictByItemStoreIdsV2`
  - `fillRestrictDTOSV2`
  - `isAreaAndCustTypeNo`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictServiceV2Impl.java`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictRecordRuntimeQueryServiceImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemRatioSyncErpRestrictRecordListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/HasRestrictedListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemRestrictApiImpl.java`
  - `syncRestrictOrder`

## 验证案例

- **Given** 一条限购未配置任何客户范围，并配置每日最大数量。
- **When** 任意客户查询该商品。
- **Then** 返回每日最大数量，`hasRestricted = 1`。

- **Given** 同时配置区域和客户类型。
- **When** 客户只命中其中一个条件。
- **Then** 不返回额度限购；只有两者同时命中才生效。

- **Given** 客户不命中区域和类型，但存在于指定客户表。
- **When** 查询限购。
- **Then** 仍返回完整额度限购。

- **Given** 一条规则只有客户标签，客户标签与规则标签有交集。
- **When** 查询限购。
- **Then** 规则生效；无交集时不生效。

- **Given** 同一商品在 `item_restrict_record` 有多条明细，日/月数量大小不同。
- **When** 发送 `HasRestrictedSyncEvent`。
- **Then** `HasRestrictedListener` 按维度取非空最小值回写旧主表，任一维度非空则 `has_restricted=1`，并同步订单 Redis、Kafka ES 标记与限购信息 ES。

- **Given** ERP 同步一条 `source=1` 的限购明细，商品存在导单系数。
- **When** `erpBatchAddRestrictRecord` 写入。
- **Then** `orderCount = ERP限购数量 ÷ itemRatio`（向下取整）；导单系数变化后由 `ItemRatioSyncErpRestrictRecordListener` 重算。

## 异常与补偿

- `SyncRestrictToEsListener` 达到最大重试次数（16 次）后只记录日志，需要重放消息并回查 ES。
- `HasRestrictedListener` 最多重试 3 次，耗尽后只记录日志，需要重放并回查 DB 与 ES。
- 至少 500 个指定客户时，ES 不保存客户 ID 字符串，只保存 `isCustRef=true`；前台必须回查 MySQL 客户关系（当前来源为 `item_restrict_record` 的客户单位明细）。
- 一品多码投影失败按 `MC-RESTRICT-001` 补偿，不能以原品已正确为完成条件。
- 订单 Redis 同步已收敛到 `HasRestrictedListener` 消息链路，消息失败或重试耗尽时需重放并回查订单 Redis。

## 已知风险

1. `ItemRestrictServiceImpl` 对客户类型和指定客户使用字符串 `contains`，未按分隔后的精确集合匹配，存在编号子串误命中的可能。
2. 前台服务将区域拆成集合精确匹配并支持 `01` 全国；商品中心部分查询代码使用字符串 `contains`，跨服务结果可能不一致。
3. 旧主表回写由 `HasRestrictedListener` 取第一条明细的区域/客户类型/标签字段，多条明细范围不同时聚合主表只保留第一条的非空范围，可能与任意单条明细的范围都不完全一致；旧主表字段的实际消费方需要逐项确认。
4. 删除通过清空额度和适用范围实现，不物理删除主记录；`SyncRestrictToEsListener` 查询不到数据时也不会主动清理 ES 旧字段。
5. `batchUpdateItemRestrictAll` 的旧客户关系删除代码当前被注释，异步消费者只 `REPLACE` 本次传入关系；批量减少指定客户时可能残留旧关系。
6. `batchUpdateItemRestrictAndCust` 虽然接收 `custDTOList`，当前只把它放入变更日志构建，不写 `item_restrict_cust`，也不发送客户关系保存消息；不能根据方法名推断客户关系已更新。
7. 三个批量方法写入字段不同：`batchUpdateItemRestrict` 只写日数量和范围，`batchUpdateItemRestrictAndCust` 写日/周/月数量和范围，`batchUpdateItemRestrictAll` 写日/月数量与次数、单笔数量和范围；未出现在对应赋值代码中的字段不会因 DTO 携带而自动更新。
8. 购物中心查询和批量采购没有完整复用本规则的标准客户匹配与额度维度，不能用本规则推断其渠道结果，见 `PR-CHANNEL-001`。
9. CC 与前台使用两个独立新路径开关；配置不同步时，不同入口可能分别读取 `item_restrict` 和 `item_restrict_record`，结果不能相互替代。
10. 新路径同一商品命中多条记录时按维度取最小值；它不是旧表“单行覆盖”语义，迁移验证必须准备多规则组合案例。
11. 新明细接口（`/item/restrictRecord`）不经过审核流程；页面审批配置对新明细增删不生效，需按渠道确认是否符合治理要求。

以上均为当前代码风险，不是新增业务口径。

## 来源与冲突

- 代码行为：旧表额度、适用范围、客户关系、ES、订单 Redis、`hasRestricted` 聚合链路，以及新明细表双读/聚合/runtime 回退路径、ERP 来源明细与导单系数换算已核验。
- 业务人员口径：限购与限销完全独立。
- 需求文档：本轮未发现覆盖全部字段和异常语义的统一文档。
- 冲突：未发现明确来源冲突；已知风险需要后续业务确认后再治理。

## 维护信息

- 最后核验：2026-08-21
- 关联规则：`PR-STEP-001`、`PR-CHANNEL-001`、`PR-SYNC-001`、`PR-THIRD-001`、`MC-RESTRICT-001`
- 关键数据：`item_restrict`、`item_restrict_record`、`item_restrict_cust`、`item_restrict_cust_change_record`
