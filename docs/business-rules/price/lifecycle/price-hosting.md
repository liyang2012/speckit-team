# 价格托管生命周期

## 触发条件与入口

ItemPriceTrustListener 的 CREATE / UPDATE / END。

本页为 2026-09-19 当前源码审校结论，实际审校者 Codex。运行状态、配置值和投递结果未验证；Owner / Reviewer 待指定。

## 核心业务对象

以 itemStoreId 标识门店商品，storeId 标识店铺；价格、策略类型、经营模式和渠道按关联规则的具体入口区分，不合并为一个统一门禁。

## 正常处理过程

1. 事件和商品ID检查后取5秒Redis锁，事务内检查有效托管状态顺序和商品资料。
2. CREATE/UPDATE必须正价：自营低于正成本拒绝，合营仅警告，缺正成本放行，三方无成本比较。
3. 自营新增主/明细或改已有策略价格；合营三方仅update配置价格类型现存行，再改Redis。
4. END软删托管；自营软删策略，三方标识开启时事务内发重推请求。
5. DB事务返回true后尝试比价中心通知；该通知自身catch异常。

## 状态变化与必要结果

| 阶段 | 观察点 |
|---|---|
| CREATE/UPDATE | 托管有效记录、对应价格行或自营策略 |
| END | 软删范围、三方推价请求 |
| 再次CREATE | 旧策略已删时是否恢复；当前update不恢复 |

## 失败、顺序与补偿

5秒无续约且delete锁无token比较；DB不覆盖Redis/MQ原子性。异常>=4只日志；业务返回false不重试；缺价格行不insert，缺自营策略END可能空指针；通知失败被吞。

必要结果是后续运行验收观察点，不代表本轮已达到。原始文档及历史审校保存在治理基线和 review 历史；当前风险保留在规则卡及 Gap 队列。

## 关联规则

`PRICE-007`、`PRICE-001`

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemPriceTrustListener.java`
