# PR-AUDIT-001 限购变更审核配置与前置锁定

## 状态

有效。最后核验：2026-06-16。

## 规则

限购变更（新增/修改）受 `ChangeAuditCfgEnum.CONTROL_SALES_CHANGE`（枚举值 3，"加购限购变更"）审核配置管控。提交前通过 `isUnderReview()` 检查是否已有待审核记录，防止并发编辑。审核通过后由 `ItemChangeAuditApiImpl.controlSalesChange()` 回调实际执行变更。三方模式使用独立的 `ItemThirdChangeAuditService`。

## 适用范围

- 包含：限购新增/修改的审核配置判断、前置 isUnderReview 检查、审核通过回调、自营/合营/三方审核差异
- 排除：限购删除（不经过审核直接执行）、Excel 导入（导入后走审核或直接执行取决于配置）

## 必要结果

| 表面 | 必须成立的结果 |
|---|---|
| item_change_audit | 需要审核时写入待审核记录，审核后状态变更 |
| isUnderReview 检查 | 已有待审核记录时拒绝新提交 |
| controlSalesChange 回调 | 审核通过后同步执行 addItemRestrict() |

## 代码证据

- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/store/service/ItemRestrictApiImpl.java`：addExamine() 判断是否需要审核，写入 item_change_audit
- `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/change/service/ItemChangeAuditApiImpl.java`：CONTROL_SALES_CHANGE 审核通过分支，构建 before/after 变更日志并回调 controlSalesChange()
- `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/config/enums/ChangeAuditCfgEnum.java`：CONTROL_SALES_CHANGE(3, "加购限购变更")
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/store/controller/ItemRestrictController.java`：/add 和 /update 前置 isUnderReview 检查
- `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdRestrictController.java`：三方 /addItemRestrict 前置 isUnderReview 检查

## 验证案例

- **前提**：限购新增提交，审核配置已开启
- **动作**：addExamine() 判断需要审核
- **结果**：写入 item_change_audit (PENDING_REVIEW)，不直接执行限购变更

- **前提**：审核通过
- **动作**：controlSalesChange() 反序列化 afterInfo 并调用 addItemRestrict()
- **结果**：限购变更实际应用，变更日志写入

- **前提**：已有待审核记录
- **动作**：新提交 isUnderReview() 检查
- **结果**：拒绝提交，返回"正在审核中"提示

## 异常与补偿

审核配置未开启时直接执行变更，不走审核流程。isUnderReview 检查是非加锁的检查（只查询是否存在待审核记录），极短窗口内仍可能并发提交两条审核。审核回调 controlSalesChange() 是同步执行，如果 addItemRestrict() 失败则整个审核回调失败。

## 当前代码风险

1. **前置锁定非原子**：isUnderReview() 只查询不锁定，高并发下存在竞态窗口。
2. **审核回调同步执行**：controlSalesChange() 在审核通过的同一请求中执行，失败时审核状态可能不一致。

## 来源与冲突

- 代码行为：审核配置按 businessModel 区分，前置检查为查询模式
- 业务人员口径：未提供
- 需求或设计文档：未找到
- 冲突：无

## 维护信息

- 最后核验：2026-06-16
- 关联规则：PR-CUST-001（审核通过后写入客户关系）、PR-SYNC-001（审核后触发投影）
- 关联需求：无
