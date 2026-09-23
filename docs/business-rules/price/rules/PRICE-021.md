# PRICE-021 客户商品价格策略主表管理

## 状态

有效。最后核验：2026-09-19（Codex 当前源码审校；未执行业务运行验收）。

## 规则

列表使用strategySourceList：清除null/ALL/未知值并去重，只有ALL或未知值时不过滤；同时有具体值则按具体值过滤。旧strategyType仅在列表为空时转换，随后清空。筛选1个体/2群体/3托管；托管实际source=10，手工source=20，不能把筛选3当存储source3。SQL单独筛1/2时排除source10，和托管混选时OR组合。

deleteItemPriceStrategy在事务内先查子ID→主表batchDelete→子表batchDelete；两份SQL都只更新未删除且不在当前时间范围/非长期的记录。可能全部未删除仍返回成功，不是无条件删除。结束单条先查未删托管子记录，批量整批拦截任何托管子记录；通过后先子表end_time=now/validity2，再更新无“仍有未来end_time子记录”的主表。与源码注释“先主表”相反。

详情主表不存在返回空对象；商品从ES补，未命中即跳过，不保证商品列表完整；仅自营商品请求核算成本价，按5位向上取整。客户标签/类型/区域只有编号和名称数量相等才组装。挂网价类型优先priceTypeCode，再pricePercentage，否则固定价。

## 适用范围

当前列明入口与当前源码；数据库、缓存、消息和下游投影的运行结果未验证。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 删除 | 仅SQL满足非进行中/非长期条件的主子记录置删除 |
| 结束 | 托管子记录整批拦截；先结束子表再按条件结束主表 |
| 详情 | ES缺失商品跳过；成本仅自营且有返回时填充 |
| 投影 | 本方法未直接发送MQ/刷新ES，后续投影未验证 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/pricestrategy/service/ProdPriceStrategyMainApiImpl.java`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/ItemCustProdPriceStrategyMainMapper.xml`
- `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/pricestrategy/ItemCustProdPriceStrategyMapper.xml`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/pricestrategy/constants/ItemPriceStrategySourceConstants.java`

## 验证案例

上述必要结果是源码推导的验证预期；验证矩阵见 `../verification/lifecycle-cases.md`，未执行。

## 异常与补偿

空删除/结束字符串直接成功；ID转换/查询异常传播；无投影补偿调用，实际同步另验。

## 当前代码风险

删除忽略受影响行数，成功Response不代表选中记录均已删除；详情会因ES缺失省略商品；仅查主/子记录不证明操作人所属店铺权限，外部权限边界未验证。

## 来源与冲突

- 当前代码为本轮事实来源；业务人员口径未提供，不将未经确认的业务意图写成已满足要求。
- 文档旧描述不符处按当前实现修正；运行行为未验证。

## 维护信息

- 审校者：Codex；核验日期：2026-09-19；依据：当前源码。
- 责任 Owner / Reviewer：待指定；本轮审校者不替代维护责任人。
