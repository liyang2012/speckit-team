# POOL-AGG-001 商品池 V1 聚合顺序与 V2 可选比价

## 状态

有效（当前源码范围）。最后核验：2026-09-19。运行行为未验证。

## 规则

V1 应用服务先获取三方价格/库存同步开关写入 QO，再调用 CC 列表，随后对 isDuplicate=1 的记录批量填充营销活动详情（无匹配详情时赋空 DTO）。此开关调用在方法中没有 businessModel=3 判断。

V1 控制器仅在列表非空时，以 itemStoreId 集合查询状态 1/4/7/8/17/18、开始时间为当前时间向前一个日历月的订单；再取上月销量和比价。每项填充未支付、待审核、待接单/发货等库存/订单派生字段；supplierId 非空时额外逐项查上次供货价并设置 salesLastMonth（无销量时为 0）。最后填服务费率与控制器营销标签。三方模式查询导单系数的局部片段有 catch，但不覆盖其他聚合。

V2 控制器查得非空列表后，只有 isLoadPriceComparison=true 才调用比价；否则仍给各项初始化空比价 DTO。不能把 V1 所有订单/销量增强套用到 V2。

## 适用范围

当前 V1 与 V2 列表方法及 V1 fillActiveInfo；不证明远程订单状态命名、营销数据及时性或运行性能。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 当前入口 | 按各入口与条件装配返回 DTO；比价等远程调用成功不等于跨服务状态一致。 |

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoController.java#ItemStoreInfoController#findItemStoreList`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoService.java#ItemStoreInfoService#findItemStoreList`
- `item2/jzt-item-web/jzt-item-app/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoService.java#ItemStoreInfoService#fillActiveInfo`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoV2Controller.java#ItemStoreInfoV2Controller#findItemStoreList`

## 验证案例

V1 非空列表核对订单状态集合与日历月起止；supplierId 为空时不进入上次供货价填充；V2 开关 false 时不调用比价。对订单/比价抛错单独验证传播，不能预期基础列表自动返回。

以上为源码导出的待执行案例，本轮未执行业务测试。

## 异常与补偿

V1 的订单、销量、比价、营销调用和 V2 比价没有统一局部 try/catch；只确认三方导单系数片段有保护。不承诺所有增强失败均降级返回。

## 当前代码风险

串行和逐商品外调会影响耗时；辅助系统异常可能阻断当前列表响应，未进行运行压测或故障注入。

## 来源与冲突

- 代码行为：GitNexus 定位后阅读上述当前源码。
- 业务人员口径、需求文档：未提供。
- 历史 Wiki 的超范围保证已按源码收窄，原审校记录保留于 review.json history。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
