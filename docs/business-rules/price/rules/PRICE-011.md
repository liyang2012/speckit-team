# PRICE-011 打平成本变更触发的 B2B 倒挂下架

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

`CostAccountingPriceRealChangeListener` 实际调用 `getCompareCostAccountAndSalePriceMap(storeId, ids, true)`，不调用扩展的 merge 方法。比较先读取真实成本表，排除赠品和非正成本，再查询自营/合营商品；isFilterDown=true 用 `distribution_channel like 'btwob%'` 筛候选。

合营比较 COMMON-PRICE；自营开启自主定价时遍历允许的店铺维护价类型，否则遍历客户策略和商品客户策略引用价格/固定价。命中标准是成本严格大于比较价；店铺/ERP 维护价仅取正值，负价格类型加点应用到比较价。此处并不计算某个实际客户的完整 V5 最终售价。

返回非空时构造 B2B 下架请求，目标 TAKE_DOWN、上次状态 PUT_ON，停止原因为 SALES_PRICE_IS_LOWER_THAN_ACCOUNTING_COST_PRICE。调用 updateShelfStatus 后**未检查业务返回**即尝试通知采购员和采购主管；只有采购 ID 能映射 HR ID 时才发送，主管与采购员相同时避免重复。

扩展 merge 比较用于其他调用点（例如上架校验见 SS-SHELF-008），不能据接口定义推定本监听器检查所有上级/上上级或活动品。此路径仅发 B2B 操作，不能将其他渠道概括成整个系统的成本豁免。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 条件 | 当前结果 |
|---|---|
| 无真实成本、赠品或成本非正 | 此比较不返回倒挂 |
| 比较价等于成本 | 不倒挂 |
| 成本大于候选维护价/固定价 | 返回候选，下发 B2B 下架 |
| 下架接口返回业务失败但不抛异常 | 本监听器仍继续通知流程 |
| 采购人员缺 HR 映射 | 不发该人员消息 |
| 异常重消费次数恰为 5 | 记最大重试日志而不再抛出 |

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/CostAccountingPriceRealChangeListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/pricestrategy/service/impl/ItemPriceCostaccountingRealServiceImpl.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

等于成本不命中；缺人员映射跳过通知；重试判断==5不是>=5。混合合营分支候选范围、忽略下架返回及通知部分失败保留风险，运行未验证。

## 当前代码风险

比较器合营分支传给 COMMON-PRICE helper 的是当时全部候选 tempItemStoreIdList，而非仅合营子集，混合输入可能扩大比较。该监听器检查源维护价而非真实客户最终售价；下架结果不校验、消息无原子提交，通知不证明下架成功。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
