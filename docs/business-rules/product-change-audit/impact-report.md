# product-change-audit 影响报告

扫描日期: 2026-06-22

---

## 扫描统计

| 维度 | 数量 |
|---|---|
| 源码路径（paths） | 8 |
| 核心符号（symbols） | 10 |
| 数据库表（tables） | 3 |
| MQ Topic（topics） | 4 |
| 入口（entrypoints） | 6 |

---

## 源码路径

| 仓库 | 路径 | 行数 | 扫描范围 |
|---|---|---|---|
| jzt-item-cc | `change/service/ItemChangeAuditApiImpl.java` | 1582 | audit L693-998, isUnderReview L514-523, auditRejected L1445-1462 |
| jzt-item-cc | `change/service/ItemChangeLogApiImpl.java` | ~214 | 日志查询 |
| jzt-item-cc | `third/itemchangelog/service/ItemChangeLogToThirdApiImpl.java` | 290 | 三方日志 + ES 双写 |
| jzt-item-web | `change/controller/ItemChangeAuditController.java` | ~324 | HTTP 入口 |
| jzt-item-web | `third/change/controller/ItemThirdChangeAuditController.java` | ~82 | 三方审核入口 |
| jzt-item-web | `third/change/service/ItemThirdChangeAuditService.java` | 66 | Web 层服务 |
| jzt-item-web | `third/change/remote/ItemThirdChangeAuditDubboApiClient.java` | 170 | Dubbo 客户端 + jsonDataHandle |
| jzt-item-web | `third/store/controller/ThirdItemBatchController.java` | 1408 | 批量导入完整读取 |

---

## 核心符号

| 符号 | 类型 | 职责 |
|---|---|---|
| `ItemChangeAuditApiImpl.audit` | Method | 审核核心逻辑（L693-998，~300 行） |
| `ItemChangeAuditApiImpl.isUnderReview` | Method | 重复提交检查 |
| `ItemChangeAuditApiImpl.storeInfoChange` | Method | 基本信息变更审核通过后执行 |
| `ItemChangeAuditApiImpl.priceChange` | Method | 价格变更审核通过后执行 |
| `ItemChangeAuditApiImpl.controlSalesChange` | Method | 控销变更审核通过后执行 |
| `ItemChangeAuditApiImpl.putOnChange` | Method | 上架审核通过后执行 |
| `ItemChangeAuditApiImpl.putOnChangeRejected` | Method | 上架审核驳回恢复 WAIT_PUT_ON |
| `ItemChangeLogToThirdApiImpl` | Class | 三方变更日志查询 + ES 双写 |
| `ThirdItemBatchController` | Class | 批量导入 8 步校验链 |
| `ChangeAuditCfgEnum` | Enum | 25+ 种变更类型枚举 |

---

## 数据库表

| 表名 | 用途 | 关联规则 |
|---|---|---|
| `item_change_audit` | 变更审核记录（beforeInfo/afterInfo JSON 快照） | PCA-AUDIT-001, PCA-AUDIT-002 |
| `item_change_audit_cfg` | 审核配置（change_type + application_scope） | PCA-AUDIT-003 |
| `item_change_log` | 变更日志（变更前后快照、操作人、审核人） | PCA-AUDIT-005 |

---

## MQ Topic

| Topic/Service | 方向 | 用途 |
|---|---|---|
| `itemThirdBasicInfoSyncRocketService` | Producer | 三方基础信息同步 ES（事务后） |
| `syncRestrictToEsRocketService` | Producer | 限销同步 ES（事务后） |
| `itemBasePriceChangeRocketService` | Producer | 合营维护价变更（事务后，仅价格类型变更） |
| `itemPicSyncRocketService` | Producer | 图片同步（基本信息变更时） |

---

## 跨能力依赖

| 依赖能力 | 依赖方向 | 依赖内容 |
|---|---|---|
| shelf-status | → | 上架审核通过后调用 putOnChange，驳回后恢复 WAIT_PUT_ON |
| price | → | 价格审核通过后调用 priceChange，合营维护价变更 MQ |
| sales-restriction | → | 控销审核通过后调用 controlSalesChange，限销同步 ES |
| product-master-data | → | 基本信息变更审核后更新门店商品，品牌/图片同步标品 |
| multiple-code | → | storeInfoChange 后触发 multiPleCodeSyncApi.syncStoreInfoChange |
| supply-procurement | ← | 批量导入涉及库存/价格/效期更新 |
