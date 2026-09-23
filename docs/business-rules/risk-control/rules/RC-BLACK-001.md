# RC-BLACK-001 ERP销售黑名单查询与禁止库存共享重算

## 状态

有效；2026-09-19 按当前源码修正文档。运行结果未验证。

## 规则

本卡覆盖Consumer黑名单事件引发的共享标记重算，不声明总公司全局封禁、全部下级库存清零或销售全渠道隐藏。

`selectSaleBlackList`按cust_id和branch_id连接黑名单与商品，要求黑名单/商品未删除、自营business_model=1、原品is_duplicate=0、已分配is_allocate=1；该查询没有store_id过滤。`selectNonSaleBlackList`扫描禁止共享source=2/3并排除仍命中上级/上上级黑名单的记录，是恢复候选查询，不能叫写入传播。

### 门禁决策表

| 事件处理条件 | 实际分支 | 边界 |
|---|---|---|
| TTY校验开启 | 调用本Consumer ItemNoShareStockApiImpl重算当前商品 | 类名DubboApiClient内部@Resource是本地API，不能误接CC同名实现 |
| 上级黑名单计数>0 | suppsFlag=1且supupsFlag=1 | 不继续查询上上级 |
| 上级未命中、上上级命中 | suppsFlag=0、supupsFlag=1 | 依据当前事件商品查询 |
| 两级均未命中 | 两标记0 | 删除自动限销/黑名单来源旧记录，不新增 |
| TTY未开启 | 找上级公司、店铺、对应客户，调用本地限销共享重算 | 任一必要上级资料缺失会日志返回 |

重算先删除当前商品source为自动限销/上级黑名单的旧记录，再按标记是否任一1插入，最后发送STORAGE_UNSHARE库存Redis事件。成本价ES同步调用被注释。未开启TTY的本地限销入口查询上级已分配商品，依据客户信息判断是否禁止共享；它不会在此把黑名单写回母公司。

## 适用范围

- 包含：本卡列明的方法、条件与源码声明的副作用。
- 排除：未连接的运行环境、外部系统真实生效和相邻能力的完整业务规则；引用相邻卡仅用于导航。

## 必要结果

源码检查须满足上列分支和执行顺序。涉及DB、Redis、ES、MQ时，应分别观察记录和投影；方法返回或消息发送不能代替端到端完成证明。本次只核验源码与文档，不报告这些运行结果已成立。

## 代码证据

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/consumer/nocore/ItemBlackToNoShareStockListener.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/stockShare/remote/ItemNoShareStockDubboApiClient.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/service/ItemNoShareStockApiImpl.java`
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/service/ItemStoreLimitSaleApiImpl.java`
- `jzt-item-consumer/src/main/resources/mapper/black/ItemGosSaleRestblacklistMapper.xml`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md) 中 `RC-BLACK-001` 的正常、边界和失败场景。矩阵是待执行案例，不是测试已通过的记录。

## 异常与补偿

上述删除/插入/消息不在同一个已声明事务中。监听器异常在重消费次数恰为3时仅记录，其他次数抛异常；上级资料不足的正常返回不触发异常重试。

## 当前代码风险

空event/itemStoreId检查构造成功响应却未return，后续仍可能解引用；删旧后插入或发消息失败可留下不一致。责任待确认；复核条件为具体event、两级关系、DB自动来源记录及Redis投影。

## 来源与冲突

- 代码行为：以上源码逐段核验，GitNexus用于入口定位，当前文件确定事实。
- 业务人员口径：未提供；实际Owner/Reviewer仍待确认。
- 需求或设计：不覆盖当前实现事实。
- 修订：撤回旧文档中无源码支持的统一顺序、即时生效或重试保证。原正文和审校记录保存在v3.7.0基线及review历史；业务意图是否要求更强保证仍待确认。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`RC-RISK-001`, `RC-SPECIAL-001`, `RC-OUTBOUND-001`, `RC-FORBID-001`, `RC-INTEG-001`
- 关联需求：无
