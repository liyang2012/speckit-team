# PR-QUOTA-001 购买额度与适用客户范围

## 状态

有效，但客户匹配、删除清理和下游投影存在当前代码风险。2026-06-12 按当前代码增量核验。

## 规则

`item_restrict` 使用以下字段描述购买额度：

| 周期 | 最大数量 | 最大次数 |
|---|---|---|
| 日 | `day_count` | `day_times` |
| 周 | `week_count` | `week_times` |
| 月 | `month_count` | `month_times` |
| 单笔订单 | `order_count` | 无 |

当前前台适用范围判定为：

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

`hasRestricted = 1` 的当前判定字段为 `orderCount`、日/周/月数量或次数。仅配置 `startNum`、`minUnit`、区域、客户类型、指定客户或客户标签，不会单独将 `hasRestricted` 置为 `1`。

## 适用范围

- 自营、合营和三方门店商品的额度限购。
- 商品中心查询、维护、批量导入和删除。
- 标准前台商品查询和订单侧日周月限制。
- 指定客户关系少于 500 条和至少 500 条两种 ES 查询路径。

起订量和最小可售单位的计算不由本规则定义，见 `PR-STEP-001`。
购物中心和批量采购的独立消费语义见 `PR-CHANNEL-001`。

## 必要投影

- MySQL：`item_restrict` 额度和适用范围。
- MySQL：`item_restrict_cust` 指定客户关系。
- MySQL：`item_restrict_cust_change_record` 客户增删历史。
- 订单侧 Redis：日、周、月最大数量和次数。
- ES：额度、区域、客户类型、客户标签、客户关系标记和客户集合。
- MySQL/ES：`hasRestricted`。
- 一品多码：需要继承限购的活动品投影。

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdRestrictController.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`
  - `addExamine`
  - `addItemRestrict`
  - `batchUpdateItemRestrictAndCust`
  - `batchUpdateItemRestrictAll`
  - `deleteRestrictByIds`
  - `syncRestrictOrder`
  - `fillHasRestricted`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictServiceImpl.java`
  - `findRestrictByItemStoreIds`
  - `multiFindRestrictByItemStoreIdsV2`
  - `fillRestrictDTOSV2`
  - `isAreaAndCustTypeNo`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/SyncRestrictToEsListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/HasRestrictedListener.java`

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

## 异常与补偿

- `SyncRestrictToEsListener` 达到最大重试次数后只记录日志，需要重放消息并回查 ES。
- `HasRestrictedListener` 最多重试 3 次，耗尽后只记录日志，需要重放并回查 DB 与 ES。
- 至少 500 个指定客户时，ES 不保存客户 ID 字符串，只保存 `isCustRef=true`；前台必须回查 MySQL 客户关系。
- 一品多码投影失败按 `MC-RESTRICT-001` 补偿，不能以原品已正确为完成条件。

## 已知风险

1. `ItemRestrictServiceImpl` 对客户类型和指定客户使用字符串 `contains`，未按分隔后的精确集合匹配，存在编号子串误命中的可能。
2. 前台服务将区域拆成集合精确匹配并支持 `01` 全国；商品中心部分查询代码使用字符串 `contains`，跨服务结果可能不一致。
3. `syncRestrictOrder` 只根据日、周、月数量和次数决定新增或删除，不包含 `orderCount`。仅配置单笔最大数量时，订单同步事件可能被标记为删除。
4. 保存和部分批量更新在数据库事务提交前发送订单同步消息；若后续事务回滚，订单 Redis 可能短暂或持续保留未提交规则。
5. 删除通过清空额度和适用范围实现，不物理删除主记录；`SyncRestrictToEsListener` 查询不到数据时也不会主动清理 ES 旧字段。
6. `batchUpdateItemRestrictAll` 的旧客户关系删除代码当前被注释，异步消费者只 `REPLACE` 本次传入关系；批量减少指定客户时可能残留旧关系。
7. `batchUpdateItemRestrictAndCust` 虽然接收 `custDTOList`，当前只把它放入变更日志构建，不写 `item_restrict_cust`，也不发送客户关系保存消息；不能根据方法名推断客户关系已更新。
8. 三个批量方法写入字段不同：`batchUpdateItemRestrict` 只写日数量和范围，`batchUpdateItemRestrictAndCust` 写日/周/月数量和范围，`batchUpdateItemRestrictAll` 写日/月数量与次数、单笔数量和范围；未出现在对应赋值代码中的字段不会因 DTO 携带而自动更新。
9. 购物中心查询和批量采购没有完整复用本规则的标准客户匹配与额度维度，不能用本规则推断其渠道结果，见 `PR-CHANNEL-001`。

以上均为当前代码风险，不是新增业务口径。

## 来源与冲突

- 代码行为：额度字段、适用范围、客户关系、ES、订单 Redis 和 `hasRestricted` 已核验。
- 业务人员口径：限购与限销完全独立。
- 需求文档：本轮未发现覆盖全部字段和异常语义的统一文档。
- 冲突：未发现明确来源冲突；已知风险需要后续业务确认后再治理。

## 维护信息

- 最后核验：2026-06-12
- 关联规则：`PR-STEP-001`、`PR-CHANNEL-001`、`PR-SYNC-001`、`MC-RESTRICT-001`
- 关键数据：`item_restrict`、`item_restrict_cust`、`item_restrict_cust_change_record`
