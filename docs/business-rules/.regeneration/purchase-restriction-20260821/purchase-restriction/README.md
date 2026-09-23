# 限购业务规则

本目录是商品域限购业务的事实入口。限购以门店商品为主体，限制客户的购买数量、购买次数或有效购买步长。

限购不包含营销活动限销、专销、禁销、`LIMIT_SALE`、`limitSaleSign` 或 `item_active_limit`。

## 强制规则

证据优先级：

1. 当前代码行为。
2. 业务人员口径。
3. 需求文档。

修改限购相关行为时必须：

1. 识别受影响的 `PR-*` 规则编号。
2. 重新核验 `jzt-item-web`、`jzt-item-cc`、`item-front-server`、`item-front-web` 和 `jzt-item-consumer` 中的当前行为。
3. 同步更新规则卡、[限购生命周期](lifecycle/purchase-restriction.md)、[限购审核流程](lifecycle/purchase-restriction-audit.md)和[验证矩阵](verification/lifecycle-cases.md)。
4. 按场景核验旧/新 MySQL、客户关系、变更记录、订单 Redis、ES、`hasRestricted`、前台 runtime、MQ 和活动品投影。

## 术语和数据

| 术语 | 当前含义 |
|---|---|
| 额度限购 | 日、周、月累计最大数量或次数，以及单笔订单最大数量 |
| 适用范围 | 区域、客户类型、指定客户和客户标签共同决定的限购客户范围 |
| 起订数量 | `startNum`，一次购买的有效起始数量 |
| 最小可售单位 | `minUnit`，可拆零商品的购买和增减数量单位 |
| 购买步长 | 大小包装、拆零、小数属性、`startNum` 和 `minUnit` 共同计算出的加购、减购和最小可售数量 |
| 有限购标记 | `hasRestricted`，当前只反映数量和次数类额度是否存在 |
| 必要投影 | 某场景完成时必须一致的 DB、Redis、ES、MQ 或活动品结果 |

核心数据：

- `item_restrict`：额度、适用范围、起订量、最小可售单位和 `has_restricted`。
- `item_restrict_record`：新限购规则明细；同一商品可有多条作用域规则，查询时按维度取最小额度。
- `item_restrict_cust`：限购规则与指定客户关系。
- `item_restrict_cust_change_record`：指定客户增删变更记录。

## 业务入口

| 仓库 | 入口 | 主要职责 |
|---|---|---|
| `jzt-item-web` | `/item/restrictRecord` | 自营、合营限购新明细新增、查询和删除（直接写入，不经过审核） |
| `jzt-item-web` | `/item/restrict` | 自营、合营限购查询、维护、导入和删除；`/add` 仅保留三方场景 |
| `jzt-item-web` | `/item/third/restrict` | 三方限购维护、导入、查询和删除 |
| `jzt-item-web` | `ItemRestrictRecordService#dataXBatchAddRestrict` | ERP DataX 同步入口（LS001/LS003，LSR001 客户单位 / LSR002 区域+类型 / LSR003 类型） |
| `jzt-item-cc` | `ItemRestrictApiImpl` | 主表、客户关系、审核、日志、导单系数（updateItemRatio）和下游同步 |
| `jzt-item-cc` | `ItemRestrictRecordApiImpl` / `ItemRestrictV2ApiService` | 新明细维护、聚合查询和 runtime 增量刷新消息 |
| `item-front-server` | `ItemRestrictServiceImpl` | 客户适用范围、购买步长和库存不足判定 |
| `item-front-server` | `ItemRestrictServiceV2Impl` / `ItemRestrictRecordRuntimeQueryServiceImpl` | 新明细 bitmap 查询与 DB 回退 |
| `item-front-web` | `BullProurementServiceImpl#getCustCartNum` | 批量采购场景按开关消费日、月限购数量 |
| `jzt-item-consumer` | 限购 MQ Listener | ES、`hasRestricted`、批量客户关系和活动品投影 |
| `jzt-item-consumer` | `HasRestrictedListener` | 新明细聚合回写主表，统一同步订单 Redis、`hasRestricted` ES 和商品 ES |
| `jzt-item-consumer` | `ItemRatioSyncErpRestrictRecordListener` | 导单系数变化时重算 ERP 来源限购明细 |
| `jzt-item-consumer` | `itemRestrictRecordRuntimeRefreshJobHandler` / `itemRestrictRecordRuntimeIncrementRefreshByItemStoreIdsJobHandler` | 新明细 runtime 全量广播和按商品增量补偿 |
| `jzt-item-web` / `jzt-item-cc` / `jzt-item-consumer` | 限购修复入口 | 按商品重发 ES、全量重发 ES、初始化 `hasRestricted`、新明细初始化与物理清理 |

## 生命周期地图

```text
页面维护 / Excel 导入 / 批量维护
  -> ItemRestrictController（/add 仅三方）/ ItemThirdRestrictController
  -> 审核配置判断 (PR-AUDIT-001)
  -> 待审核记录 或 ItemRestrictApiImpl
  -> item_restrict
  -> item_restrict_cust (PR-CUST-001)
  -> item_restrict_cust_change_record
  -> afterCommit: 商品 ES / active / HasRestrictedSyncEvent
  -> HasRestrictedListener 统一同步订单 Redis / hasRestricted DB+ES / 商品 ES
  -> 活动品投影

新明细维护（自营/合营）
  -> /item/restrictRecord -> ItemRestrictRecordService -> batchAddRestrictRecord
  -> 不经过审核，直接写入 item_restrict_record
  -> 合营/三方先删历史客户标签/客户单位明细
  -> 事务提交后发送 runtime 增量刷新、咆哮位图、ES 和 active 同步

ERP 同步与导单系数联动 (PR-THIRD-001)
  -> DataX ERP 同步 -> dataXBatchAddRestrict -> erpBatchAddRestrictRecord
  -> orderCount = ERP 数量 ÷ 导单系数（FLOOR）
  -> updateItemRatio 修改导单系数 -> ITEM_RATIO_SYNC_ERP_RESTRICT_RECORD
  -> ItemRatioSyncErpRestrictRecordListener 按 ×旧 ÷新（FLOOR）重算 source=1 明细

前台查询或加购
  -> ItemRestrictDubboImpl
  -> ItemRestrictServiceImpl
  -> 按独立 Nacos 开关选择 item_restrict 或 item_restrict_record/runtime
  -> 适用客户匹配；新明细多规则按额度维度取最小值
  -> 额度字段
  -> 起订量和最小可售单位（仍来自旧 item_restrict）
  -> 包装步长和库存不足判定

购物中心查询 / 批量采购
  -> 购物中心旧接口自 2026-07-06 已废弃且 cc 直接返回 null
  -> 批量采购按采购规则开关执行自己的额度比较
  -> 不得默认与标准前台查询完全一致

三方限购 (PR-THIRD-001)
  -> ItemThirdRestrictController（独立入口）
  -> type + count 模型（非分列额度）
  -> 客户大分类映射
  -> 导单系数联动

消息失败或投影不一致
  -> RocketMQ 重试 / 按商品重发 / 全量重发 / 标记初始化
  -> 新明细 runtime 核心 MQ 全量广播 / 按商品增量补偿
  -> initItemRestrictRecordJobHandler / delItemRestrictRecordJobHandler 初始化与物理清理
  -> 回查全部必要投影
```

## 规则索引

| 规则 | 含义 |
|---|---|
| [PR-QUOTA-001](rules/PR-QUOTA-001.md) | 购买额度与适用客户范围 |
| [PR-STEP-001](rules/PR-STEP-001.md) | 起订量、最小可售单位与包装步长 |
| [PR-CHANNEL-001](rules/PR-CHANNEL-001.md) | 不同查询和采购渠道的限购消费边界 |
| [PR-SYNC-001](rules/PR-SYNC-001.md) | 限购投影、重试和修复完成条件 |
| [PR-AUDIT-001](rules/PR-AUDIT-001.md) | 限购变更审核配置与前置锁定 |
| [PR-CUST-001](rules/PR-CUST-001.md) | 限购客户关系管理与变更追踪 |
| [PR-THIRD-001](rules/PR-THIRD-001.md) | 三方限购经营模式差异 |

一品多码只负责限购规则向活动品的复制和投影，见 [MC-RESTRICT-001](../multiple-code/rules/MC-RESTRICT-001.md)。

## 完成条件

限购维护完成不能只依据接口返回、数据库主表写入或消息发送成功。必须按具体场景确认：

- `item_restrict` 当前值正确。
- 新明细路径启用时，`item_restrict_record`、各实例 runtime 与当前有效规则一致。
- 指定客户关系和客户变更记录正确。
- 额度和客户范围在审核通过后生效；三方包装和步长字段需额外检查审核前副作用。
- 订单 Redis 中的日、周、月限制正确。
- 商品 ES 中的额度、适用范围和购买步长正确。
- `hasRestricted` 的 DB 和 ES 投影正确。
- 关联活动品需要投影时，其 DB、Redis 和 ES 与原品规则一致。
- 实际消费渠道已按其当前实现核验；购物中心旧接口当前不可用，不能以标准前台结果替代或沿用旧 SQL 语义。
- 使用修复入口后必须回查目标数据；接口返回或异步任务启动不代表修复完成。

## 查询建议

- 业务关键词：`限购`、`购物中心限购`、`批量采购限购`、`起订量`、`最小可售单位`
- 核心符号：`ItemRestrictApiImpl`、`ItemRestrictRecordApiImpl`、`ItemRestrictRecordService`、`ItemRestrictServiceImpl`、`BullProurementServiceImpl#getCustCartNum`、`HasRestrictedListener`、`ItemRatioSyncErpRestrictRecordListener`、`itemRestrictRecordRuntimeRefreshJobHandler`、`itemRestrictRecordRuntimeIncrementRefreshByItemStoreIdsJobHandler`
- 精确数据与消息：`item_restrict`、`item_restrict_record`、`item_restrict_cust`、`SAVE_ITEM_RESTRICT_CUST_RELATION`、`HAS_RESTRICTED_SEND`、`JZZC_ITEM_RESTRICT`、`ITEM_RATIO_SYNC_ERP_RESTRICT_RECORD`、`ITEM_RESTRICT_RECORD_RUNTIME_INCREMENT_REFRESH`
- 修复入口：`/schedule/initRestrictIdToEsByItemStoreId`、`SyncTaskApiImpl#syncRestrictToEs`、`initHasRestrictedHandler`、`repairItemHasRestrictedJobHandler`、`syncEsItemHasRestrictedJobHandler`、`initItemRestrictRecordJobHandler`、`delItemRestrictRecordJobHandler`、`itemRestrictRecordRuntimeRefreshJobHandler`、`itemRestrictRecordRuntimeIncrementRefreshByItemStoreIdsJobHandler`

## 当前证据边界

Wiki 版本和仓库 commit 基线见 [.wiki-state.json](.wiki-state.json)。

目录于 2026-08-21 按五个 Java 仓库当前代码全量复核。业务人员已明确限购与限销是完全不同的业务；未提供字段级例外口径。新旧限购查询分别受 CC 与前台两个独立 Nacos 开关控制，代码默认均为关闭，实际环境值未验证。购物中心旧接口已废弃且当前返回链不可用；批量采购导入分流、独立维护 API 和修复任务继续按渠道差异或风险记录，不擅自改写为统一业务口径。新明细 runtime 的全量与增量监听器已确认显式使用核心 RocketMQ，并要求逐实例核验广播收敛。自营/合营新增已迁移到 /item/restrictRecord（不经过审核），旧 /add 仅保留三方；订单 Redis、`hasRestricted` 与商品 ES 同步已收敛到 `HasRestrictedListener`；ES 客户关系投影来源已切换为 `item_restrict_record`；ERP 来源明细随导单系数换算与重算。

### 候选运行备注（Run codex-purchase-restriction-20260624）

`ItemStoreInfoApiImpl.java` 自 revision 8 的变更属于首销时间阈值查询，与限购投影无关；`MC-RESTRICT-001` 外部规则基线已捕获且未漂移，但不等同于人工接受。已知风险及其正式整改状态见 [deep-scan-conflicts.md](deep-scan-conflicts.md) 和 `risk-review.json`。
