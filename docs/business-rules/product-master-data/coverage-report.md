# product-master-data 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 16
- 规则数: 8
- 生命周期数: 6
- 验证案例数: 22

## 人工审校概况

- 已审校: 8
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 4
- 需要复核: 0

- COV-1132F14E5664 [open] [medium] open_item：层级操作不是递归；创建缺父禁用而启用缺父放行，属于当前边界，实际孤立层级数据未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-1459C711E4D0 [open] [medium] open_item：该入口不查名称重复，查询 UNION ALL 不去重；是否有数据库约束及实际重复数据本轮未查库确认。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-23EA36350537 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:标品与商品主数据 / 门店商品接口契约与数据模型 - DTO 数据模型；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-3098B84B7AF3 [open] [medium] open_item：空品牌集合保留旧 item_base_brand_ref，而主表品牌被清空；属性又按基本码跨版本写入，需业务评估这些不一致边界。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-339530468C70 [open] [medium] open_item：YJJ首查不截断，候选大时IN参数和内存可大于10000；多条查询间无一致快照保证。本轮仅文档核验，未执行EXPLAIN或真实请求。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-3C7AD3882AF7 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:标品与商品主数据 / 门店商品接口契约与数据模型 - 契约工具；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-42422FADC746 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:标品与商品主数据 / 标品基础信息；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-499615CDC910 [open] [medium] open_item：**PMD-TODO-001** `open` P1 — 门店商品创建的其他入口与外部回执仍需独立追踪；本轮不再沿用“ERP 回执必然创建门店商品”的旧推断，申码边界见 product-admission 和准入旅程。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-70E99EB9FFC4 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:标品与商品主数据 / 门店商品接口契约与数据模型 - Dubbo API 契约；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-7FDEC54030DB [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:标品与商品主数据 / 图片、文件与说明书；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-81BC6021E0D5 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:标品与商品主数据 / 门店商品接口契约与数据模型 - V2 接口与模型；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-8422F48A7ED7 [open] [medium] open_item：没有默认版本主图时，对应版本主图可被入口 SQL 遗漏；多个默认主图行按时间降序遍历并覆盖 map，不能认作严格取最新图。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-B1561F9093F7 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:标品与商品主数据 / 商品主数据扩展；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-B465B4E18832 [open] [medium] open_item：已记录为当前查询边界：多次查询间可能读取不同时点；真实请求、索引与发布兼容未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-C2AA7C3EE2C3 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:28: | 搜索中心标品查询、YJJ 标品聚合、按商品名品牌查标品、门店商品关联 YJJ 查询、批量新品标品查询 | 标品与商品主数据 | 已确认导航 | `jzt-item-cc` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-C4FC59A9A5DF [open] [medium] open_item：JpsOneFlag 排除项缺少后续0112分支列出的“地诺前列酮”；普通/进口、H批文且仅该名称时先命中0101。历史兜底也未显式过滤删除标品。应确认业务口径，当前不改代码。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-D685A3557C8E [open] [medium] open_item：**PMD-TODO-003** `open` P2 — 本轮明确所审查询的默认/非默认条件；其余多版本创建、选择入口保留待审，不由这些查询推断完整版本生命周期。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-D74EBA7EDCBE [closed] [medium] open_item：冲突：旧文档与当前源码的差异已按本文更正；尚未取得运行证据。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-DD258103D5DB [open] [medium] open_item：提交后事件顺序调用存在部分发送边界，不能将接口成功或第一条事件发送当作全部投影完成。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-E96E79C28C9D [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:标品与商品主数据；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-E9EE3E8BDC20 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:标品与商品主数据 / 门店商品持久化与基础设施；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-EB53670AD839 [open] [medium] open_item：本地数据提交与符合条件的事件触发应分开验证；MQ 接收、消费者处理和 ES/外围完成属于运行证据，当前未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-F31B75017B79 [open] [medium] open_item：**PMD-TODO-002** `open` P2 — 本轮已核对规则所用的 Mapper 方法；ItemStoreInfoMapper 其余数百个查询与写入未作为全文件业务审计，旧 SQL 数量统计不再代表覆盖率。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-F676D80CF6E4 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:标品与商品主数据 / 商品选品与查询；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
