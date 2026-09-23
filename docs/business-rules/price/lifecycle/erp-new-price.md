# ERP 新维护价同步与治理

## 触发条件与入口

DataX realtime NewPriceSchema/NewPriceRepo → item_erp_new_price；策略投影入口另见PRICE-016。

本页为 2026-09-19 当前源码审校结论，实际审校者 Codex。运行状态、配置值和投递结果未验证；Owner / Reviewer 待指定。

## 核心业务对象

以 itemStoreId 标识门店商品，storeId 标识店铺；价格、策略类型、经营模式和渠道按关联规则的具体入口区分，不合并为一个统一门禁。

## 正常处理过程

1. JDBC cursor与三类Hermes监听：单位价、其他类型价、开放商品比例/单位变化。
2. 按比例换算向上5位，replace写item_erp_new_price；不是item_cust_prod_price_strategy。
3. 白名单独立管理，先删后插；导入仅查候选。
4. 独立syncErpNewPriceStrategyToEs发策略事件；独立syncErpNewPriceFlagToItemES发商品标记。
5. ES消费和全量初始化按PRICE-016分别检查，不能将白名单保存等同自动全部投影。

## 状态变化与必要结果

| 表面 | 观察点 |
|---|---|
| ERP新价表 | 价格、补贴、有效期、状态、删除标记 |
| 白名单 | 按店铺替换结果 |
| ES | 策略索引与商品标记分开观察 |

## 失败、顺序与补偿

Hermes物理删除被忽略，全量只读有效记录不能保证清理旧目标。白名单catch后返回失败不保证全部回滚；ES标记缺ID返回true但不发。无运行补偿保证。

必要结果是后续运行验收观察点，不代表本轮已达到。原始文档及历史审校保存在治理基线和 review 历史；当前风险保留在规则卡及 Gap 队列。

## 关联规则

`PRICE-003`、`PRICE-016`、`PRICE-004`

## 代码证据

- `datax-item-erp/product/jzzc-prod-ali/realtime/item/erpNewPrice/newPrice/NewPriceSchema.yml`
- `datax-item-erp/product/jzzc-prod-ali/realtime/item/erpNewPrice/newPrice/NewPriceRepo.yml`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/ErpNewPriceApiImpl.java`
