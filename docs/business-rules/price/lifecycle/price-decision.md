# 售价计算、审核与价格区间

## 触发条件与入口

V5查询、价格变更审核、区间聚合是独立操作。

本页为 2026-09-19 当前源码审校结论，实际审校者 Codex。运行状态、配置值和投递结果未验证；Owner / Reviewer 待指定。

2026-09-20 局部复核 PRICE-014：修正区间聚合筛选及事务、发送边界；其余规则审校日期沿用原记录。

## 核心业务对象

以 itemStoreId 标识门店商品，storeId 标识店铺；价格、策略类型、经营模式和渠道按关联规则的具体入口区分，不合并为一个统一门禁。

## 正常处理过程

1. V5活动品转原品，准备成本，首条品牌终端标志可短路整个批次；否则策略过滤/排序/取价。
2. 自营无正价才尝试兜底；合营符合卖方ERP与客户区域时先商品级、后黑名单及店铺级加价。
3. 人工变更按最新审核配置分流；合营均价/毛利率任一严格超限触发，无固定20%统一门槛。
4. 区间按普通自营/自主定价自营/非自营分流聚合 min/max；普通自营 Java 仅保留正价，另外两路没有同样的正价限制。`calculusPrice` 声明本地事务，比较旧区间后新增、修改或软删除，每类 DB 写入后在方法返回前调用多码发送链，未使用提交后回调。
5. 类型配置与V2读取见PRICE-019/020；环形配置管理见PRICE-018；T+1输出见PRICE-017。

## 状态变化与必要结果

| 表面 | 观察点 |
|---|---|
| finalPrice | 策略顺序、首可用值、fallback和商品/店铺加价区别 |
| 审核 | 计算阈值与PENDING_REVIEW/直接执行 |
| 区间 | price_type1/2、缺失软删除与多码同步 |

## 失败、顺序与补偿

负类型加点可能回退引用基础价；零/负成本可能产生非正兜底；黑名单只拦店铺加价。区间混合自主/非自营遗漏可触发误删，真实数据需验证。

区间发送器在无活动品时跳过 MQ；发送工具捕获发送阶段异常并记录非成功结果，不能把发送调用或方法 success 当作活动品区间完成。本地事务与消息没有原子提交保证，具体风险与源码证据见 PRICE-014。

必要结果是后续运行验收观察点，不代表本轮已达到。原始文档及历史审校保存在治理基线和 review 历史；当前风险保留在规则卡及 Gap 队列。

## 关联规则

`PRICE-004`、`PRICE-005`、`PRICE-006`、`PRICE-012`、`PRICE-014`、`PRICE-017`、`PRICE-018`、`PRICE-019`、`PRICE-020`

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/SalePriceDubboApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStorePriceApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditCfgApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/es/service/impl/EsCommonOptionServiceImpl.java`
