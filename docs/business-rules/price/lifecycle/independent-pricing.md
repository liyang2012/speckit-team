# 店铺自主定价类型校验

## 触发条件与入口

ItemIndependentPricingApiImpl 查询允许类型及checkIndependentPricingTypeCode。

本页为 2026-09-19 当前源码审校结论，实际审校者 Codex。运行状态、配置值和投递结果未验证；Owner / Reviewer 待指定。

## 核心业务对象

以 itemStoreId 标识门店商品，storeId 标识店铺；价格、策略类型、经营模式和渠道按关联规则的具体入口区分，不合并为一个统一门禁。

## 正常处理过程

1. 校验参数为空直接true；非空再查店铺自主开关。
2. 关闭时true；开启时查询全局is_delete=0配置，类型不存在false。
3. 列表接口关闭/空店铺返回空列表；保存入口自行调用该校验。
4. 本接口不写独立价格，也不决定最终售价优先级。

## 状态变化与必要结果

| 表面 | 观察点 |
|---|---|
| 返回值 | 参数空/关闭/开启存在/开启不存在四分支 |
| 调用方 | 客户策略、商品策略、开放平台保存的独立门禁 |

## 失败、顺序与补偿

缓存/SQL异常无本层兜底。空参true不能替代必填校验；表无storeId查询条件。不存在由此证据推导的价格写入、最高优先级或唯一索引保证。

必要结果是后续运行验收观察点，不代表本轮已达到。原始文档及历史审校保存在治理基线和 review 历史；当前风险保留在规则卡及 Gap 队列。

## 关联规则

`PRICE-002`、`PRICE-008`、`PRICE-009`、`PRICE-015`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/ItemIndependentPricingApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/dictitem/ItemIndependentPricingConfigMapper.xml`
