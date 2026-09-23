# shelf-status 当期源码风险与历史扫描

2026-09-19已核验8卡。V2/V3/三方校验入口和传参不同；putOnCheckCommon存在渠道漏传及空data未return；ZYT新建修改共享QO；状态聚合由实际调用决定，不能凭模型宣称所有入口自动同步。历史25项枚举不是完整门禁证明，当前38条矩阵未执行。销售时间ES投影不能证明不存在定时执行入口，该缺口继续追踪。

## 当期风险处置

下列风险已正式register→identified，责任人待指定。每条可展开为多个源码分支，以关联规则和矩阵为具体复核入口。文档修复不代表生产修复；没有运行或外部投影验证。

- **RISK-SS-SHELF-002-057610D65D56**（SS-SHELF-002）：聚合被实际调用后，主表字段应与此算法相符；无渠道记录的商品会跳过。运行一致性未验证。

- **RISK-SS-SHELF-006-0F57E0B7236E**（SS-SHELF-006）：共享QO改变后续日志/时间/消息，形成同请求状态不一致风险；保留待验证，不改业务实现。

- **RISK-SS-SHELF-004-363CEE9508B1**（SS-SHELF-004）：需核对源消息、原品/活动品原因DB和Redis、目标校验入口；源码治理未验证投递及缓存序列化实际效果。

- **RISK-SS-SHELF-007-3975B4C12EF9**（SS-SHELF-007）：`ItemSalesApplyApiImpl.isShelfByChannal` 阻断日志直接读取可能为null的storeLicenseStatus；RPC异常可能形成空指针而非正常待上架回退。CC V2/V3也并非一个检查调用覆盖所有店铺，调用方须正确分组。本轮不据此推断部署或运行成功。

- **RISK-SS-SHELF-003-44C6534E16BE**（SS-SHELF-003）：先校验后去重可误拒绝；并发读计数再写和跨店铺请求只取首商品店铺均需验证，不声明严格全局限额。

- **RISK-SS-SHELF-002-48FAC8EEEAAA**（SS-SHELF-002）：调用顺序和后置消息失败可能造成渠道/主表短时或持续不一致，需对账；未从源码证明所有入口最终汇聚。

- **RISK-SS-SHELF-004-6A4E7C9D1F83**（SS-SHELF-004）：DB写成功后Redis失败、消息达阈值结束，以及写入JSON字符串与读取逗号转换的兼容性须运行核验；未擅自修改业务代码。

- **RISK-SS-SHELF-008-82574EC742D8**（SS-SHELF-008）：V2/V3语义不同；失败ID解析依赖固定文案；putOnCheckCommon未传入渠道且空data分支构造对象不return，null仍可能后续stream异常。保留源码风险与运行缺口。

- **RISK-SS-SHELF-001-BCD92503AB6E**（SS-SHELF-001）：入口迁移未证明全部完成；V2成本提示与V3拦截有差异。新建ZYT污染共享QO及写入部分成功须运行核验。

- **RISK-SS-SHELF-005-F5F09EB99A78**（SS-SHELF-005）：未知非空changeLogType未命中分支时type/content可未设；QO被ZYT修改可改变后续日志和操作时间。

完整证据与后续入口见[风险跟踪](verification/source-risk-register-2026-09-19.md)。

## 历史扫描原文

以下为原扫描全文的历史引文，仅保留追溯。里面的路径缩写、行号、已验证/已解决措辞、统计与行为断言均属于原时点，不作为当前证据；当前事实以上方规则及2026-09-19审校为准。原始hash另保存在governance/v3.7.0/baseline.json。

> # shelf-status 深度扫描冲突与发现
>
> 扫描日期: 2026-06-22
> 扫描范围: putOnCheckV3 全部校验条件、定时上下架执行逻辑、营销中心上下架交互、一致性检查
>
> ---
>
> ## DSC-SS-001: 定时上下架仅有 ES 同步，未发现实际执行入口
>
> **状态**: `open`
> **优先级**: P1
> **影响范围**: 定时上下架功能完整性
>
> **发现**:
> - `ItemSalesTaskToEsListener`（jzt-item-consumer, 166 行）仅将 salesTime 字段同步到 ES（Kafka Topic: `JZZC_ITEM_SALESTIME`）
> - `EsCommonOptionServiceImpl`（jzt-item-cc, L1034-1093）在构建 ES 文档时读取 `item_sales_time_relation` + `item_sales_time_detail`，将时间窗口转换为 `weekday+hour` 字符串格式
> - 未找到独立的定时任务（cron/scheduled executor）基于销售时间窗口触发实际的上下架操作
> - `ItemSalesTimeTaskApi`（jzt-item-cc）接口定义为空，`ItemSalesTimeTaskServiceImpl` 仅继承 ServiceImpl 无自定义方法
>
> **假设**: 定时上下架的"定时"效果可能通过 ES 查询时过滤 `salesTime` 字段实现（前端按当前时间匹配可见商品），而非实际修改 shelfStatus。需业务确认。
>
> **源码证据**:
> - `jzt-item-consumer/.../ItemSalesTaskToEsListener.java` L1-166
> - `jzt-item-cc/.../EsCommonOptionServiceImpl.java` L1034-1093
> - `jzt-item-cc/.../ItemSalesTimeTaskServiceImpl.java` L23-27
>
> ---
>
> ## DSC-SS-002: putOnCheckCommon 按 storeId_supplierId 分组后的三方/自营差异
>
> **状态**: `open`
> **优先级**: P2
> **影响范围**: 上架校验一致性
>
> **发现**:
> - `putOnCheckCommon`（ItemStoreInfoApiImpl L6884-6967）将入参按 `storeId_supplierId` 分组后分别调用校验
> - 三方店：调用 `ItemCheckThirdStoreInfoApi.thirdPutOnCheckV3`（L610-953）
> - 自营店：调用 `this.putOnCheckV3`（L6540-6876）
> - 三方校验缺少以下自营有的校验条件：毛利率门槛、指定人员开票、终端零售价、追溯码、中药导单系数
> - 三方额外有：批准文号注销检查、证照过期/注销检查
>
> **风险**: 三方和自营校验条件差异未在文档中记录，可能导致跨经营模式上架不一致。
>
> **源码证据**:
> - `jzt-item-cc/.../ItemStoreInfoApiImpl.java` L6884-6967
> - `jzt-item-cc/.../ItemCheckThirdStoreInfoApiImpl.java` L610-953
>
> ---
>
> ## DSC-SS-003: putOnCheckV3 完整校验条件枚举（25+ 条件）
>
> **状态**: `resolved`（已完整枚举）
> **优先级**: P0
> **影响范围**: 上架校验覆盖率
>
> **完整校验条件列表（putOnCheckV3, L6540-6876）**:
>
> | # | 校验条件 | 校验来源 | 阻止文案 |
> |---|---|---|---|
> | 1 | 新品首次上架需审核 | `getNonNewItemStoreIds` 反查 | 为首次上架，需审核通过后才能上架 |
> | 2 | 非新品上架需审核 | `auditCfgMap` 经营类型匹配 | 为非首次上架，需审核通过后才能上架 |
> | 3 | 平台/ERP 禁售 | `getForbidItemStoreIds` isSale=0 / isErpSale=0 | 为平台或erp禁止销售的品类 |
> | 4 | 非活跃 | isActive != "01" | 在erp里是不活动或不可售的状态 |
> | 5 | 已删除 | isDelete == 1 | 已删除，不允许上架 |
> | 6 | ioId 不匹配（B2B） | ioids 不包含 info.ioId | 不可在B2B平台售卖 |
> | 7 | 销售价为空（合营） | priceDTO.getPrice() 为空 | 销售价为空 |
> | 8 | 商户质保协议过期（合营） | qry.isSupplierWaitPact | 质保协议过期 |
> | 9 | 店铺质保协议过期 | qry.isStoreWaitPact | 质保协议过期 |
> | 10 | 毛利率超门槛（合营） | salePrice - costAccountingPrice 计算 | 平台销售价超过了平台限价 |
> | 11 | 未分配 ioId | isAllocate == 0 | 商品未分配ioId |
> | 12 | 指定人员开票（B2B） | getAssItemStoreIdListGroup | 为指定人员开票商品 |
> | 13 | 生产企业名称不匹配 | productionTypeStoreName != manufacturer && != holder | 店铺为生产企业…必须与店铺企业名称一致 |
> | 14 | 经营范围外（已注释） | enableJspValid 被注释 | — |
> | 15 | 终端零售价为空 | checkNoPlatRetailPriceList | 终端零售价为空 |
> | 16 | 营业执照注销 | saleFacade.getStoreCloseAndCanalStatus | 店铺营业执照已注销 |
> | 17 | 店铺关店 | saleFacade.getStoreCloseAndCanalStatus | 店铺已关店 |
> | 18 | 追溯码缺失（三方+中西成药） | trackingCodeFlag != 1 | 没有维护追溯码 |
> | 19 | 中药导单系数未设置 | ZY_DICT_CODE + ZY_PACK_UNIT_CODE | 请先设置导单系数和最小包装单位 |
> | 20 | Redis 不可上架原因 | getCannotPutOnReasonMap | 各种不可上架原因描述 |
> | 21 | 证照核验不一致（2024-04-10 新增） | checkJspClassifyNo | 店铺证照核验不一致，且超时未更新 |
> | 22 | 审核中拦截 | getPutOnList channelShelfStatus=4 | 已经在上架审核中 |
> | 23 | 平台售价校验（仅提醒） | checkSalePrice | 售价提醒（不阻止上架） |
>
> **三方专属校验（thirdPutOnCheckV3, L610-953）**:
> - 批准文号注销（approvalLogoutList）
> - 证照注销（storeLicenseLogoutList）
> - 证照过期（storeLicenseExpiredList）
> - 近效期（nonFvalidityList）
> - 过期商品（oldFvalidityList）
> - 效期为空（emptyLvalidityList）
> - 可售库存≤0（nonStorageList）
>
> **源码证据**:
> - `jzt-item-cc/.../ItemStoreInfoApiImpl.java` L6540-6876
> - `jzt-item-cc/.../ItemCheckThirdStoreInfoApiImpl.java` L610-953
>
> ---
>
> ## DSC-SS-004: 营销中心上下架 MQ 消费者高重试次数
>
> **状态**: `confirmed-risk`
> **优先级**: P2
> **影响范围**: 营销中心上下架可靠性
>
> **发现**:
> - `MarketUpdateShelfStatusListener`（jzt-item-web, 115 行）
> - Topic: `UPDATE_SHELF_STATUS`，单线程，MAX_RETRY_TIMES=16，enableMsgTrace=true
> - 超过最大重试次数后仅记录日志，无死信队列或补偿机制
> - 上架前调用 `fillItemStoreBaseQO` 查询 ioIds + 企业名 + 证照等前置数据
> - 实际上下架调用 `putOnItemStoreMarket` / `putDownItemStoreMarket`
>
> **风险**: 16 次重试后消息丢失，营销中心与商品中心上下架状态不一致。
>
> **源码证据**:
> - `jzt-item-web/.../MarketUpdateShelfStatusListener.java` L1-115
>
> ---
>
> ## DSC-SS-005: 一致性检查修复逻辑
>
> **状态**: `resolved`（修复逻辑已确认，2026-07-29）
>
> **发现**:
> - `ItemShelfStatusCheckApiImpl`（jzt-item-consumer, L38-122）实现三方一致性比对：
>   - 主表（mainUpList）vs 渠道表（channelUpList）
>   - 主表 vs ES（esUpList）
> - 不一致时记录到 `item_shelf_status_check` 表
> - `isFix=true` 时触发修复：渠道表不一致走 `fixItemShelfStatus(fixChannelList, 2)`，ES 不一致走 `fixItemShelfStatus(fixEsList, 1)`
> - 修复入口以主表 shelfStatus 为权威来源
>
> **源码证据**:
> - `jzt-item-consumer/.../ItemShelfStatusCheckApiImpl.java` L38-122
>
> ---
>
> ## DSC-SS-006: 自动上下架 DataX 定时任务入口
>
> **状态**: `open`
> **优先级**: P2
> **影响范围**: 自动上下架完整性
>
> **发现**:
> - `ScheduleController`（jzt-item-web, L620-676）提供 HTTP 入口供 DataX 调用：
>   - `POST /stopSale/autoUpOrDownShelvesOfB2B` — 指定人员开票自动上下架（B2B 渠道）
>   - `POST /stopSale/updateStatusByStorageZerodays` — 90日无库存自动上下架
>   - `POST /stopSale/specialControlledDrugsNoDisplay` — 特管药品 B2B 下架
>   - `POST /stopSale/specialControlNoSale` — 特管管控加入限销表
>   - `POST /stopSale/storeInfoInit` — 按渠道初始化主表状态
> - `ItemStopSaleScheduleController` 已全文注释（L1-124），功能已迁移到 ScheduleController
> - 实际执行逻辑在 `ItemStopSaleApiService` / `ItemStopSaleApiImpl` 中
>
> **源码证据**:
> - `jzt-item-web/.../ScheduleController.java` L620-676
> - `jzt-item-web/.../ItemStopSaleScheduleController.java` L1-124（全文注释）
>
> ---
>
> ## 规则卡 9 节完整性
>
> | 节 | 状态 | 备注 |
> |---|---|---|
> | 规则定义 | OK | 6 条规则均有明确定义 |
> | 触发条件 | OK | 上下架触发条件完整 |
> | 前置校验 | OK | putOnCheckV3 校验已覆盖 |
> | 执行步骤 | OK | updateShelfStatus 底层链路清晰 |
> | 后置副作用 | PARTIAL | B2B 推送诊所/比价中心/灯塔的具体 Topic 未逐一验证 |
> | 异常处理 | PARTIAL | MarketUpdateShelfStatusListener 最大重试后无补偿 |
> | 并发控制 | OK | 渠道级状态管理避免了并发冲突 |
> | 幂等性 | PARTIAL | putOnCheck 本身无状态写入，但 updateShelfStatus 幂等性未验证 |
> | 数据一致性 | OK | 一致性检查机制已覆盖 |
