# 价格同步入口与完成边界

## 触发条件与入口

价格变更、托管结束及三方 ERP 入站是不同触发；标识请求不等于价格值已落库。

本页为 2026-09-19 当前源码审校结论，实际审校者 Codex。运行状态、配置值和投递结果未验证；Owner / Reviewer 待指定。

## 核心业务对象

以 itemStoreId 标识门店商品，storeId 标识店铺；价格、策略类型、经营模式和渠道按关联规则的具体入口区分，不合并为一个统一门禁。

## 正常处理过程

1. 三方有效托管 END 且商品 ERP 同步标志 1：事务内发价格同步标识，请求开放平台推价。
2. CC V2/V3 修改入口也可按三方同步标志发请求，审核分支之后发送，不能视为审核通过门禁。
3. 入站价格按 PRICE-013 的真实 Consumer 本地链校验、写入及联动；人工审核执行按 PRICE-012。
4. DataX ERP 新价是 PRICE-003 的独立同步链，不能将所有价格变更串成同一 RocketMQ→DataX 流水线。

## 状态变化与必要结果

| 表面 | 观察点 |
|---|---|
| 标识MQ | 身份数据及目标topic，随后是否真实收到价格回复 |
| 价格写入 | 各入口实际DB、Redis、多码、日志、比价消息分别对账 |
| 审核 | PENDING_REVIEW 与实际价格生效分开确认 |

## 失败、顺序与补偿

通用“申码成功必发价格标识”未由当前调用证据建立；留待准入链联动确认。CC与Consumer同名V2分开核验；pipeline、upsert、方法success不等于跨系统一致。消息补偿是否执行需独立证据。

必要结果是后续运行验收观察点，不代表本轮已达到。原始文档及历史审校保存在治理基线和 review 历史；当前风险保留在规则卡及 Gap 队列。

## 关联规则

`PRICE-001`、`PRICE-012`、`PRICE-013`、`PRICE-003`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStorePriceApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemPriceTrustListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ThirdPriceSyncListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/api/impl/ItemStorePriceApiImpl.java`
