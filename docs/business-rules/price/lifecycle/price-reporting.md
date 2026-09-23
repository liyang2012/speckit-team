# 价格报表与成本变动查询

## 触发条件与入口

T+1价格发送Job和成本变动queryList是独立入口。

本页为 2026-09-19 当前源码审校结论，实际审校者 Codex。运行状态、配置值和投递结果未验证；Owner / Reviewer 待指定。

## 核心业务对象

以 itemStoreId 标识门店商品，storeId 标识店铺；价格、策略类型、经营模式和渠道按关联规则的具体入口区分，不合并为一个统一门禁。

## 正常处理过程

1. T+1窗口是服务器昨天00:00到本次now；配置变化则全量1000/页，参数是最大页数；否则一次LIMIT参数条。
2. 全量SQL缺store_id，需专项核验跨店风险；增量不是分页，超上限或窗口移出不保证补发。
3. 自营后处理合营COMMON-PRICE，200条调用reportKafkaTemplate；开关决定发送，future未等待。
4. 成本记录查询强制覆盖为近7天；changeType有值才过滤涨跌，非固定涨价查询。
5. 补库存、统计策略记录数及原始非null price最小值，不重新计算某客户最终售价。

## 状态变化与必要结果

| 表面 | 必要观察点 |
|---|---|
| 报表 | itemdb_erp_sale_price_adjust_record实收、店铺隔离、窗口覆盖 |
| 监控 | 时间覆盖、涨跌条件、库存、effectNumber、原始price最小值 |

## 失败、顺序与补偿

接口/Job存在不代表部署运行。全量空最小ID可能NPE；无发送检查点；Jobcatch停止后续店铺。策略统计缺客户身份，不将字段名minSalePrice误解为最低挂网价。

必要结果是后续运行验收观察点，不代表本轮已达到。原始文档及历史审校保存在治理基线和 review 历史；当前风险保留在规则卡及 Gap 队列。

## 关联规则

`PRICE-017`、`PRICE-022`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/ItemPriceJobDubboApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/ItemCostAccountPriceApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/store/ItemPriceJobMapper.xml`
