> 历史扫描存档，非本轮事实。当前规则与审校报告优先。

# product-change-audit 深度扫描冲突与发现

扫描日期: 2026-06-22
扫描范围: 三方变更审核差异、批量导入校验、审核核心逻辑、变更日志双写

---

## DSC-PCA-001: 三方与通用审核共享同一 Dubbo 服务

**状态**: `resolved`
**优先级**: P1
**影响范围**: 审核流程一致性

**发现**:
- `ItemThirdChangeAuditController`（jzt-item-web）→ `ItemThirdChangeAuditService` → `ItemThirdChangeAuditDubboApiClient` → `ItemChangeAuditApi.audit()`
- `ItemChangeAuditController`（jzt-item-web）→ `ItemChangeAuditService` → `ItemChangeAuditApi.audit()`
- 两者最终调用同一个 `ItemChangeAuditApiImpl.audit()`（jzt-item-cc, L693-998）
- **唯一差异**：三方审核客户端的 `audit()` 方法在调用前执行 `jsonDataHandle()`，将 `afterInfo` JSON 中的 `custIdList` 补充为完整的客户信息（custDTOList），包含客户名称、类型、区域等
- 三方变更日志通过 ES 查询（`ItemChangeLogToThirdApiImpl`），通用变更日志通过 DB 查询（`ItemChangeLogApiImpl`）

**源码证据**:
- `jzt-item-web/.../ItemThirdChangeAuditDubboApiClient.java` L29-170
- `jzt-item-cc/.../ItemChangeAuditApiImpl.java` L693-998
- `jzt-item-cc/.../ItemChangeLogToThirdApiImpl.java` L48-290

---

## DSC-PCA-002: 批量导入校验链（ThirdItemBatchController）

**状态**: `resolved`
**优先级**: P1
**影响范围**: 三方商品批量导入

**完整校验链**:

| 步骤 | 方法 | 校验内容 | 失败处理 |
|---|---|---|---|
| 1 | Excel 表头校验 | 12 列表头匹配 | 返回"模板错误" |
| 2 | `checkExcelData` | 数据合规性（格式、必填） | 标记 status=0 |
| 3 | `checkDataExistByItemInfo` | 商品存在性（erpNo → itemStoreId） | 加入 failList |
| 4 | `checkItemPartInfo` | 大中包装数（大包装 = 中包装整数倍，起购数与包装关系） | 标记 status=0 |
| 5 | `checkItemStorageInfo` | 库存校验（同步 ERP 开关：isThirdStorePriceOpenSync） | 标记 status=0 |
| 6 | `checkItemPriceInfo` | 价格校验（"是"同步时必须开启店铺开关，"否"时直接设价） | 标记 status=0 |
| 7 | `checkRestrictInfo` | 起订数校验（`itemThirdRestrictService.checkRestrictFormSf`） | 标记 status=0 |
| 8 | 效期校验 | 近效期 ≤ 30 天拦截、远效期（已注释）、近效期 > 远效期拦截 | 标记 status=0 |

**写入逻辑**:
- 价格更新：`batchUpdThirdPriceV2`，分批 500 条（`PublicUtil.splitData`）
- 同步 ERP 价格标记：`isThirdErpPrice` = 0（不同步）/ 1（同步）
- 上限 5000 行

**源码证据**:
- `jzt-item-web/.../ThirdItemBatchController.java` L81-1408

---

## DSC-PCA-003: audit 方法审核通过后按类型分发

**状态**: `open`
**优先级**: P2
**影响范围**: 审核后置操作完整性

**已核验的分发路径**（`ItemChangeAuditApiImpl.audit()` L693-998）:

| 变更类型 | typeId | 通过操作 | 驳回操作 |
|---|---|---|---|
| 基本信息变更 | 1/20/21/22 | `storeInfoChange()` 更新门店商品 + 品牌同步 + 图片同步 + MQ | 仅更新审核状态 |
| 价格变更 | 2 | `priceChange()` + 合营维护价变更记录 | 仅更新审核状态 |
| 控销变更 | 3 | `controlSalesChange()` + 变更日志详细记录 | 仅更新审核状态 |
| 新品上架 | 4 | `putOnChange()` 调用上架 | `putOnChangeRejected()` 恢复 WAIT_PUT_ON |
| 非新品上架 | 5 | `putOnChange()` 调用上架 | `putOnChangeRejected()` 恢复 WAIT_PUT_ON |

**事务后 MQ（afterCommit）**:
- `itemThirdBasicInfoSyncRocketService` — 三方基础信息同步 ES
- `syncRestrictToEsRocketService` — 限销同步 ES
- `itemBasePriceChangeRocketService` — 合营维护价变更（仅价格类型变更时）

**待核验**: `priceChange()` 和 `controlSalesChange()` 的完整实现细节

**源码证据**:
- `jzt-item-cc/.../ItemChangeAuditApiImpl.java` L693-998, L1414-1436

---

## DSC-PCA-004: 变更日志 DB + ES 双写模式

**状态**: `open`
**优先级**: P2
**影响范围**: 变更日志一致性

**发现**:
- DB 写入：`changeLogMapper.batchReplaceItemChangeLog(batch)` — 分批 500 条
- ES 写入：`itemChangeLogApi.putChangeLogToES(syncEsLogs, typeId)` — 通过 Kafka 同步
- 三方日志查询从 ES 读取（`pageItemChangeLogByTypeThird`），通用日志也从 ES 读取（`pageItemChangeLogByType`）
- 三方日志合并逻辑：连续相同类型的库存同步记录只保留最新一条（`lastAfterKey` 去重）

**源码证据**:
- `jzt-item-cc/.../ItemChangeLogToThirdApiImpl.java` L234-276

---

## DSC-PCA-005: 审核驳回使用乐观锁

**状态**: `resolved`
**优先级**: P2
**影响范围**: 审核并发安全

**发现**:
- `auditRejected()` 方法（L1445-1462）使用 `version` 字段实现乐观锁
- `UpdateWrapper` 包含 `.eq("version", changeAudit.getVersion())`
- 同时更新 `process_status` 为 `PROCESSED`

**源码证据**:
- `jzt-item-cc/.../ItemChangeAuditApiImpl.java` L1445-1462

---

## 规则卡 9 节完整性

| 节 | 状态 | 备注 |
|---|---|---|
| 规则定义 | OK | 5 条规则均有明确定义 |
| 触发条件 | OK | 审核提交/通过/驳回条件清晰 |
| 前置校验 | OK | isUnderReview 重复提交检查 |
| 执行步骤 | OK | 按变更类型分发逻辑清晰 |
| 后置副作用 | PARTIAL | priceChange/controlSalesChange 内部细节未完全验证 |
| 异常处理 | OK | 驳回时恢复 shelfStatus |
| 并发控制 | OK | 乐观锁（version）保护审核操作 |
| 幂等性 | PARTIAL | isUnderReview 防重复提交，但审核操作本身幂等性未验证 |
| 数据一致性 | OK | DB + ES 双写 + 事务后 MQ 同步 |
