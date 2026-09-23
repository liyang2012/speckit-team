# PA-APPLY-010 合营采购渠道自动分配规则

## 状态

有效。最后核验：2026-09-19。

## 规则

合营申码提交时，系统自动分配采购渠道（purchaseChannel）：首先 `custType` 为空时固定 PC02；非空时若 `itemClassifyNo` 非空且满足源码的 `"YZP".contains(itemClassifyNo)`（正常单字编码为 Y、Z、P），则设为 PC04/非两票制；否则如果 `custType` 为 7 或 13，则设为 PC01/生产企业；否则设为 PC02/非生产企业。因此 custType 为空且分类 Y/Z/P 时仍是 PC02。暂存不执行这段自动分配。

## 适用范围

- 包含：合营申码提交（businessModel=2）
- 排除：三方申码、自营商品

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 数据库 `item_sales_apply` | 采购渠道字段按规则正确设置 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java`：`saveSalesApply`（行 484-503），采购渠道分配逻辑

## 验证案例

- **前提**：itemClassifyNo=Y
- **动作**：提交合营申码
- **结果**：purchaseChannel=PC04（非两票制）

- **前提**：itemClassifyNo=A，custType=7
- **动作**：提交合营申码
- **结果**：purchaseChannel=PC01（生产企业）

- **前提**：itemClassifyNo=A，custType=1
- **动作**：提交合营申码
- **结果**：purchaseChannel=PC02（非生产企业）

## 异常与补偿

无自动补偿，采购渠道错误需人工修正。

## 当前代码风险

无已知风险。

## 来源与冲突

- 代码行为：采购渠道分配在 saveSalesApply 方法行 484-503 确认
- 业务人员口径：未提供
- 需求或设计文档：未找到
- 冲突：无

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`PA-APPLY-001`
- 关联需求：无
