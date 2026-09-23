# 比价中间表的初始化与增量

## 触发条件与入口

ComparisonPriceInitListener / ComparisonPriceChangeListener。

本页为 2026-09-19 当前源码审校结论，实际审校者 Codex。运行状态、配置值和投递结果未验证；Owner / Reviewer 待指定。

## 核心业务对象

以 itemStoreId 标识门店商品，storeId 标识店铺；价格、策略类型、经营模式和渠道按关联规则的具体入口区分，不合并为一个统一门禁。

## 正常处理过程

1. 初始化按storeId计数，游标每页100查询并同步发送change消息；不足100或空页结束，循环有count上限。
2. change按商品经营模式：自营取店铺比价类型，typeSource=1查维护价，其他取Redis codeKey；类型/配置/codeKey缺失跳过。
3. 非自营按third.memberPriceType批查，无价填0。
4. 每50条upsert item_comparison_price。直接change触发不需要先经init；三方V2发change不带afterCommit保证。

## 状态变化与必要结果

| 表面 | 观察点 |
|---|---|
| init消息 | 游标覆盖和已发送change批次 |
| change消息 | 源维护价/Redis值、缺配置跳过、非自营缺价0 |
| DB | 每50条写入与重复事件结果；物理唯一约束未查库确认 |

## 失败、顺序与补偿

init分页大try内异常会中断余下循环并吞掉，不是只跳过一页。change计算/DB异常向外传播，由onMessage重试，恰16次才只日志；不是“DB失败不重试”。DB批次无整体事务。event空在参数表达式已解引用。外部重推只是补偿入口，未验证执行。

必要结果是后续运行验收观察点，不代表本轮已达到。原始文档及历史审校保存在治理基线和 review 历史；当前风险保留在规则卡及 Gap 队列。

## 关联规则

`PRICE-013`、`PRICE-019`、`PRICE-012`

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ComparisonPriceInitListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ComparisonPriceChangeListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/ComparisonPriceChangeService.java`
- `jzt-item-consumer/src/main/resources/mapper/store/ItemComparisonPriceMapper.xml`
