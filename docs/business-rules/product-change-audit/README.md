# 商品变更与审核业务规则

本目录是商品变更与审核的业务事实入口，记录下列已登记规则、生命周期与待验证边界；其他导航入口不代表已完整审校。

## 能力边界

**包含**

- 门店商品资料修改（品牌、图片、基础信息变更）的审核流程
- 变更审核提交、审批和驳回
- 审核配置管理（按变更类型和经营模式配置是否需审核）
- 变更日志记录和查询（DB + ES 双写）
- 批量导入修改（Excel 导入三方商品库存/价格/有效期等）
- 图片上传自动审核（敏感词检测）

**不包含**

- 标品编辑保存（属于标品与商品主数据，事实入口：`product-master-data`）
- 申码流程（属于商品准入与申码，事实入口：`product-admission`）
- 上下架状态管理本身（属于上下架与可售状态，但上下架审核归入本能力，事实入口：`shelf-status`）
- 价格和加购限购的具体规则（属于价格和限购能力，本能力记录其审核委托）

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现敏感词漏审、状态锁定失效、变更日志丢失或自动审核失控时，升级至商品中心技术负责人与风控组`


责任核验（2026-09-19）：原登记团队未找到可核实的指派记录，保留在全库治理原始基线与责任核验清单；不将代理源码审校等同于团队责任确认。实际审校者见 review.json。
## 证据规则

证据优先级：

1. 当前代码行为
2. 已确认的业务人员口径
3. 需求或设计文档

来源冲突时，保留冲突和影响范围，不自行融合。

## 术语与对象

| 术语或对象 | 当前含义 | 适用范围 |
|---|---|---|
| 变更审核（ItemChangeAudit） | 门店商品资料变更的审批记录 | 全经营模式 |
| 审核配置（ItemChangeAuditCfg） | 按变更类型和经营模式配置是否需要审核 | 全范围 |
| 变更类型（ChangeAuditCfgEnum） | 25+ 种变更类型枚举，涵盖基础信息、价格、限销、上下架等 | 全范围 |
| 审核状态（ChangeApproveStatus） | 1=待审核、2=已驳回、3=已通过、4=系统自动审核 | 变更审核 |
| 变更日志（ItemChangeLog） | 变更前后快照和操作记录 | 全范围 |

## 生命周期地图

- [变更审核、配置和日志查询边界](lifecycle/change-audit-flow.md)：提交端读取待审状态后决定拦截；audit先尝试更新审核字段再执行类型委托；日志与通知按分支处理。配置管理、日志读取是独立入口，不是每次审核的强制步骤。
- [批量图片人工与自动审核分流](lifecycle/image-auto-audit.md)：需审配置命中→PENDING；否则逐图下载/OCR/敏感词→拒绝或SYSTEM→先批量写审核记录→再更新允许通过的图片。

## 系统入口与职责

| 入口类型 | 仓库或系统 | 入口 | 当前职责 |
|---|---|---|---|
| HTTP | jzt-item-web | `POST /item/changeAudit/audit` | 审核操作（通过/驳回） |
| HTTP | jzt-item-web | `POST /item/changeAudit/auditBase` | 批量审核 |
| HTTP | jzt-item-web | `POST /item/changeAuditCfg/add` | 新增审核配置 |
| HTTP | jzt-item-web | `POST /item/changeAuditCfg/modify` | 修改审核配置 |
| Dubbo | jzt-item-cc | `ItemChangeAuditApi#audit` | 审核核心逻辑 |
| Dubbo | jzt-item-cc | `ItemChangeAuditApi#isUnderReview` | 检查是否已有待审核记录 |
| Dubbo | jzt-item-cc | `ItemChangeAuditCfgApi#selectAuditListByChangeType` | 查询需审核的类型和范围 |
| Dubbo | jzt-item-cc | `ItemChangeLogApi#addItemChangeLog` | 变更日志写入和 ES 同步 |

## 生命周期文档

- [变更审核流程](lifecycle/change-audit-flow.md)
- [图片上传自动审核](lifecycle/image-auto-audit.md)

## 规则索引

| 规则 | 含义 | 状态 |
|---|---|---|
| [PCA-AUDIT-001](rules/PCA-AUDIT-001.md) | 同类型同商品待审查询与提交入口门禁 | 有效 |
| [PCA-AUDIT-002](rules/PCA-AUDIT-002.md) | 变更审核按类型调用后置操作及失败边界 | 有效 |
| [PCA-AUDIT-003](rules/PCA-AUDIT-003.md) | 审核配置新增SQL查重与修改范围交集校验 | 有效 |
| [PCA-AUDIT-004](rules/PCA-AUDIT-004.md) | 批量图片按人工审核配置或OCR结果分流 | 有效 |
| [PCA-AUDIT-005](rules/PCA-AUDIT-005.md) | 商品变更日志按经营模式和渠道过滤ES结果 | 有效 |

## 完成条件

按具体规则分别核对本地写入、委托返回和外部投影；本轮完成的是规则、事务、顺序、异常四项源码审校。数据库物理约束、外部服务与实际交付均未在本轮验证，不能据静态代码直接判定运行成功。

## 查询建议

- 业务关键词：`变更审核、审核配置、变更日志、审核通过、审核驳回`
- 核心符号：`ItemChangeAuditApiImpl、ItemChangeAuditCfgApiImpl、ItemChangeLogApiImpl`
- 精确数据：`item_change_audit、item_change_audit_cfg、item_change_log、ChangeAuditCfgEnum`

## 当前证据边界

Wiki 版本和仓库 commit 基线见 [.wiki-state.json](.wiki-state.json)。

核验日期：2026-06-16。已覆盖审核流程、审核配置、变更日志、图片自动审核。未覆盖：三方变更审核的完整差异细节、批量导入修改的完整校验逻辑。

## 历史处置记录（本轮不续签）

| ID | 原 TODO | 状态 | 优先级 | 处置证据 |
|---|---|---|---|---|
| PCA-TODO-001 | 三方变更审核与通用审核差异 | `resolved` | P1 | `ItemThirdChangeAuditController` 和 `ItemChangeAuditController` 均调用同一个 `ItemChangeAuditApi.audit()` Dubbo 服务，唯一差异是 `ItemThirdChangeAuditDubboApiClient.jsonDataHandle()` 在审核前将 afterInfo JSON 中的客户 ID 补充为客户详细信息。三方变更日志查询从 ES 读取（`ItemChangeLogToThirdApiImpl`），通用审核日志从 DB 读取。三方日志支持额外类型：手动修改库存/系统库存同步/效期同步/生产日期同步/价格同步/价格推荐 |
| PCA-TODO-002 | 批量导入修改完整校验逻辑 | `resolved` | P1 | `ThirdItemBatchController`（1408 行）完整核验。校验链：1) Excel 表头校验 2) 数据合规性 `checkExcelData` 3) 商品存在性 `checkDataExistByItemInfo` 4) 大中包装数 `checkItemPartInfo`（大包装必须是中包装整数倍）5) 库存校验 `checkItemStorageInfo`（同步 ERP 开关校验）6) 价格校验 `checkItemPriceInfo`（同步 ERP 价格开关）7) 起订数校验 `checkRestrictInfo` 8) 效期校验（近效期 ≤ 30 天拦截、远效期已注释、近效期 > 远效期拦截）。上限 5000 行，分批 500 条调用 `batchUpdThirdPriceV2` |

## 持续补充待办

- [x] **PCA-TODO-003** `resolved` P2 — 已读取 priceChange/controlSalesChange，分别委托价格审核与加购限购；参数来源和失败边界见 PCA-AUDIT-002。仅关闭源码阅读待办，不代表底层全部业务已验证。
- [x] **PCA-TODO-004** `resolved` P2 — 已读取 Web、CC 和 Mapper，新增 SQL 查重与修改 Java 比较并存；直调及并发边界见 PCA-AUDIT-003。

## 本轮源码复核（2026-09-19）

本轮逐条审校本目录规则卡。最新事实以规则卡与结构化报告为准；以上历史处置只保留原记录，不代表本轮重新验证其全部入口。原“待办”中已被本轮卡片覆盖的项目以当前卡片为准，其他入口仍需单独验证。
