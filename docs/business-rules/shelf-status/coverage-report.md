# shelf-status 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 18
- 规则数: 8
- 生命周期数: 3
- 验证案例数: 38

## 人工审校概况

- 已审校: 8
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 10
- 需要复核: 0

- COV-057610D65D56 [open] [medium] open_item：聚合被实际调用后，主表字段应与此算法相符；无渠道记录的商品会跳过。运行一致性未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-0824FD7C2E45 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:上下架与可售状态 / 销售时间与停售状态；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-0F57E0B7236E [open] [medium] open_item：共享QO改变后续日志/时间/消息，形成同请求状态不一致风险；保留待验证，不改业务实现。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-1AAFC7BD49C7 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:上下架与可售状态 / 上下架生命周期；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-20B15E334EDA [open] [medium] open_item：**SS-TODO-005** `open` P2 — 核验自动上下架 DataX 定时任务（ScheduleController）完整调用链。**下一步**：逐一跟踪 itemStopSaleApiService 的 autoUpOrDownShelvesOfB2B / updateStatusByStorageZerodays / specialControlledDrugsNoDisplay 方法实现。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-276318AE07FA [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:上下架与可售状态 / 上下架生命周期；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-28CCD9119060 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:上下架与可售状态 / 销售时间与停售状态；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-2C1E0C2DD94B [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:584: ## 上下架与可售状态；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-363CEE9508B1 [open] [medium] open_item：需核对源消息、原品/活动品原因DB和Redis、目标校验入口；源码治理未验证投递及缓存序列化实际效果。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-3975B4C12EF9 [open] [medium] open_item：`ItemSalesApplyApiImpl.isShelfByChannal` 阻断日志直接读取可能为null的storeLicenseStatus；RPC异常可能形成空指针而非正常待上架回退。CC V2/V3也并非一个检查调用覆盖所有店铺，调用方须正确分组。本轮不据此推断部署或运行成功。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-44C6534E16BE [open] [medium] open_item：先校验后去重可误拒绝；并发读计数再写和跨店铺请求只取首商品店铺均需验证，不声明严格全局限额。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-48FAC8EEEAAA [open] [medium] open_item：调用顺序和后置消息失败可能造成渠道/主表短时或持续不一致，需对账；未从源码证明所有入口最终汇聚。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-58290CFC6EA8 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:上下架与可售状态；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-6231BD8E53A0 [open] [medium] open_item：**SS-TODO-004** `open` P2 — 核验 putOnCheckCommon（L6884-6967）按 storeId_supplierId 分组后调用三方/自营校验的完整差异。**下一步**：对比三方 thirdPutOnCheckV3 vs 自营 putOnCheckV3 的校验条件差异（三方缺少毛利率/指定人员/终端零售价/追溯码/中药导单系数校验）。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-6614F5B96367 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:上下架与可售状态；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-6A4E7C9D1F83 [open] [medium] open_item：DB写成功后Redis失败、消息达阈值结束，以及写入JSON字符串与读取逗号转换的兼容性须运行核验；未擅自修改业务代码。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-82574EC742D8 [open] [medium] open_item：V2/V3语义不同；失败ID解析依赖固定文案；putOnCheckCommon未传入渠道且空data分支构造对象不return，null仍可能后续stream异常。保留源码风险与运行缺口。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-8C911CCE489B [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:上下架与可售状态 / 上下架生命周期；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-BCD92503AB6E [open] [medium] open_item：入口迁移未证明全部完成；V2成本提示与V3拦截有差异。新建ZYT污染共享QO及写入部分成功须运行核验。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-E9C0A3F43B25 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:上下架与可售状态 / 销售时间与停售状态；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-ECA3D790E238 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:32: | 上下架、下架、申请上架、上架前校验、自动上架、自动下架、不可上架原因、单日下架上限、核算成本价上架校验 | 上下架与可售状态 | 已确认导航 | `jzt-item-web`、`jzt-item-cc`、`jzt-item-consumer` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-F16D35E54628 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:上下架与可售状态；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-F5A46539EFAD [open] [medium] open_item：**SS-TODO-001** `open` P1 — 核验定时上下架计划（item_sales_time_task/relation/detail）是否有除 ES 同步外的实际上下架执行逻辑。**下一步**：确认销售时间窗口是否仅作为 ES 查询时过滤条件，还是有独立定时任务触发实际上下架操作。历史线索：ItemSalesTaskToEsListener发送salesTime投影。该线索不足证明不存在独立定时执行入口；待沿当前销售时间消费者、查询过滤器与调度注册逐段核验，运行行为未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-F5F09EB99A78 [open] [medium] open_item：未知非空changeLogType未命中分支时type/content可未设；QO被ZYT修改可改变后续日志和操作时间。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
