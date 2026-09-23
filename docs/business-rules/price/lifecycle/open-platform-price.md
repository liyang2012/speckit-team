# 开放平台价格配置与查询

## 触发条件与入口

ItemOpenPriceStrategyApiImpl 保存/启用；OpenPlatformPriceImpl 按平台店铺查询。

本页为 2026-09-19 当前源码审校结论，实际审校者 Codex。运行状态、配置值和投递结果未验证；Owner / Reviewer 待指定。

## 核心业务对象

以 itemStoreId 标识门店商品，storeId 标识店铺；价格、策略类型、经营模式和渠道按关联规则的具体入口区分，不合并为一个统一门禁。

## 正常处理过程

1. 配置要求单店；新增默认启用，应用查询阻止已启用策略重复；自主定价拦ERP2/3及未允许的大类1子类型。
2. 保存先主表、删旧关系、按请求排序写新关系。关系业务校验可返回失败对象，不能由事务注解推断回滚。
3. 查询先读Redis版本，再校验参数、按SQL sort加载启用策略；strategyType2独立走V5，其他按配置顺序填价。
4. 已有非零价格跳过；开票价只在配置大类4时参与，不是统一兜底。严格V2时每轮先过滤空/零。
5. ERP新维护价V2每客户每商品按排序首个正价，再跨客户最大；V1用erpNo取Long ID map有漏填风险。

## 状态变化与必要结果

| 表面 | 必要观察点 |
|---|---|
| 配置DB | 主表、关系的实际提交及有序读取 |
| 查询 | 版本、配置顺序、已非零跳过和开票价配置 |
| 下游读取 | V5或ERP新维护价ES命中范围、分页上限 |

## 失败、顺序与补偿

未见配置保存直接写ES，不承诺该必要结果。失败Response可能提交已改主表/删除关系；查重无锁或物理唯一证据。V5异常后||判空可能空指针；Redis异常在参数校验前，不能承诺统一安全降级。

必要结果是后续运行验收观察点，不代表本轮已达到。原始文档及历史审校保存在治理基线和 review 历史；当前风险保留在规则卡及 Gap 队列。

## 关联规则

`PRICE-015`、`PRICE-023`、`PRICE-002`、`PRICE-004`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/openPrice/ItemOpenPriceStrategyApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/open/service/OpenPlatformPriceImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/PriceSourceService.java`
