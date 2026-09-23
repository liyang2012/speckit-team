# 客户定价策略管理

## 触发条件与入口

CustPriceStrategyApiImpl.addCustPriceStrategy / modifyCustPriceStrategy。

本页为 2026-09-19 当前源码审校结论，实际审校者 Codex。运行状态、配置值和投递结果未验证；Owner / Reviewer 待指定。

## 核心业务对象

以 itemStoreId 标识门店商品，storeId 标识店铺；价格、策略类型、经营模式和渠道按关联规则的具体入口区分，不合并为一个统一门禁。

## 正常处理过程

1. 查询同店铺、itemType、priceRule有效记录；修改跳过自身。
2. 客户类型相交时检查全国01或同省区域包含；重叠返回失败。
3. 自主允许类型校验后insert/update。
4. syncCustPriceStrategyToEs另行接收增删请求发MQ；保存入口不直接发MQ/Rabbit。

## 状态变化与必要结果

| 表面 | 观察点 |
|---|---|
| DB | 重叠/自主校验及实际insert/update |
| MQ/ES | 另行同步入口和消费投影；规则PRICE-016 |

## 失败、顺序与补偿

add虽声明事务却catch返回false，modify无方法事务；先查后写无锁。此入口未写客户100/商品1000限制或互斥清空；batchReplace空实现仍success。不可用定时接口存在证明已补偿。

必要结果是后续运行验收观察点，不代表本轮已达到。原始文档及历史审校保存在治理基线和 review 历史；当前风险保留在规则卡及 Gap 队列。

## 关联规则

`PRICE-008`、`PRICE-002`、`PRICE-016`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/CustPriceStrategyApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/CustPriceStrategyMapper.xml`
