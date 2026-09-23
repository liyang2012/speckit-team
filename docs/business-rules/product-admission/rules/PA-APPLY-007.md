# PA-APPLY-007 特管药品三方申码拦截

## 状态

有效。最后核验：2026-09-19。

## 规则

三方申码行业库匹配过程中，调用 `specialControlledDrugStrategyApi.checkIsSpecialControlByApply()` 检查商品是否为特管药品。如为特管药品，直接将申码状态设为 SUBMIT_FALSE(7)，失败原因"特管药品"，跳过该条后续结果解析与发布候选填充。同步入口 `fillThirdItemCreateInfo` 已先调用行业库，再执行此检查；不能宣称未发生行业库请求。

## 适用范围

- 包含：三方申码的行业库匹配阶段
- 排除：合营申码、自营商品

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 数据库 `item_sales_apply` | 特管药品记录状态为 SUBMIT_FALSE(7) |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java#thirdItemCreateQOListProcessor`：行业库响应后的特管药品结果处理

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/third/salesapply/service/ItemSalesApplyToThirdApiImpl.java#fillThirdItemCreateInfo`：先请求行业库，再解析响应

### 门禁决策表

| 场景 | 结果处理 |
|---|---|
| 判定为特管药品 | 置 SUBMIT_FALSE(7)，记录特管原因并 continue |
| 非特管且行业库无结果 | 继续 PA-APPLY-005 的 MATCH_FALSE 分支 |
| 非特管且有匹配结果 | 继续厂家、包装、工艺与源商品判定；不保证通过 |

## 验证案例

- **前提**：三方商品为特管药品
- **动作**：行业库匹配
- **结果**：状态设为 SUBMIT_FALSE(7)，原因"特管药品"

- **前提**：三方商品非特管药品
- **动作**：行业库匹配
- **结果**：正常进入行业库匹配流程

## 异常与补偿

本方法将候选置失败，后续由保存或回写入口持久化。这里未实现自动补偿，也未声明另一个专门审批流程。

## 当前代码风险

无已知风险。

## 来源与冲突

- 代码行为：特管药品检查在 thirdItemCreateQOListProcessor 方法行 823-840 确认
- 业务人员口径：未提供
- 需求或设计文档：未找到
- 冲突：无

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`PA-APPLY-005`
- 关联需求：无
