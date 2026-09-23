# RC-RISK-001 风险品策略状态、标品冲突检查与异步下架

## 状态

有效；2026-09-19 按当前源码修正文档。运行结果未验证。

## 规则

风险策略有七种状态，不能将枚举顺序解释成每次必经、受条件保护的状态机。创建和编辑都会把状态设为1（待执行）。创建/编辑在本地事务中写策略、绑定标品/批号及创建/编辑日志；其他操作未在方法上声明同样事务。

| 操作 | 源码行为 | 后续边界 |
|---|---|---|
| noticeStore | 校验标品冲突，写2，发通知事件，写日志 | Consumer通知后写3；没有影响门店也写3 |
| downAck | 校验标品冲突，写4 | 本方法不发下架事件，不写状态日志 |
| reviewPass | 校验标品冲突，写5，发下架事件，写日志 | Consumer分批处理后写6；不是请求返回即全投影完成 |
| reviewReject | 要求策略ID和最长100字符的驳回原因，写1和原因 | 没有在该方法要求当前必须为4，也不写同类日志 |
| upAck | 写7，发允许上架事件，写日志 | Consumer删除不可上架原因和平台处理记录，不主动执行上架 |

`getBaseInStrategyInfo` 查询未删除的策略-标品绑定与策略，状态5/6的基本码会被拒绝重复绑定。这是应用层查询检查；未查物理DDL，不能称为数据库唯一约束，也不能据此保证并发串行化。操作入口没有统一的前置状态比较。

Consumer按策略店铺与标品选商品，storeType=2包含自营和合营，3为三方，其他不加该经营模式过滤；还支持指定店铺集合。下架分批200条：调用B2B下架→发送不能上架原因事件→写平台处理记录，最后通知、写状态6。处理来源枚举1平台下架、2店铺下架、3店铺忽略；本卡消费路径新增的是1。日志类型1创建、2编辑、3通知、4下架、5恢复上架，不代表每次状态更新均有日志。

## 适用范围

- 包含：本卡列明的方法、条件与源码声明的副作用。
- 排除：未连接的运行环境、外部系统真实生效和相邻能力的完整业务规则；引用相邻卡仅用于导航。

## 必要结果

源码检查须满足上列分支和执行顺序。涉及DB、Redis、ES、MQ时，应分别观察记录和投影；方法返回或消息发送不能代替端到端完成证明。本次只核验源码与文档，不报告这些运行结果已成立。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/risk/ItemRiskStrategyApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/risk/ItemRiskStrategyBaseMapper.xml`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/risk/api/impl/ItemRiskStrategyApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemRiskStrategyListener.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/risk/enums/RiskStrategyStatusEnum.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/risk/enums/RiskStrategySourceEnum.java`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/risk/enums/RiskStrategyLogTypeEnum.java`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md) 中 `RC-RISK-001` 的正常、边界和失败场景。矩阵是待执行案例，不是测试已通过的记录。

## 异常与补偿

本地创建/编辑异常按事务回滚。其他状态更新、MQ发送、日志以及Consumer分页不是一个跨系统事务。监听器异常在重消费次数恰为16时只记录，其他次数抛异常；未见此分支落补偿单。风险解除不等于自动恢复商品上架。

## 当前代码风险

并发检查与写入之间有竞争窗口；状态可能先于异步结果更新，重试可能重复执行部分副作用。责任待确认；复核需指定策略ID、消息及不可上架原因/商品状态证据。

## 来源与冲突

- 代码行为：以上源码逐段核验，GitNexus用于入口定位，当前文件确定事实。
- 业务人员口径：未提供；实际Owner/Reviewer仍待确认。
- 需求或设计：不覆盖当前实现事实。
- 修订：撤回旧文档中无源码支持的统一顺序、即时生效或重试保证。原正文和审校记录保存在v3.7.0基线及review历史；业务意图是否要求更强保证仍待确认。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`RC-SPECIAL-001`, `RC-BLACK-001`, `RC-OUTBOUND-001`, `RC-FORBID-001`, `RC-INTEG-001`
- 关联需求：无
