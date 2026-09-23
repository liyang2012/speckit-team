# qualification-compliance 影响报告

扫描日期: 2026-06-22

---

## 扫描统计

| 维度 | 数量 |
|---|---|
| 源码路径（paths） | 5 |
| 核心符号（symbols） | 10 |
| 数据库表（tables） | 13 |
| MQ Topic（topics） | 12 |
| 入口（entrypoints） | 17 |

---

## 核心符号

| 符号 | 类型 | 职责 |
|---|---|---|
| `RegistrationCheckApiImpl` | Class | 注册证检测消费侧 API |
| `XxlJobHandler.autoItemRegCheckJobHandler` | Method | 定时注册证检测 |
| `ItemRegistrationUnqualifiedAuditApi` | Interface | 资质审核 API |
| `ItemThirdRegistrationLicenseApi` | Interface | 三方注册证 API |
| `ItemMedicalInsuranceSettingApi` | Interface | 医保配置 API |
| `ItemStoreInfoTrackingApi` | Interface | 追溯码标识 API |
| `ItemInspectReportApi` | Interface | 检验报告 API |
| `ItemValidityApi` | Interface | 效期 API |
| `ApplyToSYWebApi` | Interface | DZSY 外部 API |
| `StoreLicenseExpireItemStoreListener` | Class | 门店证照到期下架 |

---

## 跨能力依赖

| 依赖能力 | 依赖方向 | 依赖内容 |
|---|---|---|
| shelf-status | → | 资质触发下架通过上下架能力执行 |
| product-admission | ↔ | 商品准入与申码流程 |
| integration-consistency | → | DZSY 集成基础设施 |
| product-master-data | ← | 门店商品基础信息 |
