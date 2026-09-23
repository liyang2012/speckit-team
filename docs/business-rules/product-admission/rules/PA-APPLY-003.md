# PA-APPLY-003 合营经营范围校验

## 状态

有效。最后核验：2026-09-19。

## 规则

合营申码提交前，Web 层对商业企业（CE 类型）执行经营简码范围校验。通过 `saleApiClient.findByPartnerIdAndStoreId` 获取供应商经营简码范围，通过 `saleStoreInfoApi.getSaleStoreInfoExternal` 获取店铺经营简码范围，使用 `JspClassifyUtil.getOutOfBusinessScope()` 计算超出范围的编码。超出范围则阻断提交并返回具体超范围编码信息。生产企业不执行此校验。

## 适用范围

- 包含：合营申码（businessModel=2），且商户类型为商业企业（CE）
- 排除：合营申码中商户类型为生产企业、三方申码、自营

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| Web 层响应 | 经营范围不匹配时阻断提交，返回具体超范围编码 |

## 代码证据

- `item2/jzt-item-web/jzt-item-infras/src/main/java/com/jzt/zhcai/item/store/remote/ItemSalesApplyDubboApiClient.java`：`saveItemSalesApply`（行 185），经营范围校验逻辑

## 验证案例

- **前提**：合营商业企业，商品经营简码在店铺范围内
- **动作**：提交申码
- **结果**：校验通过，继续后续流程

- **前提**：合营商业企业，商品经营简码不在店铺范围内
- **动作**：提交申码
- **结果**：阻断，返回超范围编码信息

## 异常与补偿

无自动补偿，需调整店铺经营范围或更换商品。

## 当前代码风险

无已知风险。

## 来源与冲突

- 代码行为：经营范围校验在 Web 层 DubboApiClient 中确认
- 业务人员口径：未提供
- 需求或设计文档：未找到
- 冲突：无

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`PA-APPLY-009`
- 关联需求：无
