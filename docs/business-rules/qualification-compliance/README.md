# 资质证照与合规（qualification-compliance）

## 能力边界

本能力覆盖商品域中与资质证照、合规审核、医保配置、追溯码管理、检验/质检报告和效期管理相关的已登记规则与导航入口。包括：

- **注册证合规检测**：定时扫描上架商品，识别缺少注册证的商品并记录不合规记录
- **OCR 自动审核**：上传注册证后通过 OCR 识别批准文号并与商品比对，自动通过或转人工审核
- **电子首营（DZSY）集成**：证照推送、盖章、交换、效期同步
- **营业执照到期下架**：门店营业执照注销或到期时自动下架全店商品
- **医保配置管理**：国家/平台/门店三级医保价格与分类维护
- **追溯码管理**：三方中西成药商品必须有追溯码标识，无码自动下架
- **检验报告与质检报告**：报告上传、盖章、批次管理
- **效期同步**：从 ERP 获取商品效期并同步至 ES

### 排除边界

- 商品准入与申码流程属于 `product-admission` 能力
- 上下架状态管理属于 `shelf-status` 能力（本能力只涉及资质触发的下架原因）
- 库存同步属于 `inventory` 能力（效期数据仅作为库存展示的补充维度）
- 限销规则属于 `sales-restriction` 能力

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现过期证照准入、特管药品漏审、首营合规处罚风险时，升级至商品中心技术负责人与法务合规组`


责任核验（2026-09-19）：原登记团队未找到可核实的指派记录，保留在全库治理原始基线与责任核验清单；不将代理源码审校等同于团队责任确认。实际审校者见 review.json。
2026-09-19 审校范围：六张规则卡的当前实现；门店证照注销/到期、检验报告等导航入口未因本轮规则审校获得完整语义或运行验收。

## 生命周期总图

```
                    ┌─────────────────────────────────────────────┐
                    │            资质合规生命周期                    │
                    └─────────────────────────────────────────────┘

 [1.注册证检测]               [2.证照上传与审核]             [3.合规恢复]
  XXL-Job 定时扫描  ──→  记录不合规  ──→  提交证照  ──→  OCR自动审核  ──→  通过：删除不合规记录
  检查上架商品注册证         30天内未补全        支持批量上传      失败：转人工审核       清除禁售标记
  食品/医疗器械分类         自动禁售下架                           通过MQ通知DZSY        同步Redis/ES

 [4.效期管理]                [5.医保配置]                   [6.追溯码管理]
  ERP效期查询  ──→  多仓效期存储  ──→  三级医保类型  ──→  Redis缓存  ──→  三方中西成药无码  ──→  自动下架
  重试机制                   默认仓更新ext        区域交叉去重       ES同步            自定义标识优先
  统计跟踪                   批量导入/覆盖        删除失效缓存                       活动品同步
```

## 系统入口

| 类型 | 入口 | 位置 |
|---|---|---|
| Dubbo API | `ItemRegistrationUnqualifiedAuditApi` | jzt-item-cc server |
| Dubbo API | `ItemThirdRegistrationLicenseApi` | jzt-item-cc server |
| Dubbo API | `RegistrationCheckApi` | jzt-item-cc server |
| Dubbo API | `RegistrationUnqualifiedRecordApi` | jzt-item-cc server |
| Dubbo API | `ItemMedicalInsuranceSettingApi` | jzt-item-cc server |
| Dubbo API | `ItemStoreInfoTrackingApi` | jzt-item-cc server |
| Dubbo API | `ItemInspectReportApi` | jzt-item-cc server |
| Dubbo API | `ItemValidityApi` | jzt-item-cc server |
| Dubbo API | `ApplyToSYWebApi`（外部DZSY） | jzt-item-cc server |
| HTTP Controller | `ItemRegistrationUnqualifiedAuditController` | jzt-item-web |
| HTTP Controller | `ItemThirdRegistrationUnqualifiedAuditController` | jzt-item-web |
| HTTP Controller | `RegistrationCheckController` | jzt-item-web |
| HTTP Controller | `ItemMedicalInsuranceSettingController` | jzt-item-web |
| HTTP Controller | `ItemStoreInfoTrackingController` | jzt-item-web |
| HTTP Controller | `ItemInspectReportController` | jzt-item-web |
| MQ Consumer | `RegistrationCheckApiImpl.registrationConsume()` | jzt-item-consumer |
| MQ Consumer | `ItemLicenseToSYListener` | jzt-item-consumer |
| MQ Consumer | `UpdateLicenseToDzsyListener` | jzt-item-consumer |
| MQ Consumer | `StoreLicenseExpireItemStoreListener` | jzt-item-consumer |
| MQ Consumer | `StoreLicenseCanalListener` | jzt-item-consumer |
| XXL-Job | `autoItemRegCheckJobHandler` | jzt-item-cc consumer |
| XXL-Job | `autoRemoveItemRegCheckJobHandler` | jzt-item-cc consumer |
| XXL-Job | `autoSyncItemLicenseLvalidityJobHandler` | jzt-item-cc consumer |
| XXL-Job | `syncSelfStoreItemLicenseLvalidityJobHandler` | jzt-item-cc consumer |

## 核心数据表

| 表名 | 用途 |
|---|---|
| `item_registration_unqualified_record` | 注册证不合规检测记录 |
| `item_registration_unqualified_audit` | 资质审核记录 |
| `item_registration_license` | 注册证证照文件 |
| `item_supply_certificate` | 合营供应链资质证照 |
| `item_medical_insurance_setting` | 医保价格与分类配置 |
| `item_medical_store_black_setting` | 医保门店黑名单 |
| `item_store_info_tracking` | 追溯码标识 |
| `item_inspect_report` | 检验报告 |
| `item_inspect_report_batch` | 检验报告批次 |
| `item_quality_report` | 质检报告 |
| `item_store_info_ext` | 门店商品扩展信息（效期、证照到期标记） |
| `item_warehouse_storage` | 仓库维度效期存储 |
| `item_license_ref_config` | 证照类型映射配置 |

## 生命周期索引

| 生命周期 | 文件 |
|---|---|
| 注册证合规检测与审核 | [lifecycle/registration-cert-compliance.md](lifecycle/registration-cert-compliance.md) |
| 电子首营证照同步 | [lifecycle/dzsy-license-sync.md](lifecycle/dzsy-license-sync.md) |
| 医保与追溯码管理 | [lifecycle/medical-insurance-tracking.md](lifecycle/medical-insurance-tracking.md) |

## 规则索引

| 规则编号 | 标题 | 文件 |
|---|---|---|
| QC-CERT-001 | 注册证不合规检测与30天自动禁售 | [rules/QC-CERT-001.md](rules/QC-CERT-001.md) |
| QC-CERT-002 | OCR 自动审核：批准文号比对与自动通过 | [rules/QC-CERT-002.md](rules/QC-CERT-002.md) |
| QC-CERT-003 | 电子首营证照推送四步流程 | [rules/QC-CERT-003.md](rules/QC-CERT-003.md) |
| QC-MED-001 | 医保三级类型与区域交叉去重 | [rules/QC-MED-001.md](rules/QC-MED-001.md) |
| QC-TRACK-001 | 三方中西成药追溯码强制要求与无码自动下架 | [rules/QC-TRACK-001.md](rules/QC-TRACK-001.md) |
| QC-VALID-001 | 效期ERP同步与多仓管理 | [rules/QC-VALID-001.md](rules/QC-VALID-001.md) |

## MQ Topic 清单

| Topic | 方向 | 用途 |
|---|---|---|
| `item-cc_registration_check` | CC -> Consumer | 注册证检测结果通知 |
| `item-cc_item_license_to_sy` | CC -> Consumer | 自营证照推送至DZSY |
| `item-cc_update_license_to_dzsy` | CC -> Consumer | 三方证照更新推送DZSY |
| `item-cc_update_self_operated_license_to_dzsy` | CC -> Consumer | 自营证照修改推送DZSY |
| `item-cc_apply_license_to_sy` | CC -> Consumer | 首营证照申请推送 |
| `jzt-dzsy-pf_dzsy_item_update_license_validity` | DZSY -> Consumer | DZSY推送证照到期更新 |
| `item-cc_put_down_by_store_license_expire` | CC -> Consumer | 门店证照到期下架 |
| `core_jzt-sale-web_store_license_canal_topic` | sale-web -> Consumer | 营业执照注销全店下架 |
| `item-cc_medical_area_to_es` | CC -> Consumer | 医保区域同步至ES |
| `item-cc_medical_info_to_redis_and_es` | CC -> Consumer | 医保信息同步Redis和ES |
| `item-cc_sync_cust_license_type_redis` | CC -> Consumer | 客户证照类型Redis同步 |
| `KafkaTopic.JZZC_ITEM_EXT` | CC -> Kafka | 追溯码等扩展信息ES同步 |
