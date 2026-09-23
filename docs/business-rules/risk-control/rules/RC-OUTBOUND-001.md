# RC-OUTBOUND-001 不直接出库配置与相邻黑名单边界

## 状态

有效；2026-09-19 按当前源码修正文档。运行结果未验证。

## 规则

不直接出库配置由ItemOutBoundLimitApiImpl维护。batchSave按商品ID和可选storeId查已有未删除配置，仅处理差集，再取商品资料构造记录；手动事务只包围batchSave落库。提交后发送出库ES标记事件，再逐个调用一品多码syncItemOutboundLimit。

batchDel按商品ID和可选storeId将is_delete置1，随后同样发送事件及多码同步，方法上的@Transactional已注释。列表排除活动品；查询布尔标记按itemStoreId判断未删除记录，不带门店条件。查询方法在空值检查前对传入列表stream，重复ID还会触发无合并函数的toMap问题。

商品/供应商加价黑名单是相邻价格能力：实体分别声明storeId+itemStoreId、storeId+partnerId，不能只凭实体证明何时跳过加价。加价行为由PRICE-006及价格能力维护；医保黑名单维护/展示分别由MED-008/MED-007维护。本卡保留导航，不重复将其写成出库链路的同步副作用。

| 场景 | 静态预期 |
|---|---|
| 全部已配置 | 保存直接成功，无新增事件 |
| 有待新增配置 | 手动事务写DB后，发消息并逐品多码同步 |
| 删除配置 | 逻辑删除后发消息，外部投影完成另验 |
| 查询布尔标记 | 仅查未删除记录；null和重复ID是异常风险 |

## 适用范围

- 包含：本卡列明的方法、条件与源码声明的副作用。
- 排除：未连接的运行环境、外部系统真实生效和相邻能力的完整业务规则；引用相邻卡仅用于导航。

## 必要结果

源码检查须满足上列分支和执行顺序。涉及DB、Redis、ES、MQ时，应分别观察记录和投影；方法返回或消息发送不能代替端到端完成证明。本次只核验源码与文档，不报告这些运行结果已成立。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/outBoundLimit/ItemOutBoundLimitApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/outboundlimit/ItemOutboundLimitMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/pricestrategy/entity/hy/ItemHyCustPriceStrategyItemBlacklistDO.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/pricestrategy/entity/hy/ItemHyCustPriceStrategySupplierBlacklistDO.java`

## 验证案例

见 [生命周期验证矩阵](../verification/lifecycle-cases.md) 中 `RC-OUTBOUND-001` 的正常、边界和失败场景。矩阵是待执行案例，不是测试已通过的记录。

## 异常与补偿

保存DB异常尝试回滚并抛ItemException；提交后的消息/多码同步不受已提交事务保护。删除没有同等本地事务。出库业务系统是否据此阻止实际发货，本仓证据不足；不得称变更立即在所有系统生效。

## 当前代码风险

提交后故障、无门店过滤的查询和异常入参需专项验证；登记风险，不修改生产代码。责任待确认。医保广播及价格黑名单运行行为由对应能力单列验证。

## 来源与冲突

- 代码行为：以上源码逐段核验，GitNexus用于入口定位，当前文件确定事实。
- 业务人员口径：未提供；实际Owner/Reviewer仍待确认。
- 需求或设计：不覆盖当前实现事实。
- 修订：撤回旧文档中无源码支持的统一顺序、即时生效或重试保证。原正文和审校记录保存在v3.7.0基线及review历史；业务意图是否要求更强保证仍待确认。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`RC-RISK-001`, `RC-SPECIAL-001`, `RC-BLACK-001`, `RC-FORBID-001`, `RC-INTEG-001`
- 关联需求：无
