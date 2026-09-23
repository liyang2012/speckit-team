# PR-CHANNEL-001 不同渠道的限购消费边界

## 状态

有效，但购物中心旧接口已经废弃且当前不可用，批量采购仍存在渠道差异；维护入口已按经营模式分流。最后核验：2026-08-21。

## 规则

限购配置是共享源数据，但不同消费渠道没有实现完全相同的客户匹配和额度判定。标准前台查询、购物中心查询和批量采购必须分别按当前入口核验，不能用一个渠道的返回结果推断另一个渠道。维护入口同样已按经营模式分流：旧 `ItemRestrictController#addItemRestrict` 仅保留三方场景，自营/合营新增需走新明细接口 `/item/restrictRecord`。

### 标准前台查询

`ItemRestrictServiceImpl` 和 `ItemRestrictApiImpl#findRestrictByItemStoreIds` 按区域、客户类型、指定客户和客户标签判断适用范围，并返回额度或商品级步长。

### 购物中心查询

`findItemRestrict4ShoppingMall` 的 Web、Service、Dubbo 合同仍保留，Web 入口仍要求 `custId`；但 Web Controller 和 cc 实现均已标记 `@Deprecated(since = "20260706")`，cc 实现直接返回 `null`。Web Controller 随后仍执行 `rsp.getData()`，因此当前调用存在空指针失败风险。旧版“只检查任意客户关系、不按请求客户完整匹配”的 SQL 行为已不是当前实现，不能继续作为现行规则。

### 批量采购

`matchingProducts` 先按导入类型分流：商品编码或订单号导入进入 `importItemByItemStoreId`，品名/规格/厂家或自定义模板进入 `importItemByName`。只有后者在比价规则 `purchaseLimitLtQty=2` 时调用 `BullProurementServiceImpl#getCustCartNum` 执行限购校验。该校验：

- 使用会员中心的客户类型、地区、客户 ID 和标签查询适用限购。
- 调用订单中心查询当日、当月已购数量。
- 只比较 `dayCount` 和 `monthCount`。
- 不比较周额度、日/月次数和 `orderCount`。
- 当前以“已购数量 + 本次采购数量大于等于上限”判失败。

## 适用范围

- 包含：标准前台限购查询、购物中心查询、批量采购导入后的限购判定、维护入口按经营模式的分流边界。
- 排除：订单系统最终下单拦截的内部实现，当前工作区无法核验。

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 标准前台返回 | 目标客户命中的额度和商品级步长符合标准匹配规则 |
| 维护入口分流 | 自营/合营新增走 /item/restrictRecord；旧 ItemRestrictController /add 仅接受三方 |
| 购物中心返回 | 当前旧接口不得作为可用限购查询；调用时应记录接口失败，并迁移到明确的新查询合同后再定义客户匹配语义 |
| 批量采购结果 | 名称/自定义导入在开关开启时按日/月数量比较；商品编码/订单号导入当前不调用该校验，是否应统一属于待确认业务策略 |
| 订单中心查询 | 已购数量调用成功与否必须留痕；调用异常不能推断为真实零购买 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`
  - `findItemRestrict4ShoppingMall`
  - `findRestrictByItemStoreIds`
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java`
  - `findItemRestrict4ShoppingMall`
- `item-front/item-front-server/item-front-service/src/main/java/com/jzt/zhcai/item/front/restrict/service/impl/ItemRestrictServiceImpl.java`
  - `multiFindRestrictByItemStoreIdsV2`
  - `fillRestrictDTOSV2`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/store/service/impl/BullProurementServiceImpl.java`
  - `matchingProducts`
  - `importItemByItemStoreId`
  - `importItemByName`
  - `getCustCartNum`
- `item-front/item-front-web/src/main/java/com/jzt/zhcai/item/front/facade/OrderFacade.java`
  - `queryItemLimitV2`

## 验证案例

- **前提**：标准前台查询中客户只命中指定客户关系。
- **动作**：调用标准限购查询。
- **结果**：返回完整额度限购。

- **前提**：调用方仍请求购物中心旧限购接口。
- **动作**：调用 `findItemRestrict4ShoppingMall`。
- **结果**：cc 当前返回 `null`，Web 继续解引用响应，存在空指针失败；不得再按旧客户关系 SQL 推断结果。

- **前提**：自营通过旧 ItemRestrictController /add 提交限购新增。
- **动作**：入口分流校验。
- **结果**：拒绝提交，提示“自营、合营请使用新的限购新增接口”；需改走 /item/restrictRecord。

- **前提**：批量采购开关开启，已购数量加本次采购数量等于日上限。
- **动作**：执行批量采购匹配。
- **结果**：当前代码将商品标记为失败，并返回“单日购买数量限制不可购买”。

## 异常与补偿

- 订单中心查询异常时 `OrderFacade#queryItemLimitV2` 记录日志并返回 `null`，调用方按空结果构造零购买统计。该场景需要人工回查订单侧真实已购数量。
- 购物中心旧接口失败时不能降级为“无限购”或套用旧 SQL 语义；应由调用方确认替代接口后重新核验合同。
- 其他渠道结果不一致时，分别保留入口、请求客户维度和返回证据，不能以标准前台结果覆盖其他渠道。

## 当前代码风险

1. 购物中心旧查询合同仍暴露，但 cc 已直接返回 `null`，Web 仍解引用响应，当前调用可能空指针失败。
2. 批量采购忽略周额度、次数额度和单笔额度。
3. 批量采购使用 `>=` 判失败，导致累计后恰好等于配置上限时也不可采购。
4. 订单中心调用失败会被当作无购买记录继续计算，存在放过超限采购的可能。
5. 商品编码/订单号导入当前绕过 `getCustCartNum`；代码行为已确认，但业务是否要求所有导入方式使用同一限购策略尚未提供口径。

## 来源与冲突

- 代码行为：标准前台、购物中心旧接口和批量采购入口已按当前源码核验；购物中心旧 SQL 结论已撤销。
- 业务人员口径：本轮未提供渠道是否必须完全一致的口径。
- 需求或设计文档：本轮未发现统一描述三个渠道判定边界的文档。
- 冲突：无明确来源冲突；渠道差异需要业务确认后才能治理。

## 维护信息

- 最后核验：2026-08-21
- 关联规则：`PR-QUOTA-001`、`PR-STEP-001`、`PR-AUDIT-001`（新明细入口不审核）
- 关联需求：无
