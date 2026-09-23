# 库存业务规则

本目录是库存管理的业务事实入口，记录当前已核验的规则、生命周期、完成条件、风险和验证口径。

## 能力边界

**包含**

- 自营库存：ERP/AMS 同步、分布式锁版本控制、Redis 实时缓存、三级库存展示（本级/上级/上上级）
- 三方库存：手动管理、预占库存生命周期、MQ 同步、180日无库存自动下架
- 合营库存：可售/已售库存、批号管理、变更日志
- 预售库存：独立库存池、下单扣减/取消回退、预售日志
- 库存共享：共享策略配置、禁止共享商品管理、冷藏品限制、指定人员开票黑名单
- 库存等级分类：超大库存/大库存/正常/缺货（基于预计可售天数）
- 电商ERP库存：`item_jzzcerp_storage_price` 表的库存/成本/预占同步
- 库存预警策略和库存展示策略

**不包含**

- 上下架状态管理（属于上下架与可售状态，事实入口：`shelf-status`），但库存变化触发的自动上下架归入本能力
- 价格变更本身（属于价格能力），但库存同步时携带的核算成本价归入本能力
- 限销规则（属于限销能力），但限销导致的禁止库存共享归入本能力
- DataX 同步配置本身（属于集成与数据一致性），但 DataX 库存数据写入 Redis 归入本能力

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现超卖、库存扣减死锁、预占库存泄漏或多仓库存不一致时，升级至商品中心技术负责人与履约业务负责人`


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
| 库存（storage） | 商品在库存组织中的可售数量，系统内部使用 storage 命名 | 门店商品 |
| 三级库存 | 本级/上级/上上级分支机构的可售库存层级展示 | 自营门店商品 |
| 预占库存（reservation） | 订单创建时预占的库存数量，三方和合营均有 | 三方、合营 |
| 库存共享（share stock） | 下级分支机构可展示和销售上级分支机构的库存 | 自营门店商品 |
| 禁止共享（no share stock） | 特定商品被标记不允许使用上级库存 | 自营门店商品 |
| 预计可售天数（expectSaleDays） | 基于历史销量和当前库存计算的可售天数 | 自营门店商品 |
| 库存等级（StockStatusEnum） | >60 返回1，30≤天数<60 返回2，7≤天数<30 返回3，其余含60返回4；特殊值返回-1 | 自营门店商品 |
| 预售库存（presell） | 预售活动的独立库存池 | 门店商品 |

## 生命周期地图

```text
AMS Kafka -> 仓库分支 -> 默认仓匹配分支 -> 版本与锁检查 -> AMS表 -> 双开关兼写旧表
仓库分支 afterCommit 通知；默认仓直接通知块当前已注释，投影效果待运行验证
三方显式 IDs 预占清零 -> 汇总非删除记录 -> 更新已有库存行 -> afterCommit 通知
XXL 初始化预占 Redis（非月度清理）
库存展示与不共享原因 -> 消费组装数据集 -> 响应字段与优先原因
预售增加/扣减 -> 不同固定锁 -> 每商品事务写库存和日志（非整体批量事务）
```

## 系统入口与职责

| 入口类型 | 仓库或系统 | 入口 | 当前职责 |
|---|---|---|---|
| Kafka | jzt-item-cc | `ItemAmsStorageSyncEventHandler` | ERP/AMS 库存同步核心入口 |
| Dubbo | jzt-item-cc | `ItemStorageApi#amsChangeItemDetailStorage` | 自营库存写入（分布式锁 + 版本控制） |
| Dubbo | jzt-item-cc | `ItemStorageApi#getProdStorage` | 三级库存实时查询 |
| Dubbo | jzt-item-cc | `ItemThirdStorageInfoApi#storageManage` | 三方库存管理 |
| Dubbo | jzt-item-cc | `ItemThirdStorageInfoApi#addReservationStorage` | 三方预占库存 |
| Dubbo | jzt-item-cc | `ItemStoreShareStockApi#modifyItemStoreShareStock` | 库存共享策略修改 |
| Dubbo | jzt-item-cc | `ItemPreSellApi#presellStorageDecrement` | 预售库存扣减 |
| HTTP | jzt-item-web | `POST /item/third/storage/storageManage` | 三方库存手动录入 |
| HTTP | jzt-item-web | `POST /item/stockShare/modify` | 共享策略修改 |
| HTTP | jzt-item-web | `POST /item/presell/batchAddItem` | 预售商品批量添加 |
| MQ Consumer | jzt-item-consumer | `ItemStorageToRedisListener` | 库存同步到 Redis |
| MQ Consumer | jzt-item-consumer | `ThirdStorageRedisSyncDBListener` | 三方 Redis -> DB 同步 |
| XXL-Job | jzt-item-web | `putDownByThridStorageJobHandler` | 三方库存变化触发下架 |

## 生命周期文档

- [自营库存 ERP 同步](lifecycle/self-stock-erp-sync.md)
- [三方库存预占生命周期](lifecycle/third-stock-reservation.md)
- [库存共享三级展示](lifecycle/stock-sharing-hierarchy.md)
- [预售库存变更](lifecycle/presell-storage.md)

## 规则索引

| 规则 | 含义 | 状态 |
|---|---|---|
| [INV-STOCK-001](rules/INV-STOCK-001.md) | AMS 库存同步使用分布式锁和版本控制 | 有效 |
| [INV-STOCK-002](rules/INV-STOCK-002.md) | 三级库存展示规则（本级/上级/上上级） | 有效 |
| [INV-STOCK-003](rules/INV-STOCK-003.md) | 库存不共享原因优先级链 | 有效 |
| [INV-STOCK-004](rules/INV-STOCK-004.md) | 三方预占库存清零与已售重算 | 有效 |
| [INV-STOCK-005](rules/INV-STOCK-005.md) | 库存等级按预计可售天数分类 | 有效 |
| [INV-STOCK-006](rules/INV-STOCK-006.md) | 预售库存独立池扣减与回退 | 有效 |

## 完成条件

本轮完成的是六张规则卡的当前源码审校与治理。AMS 写入、MQ 投递/消费、Redis 最终值、三方汇总及预售并发一致性须按验证矩阵取得运行证据，不能由事务注解、发送调用或源码审校推定通过。

## 查询建议

- 业务关键词：`库存、storage、预占、reservation、共享库存、share stock、预售、presell`
- 核心符号：`ItemStorageApiImpl、ItemThirdStorageInfoApiImpl、ItemStoreShareStockApiImpl、ItemPresellService`
- 精确数据：`item_storage_ams、item_third_storage_info、item_store_share_stock、item_no_share_stock`

## 当前证据边界

Wiki 版本和仓库 commit 基线见 [.wiki-state.json](.wiki-state.json)。

核验日期：2026-09-19。当前源码覆盖 AMS 两条同步分支、显式 IDs 三方预占清零/Redis初始化、库存展示及原因、预售变更与库存等级。历史候选范围仍保留在待办/Gap 队列；合营完整库存、手动录入、预警、电商 ERP/DataX 完整链路及运行效果未在本轮验证。

## 持续补充待办

### 开放待办

- [ ] **[open]** **[P1]** 核验电商ERP库存同步（`item_jzzcerp_storage_price`）完整链路。历史已读取Java实体字段，不是物理表结构查验；库存预警查询线索仍需按当前方法和实际DataX YAML逐段取证。本轮未查物理DDL或确认写入全链，下一步追踪此表的Listener/Job/Service及Repo/Schema，不能由未找到JSON推断没有同步。
- [ ] **[open]** **[P1]** 核验 DataX 库存数据写入 Redis 的完整字段映射。当前已确认 Redis Hash 字段包括 storage_number、is_forbid_share、is_enable_sale，但未找到 DataX JSON 配置文件。可能通过 Kafka Consumer 或 YAML 配置同步。
- [ ] **[open]** **[P2]** 核验库存预警策略完整规则。当前已分析 `StorageWarningStrategyApiImpl`（468行）：支持店铺级和商品级策略，优先级商品级>店铺级；不可售商品过滤（标品/商品不可售）；库存源按经营模式分流（合营+电商ERP→`item_jzzcerp_storage_price`，其他→流通ERP库存-保有量）。

### 已处置记录

| 原待办 | 处置状态 | 处置说明 |
|---|---|---|
| 核验库存预警策略（StorageWarningStrategyApi）的完整规则 | **deferred**（范围待补全） | 已读取 `StorageWarningStrategyApiImpl`（468行），分析了 4 个核心方法：getStorageWarningStrategyList/getStorageWarningItemList/saveStorageWarningStrategy/getNeedWarningList。历史记录只作为线索，本轮未确认完整链路或运行效果。 |
| 核验电商ERP库存同步（ItemJzzcerpStoragePriceDO）完整链路 | **deferred**（仅实体线索） | 历史记录读取的是 Java 实体字段，不是物理表结构查验。查询逻辑在 `StorageWarningStrategyApiImpl.getNeedWarningList()` 中已分析。写入入口待追踪。 |
