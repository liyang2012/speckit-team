# PRICE-010 核算成本选取、落库与变更记录

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

当前 `calRealShareCostAccountingPrice` 不是“本级缺失依次上级、上上级、ERP”算法。合营按分公司电商 ERP 开关，直接取 jzzcerpCostAccountingPrice 或 costAccountingPrice。自营只有共享库存、共享成本开关均开、商品共享标记为真且共享成本 > 0 时才取共享价；冷藏还要求冷藏共享开关，否则取本级；其他情况取本级。共享价选取不要求本级缺失。

`getRealShareCostAccountingPriceMap` 从 ES 取数据后按商品分公司执行该函数，过滤 null 结果；`getCostAccountingPriceMap(Map)` 对入参成本缺失/非正的商品批量取成本后填回。`initRealCostAccountingPriceToDB` 消费 ES 的已计算 realCostAccountingPrice，非赠品非正成本跳过，赠品允许；构造 shareBranchId（缺失取本分公司）等后 upsert，没有在此重算三级继承。

`CostAccountPriceSendListener` 另消费成本变更事件，按商品与新成本锁（等 10 秒、租约 5 秒），查重后写变更记录；涨价类型 1、降价 2，变化幅度用旧价作分母，旧价 0 时幅度 null。`costAccountPriceSendJobHandler` 调用删除早于当前日期减 7 天的数据，再为正常自营店铺发数量通知事件；调度存在不等于已执行。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 条件 | 当前结果 |
|---|---|
| 合营且电商 ERP 开启 | 取 jzzcerp 成本，不进行非空逐级回退 |
| 自营满足共享开关/标记/正共享价 | 选共享价；冷藏另需冷藏共享 |
| ES real 成本非正且非赠品 | 初始化 DB 跳过 |
| 旧成本 0、现价非 0 | 涨/降类型可有值，幅度 null |
| 日志锁失败或锁内异常 | 记录日志返回，不保证触发 MQ 重试 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/SalePriceDubboApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/pricestrategy/service/impl/ItemPriceCostaccountingRealServiceImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/CostAccountPriceSendListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/xxljob/handle/XxlJobHandler.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/pricestrategy/service/ItemCostAccountPriceConsumerApiImpl.java`
- `jzt-item-consumer/src/main/resources/mapper/pricestrategy/ItemRealCostAccountPriceRecordMapper.xml`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

锁失败/锁内异常被吞，查重SQL金额null等值不匹配；相等幅度可能由0覆写null，旧价0幅度null。实际共享配置、日志完整性及任务执行未验证。

## 当前代码风险

日志查重 SQL 用 普通等号条件（例如 itself_before_cost_account 与 qry.itselfBeforeCostAccount 参数比较） 比较本级和上级四个金额；事件通常只赋其中一组，另一组 null，SQL null 等值不能匹配，防重效果不能保证。锁含新价，不同新价不互斥。calculateChange 相等时先设 0、随后又可能覆写幅度 null。落库和日志链 catch 吞异常，不能声称每次变更已完整记账。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
