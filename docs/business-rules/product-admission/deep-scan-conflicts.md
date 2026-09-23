# product-admission 深度扫描冲突与发现

扫描日期: 2026-06-22
扫描范围: TODO 待办清理、COV-017 工艺标签弱匹配、batchSaveSaleApplySfByMq 事务边界

---

## DSC-PA-001: batchSaveSaleApplySfByMq 单条异常只回滚不落失败记录

**状态**: `confirmed-risk`
**优先级**: P1
**影响范围**: 三方 MQ 批量创建可靠性

**发现**:
- `ItemSalesApplyToSfApiImpl#batchSaveSaleApplySfByMq`（jzt-item-cc, L541-798）
- 当 applyWayType=BATCH_JK 时，批量创建中某条商品写库或补充信息时抛异常
- 当前行为：异常条目事务回滚 + 仅记录日志，不额外落失败申码记录
- 后续条目继续处理（非全量回滚）
- 已有验证案例 PA-V-024 记录此行为

**风险**: 批量创建中失败的商品无法通过申码表追踪，需依赖日志人工排查。
**建议**: 增加失败记录补偿机制，异常时仍写入 `item_sales_apply` 失败记录。

**源码证据**:
- `jzt-item-cc/.../ItemSalesApplyToSfApiImpl.java` L541-798

---

## DSC-PA-002: 三方行业库工艺标签弱匹配

**状态**: `open`（需业务确认）
**优先级**: P1
**影响范围**: 三方申码行业库匹配准确性

**发现**:
- 工艺标签匹配（糖度/浓缩/人工或天然）存在代码级弱匹配风险：
  1. **糖度**：允许源商品未标注时匹配目标"有糖"，写入 `sugarTag=2`
  2. **浓缩**：仅区分"非浓缩"/"浓缩"/双方未标注三种状态
  3. **人工/天然**：分支存在复用糖度未标注变量的实现
- 已有验证案例 PA-V-023 记录此风险
- 已有规则 PA-APPLY-005 记录此弱匹配行为

**下一步**: 业务确认是否接受该弱匹配口径

**源码证据**:
- `jzt-item-cc/.../rules/PA-APPLY-005.md` 弱匹配风险描述

---

## DSC-PA-003: 自营商品创建边界已排除

**状态**: `dismissed`
**优先级**: P2
**影响范围**: 能力边界清晰度

**发现**:
- `businessModel=1` 的普通商品维护或一品多码活动品创建不进入 `item_sales_apply` 申码状态机
- 属于 multiple-code 能力范围，不归入 product-admission

---

## 规则卡 9 节完整性

| 节 | 状态 | 备注 |
|---|---|---|
| 规则定义 | OK | 10 条规则均有明确定义 |
| 触发条件 | OK | 合营/三方/跨店申码触发条件清晰 |
| 前置校验 | OK | 经营范围/供应商资质/合同有效期/DZSY Token |
| 执行步骤 | OK | applyType 分流和行业库匹配状态机完整 |
| 后置副作用 | OK | MQ 分流、证照写入、跨店标签更新 |
| 异常处理 | PARTIAL | batchSaveSaleApplySfByMq 单条异常不落失败记录（confirmed-risk） |
| 并发控制 | OK | erpNo 双重去重防止重复 |
| 幂等性 | OK | retrySalesApplyFail 含 erpNo 去重 + 经营范围校验 |
| 数据一致性 | OK | 行业库匹配状态机 + 定时器重检降级 |
