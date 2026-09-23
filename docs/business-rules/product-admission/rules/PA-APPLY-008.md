# PA-APPLY-008 三方申码生产企业名称一致性校验

## 状态

有效。最后核验：2026-09-19。

## 规则

三方申码匹配后，调用方传入非空生产企业店铺名称时，只对 TO_BE_RELEASED(14) 候选执行名称一致性校验：商品持有人（holder）或生产厂家（manufacturer）名称必须与店铺企业名称完全一致。不一致则将状态设为 SUBMIT_FALSE(7)，失败原因"店铺为生产企业，商品的生产厂家或持有人/注册人/备案人必须与店铺企业名称一致"。

## 适用范围

- 包含：三方申码匹配后的校验阶段，且店铺类型为生产企业
- 排除：商业企业类型店铺、合营申码

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 数据库 `item_sales_apply` | 名称不一致时状态为 SUBMIT_FALSE(7) |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java`：`checkHolderAndManufacturerAuthV2`（行 1321-1339）和 `checkHolderAndManufacturerAuth`（行 1345-1346，委托给 V2）

## 验证案例

- **前提**：三方店铺为生产企业，商品持有人名称与店铺企业名称一致
- **动作**：名称校验
- **结果**：校验通过

- **前提**：三方店铺为生产企业，商品持有人和厂家名称均与店铺不一致
- **动作**：名称校验
- **结果**：SUBMIT_FALSE(7)，原因"店铺为生产企业..."

## 异常与补偿

名称比较为 String.equals，holder 或 manufacturer 任意一个相等即通过；空店铺名称或非待发布状态不进入此检查。方法先改候选对象，另由回写入口持久化；开放平台通知仅在 thirdStoreId 非空时发送。

## 当前代码风险

无已知风险。

## 来源与冲突

- 代码行为：名称校验在 `ItemSalesApplyToThirdApiImpl` 的 `checkHolderAndManufacturerAuthV2` 和 `checkHolderAndManufacturerAuth` 确认。原引用的 `ItemSalesApplyToSfApiImpl` 中不存在此方法。
- 业务人员口径：未提供
- 需求或设计文档：未找到
- 冲突：无

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`PA-APPLY-005`
- 关联需求：无
