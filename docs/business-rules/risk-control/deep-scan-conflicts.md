# risk-control 深度扫描冲突与发现

扫描日期: 2026-06-22
扫描范围: 风险策略 7 阶段完整性、特管药品三源匹配、不可售管理

---

## DSC-RC-001: ItemRiskStrategyApiImpl 双仓库实现

**状态**: `resolved`
**优先级**: P0
**影响范围**: 风险品策略完整性

**发现**:
- `ItemRiskStrategyApiImpl` 在 jzt-item-cc（L56）和 jzt-item-consumer（L57）均有实现
- CC 侧为 API 定义和写入，Consumer 侧为消费处理
- `SpecialControlledDrugStrategyApiImpl` 同样在 jzt-item-cc（L64）和 jzt-item-consumer（L47）双仓库存在

**源码证据**:
- `jzt-item-cc/.../ItemRiskStrategyApiImpl.java` L56
- `jzt-item-consumer/.../ItemRiskStrategyApiImpl.java` L57

---

## DSC-RC-002: 特管药品三源匹配入口确认

**状态**: `resolved`
**优先级**: P0
**影响范围**: 特管药品识别

**发现**:
- `SpecialControlledDrugStrategyApiImpl`（jzt-item-cc L64）提供特管药品策略管理
- Topic `<CORE_PREFIX>_special-control-process` 用于三源匹配处理（ERP/平台/质管）
- `SpecialControlProcessListener`（jzt-item-consumer）消费处理
- 两种控制模式：不可见不可买 / 可见不可买

---

## DSC-RC-003: 风控与前台集成——initSpecialControlDrug

**状态**: `resolved`
**优先级**: P0
**影响范围**: 前台特控品展示

**发现**:
- `ItemStoreInfoServiceImpl.initSpecialControlDrug()`（item-front-server）初始化特控品标记
- 与 `RC-INTEG-001` 规则卡对应：风控与前台 ES/上架/限销的集成

---

## 规则卡 9 节完整性

| 节 | 状态 | 备注 |
|---|---|---|
| 规则定义 | OK | 6 条规则均有明确定义 |
| 触发条件 | OK | 风险品策略/特管药品/不可售触发条件完整 |
| 前置校验 | OK | 三源匹配/黑名单/出库限制已覆盖 |
| 执行步骤 | OK | 7 阶段生命周期清晰 |
| 后置副作用 | OK | MQ 通知/下架/ES 同步已覆盖 |
| 异常处理 | PARTIAL | listener 重试策略未逐一验证 |
| 并发控制 | OK | 策略创建有唯一性约束 |
| 幂等性 | PARTIAL | 风险品处理幂等性未直接验证 |
| 数据一致性 | OK | 双仓库（CC+Consumer）协同保证 |
