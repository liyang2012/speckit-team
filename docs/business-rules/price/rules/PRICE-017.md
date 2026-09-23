# PRICE-017 T+1 价格变动推送报表

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

`sendChangePricePageToReportHandler` 枚举自营店铺，调用 ItemPriceJobDubboApiImpl 新入口；默认参数100000，解析失败仍用该值。窗口从服务器时区昨天00:00到本次调用now，不是仅昨天全天，也未读取调度平台证明每日执行。

自主定价开关明确false时取YDJ-ERP，否则取store.pricetype.zzdj.zzdjydj。配置在窗口内更新则全量处理自营原品：每页1000，最多参数指定页数；否则增量SQL一次LIMIT参数条，不是按该次数翻页。MP_走商品级关系变更，CP_拆第二段查客户级，其他查item_store_price；按经营模式和非活动品过滤，但名为getEnabledSelfItemListByItemStoreId的SQL没有上架状态条件。随后独立处理合营COMMON-PRICE增量。

结果按200条组装，isSendKafkaToReport=true才调用reportKafkaTemplate，Topic常量ITEM_PRICE_TO_REPORT的值为itemdb_erp_sale_price_adjust_record。发送未等待future；调用结束不证明报表已接收。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 窗口 | 昨天00:00到调用now，服务器时区 |
| 分页 | 全量1000/页且有最大页数；增量单次LIMIT |
| Kafka | 200条/批发出调用；投递和报表消费未验证 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/ItemPriceJobDubboApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/xxljob/handler/XxlJobHandler.java#XxlJobHandler#sendChangePricePageToReportHandler`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemPriceJobMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/PriceTypeMapper.xml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/prop/StorePriceTypeZzdjProperties.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/kafka/KafkaTopic.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

Job总catch标记失败并停止剩余店铺；下次窗口可能已移动，不能宣称自动补偿完整。

## 当前代码风险

全量getAllStoreItemList缺store_id条件，起点后会扫描其他店铺自营原品；增量单次LIMIT无游标和排序，超过上限或失败窗口移出后不能保证补发。全量无商品时minItemStoreId-1可能空指针。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。

## 关键配置项

| Key | 源码默认值 | 生效条件 | 影响 | 证据引用 |
|---|---|---|---|---|
| store.pricetype.zzdj.zzdjydj | null（字段未初始化） | 自主定价开关非false | 报表使用的自主定价药店价类型 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/prop/StorePriceTypeZzdjProperties.java` |
| sendChangePricePageToReportHandler.jobParam | 100000 | Job执行；整数解析成功覆盖 | 全量最大页数或增量行上限 | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/xxljob/handler/XxlJobHandler.java#XxlJobHandler#sendChangePricePageToReportHandler` |

以上仅为源码默认值，实际环境配置未验证。
