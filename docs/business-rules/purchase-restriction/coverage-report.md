# purchase-restriction 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 39
- 规则数: 7
- 生命周期数: 2
- 验证案例数: 91

## 人工审校概况

- 已审校: 7
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 26
- 需要复核: 0

- COV-026BC975744C [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:134: - 新限购明细 runtime 刷新；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-13BA947A01AE [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:135: - 限购位图全量重建；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-2EDEFB1BA46C [open] [medium] open_item：CC直接步长接口会改输入对象；CC和front minUnit提前return细节不同。front组装catch可能返回部分更新商品。旧DTO特殊列表为null时front Dubbo直接new ArrayList可抛出异常，是否遇到该输入需验证。原“库存不足必设8”需重新定位实际状态计算链；不继续用已缩成委派的旧类作证据。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-30E29B2F8799 [open] [medium] open_item：采购只检查两数量且特殊总量未消费；会员/限购/订单依赖失败可能放行。Web空响应日志和getData可空指针。旧购物中心跨仓合同需核对依赖版本，不能从本轮静态审查宣称编译或部署已成功。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-3DC829C3E510 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:136: - 限购位图增量补偿；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-3F5B8EEC70A0 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:限购；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-471EEA687036 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:36: | 限购、限购审核、限购渠道、限购客户、购买额度、起订量、最小可售单位、包装步长、三方限购 | 限购 | 已确认导航，词组源自规则卡 | `jzt-item-cc`、`jzt-item-web`、`jzt-item-consumer`、`item-front-server`、`item-front-web` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-4D7CEB3C3001 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:137: - 按商品修复限购 runtime；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-5020F5DF7659 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:153: 限购 runtime 位图 全量刷新 增量补偿 itemRestrictRecordRuntimeRefreshJobHandler itemRestrictRecordRuntimeIncrementRefreshByItemStoreIdsJobHandler ITEM_RESTRICT_RECORD_RUNTIME_REFRESH；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-51975AAF808F [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:限购 / 限购投影与异步同步；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-52D592CC7C77 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:限购；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-5F4FE3712DDE [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:限购 / 限购配置与前台判定；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-64A89F909D62 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:147: | `ITEM_RESTRICT_RECORD_RUNTIME_REFRESH` | `core_item-front-server_item-restrict-record-runtime-refresh` | 新限购明细 runtime 全量刷新 Topic |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-6AE12AE3A079 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:130: ## 限购 runtime 刷新与补偿；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-7167C5497CA7 [open] [medium] open_item：前置待审查询有竞态；addExamine与updateRestrict审核语义不同；审核回调仍写旧模型；日志可先于DB提交；业务失败Response不能等同抛异常回滚。是否需要统一管控须责任人确认，本轮只修文档。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-7E1540C2B98A [open] [medium] open_item：三方批量未清非选中字段、映射缺失、首条无序、外部失败未充分检查及跨系统部分提交；本地updateItemRatio日志可声称小数变更却未写该字段；ERP先删旧后资格过滤与系数重算覆盖不足。开放平台实现与实际环境行为未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-8DACFFB3E438 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:限购；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-9A74B4623CD2 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item-front/item-front-server:限购；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-A91F7E5C32B8 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:限购 / 限购配置与前台判定；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-B2486BE703DD [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:148: | `ITEM_RESTRICT_RECORD_RUNTIME_INCREMENT_REFRESH` | `core_item-front-server_item-restrict-record-runtime-increment-refresh` | 新限购明细 runtime 增量刷新 Topic |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-B7EFCC02CD3A [open] [medium] open_item：before缺失导致追踪不全；旧批量减少客户残留；500阈值按记录且未去重；新明细客户投影未按维度/日期过滤；常规活动品客户关系在三方判断前已经删除；front聚合companyInfo空可能异常。业务影响需指定输入与运行证据验证，责任待确认。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-BB3CDE3C6FFC [open] [medium] open_item：afterCommit通知链可中断；无事务删除与ERP系数重算可部分完成；事件等版本覆盖与并发无锁；到期任务未限制ERP source；初始化缺失；同ID增量跳过；has修复不写DB；旧表为空ES不清空；导单系数周期总量未重算。均为源码风险或运行待核验，未关闭。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-BF594D1F2F0D [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:限购 / 限购投影与异步同步；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-C305B5DCEA52 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:664: “申码”“限购”“限销”用作原问题的能力范围提示，不从扩展词推断原始意图。“事务提交/事务提交后发消息”导航至 `IC-TXMQ-001` 的 afterCommit 机制及具体调用方；是否注册回调、消息是否发出和投影是否完成必须分别核验。；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-C7E6AAE8F18A [open] [medium] open_item：历史双日期要求与当前单侧放行不一致，保持待确认业务意图/源码风险。HasRestricted用数据库日期，查询用北京日期；投影第一条范围无ORDER BY，不能保证稳定选择。runtime/DB失败空视图可能被消费者当无限购，跨渠道见PR-CHANNEL-001。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-DEE103D163BE [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:143: | `itemRestrictRecordRuntimeRefreshJobHandler` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/xxljob/handle/XxlJobHandler.java` | 发送新限购明细 runtime 全量刷新广播 |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-F12F0D0C92B1 [open] [medium] open_item：购物中心遗留端点 | 本地Web调用与CC当前合同不一致，部署行为未验证 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
