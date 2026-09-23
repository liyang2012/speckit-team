# POOL-AUTH-001 商品池查询范围装配与身份校验边界

## 状态

有效（当前源码范围）。最后核验：2026-09-19。运行行为未验证。

## 规则

`ItemStoreInfoController#findItemStoreList` 先要求 `tabType` 非空；当 `storeId` 为空且 `businessModel != 3` 时，使用请求中的 `permission`、`storeType`、`isActive`、`isOpen` 查询销售店铺集合并设置 `storeIds`。已指定店铺或三方模式跳过该集合装配。

`isPartner` 仅由请求 `supplierId` 是否非空决定，用于后续供应信息填充。此方法的 `@FillAuth` 与从 `AuthTokenContext` 设置权限的代码均为注释，`checkItemStoreListQO` 只检查 Tab。当前证据不能证明请求的店铺/供应商已绑定可信登录身份；鉴权可能在外围完成，但必须另查实际拦截链。

## 适用范围

仅此 V1 列表入口的参数装配；不据此推断 V2、三方独立入口、统计、导出或整个系统的租户隔离。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 当前入口 | 符合条件时向销售中心查询并设置 storeIds；不满足条件时保留调用方给定店铺范围。 |

## 代码证据

- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoController.java#ItemStoreInfoController#findItemStoreList`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemStoreInfoController.java#ItemStoreInfoController#checkItemStoreListQO`

## 验证案例

storeId 为空且模式为 1：观察销售查询参数和 storeIds；指定 storeId 或模式为 3：观察不调用此店铺集合装配。tabType 为空应抛 ItemException。身份伪造用例须在受控环境验证完整拦截链，当前未执行。

以上为源码导出的待执行案例，本轮未执行业务测试。

## 异常与补偿

销售中心调用无本地 try/catch；空集合的最终数据库行为未由此控制器证明。不能承诺调用异常安全降级为空。

## 当前代码风险

当前方法不证明可信身份绑定；不得将 supplierId 非空识别等同于授权。

## 来源与冲突

- 代码行为：GitNexus 定位后阅读上述当前源码。
- 业务人员口径、需求文档：未提供。
- 历史 Wiki 的超范围保证已按源码收窄，原审校记录保留于 review.json history。

## 维护信息

- 最后核验：2026-09-19
- 关联规则：无
- 关联需求：无
