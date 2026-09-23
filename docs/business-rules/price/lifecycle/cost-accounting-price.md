# 核算成本选取、记账与倒挂检查

## 触发条件与入口

成本选取、真实成本初始化、COST_ACCOUNT_PRICE_SEND日志消息、COSTACCOUNTINGPRICE_REAL_CHANGE_TOPIC下架消息是不同入口。

本页为 2026-09-19 当前源码审校结论，实际审校者 Codex。运行状态、配置值和投递结果未验证；Owner / Reviewer 待指定。

## 核心业务对象

以 itemStoreId 标识门店商品，storeId 标识店铺；价格、策略类型、经营模式和渠道按关联规则的具体入口区分，不合并为一个统一门禁。

## 正常处理过程

1. 合营按卖方ERP开关选ERP/本级成本；自营按共享库存/共享成本/商品标志/正共享价选择，冷藏再看冷藏共享。
2. 初始化读取ES已计算real成本，非赠品非正跳过，upsert真实成本表。
3. 日志监听器按事件赋本级或上级变更字段，再锁与查重、insert。
4. 下架监听器读真实成本表，非赠品正成本、自营/合营及B2B前缀候选，比较后发B2B下架并尝试采购人员通知。
5. 7天清理由独立XXL任务调用；涨价查询见PRICE-022，不等同每次变更都已发通知。

## 状态变化与必要结果

| 表面 | 观察点 |
|---|---|
| 成本返回 | 开关与模式的实际选取分支 |
| 成本DB与日志 | 初始化结果与事件记录分别核对 |
| 下架/通知 | API返回、最终状态和人员投递分别观察 |

## 失败、顺序与补偿

不存在“本级缺失无条件逐级继承”保证。日志null字段等值SQL影响防重，锁内异常被吞；下架未检查返回。只有本路径B2B请求，不宣称全系统其他渠道豁免。

必要结果是后续运行验收观察点，不代表本轮已达到。原始文档及历史审校保存在治理基线和 review 历史；当前风险保留在规则卡及 Gap 队列。

## 关联规则

`PRICE-010`、`PRICE-011`、`PRICE-022`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/SalePriceDubboApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/pricestrategy/service/impl/ItemPriceCostaccountingRealServiceImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/CostAccountPriceSendListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/CostAccountingPriceRealChangeListener.java`
