# SS-SHELF-007 店铺开闭店及核心证照实时上架门禁

## 状态

有效；2026-09-19 当前源码审校，运行与部署未验证。

## 规则

新的上架尝试必须实时调用商户中心 `SaleStoreInfoExternalDubboApi#verifyStoreOpenAndCoreLicenseMissing(storeId)`，同一店铺在一次校验中只调用一次：

- `storeCloseStatus=1`：自营、合营、三方均阻断；`storeCloseStatus=2`（关店中）保持兼容，不阻断。
- `licenseStatus=1`：核心证照缺失，自营和三方阻断，合营豁免。
- `licenseStatus=2`：核心证照注销，所有经营模式阻断。
- 多个异常状态同时存在时分别返回原因；商户中心返回多个证照类型名称时，对前端仍返回字符串并使用中文顿号 `、` 连接；名称列表为空或全部为空白时使用通用文案并告警。
- 商户接口异常、失败或无数据时阻断上架，提示“店铺信息获取异常”，记录含 `storeId` 的稳定错误日志；不误判为店铺关店。

> **行为变更（2026-09-08 核验）**：`SaleFacade.verifyStoreOpenAndCoreLicenseMissing`（CC）和 `SaleApiClient.verifyStoreOpenAndCoreLicenseMissing`（Consumer）在 Dubbo 调用失败、异常或空响应时，现在返回 `null`（此前返回空默认 DTO 实际放行上架）。这意味着**商户中心接口失败现在阻断上架**（此前为静默放行）。`SaleFacade` 方法注释仍写“商户中心不可用时放行，避免阻断商品上架”，该注释已**过期**，与实际代码行为矛盾。

### isStoreInfoError 前置判定

`StoreOpenAndCoreLicenseValidator.isStoreInfoError(status)` 在 `status == null || status.getStoreCloseStatus() == null` 时返回 `true`。该方法在 `isShelfAllowed` 中作为**前置条件**检查：

- 若 `isStoreInfoError` 为 `true`，直接判定不允许上架（阻断），商品进入 `storeInfoErrorSet`。
- 在 `putOnCheckV2`、`putOnCheckCommon`、`thirdPutOnCheckV2`、`thirdPutOnCheckV3` 四个校验方法中，当 `isStoreInfoError` 为 `true` 时，商品进入 `storeInfoErrorSet`，**跳过**关店/证照缺失/证照注销检查（else 分支）。

### storeId 自动填充

当 `qry.getStoreId() == null` 时，系统从商品记录自动推断 storeId（使用 `limit(2)` 检测唯一性）。若所有商品归属同一店铺，自动填充 storeId；若商品归属多个店铺则不填充。跨店铺且缺少storeId时仍可能传null，不保证每次均能推断有效storeId。

### thirdPutOnItemStore storeId 传递修复

`ItemOperationThirdStoreInfoApiImpl.thirdPutOnItemStore` 中修复了一个 bug：`qo.setStoreId(qo.getStoreId())`（空操作）已修正为 `qry.setStoreId(qo.getStoreId())`。此前 `qry` 不携带 storeId，导致 `verifyStoreOpenAndCoreLicenseMissing(null)` 失败。修复后 storeId 正确传递。

### checkAndUpdateShelfStatus 也受此门禁约束

由于 `checkAndUpdateShelfStatus`（SS-SHELF-001 新增推荐入口）对 B2B PUT_ON 内部调用 `putOnCheckV2`，店铺/证照门禁同样作用于该入口。

已核实该门禁存在于 CC 自营/三方 V2/V3 校验、Consumer 自营/三方 V2 校验、`putOnCheckCommon` 自动恢复、新品 B2B/智药通自动上架、以及新增的 `checkAndUpdateShelfStatus` B2B PUT_ON 入口。`ItemStopSaleApiImpl.updateStatusByStopReason` 的 B2B 自动恢复固定先执行完整 `putOnCheckCommon` 校验；通过完整校验且通过本门禁的商品才可自动上架。

## 适用范围

- 仅约束新的上架尝试，不扫描、不下架历史在架商品。
- 不写入商品不可上架原因 DB/Redis。
- 不替换旧 Web 店铺状态接口及其他 `getStoreCloseAndCanalStatus` 用途。

## 必要结果

阻断时 `ItemPutOnCheckCO.checkExplain/validIds` 返回对应原因；新品自动路径正常获得阻断DTO时将自动上架候选改为待上架；但RPC返回null时，isShelfByChannal的阻断日志解引用status，可能先抛空指针，不能承诺创建待上架记录。该路径只对缺少的渠道创建，未改写已有渠道。

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/facade/SaleFacade.java`：`verifyStoreOpenAndCoreLicenseMissing`（Dubbo 失败时返回 null，注释过期）
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStoreInfoApiImpl.java`：`putOnCheckV2`、`putOnCheckCommon`、`checkAndUpdateShelfStatus` 入口
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/store/service/ItemCheckThirdStoreInfoApiImpl.java`：三方校验
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/store/service/ItemOperationThirdStoreInfoApiImpl.java`：`thirdPutOnItemStore` storeId 传递修复
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemStopSaleApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java`
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/util/StoreOpenAndCoreLicenseValidator.java`：`isStoreInfoError`、`isShelfAllowed` 前置判定
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/third/remote/SaleApiClient.java`：`verifyStoreOpenAndCoreLicenseMissing`（Dubbo 失败时返回 null）
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/util/StoreOpenAndCoreLicenseValidator.java`

- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/store/service/ItemStoreInfoApiImpl.java`：Consumer V2实际门禁调用。
- `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/third/store/service/ItemCheckThirdStoreInfoApiImpl.java`：Consumer三方V2实际门禁调用。

## 验证案例

- **Given** 店铺已关店。**When** 任一经营模式发起上架。**Then** 阻断并返回关店原因。
- **Given** 核心证照缺失。**When** 自营、合营、三方分别上架。**Then** 自营和三方阻断，合营放行。
- **Given** 核心证照注销或与关店组合。**When** 上架。**Then** 所有经营模式阻断，组合异常分别返回原因。
- **Given** 商户中心返回多个证照类型名称且包含空白项。**When** 生成前端阻断文案。**Then** 过滤空白项并使用中文顿号 `、` 连接有效名称，对前端字段类型仍为字符串。
- **Given** 商户接口超时、异常、失败或空数据。**When** 上架。**Then** 阻断上架（行为变更：此前放行），商品进入 `storeInfoErrorSet`，返回“店铺信息获取异常”，记录含 `storeId` 的错误日志。
- **Given** 自动恢复上架候选通过店铺开闭店及核心证照门禁，但未通过完整上架校验。**When** 自动恢复上架。**Then** 不上架。

## 异常与补偿

商户中心调用失败采用阻断并提示“店铺信息获取异常”（常量 `STORE_INFO_ERROR_MSG`），不产生待补偿的商品不可上架原因。运行期通过稳定错误日志发现异常并在商户中心恢复后重新触发上架；本规则不对历史在架商品执行补偿性下架。

## 来源与冲突

- 代码行为（2026-09-08 核验）：`SaleFacade` / `SaleApiClient` 的 `verifyStoreOpenAndCoreLicenseMissing` 在 Dubbo 失败/异常/空响应时返回 `null`，`isStoreInfoError` 判定为 `true` 并阻断上架。错误提示为“店铺信息获取异常”（常量 `STORE_INFO_ERROR_MSG`，无“，请重试”）。
- `SaleFacade` 方法注释“商户中心不可用时放行，避免阻断商品上架”已**过期**，与实际代码行为矛盾。
- 代码现状：CC和Consumer有阻断分支；部署顺序、已部署版本及真实商户响应未验证，不再把源码存在写成部署已完成。

## 当前代码风险

`ItemSalesApplyApiImpl.isShelfByChannal` 阻断日志直接读取可能为null的storeLicenseStatus；RPC异常可能形成空指针而非正常待上架回退。CC V2/V3也并非一个检查调用覆盖所有店铺，调用方须正确分组。本轮不据此推断部署或运行成功。

## 维护信息

- 最后核验：2026-09-19（源码及文档治理；业务运行未验证）
- 关联规则：`SS-SHELF-001`（checkAndUpdateShelfStatus 受此门禁约束）、`SS-SHELF-004`、`SS-SHELF-005`、`SS-SHELF-006`、`SS-SHELF-008`、`MC-SHELF-001`
