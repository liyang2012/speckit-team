# 商品客户策略管理

## 触发条件与入口

ProdPriceStrategyApiImpl 主/明细保存编辑与结束；主表管理另见 PRICE-021。

本页为 2026-09-19 当前源码审校结论，实际审校者 Codex。运行状态、配置值和投递结果未验证；Owner / Reviewer 待指定。

## 核心业务对象

以 itemStoreId 标识门店商品，storeId 标识店铺；价格、策略类型、经营模式和渠道按关联规则的具体入口区分，不合并为一个统一门禁。

## 正常处理过程

1. 拒绝传入托管来源；编辑读取已存托管/结束状态。
2. 校验有效期、参与客户/商品、三方100/其他1000商品和100客户上限、定价方式。
3. 主保存按storeId锁，主编辑按strategyId锁（30秒等待/5秒租约）；委托事务helper写主表和100批明细。
4. 固定价分支正常非空商品列表没有清理旧priceTypeCode/pricePercentage，不能承诺互斥始终正确。
5. 旧明细delete SQL静默跳过进行中/长期；结束另有托管门禁；差异编辑batchDeleteV2另有语义。
6. 保存中的直接MQ段已注释；投影消费见PRICE-016，主表筛选与结束见PRICE-021。

## 状态变化与必要结果

| 表面 | 观察点 |
|---|---|
| 主/明细DB | 保存、差异删除/增加/更新与明确null字段 |
| 返回值 | 删除0行仍success；托管结束拒绝 |
| ES | 独立消费后的策略与商品标记 |

## 失败、顺序与补偿

IGNORED仅允许null更新，不自动把残留字段清空。5秒锁租约不保证长事务互斥；群体客户null列表可能空指针。运行索引投影、并发和补偿均未验证。

必要结果是后续运行验收观察点，不代表本轮已达到。原始文档及历史审校保存在治理基线和 review 历史；当前风险保留在规则卡及 Gap 队列。

## 关联规则

`PRICE-009`、`PRICE-007`、`PRICE-016`、`PRICE-021`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/ProdPriceStrategyApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/ProdPriceStrategyService.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/ItemCustProdPriceStrategyMapper.xml`
