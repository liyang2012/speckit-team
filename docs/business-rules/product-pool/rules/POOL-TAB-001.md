# POOL-TAB-001 商品池 Tab 映射与 V1 互斥返回规则

## 状态

有效（当前源码范围）。最后核验：2026-09-19。运行行为未验证。

## 规则

当前枚举为 PUT_ON=1、INVENTORY_WARNING=2、IMMOVABLE_PIN=3、TO_PUT_ON=4、FIRST_MARKETING_APPROVE=5、NO_TAB=6、LVALIDITY=7、SUPPLIER_LVALIDITY=8、OUT_OF_STOCK=9、READY_OPERATE=10、NEW_ITEM=11、STORE_AREA=12、NEAR_EXPIRED=13、PUT_DOWN=14。枚举存在不等于本入口都支持。

V1 列表中，PUT_ON 且显式 `shelfStatus != 3`，或 TO_PUT_ON 且 `shelfStatus == 3`，返回 `PageVo(null)`，跳过后续商品列表服务调用。IMMOVABLE_PIN 分支检查的是 **pageIndex > 20000**，不是 pageIndex×pageSize 或总记录数。首营审批 Tab 单独调用 `getStroreSalesApplyList`；不在本方法受支持分支内的 Tab 返回成功空响应。

## 适用范围

仅 ItemStoreInfoController#findItemStoreList，不扩展为三方独立接口或 V2 的统一规则。

## 必要结果

2026-09-22 增补：V1 `/item/store/list` 返回前由 Web 填充 `ItemStoreListCO.showCopyButton`。仅上架Tab允许为true，其他Tab默认为false；商品资格与自营裂变创建共用准入，见 `MC-ENTRY-001`。字段不改变原Tab过滤、排序、总数或分页；仅按钮查询异常时隐藏对应批次按钮，不使原列表失败。

| 表面 | 必须成立的结果 |
|---|---|
| 当前入口 | 互斥条件返回空分页；未动销 pageIndex 超过 20000 时抛出业务异常。 |

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoController.java#ItemStoreInfoController#findItemStoreList`
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ItemStoreListTabEnum.java`

## 验证案例

PUT_ON+shelfStatus=1 与 TO_PUT_ON+shelfStatus=3 均跳过 itemStoreInfoService.findItemStoreList；IMMOVABLE_PIN 的 pageIndex=20000/20001 分别检查边界。枚举编号按当前源码输入。

以上为源码导出的待执行案例，本轮未执行业务测试。

## 异常与补偿

pageIndex 超限抛 ItemException；仅互斥正常返回不需补偿。不能断言此前没有任何 RPC/SQL，因为销售店铺集合装配在前。

## 当前代码风险

“最多 2 万条”的异常文案与检查 pageIndex 的实现口径不同；不能据文案推导条数限制。

## 来源与冲突

- 代码行为：GitNexus 定位后阅读上述当前源码。
- 业务人员口径、需求文档：未提供。
- 历史 Wiki 的超范围保证已按源码收窄，原审校记录保留于 review.json history。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
