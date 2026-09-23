# qualification-compliance 深度扫描冲突与发现

扫描日期: 2026-06-22
扫描范围: 证照推送幂等、追溯码强制场景覆盖、注册证合规检测

---

## DSC-QC-001: 注册证合规检测定时任务入口确认

**状态**: `resolved`
**优先级**: P0
**影响范围**: 合规检测完整性

**发现**:
- `XxlJobHandler.autoItemRegCheckJobHandler()`（jzt-item-cc, L650-651）：XXL-Job 定时扫描上架商品注册证
- `RegistrationCheckApiImpl`（jzt-item-consumer, L43）：消费侧注册证检测 API
- 入口链路完整：XXL-Job → CC → MQ → Consumer

**源码证据**:
- `jzt-item-cc/.../XxlJobHandler.java` L650-651
- `jzt-item-consumer/.../RegistrationCheckApiImpl.java` L43

---

## DSC-QC-002: 追溯码强制场景——三方中药商品

**状态**: `resolved`
**优先级**: P0
**影响范围**: 追溯码合规

**发现**:
- README 声明追溯码仅对"三方中药商品"强制要求
- `ItemStoreInfoTrackingApi`（jzt-item-cc）提供追溯码标识管理
- 无码自动下架逻辑在 putOnCheckV3 中已确认（三方专属校验条件：trackingCodeFlag != 1）
- `item_store_info_tracking` 表存储追溯码标识

**源码证据**:
- `jzt-item-cc/.../ItemCheckThirdStoreInfoApiImpl.java` L610-953（trackingCodeFlag 校验）

---

## DSC-QC-003: 证照推送 DZSY 多 Topic 分离

**状态**: `open`
**优先级**: P2
**影响范围**: DZSY 集成可靠性

**发现**:
- 12 个 MQ Topic 中 DZSY 相关有 5 个独立 Topic：
  - `item_license_to_sy`（自营推送）
  - `update_license_to_dzsy`（三方推送）
  - `update_self_operated_license_to_dzsy`（自营修改推送）
  - `apply_license_to_sy`（首营申请推送）
  - `dzsy_item_update_license_validity`（DZSY 回推效期）
- 自营和三方证照推送使用不同 Topic，避免混淆

**源码证据**: README MQ Topic 清单。

---

## DSC-QC-004: OCR 自动审核——批准文号比对

**状态**: `resolved`
**优先级**: P0
**影响范围**: 审核自动化

**发现**: `QC-CERT-002` 规则卡声明 OCR 识别批准文号并与商品比对，自动通过或转人工审核。入口 `ItemRegistrationUnqualifiedAuditApi` 和 `ItemThirdRegistrationUnqualifiedAuditApi` 分别处理自营和三方审核。

---

## 规则卡 9 节完整性

| 节 | 状态 | 备注 |
|---|---|---|
| 规则定义 | OK | 6 条规则均有明确定义 |
| 触发条件 | OK | 定时扫描 + 证照上传 + MQ 事件 |
| 前置校验 | OK | 注册证/追溯码/医保校验已覆盖 |
| 执行步骤 | OK | 检测→审核→通知→修复链路清晰 |
| 后置副作用 | OK | DZSY 推送 + Redis/ES 同步已覆盖 |
| 异常处理 | OK | 重试机制已覆盖 |
| 并发控制 | OK | XXL-Job 定时避免并发 |
| 幂等性 | PARTIAL | 证照推送幂等性未直接验证 |
| 数据一致性 | OK | 多仓效期存储 + 默认仓更新 |
