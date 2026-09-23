# 三方 ERP 价格入站生命周期

## 触发条件与入口

ThirdPriceSyncListener 消费三方 ERP 推价。

本页为 2026-09-19 当前源码审校结论，实际审校者 Codex。运行状态、配置值和投递结果未验证；Owner / Reviewer 待指定。

## 核心业务对象

以 itemStoreId 标识门店商品，storeId 标识店铺；价格、策略类型、经营模式和渠道按关联规则的具体入口区分，不合并为一个统一门禁。

## 正常处理过程

1. 检查三方店铺、开放平台应用和接口开关、1~10000条。
2. 未申码原始资料先异步处理，随后补全已申码原品身份，剔除商品同步关闭及有效托管项。
3. Consumer Service/client 调用本地 ItemStorePriceApiImpl，非默认跨仓 CC；CC 同名方法另有调用者。
4. 三种维度独立校验；销售价和零售价有变化才写，成本直接upsert。
5. 销售价每500条 DB→多码→Redis删Hash/单类型重建→异步日志；然后零售/成本、候选自动上架事件、比价消息及Consumer维护价变更事件。

## 状态变化与必要结果

| 表面 | 必要观察点 |
|---|---|
| DB | 价/成本/零售各自接受或拒绝结果 |
| Redis | Hash其他价格类型是否被删，失败后是否恢复 |
| 上架 | 候选发送及最终门禁结果分开观察 |
| 多码/消息 | 每个副作用完成情况及重试补齐 |

## 失败、顺序与补偿

V2无统一事务/afterCommit；失败后重试可能因同价跳过未完成缓存和通知。监听器异常==16停止抛出，业务拒绝正常结束；开放平台开关查询异常返回关闭。没有全部回滚或自动补偿完成保证。

必要结果是后续运行验收观察点，不代表本轮已达到。原始文档及历史审校保存在治理基线和 review 历史；当前风险保留在规则卡及 Gap 队列。

## 关联规则

`PRICE-013`、`PRICE-001`

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/core/ThirdPriceSyncListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/remote/ItemStorePriceDubboApiClient.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/api/impl/ItemStorePriceApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStorePriceApiImpl.java`
