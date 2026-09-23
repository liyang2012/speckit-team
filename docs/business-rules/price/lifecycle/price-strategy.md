# 价格策略消息投影与重推

## 触发条件与入口

两个CC初始化入口及Consumer三个独立监听；保存入口是否主动发送见PRICE-008/009，不能默认保存后全部投影。

本页为 2026-09-19 当前源码审校结论，实际审校者 Codex。运行状态、配置值和投递结果未验证；Owner / Reviewer 待指定。

## 核心业务对象

以 itemStoreId 标识门店商品，storeId 标识店铺；价格、策略类型、经营模式和渠道按关联规则的具体入口区分，不合并为一个统一门禁。

## 正常处理过程

1. 客户策略查当前DB，组装普通数字ID、背景3策略消息，调用Kafka后Rabbit广播店铺ID。
2. 商品策略组装CUSTPROD_明细ID、背景2、itemType1策略消息，再重算商品和活动品旗标。
3. ERP新维护价INSERT/UPDATE只查erpPk并更新旗标；DELETE发erp_删除消息，能查到商品才重算旗标。
4. 旗标SQL只检查未删除/结束时间，ERP另查状态；不检查开始时间，不代表当前策略已开始。
5. 初始化只有客户与商品客户策略；固定校验字符串通过后查询候选ID并逐条Rocket同步发INSERT，不清空索引或清除孤儿记录。

## 状态变化与必要结果

| 表面 | 必要观察点 |
|---|---|
| Kafka策略 | jzzc-item-erpnewprice的动作/ID与真实落地 |
| Kafka商品 | jzzc-item-ext的原品/活动品旗标与真实落地 |
| Rabbit | 店铺广播及节点刷新结果 |
| 重推 | 候选覆盖、发送中断点及历史孤儿记录 |

## 失败、顺序与补偿

Kafka发送不等待future，程序调用顺序不等于到达顺序。异常恰16次停止抛出；异步Kafka失败可能不触发重试。未确认ERP新增策略的独立DataX投影全链；不能以注释或监听返回成功补足证据。

必要结果是后续运行验收观察点，不代表本轮已达到。原始文档及历史审校保存在治理基线和 review 历史；当前风险保留在规则卡及 Gap 队列。

## 关联规则

`PRICE-008`、`PRICE-009`、`PRICE-016`、`PRICE-003`

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/CustPriceStrategyListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/CustProdPriceStrategyListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ErpNewPriceStrategyListener.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/InitPriceStrategyApiImpl.java`
