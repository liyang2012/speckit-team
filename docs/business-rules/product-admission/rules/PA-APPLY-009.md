# PA-APPLY-009 合营申码状态锁定与重提交防护

## 状态

有效。最后核验：2026-09-19。

## 规则

合营已有 applyId 的记录在以下状态时拒绝更新（该门禁位于 isApply 判断之外，也约束暂存调用）：TO_EXTRACT(2)、TO_AUDIT(3)、AUDITING(4)、COMPLETED(6)，返回"申码中或已完成状态不能提交"。草稿（TO_SUBMIT=1）、已驳回（REJECTED=5）和失败状态允许重新提交。重新提交时，如果有 dzsyParam（新 DZSY 流程参数），复用旧的 auditBillId；否则生成新的 auditBillId（格式 SP+日期+6 位序号）。

## 适用范围

- 包含：合营申码的重新提交和草稿转正
- 排除：三方申码、首次提交

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| 数据库 `item_sales_apply` | 锁定状态的记录拒绝更新 |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/salesapply/service/ItemSalesApplyApiImpl.java`：`saveSalesApply`（行 519-534），状态锁定和 auditBillId 逻辑

## 验证案例

- **前提**：申码记录状态为 AUDITING(4)
- **动作**：重新提交
- **结果**：阻断，返回"申码中或已完成状态不能提交"

- **前提**：申码记录状态为 TO_SUBMIT(1)（草稿）
- **动作**：提交
- **结果**：正常提交，按 applyType 分流

## 异常与补偿

锁定状态直接返回失败，发生在写库前；非锁定状态仅通过此门禁，仍需满足其他校验。saveSalesApply 无有效事务注解，不能据此声明整次提交原子完成。

## 当前代码风险

无已知风险。

## 来源与冲突

- 代码行为：状态锁定在 saveSalesApply 方法行 519-534 确认
- 业务人员口径：未提供
- 需求或设计文档：未找到
- 冲突：无

## 维护信息

- 最后核验：2026-09-19
- 关联规则：`PA-APPLY-001`
- 关联需求：无
