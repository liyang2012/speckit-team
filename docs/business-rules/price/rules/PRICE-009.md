# PRICE-009 商品客户策略定价方式、有效期与编辑边界

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

`validStrategy` 按 `onlinePriceType` 校验价格类型、固定价或核算成本加点。引用价格类型必须非空，加点允许 0~1000，并清空供货加点和商品固定价；核算成本加点允许 0~平台返回的上限，清空类型和商品固定价。**固定价分支在商品列表非空时只验证价格 > 0，并没有执行位于 else 内的类型/供货加点清空**，仅清空 priceTypePercentage，不能宣称三选一始终被强制。

创建时间段策略要求起止非空、开始不早于当前、结束不早于开始；编辑时间段仅检查结束不早于当前。长期设置开始为当前、结束为 2199-12-31。个体必须有客户，群体标签/类型/区域不能全空；商品不能为空，三方最多 100，其他最多 1000，客户最多 100。

新增/编辑入口拒绝传入 source=10；编辑还查询已存记录，托管策略或已过期记录拒绝。主表编辑锁按 strategyId，新增按 storeId，均等待 30 秒、租约 5 秒，真实主/明细写入委托带事务的 ProdPriceStrategyService；编辑按差异删除、增加、更新明细，每批 100。

单条/批量提前结束显式拒绝托管策略。旧明细删除入口没有 source 门禁：SQL 仅更新非进行中且非长期记录，调用仍返回成功，不能表述为“返回不能删除”。主表删除和管理范围另见 PRICE-021。保存方法中的直接策略 MQ 发送段是注释，ES 标志推送为独立入口。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 场景 | 当前结果 |
|---|---|
| 固定价+残留 priceTypeCode/pricePercentage，商品列表非空 | 固定价合法可通过，本分支未清理两字段 |
| source=10 人工保存/编辑/提前结束 | 返回失败 |
| 删除进行中或长期明细 | SQL 不更新该行，但入口仍返回成功 |
| 主策略编辑 | 差异删除使用 batchDeleteV2，不采用旧 batchDelete 进行中条件 |
| 明细实体互斥字段显式 null | IGNORED 注解允许 null 更新；不代表入口已置 null |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/ProdPriceStrategyApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/ProdPriceStrategyService.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/java/com/jzt/zhcai/item/pricestrategy/entity/ItemCustProdPriceStrategyDO.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/ItemCustProdPriceStrategyMapper.xml`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/CustPriceStrategyEnum.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

业务校验返回失败；锁失败返回稍后重试，Interrupted抛异常。客户null列表、固定价残留字段、5秒租约和删除0行仍success等风险未运行验证。

## 当前代码风险

固定价互斥清空分支位置不覆盖正常非空商品列表；群体客户列表 null 时数量检查可空指针；编辑时间段未统一重验起止。锁 5 秒无续约不证明长事务互斥。DB/ES 同步和策略生效仍需运行证据。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
