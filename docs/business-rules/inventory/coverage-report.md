# inventory 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 14
- 规则数: 6
- 生命周期数: 4
- 验证案例数: 15

## 人工审校概况

- 已审校: 6
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 8
- 需要复核: 0

- COV-127ACE32B0E7 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:库存；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-1B42177F22DC [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:26: | 三方申码、三方商品创建申码、三方失败重提、三方申码库存/价格同步 | 商品准入与申码 | 已确认导航 | `jzt-item-web`、`jzt-item-cc`、`jzt-item-consumer` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-1E2A82107144 [open] [medium] open_item：扣减/回退锁不同且仅有5秒租约；主流程逐条读改写，不能据锁存在证明异类操作并发安全。realStorageSync 未实现。源码风险保留开放，本轮未连接中间件。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-230BB6CAE5C1 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:462: ### 药九九价格库存同步；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-25A609E48C3F [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:590: - 90日无库存自动上下架、缺货自动上架；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-3191D1DD810F [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:504: | JZZC ERP 库存批号同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/syncJzzcErp` | JZZC ERP 库存批号同步 |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-3A76652AEBA2 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:403: 当前已定位 PC 详情、基础详情缓存读取及价格/库存加载入口，范围以 FQ-DETAIL-001、FQ-CACHE-001、FQ-PRICE-001 为准；其他列表、APP、搜索、下单及取消链路仍须分别定位和复核。入口已定位不表示完整业务覆盖或运行结果已验证。；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-3C4FEA8E7F70 [open] [medium] open_item：**[open]** **[P2]** 核验库存预警策略完整规则。当前已分析 `StorageWarningStrategyApiImpl`（468行）：支持店铺级和商品级策略，优先级商品级>店铺级；不可售商品过滤（标品/商品不可售）；库存源按经营模式分流（合营+电商ERP→`item_jzzcerp_storage_price`，其他→流通ERP库存-保有量）。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-3D04CF3EFD4D [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:库存 / 库存管理与同步 - 领域服务与实现；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-3DA696A90927 [open] [medium] open_item：5 秒锁租约、相同版本重复处理及失败后成功返回均是当前源码边界。应通过失败日志、指标、两类 AMS 表和实际投影对账验证；本轮不修改该实现，运行与并发风险待专项验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-3E4F4C014046 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:503: | 自营库存到 Redis | `datax-item-erp/product/jzzc-prod-ali/*/item*/storageToRedis` | 自营库存 / 成本价到 Redis |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-4003ED320E98 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:348: | `ItemApplySendOpenStorageRocketService#send` | `item2/jzt-item-cc/jzt-item-server/src/main/java/com/jzt/zhcai/item/common/rocketmq/producer/ItemApplySendOpenStorageRocketService.java` | 三方申码成功后库存同步 MQ |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-46FF7DCF1E96 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:470: | 库存等级同步 | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/storageGrade` | 库存等级落库与 ES |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-47DF7A3AA39D [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:库存 / 库存管理与同步 - 接口契约与数据模型；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-4E8C0676D0E4 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:35: | 库存、库存同步、三级库存展示、库存不共享、预占库存清理、库存等级、预售库存扣减 | 库存 | 已确认导航，词组源自规则卡 | `jzt-item-cc`、`jzt-item-web`、`jzt-item-consumer` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-4EF977CE5BDF [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:362: | `ThirdItemCreateAfterStorageSyncHandler` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/mq/handler/web/ThirdItemCreateAfterStorageSyncHandler.java` | 三方未申码商品库存同步后触发创建 |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-51B774AE7CCD [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:284: - 三方未申码库存触发；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-539368B947EA [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:285: - 三方申码库存同步；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-5924E0ADB0C8 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:库存 / 库存管理与同步 - 持久化与基础设施；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-5942D58D9E4C [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:472: | JZZC ERP 库存批号同步 | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/syncJzzcErp` | 回写 / 同步 JZZC ERP 库存批号 |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-59DB7EA78F7F [open] [medium] open_item：**[open]** **[P1]** 核验电商ERP库存同步（`item_jzzcerp_storage_price`）完整链路。历史已读取Java实体字段，不是物理表结构查验；库存预警查询线索仍需按当前方法和实际DataX YAML逐段取证。本轮未查物理DDL或确认写入全链，下一步追踪此表的Listener/Job/Service及Repo/Schema，不能由未找到JSON推断没有同步。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-5A48DEF3747C [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:501: | ERP 库存同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/storage` | ERP 库存、仓库库存、批号库存、仓库分仓 schema |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-5E36467230C9 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:298: | `jzt-item-consumer` | 三方商品创建 MQ 消费、开放平台商品创建后置、失败重提消费、库存同步触发 | `jzt-item-consumer` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-6169B7228097 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:523: 价格库存同步 custLevelPrice merchandiseLevelPrice priceStrategyToES storageGrade storageToRedis；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-662813A8B665 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:290: 三方店铺商品进入商品中心后的申码 / 首营申请链路，包含后台批量导入、标品 / 行业库匹配、开放平台商品创建同步、失败申码重提、数药通对码，以及申码成功后的库存和价格同步。；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-6DA3ED22D129 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:473: | 三方库存同步 | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/thirdStorage` | 第三方库存同步 |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-730A9210D8B6 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:库存 / 三方库存；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-754D8AB2E051 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:409: | `item-front/item-front-server` | 前台服务侧项目，承接前台商品查询、价格库存展示、限销规则、对外 Dubbo client / service 接口等链路 |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-7B8157FEF872 [open] [medium] open_item：锁 | 同类操作使用固定锁；异类并发和租约超时效果未验证 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-7CBEB7C83E74 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:527: 三方库存同步 thirdStorage presell saleclassify；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-7D523BED1BB9 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:429: 前台商品详情 PC详情 ItemStoreInfoMergeServerImpl loadItemInfo StoreServiceImpl pcDetailInfo ItemLimitSaleEsHandler ItemLimitSaleEsV2Handler getItemDetailFromEs 价格加载 库存加载；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-81FFED0F6250 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:29: | 商品详情、前台详情页、前台商品查询、前台价格展示、前台价格库存展示、毛利率、前台限销规则 | 前台查询与商品运营 | 已确认导航，入口见FQ规则 | `item-front-server`、`item-front-web` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-82BF8D1258DE [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:469: | 库存同步 | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/storage` | 库存等级、保有量等库存同步 |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-837A7849FDA1 [open] [medium] open_item：当前 `o.setSupupsItemStoreId(o.getSupupsItemStoreId())` 是自赋值，不能据此证明上上级商品 ID 已由预取结果补齐；本轮记录源码风险，不修改业务实现。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-8863CED2C9A9 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:398: 三方未申码库存触发 ThirdItemCreateAfterStorageSyncHandler ItemThirdStoreOriginalInfoApiImpl ItemApplySendOpenStorageRocketService；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-8AE4EF0C2DE9 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:库存 / 共享库存；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-8F41B49FA541 [open] [medium] open_item：MQ | 提交后尝试发送库存变更；消费结果未验证 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-964E95A1BAB1 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:493: ### ERP 价格库存同步；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-9F1060F53DB0 [open] [medium] open_item：清零接口信任调用方提供的 ID 范围；无汇总行时跳过库存更新。Redis 初始化的计数条件包含 reservation_storage>0，而分页 SQL 未含该条件，扫描覆盖效果需专项验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-9F1687245C22 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:30: | 事务提交、事务提交后发消息、事务消息、商品增量同步、价格库存同步、三方库存同步、ERP 商品同步 | 集成与数据一致性 | 已确认导航 | `datax-item-yjj`、`datax-item-erp` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-AA6E179A2FB1 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:364: | `ItemApplySendOpenStorageRocketService#send` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/rocketmq/producer/ItemApplySendOpenStorageRocketService.java` | 三方申码成功后库存同步 MQ |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-AC8425C1A874 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:297: | `item2/jzt-item-cc` | 三方申码保存、标品 / 行业库匹配、开放平台创建、失败重提、库存 / 价格同步生产者 | `jzt-item-cc` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-AF97613D514B [open] [medium] open_item：**[open]** **[P1]** 核验 DataX 库存数据写入 Redis 的完整字段映射。当前已确认 Redis Hash 字段包括 storage_number、is_forbid_share、is_enable_sale，但未找到 DataX JSON 配置文件。可能通过 Kafka Consumer 或 YAML 配置同步。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-B512C4F0E66B [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:471: | 自营库存到 Redis | `datax-item-yjj/product/jzzc-prod-ali/realtime/item/storageToRedis` | 自营库存到 Redis |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-CA6CF783DF53 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:419: | 前台库存展示 | `item-front-server`、`item-front-web` | 已定位 `loadItemInfo` 的库存加载入口（FQ-DETAIL-001）；库存规则与实际展示值另行核验 |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-CEA7D20BC935 [open] [medium] open_item：无命中分支时源码没有显式清除旧 saleInventoryReason；是否存在对象复用需结合调用场景验证。配置、缓存时效和运行效果本轮未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-D7CF90ED9A88 [open] [medium] open_item：60 天落入缺货分支是当前代码边界。是否符合业务预期需另行确认；本次仅准确记录，不自动修复枚举或把风险标为解决。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-EC726498A0AC [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:637: 3. **Tab 视角**：包含已上架、待上架、库存预警、未动销、首营审核中、临期、缺货等动态过滤。；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-FBA0EA18F40E [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:502: | 库存等级同步 | `datax-item-erp/product/jzzc-prod-ali/*/item*/storageGrade` | 库存等级落库 / ES |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-FCF004F9C816 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:535: ERP 库存同步 storage MerchandiseStorageLotno warehouse lotno storageToRedis syncJzzcErp；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
