# 上下架与可售状态业务规则

本目录是上下架与可售状态的业务事实入口，记录当前已核验的规则、生命周期、完成条件、风险和验证口径。

## 能力边界

**包含**

- 门店商品上架（putOn）和下架（takeDown）操作，支持单商品和批量操作
- 按渠道（B2B、智药通）独立维护上下架状态
- 自动上架和自动下架（90日无库存、证照过期、指定人员开票、近效期、售罄等 20+ 触发条件）
- 上架前校验（putOnCheck）：库存、证照、经营范围、特控药品、不可上架原因等
- 不可上架原因管理（cannot-put-on reason）：13+ 种原因阻止上架
- 上下架状态一致性检查（主表 vs 渠道表 vs ES）
- 单日下架数量上限控制
- 定时上下架计划（item_sales_time_task/relation/detail）
- 可售状态（saleStatus/isSale）与上下架状态（shelfStatus）的独立管理
- 上下架操作后下游同步（诊所系统、比价中心、灯塔、ES）

**不包含**

- 上下架审核流程本身（属于商品变更与审核，事实入口：`product-change-audit`），但上下架审核通过后的状态执行归入本能力
- 限销与销售控制的具体规则（属于限销能力，事实入口：`sales-restriction`）
- 库存数量的增减（属于库存能力，事实入口：`inventory`），但库存变化触发的自动上下架归入本能力
- 价格变更本身（属于价格能力，事实入口：`price`），但价格低于成本价触发的自动下架归入本能力

## 维护责任

- Owner：待确认
- Reviewer：待确认
- 复核周期：`90` 天
- 升级路径：`出现下架品异常可售、自动上下架状态错乱或单日下架超限熔断时，升级至商品中心技术负责人与业务运营负责人`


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
| 上架状态（ShelfStatusEnum） | 0=部分上架、1=待上架、2=已下架、3=已上架、4=上架审核中、5=非已上架（查询用） | 门店商品 |
| 下架原因（StopReasonEnum） | 34 种下架原因枚举（0–30及101/102/199），含自动恢复上架描述（autoPutOndesc）和层级关系 | 门店商品 |
| 渠道状态（item_store_info_channel_status） | 按渠道（B2B/智药通）独立维护的上下架状态权威表 | 门店商品 |
| 不可上架原因（cannot-put-on reason） | 原因按入口/经营模式解释；Redis与DB分别维护，非原子一致 | 门店商品 |
| 可售状态（saleStatus/isSale） | 0=不可售、1=可售，独立于上下架状态 | 门店商品 |
| 定时计划（item_sales_time_task） | 定时上下架配置，type=1 定时计划、type=2 自定义计划 | 门店商品 |

## 生命周期地图

```text
checkAndUpdateShelfStatus -> B2B PUT_ON调用V2 -> 有效IDs -> 渠道写入
V2成本仅提示；V3/公共自动恢复成本拦截；店铺核心证照另外实时检查
渠道写入（无整体事务声明） -> 正常日志/操作时间/消息
独立聚合 -> 任一3为3，否则任一2为2，其余1
自动恢复成本失败 -> 日志事件Kafka→ES（当前不写DB失败日志）
一致性检查 -> B2B上架集合比较 -> 修复发消息/递增版本 -> 再验实际结果
```

## 系统入口与职责

| 入口类型 | 仓库或系统 | 入口 | 当前职责 |
|---|---|---|---|
| HTTP | jzt-item-web | `POST /putOn` | 批量上架操作 |
| HTTP | jzt-item-web | `POST /takeDown` | 批量下架操作（已标记 Deprecated，统一使用 updateShelfStatus） |
| HTTP | jzt-item-web | `POST /putOnCheck` | 上架前校验 |
| HTTP | jzt-item-web | `POST /thirdTakeDown` | 三方商品下架 |
| Dubbo | jzt-item-cc | `ItemStoreInfoApi#updateShelfStatus` | 渠道写入入口（已 `@Deprecated`，推荐使用 `checkAndUpdateShelfStatus`） |
| Dubbo | jzt-item-cc | `ItemStoreInfoApi#checkAndUpdateShelfStatus` | 新推荐上架入口（B2B PUT_ON 前置调用 `putOnCheckV2` 过滤有效商品） |
| Dubbo | jzt-item-cc | `ItemStoreInfoApi#putOnItemStore` | 上架操作 |
| Dubbo | jzt-item-cc | `ItemStoreInfoApi#putOnCheck / putOnCheckV2 / putOnCheckV3` | 上架校验（含核心证照、自营核算成本价校验） |
| Dubbo | jzt-item-cc | `ItemStopSaleApiImpl#updateStatusByStopReason` | 自动上下架恢复（缺货/指定人员）及成本价失败日志写入 |
| Dubbo | jzt-item-cc | `ItemStoreInfoApi#batchUpdateUpOrDownStoreInfo` | 批量更新主表聚合状态 |
| MQ Consumer | jzt-item-consumer | `UpdateItemStatusListener` | 外部下架 + 不可上架原因写入 |
| MQ Consumer | jzt-item-consumer | `B2bOnAndOffAfterOperateListener` | B2B 上下架后续聚合处理 |
| MQ Consumer | jzt-item-consumer | `AssignpersonAutoShelfStatusListener` | 指定人员开票自动上下架（含成本价前置过滤与失败日志） |
| MQ Consumer | jzt-item-consumer | `PutDownByThridStorageListener` | 180日无三方库存自动下架 |
| MQ Consumer | jzt-item-web | `MarketUpdateShelfStatusListener` | 营销中心上下架操作 |
| Kafka | jzt-item-consumer | `jzzc-item-shelfstatus` | 上下架状态同步 ES |

## 生命周期文档

- [上下架状态流转](lifecycle/shelf-status-flow.md)
- [自动上下架触发与恢复](lifecycle/auto-shelf-operations.md)
- [上下架状态一致性检查](lifecycle/shelf-status-consistency.md)

## 规则索引

| 规则 | 含义 | 状态 |
|---|---|---|
| [SS-SHELF-001](rules/SS-SHELF-001.md) | 推荐校验入口与渠道写入边界 | 有效 |
| [SS-SHELF-002](rules/SS-SHELF-002.md) | 渠道级独立上下架状态与主表聚合规则 | 有效 |
| [SS-SHELF-003](rules/SS-SHELF-003.md) | 单日下架数量上限控制 | 有效 |
| [SS-SHELF-004](rules/SS-SHELF-004.md) | 不可上架原因阻止上架操作 | 有效 |
| [SS-SHELF-005](rules/SS-SHELF-005.md) | changeLogType 为 null 时自动归类为系统操作 | 有效 |
| [SS-SHELF-006](rules/SS-SHELF-006.md) | 智药通渠道新建记录默认待上架状态 | 有效 |
| [SS-SHELF-007](rules/SS-SHELF-007.md) | 店铺开闭店及核心证照实时上架门禁（商户中心失败现在阻断上架，行为反转） | 有效 |
| [SS-SHELF-008](rules/SS-SHELF-008.md) | V2成本提示、V3自动拦截与失败日志事件 | 有效 |

## 完成条件

- 上架：`item_store_info_channel_status` 目标渠道 `channelShelfStatus = PUT_ON(3)`，`item_store_info` 聚合 `shelfStatus` 更新，`item_change_log` 写入变更日志，`item_on_off_shelf_info` 记录上架时间和操作人，B2B 渠道推送诊所/比价中心/灯塔
- 下架：`item_store_info_channel_status` 目标渠道 `channelShelfStatus = TAKE_DOWN(2)` + `stopReason` 写入，单日下架上限未超过，`item_change_log` 写入变更日志
- 自动上架失败：V3/指定开票Listener按实际路径拦截；构造`changeType=19`事件发Kafka/ES，当前不在该失败路径写DB日志
- 一致性：主表 `shelfStatus` 与渠道表聚合状态一致，与 ES 索引一致

## 查询建议

- 业务关键词：`上下架、上架、下架、shelfStatus、stopReason、渠道状态、不可上架原因、核算成本价、自动上架失败`
- 核心符号：`ItemOperationThirdStoreInfoApiImpl、ItemStoreInfoApiImpl、ItemStopSaleApiImpl、AssignpersonAutoShelfStatusListener、ShelfStatusEnum、StopReasonEnum`
- 精确数据：`item_store_info_channel_status、item_store_info.shelfStatus、item_on_off_shelf_info、item_take_down_log、item_change_log`

## 当前证据边界

Wiki 版本和仓库 commit 基线见 [.wiki-state.json](.wiki-state.json)。

核验日期：2026-09-19（当前源码和治理，部署与运行未验证）。已覆盖上下架状态流转、渠道级状态管理、自动上下架、一致性检查、单日下架上限、不可上架原因、店铺核心证照实时上架门禁（含行为反转：商户中心失败现在阻断上架）、自营商品核算成本价上架门禁、新增 `checkAndUpdateShelfStatus` 推荐上架入口。未覆盖：定时上下架计划完整逻辑、营销中心上下架完整交互。

## 已处置记录

| ID | 原 TODO | 状态 | 优先级 | 处置证据 |
|---|---|---|---|---|
| SS-TODO-002 | 营销中心上下架完整交互 | `resolved` | P1 | MarketUpdateShelfStatusListener（jzt-item-web，115 行）完整读取：Topic=UPDATE_SHELF_STATUS，单线程，MAX_RETRY_TIMES=16，enableMsgTrace=true。上架前 fillItemStoreBaseQO 填充 ioIds+企业名+证照，调用 putOnItemStoreMarket；下架调用 putDownItemStoreMarket |
| SS-TODO-003 | putOnCheckV3 全部校验条件枚举 | `resolved` | P0 | ItemStoreInfoApiImpl.putOnCheckV3（L6540-6876）+ thirdPutOnCheckV3（L610-953）完整核验，枚举 25+ 校验条件（详见 deep-scan-conflicts.md DSC-SS-003） |

## 持续补充待办

- [ ] **SS-TODO-001** `open` P1 — 核验定时上下架计划（item_sales_time_task/relation/detail）是否有除 ES 同步外的实际上下架执行逻辑。**下一步**：确认销售时间窗口是否仅作为 ES 查询时过滤条件，还是有独立定时任务触发实际上下架操作。历史线索：ItemSalesTaskToEsListener发送salesTime投影。该线索不足证明不存在独立定时执行入口；待沿当前销售时间消费者、查询过滤器与调度注册逐段核验，运行行为未验证。
- [ ] **SS-TODO-004** `open` P2 — 核验 putOnCheckCommon（L6884-6967）按 storeId_supplierId 分组后调用三方/自营校验的完整差异。**下一步**：对比三方 thirdPutOnCheckV3 vs 自营 putOnCheckV3 的校验条件差异（三方缺少毛利率/指定人员/终端零售价/追溯码/中药导单系数校验）。
- [ ] **SS-TODO-005** `open` P2 — 核验自动上下架 DataX 定时任务（ScheduleController）完整调用链。**下一步**：逐一跟踪 itemStopSaleApiService 的 autoUpOrDownShelvesOfB2B / updateStatusByStorageZerodays / specialControlledDrugsNoDisplay 方法实现。
