# medical-insurance 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 11
- 规则数: 10
- 生命周期数: 4
- 验证案例数: 31

## 人工审校概况

- 已审校: 10
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 9
- 需要复核: 0

- COV-0513CCFA9D85 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:资质证照与合规 / 医保配置；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-161E88A24BA6 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:31: | 医保配置、医保价、医保价格、医保分类、医保区域、医保店铺黑名单 | 医保 | 已确认导航 | `jzt-item-web`、`jzt-item-cc`、`jzt-item-consumer`、`item-front-server` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-1FD3F49FC127 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item-front/item-front-server:资质证照与合规 / 医保配置；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-23B90EDDEDBA [open] [medium] open_item：**[open]** **[P2]** 核验 `delMedicalInsurance` 入参为 null 时的 NPE 风险（Controller 未做非空校验，Service 中 `delItemMedicalInsuranceQO.getMedicalInsuranceType()` 在 if 块外直接调用）。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-3136F1102BD3 [open] [medium] open_item：未命中/缓存异常不会清空旧展示字段；需要调用方保证DTO初值并结合实际请求核验，不能把未命中推断为false。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-316DBFB0B2B5 [open] [medium] open_item：页面与导入校验不一致，5秒锁异常放行且不构成完整写入唯一性保证；需按真实入口评估不合规输入和重复写入，不能从导入测试推断页面校验。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-386E950A997C [open] [medium] open_item：活动品重建及缓存沿用原品当前状态，原品缓存不完整可传播；本轮未对聚合消费者全流程或失败后的最终一致性作运行验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-42698BDCCDD7 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:550: - 医保店铺黑名单；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-4A3059641C17 [closed] [medium] open_item：冲突：旧文档差异已按当前源码更正；运行投影、外部系统与环境参数仍未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-52AA589FF484 [open] [medium] open_item：init可吞内部失败并让Job成功；时间参数错误不拒绝且可能扩大范围，分页/混合类型会触发MED-005/006的缓存覆盖问题。运行补偿必须先核对范围和完整组。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-535AB379D53E [open] [medium] open_item：**[open]** **[P1]** 核验 `ItemMedicalStoreBlackSettingToLocalHandler` 的 `autoStartup="false"` 实际启动配置（应用启动类或配置文件中是否通过其他方式注册该 listener），确认黑名单广播在生产是否真正生效。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-5950C6486916 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:547: - 医保价、医保分类（甲类/乙类）；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-59A3B7DF9676 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:资质证照与合规 / 医保配置；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-5AF439CEC536 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:548: - 医保区域、生效地区；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-61EFC382E544 [open] [medium] open_item：**[open]** **[P2]** 核验 `ItemMedicalRedisAndEsListener#handle` 中 `sendMq` 被重复调用两轮（先逐条循环、分组时再次循环）导致 `medical_area_to_es` 消息重复发送的线上影响（两轮共2N次；真实Kafka/ES顺序与重复投递影响仍需运行证据）。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-6760DDEB790F [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:549: - 国家医保、平台地方医保、店铺地方医保；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-6B02517D438E [open] [medium] open_item：差量多次写库与后续通知没有整体原子性；页面防重锁也不能替代事务，失败时必须按已执行阶段核对DB与投影。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-713100C083AD [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:567: | `item-cc_medical_area_to_es` | RocketMQ topic | 医保区域同步至 ES |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-760431510A5A [open] [medium] open_item：**[open]** **[P1]** 核验 `setMedicalInsuranceCaches` 空实现的影响面：是否存在外部调用方依赖该方法重建缓存；若无人调用，确认是否可废弃该入口。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-7859FF44F585 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:565: | `item_medical_store_black_setting` | `item2/jzt-item-cc/jzt-item-infra/src/main/resources/mapper/medicalInsurance/ItemMedicalStoreBlackSettingMapper.xml` | 医保店铺黑名单表 |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-88DF4AC2483E [open] [medium] open_item：页面类型只判非空，未限定1/2/3，异常类型可落入非3通用分支；真实数据库约束与现存异常数据本轮未查验。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-9777B9EFE12C [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:570: | `MEDICAL_INSURANCE_SETTING_CACHE` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/base/constant/RedisKeyConstants.java` | 医保配置缓存 key 前缀 |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-9E77E7B5CBA2 [open] [medium] open_item：时间筛选或500行分页可把同一身份的记录分开，消费者用局部组覆盖完整缓存；普通输入列表也须核对是否完整。重发相同部分批次不会补回缺失记录。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-9FA76BF2DBFC [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:566: | `item-cc_medical_info_to_redis_and_es` | RocketMQ topic | 医保信息写入缓存和 ES |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-A44BA51EEC2D [open] [medium] open_item：缓存消费者未校验非空数组和全批类型一致：[]直接异常，混合类型会用首条type错误组织后续记录和区域事件；重复区域发送增加重复投递。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-B6BBBA775846 [open] [medium] open_item：数据库提交后广播可失败且消费刷新异常不抛；源码监听器默认不自动启动，运行启动状态未知。内存为空列表也没有所声称的惰性重载兜底。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-BE2CB5D7F668 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:542: ## 医保配置与黑名单；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-D5A5D067DAAA [open] [medium] open_item：覆盖导入先物理删除后插入，没有该入口整体事务；插入或消息阶段失败可留下已删除/已写入的部分结果，需要基于实际数据恢复。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-D845C4F4558C [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:577: 医保配置 医保价 甲类 乙类 医保区域 item_medical_insurance_setting 医保黑名单 item_medical_store_black_setting initMedicalInsuranceCacheJobHandler batchSendMedicalInsuranceByTimeJobHandler；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-D9850D716FEE [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:资质证照与合规 / 医保配置；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-DA29C744AC7E [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:546: - 医保配置；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-E5FE8BF28FA1 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:568: | `KafkaTopic.JZZC_ITEM_YIBAO` | `jzt-item-consumer/src/main/java/com/jzt/zhcai/item/batch/common/kafka/KafkaTopic.java` | 医保区域字段写入商品搜索 ES 的 Kafka topic |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
