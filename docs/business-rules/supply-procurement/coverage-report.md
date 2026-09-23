# supply-procurement 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 13
- 规则数: 6
- 生命周期数: 2
- 验证案例数: 22

## 人工审校概况

- 已审校: 6
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 6
- 需要复核: 0

- COV-04991C24CB93 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:供应、采购与履约；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-06040D0349C0 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item-front/item-front-server:供应、采购与履约；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-176D1FF7E2E0 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:供应、采购与履约 / 退货管理；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-177B736ED271 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:供应、采购与履约 / 运费与支付配置；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-2381D984D269 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item-front/item-front-server:供应、采购与履约 / 预售与到货；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-2656869EB765 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:供应、采购与履约 / 运费与支付配置；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-285BEF17666B [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item-front/item-front-server:供应、采购与履约 / 运费与支付配置；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-3F1610C12D03 [open] [medium] open_item：生产发送异常可向外传播；前台handler catch仅记录并正常返回，不能承诺失败自动重试。启动初始化失败可使后续监听启动未执行；init/job是可定位重刷入口，实际调度与恢复结果未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-44B620F6679B [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:供应、采购与履约 / 供应计划与供货协同 - 接口契约与数据模型；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-51E5CBC88385 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:供应、采购与履约 / 退货管理；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-54C922962778 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:供应、采购与履约 / 供应计划与供货协同 - 持久化与基础设施；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-572AE58F2DA9 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:供应、采购与履约 / 批量采购与智能采购；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-5EFB28A84416 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:供应、采购与履约 / 运费与支付配置；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-62B8F80BB648 [open] [medium] open_item：增量SQL为ifnull(reject_quantity,0)+本次量，方法未先做业务事件去重；若数据库允许重复写入，重投可能重复累计。需真实唯一键及重复消息测试后判断，不宣称必然重试安全。多明细关联最早一条批次记录的适用性需业务确认。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-648EC8778F56 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:供应、采购与履约 / 退货管理；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-669681A008B4 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:供应、采购与履约 / 供应计划与供货协同；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-6CB1767DFF01 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:供应、采购与履约 / 供应计划与供货协同 - 领域服务与实现；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-6DD3E526C109 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item-front/item-front-server:供应、采购与履约 / 批量采购与智能采购；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-71CAFE8A399B [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:供应、采购与履约 / 批量采购与智能采购；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-7B561BA12268 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:供应、采购与履约；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-88D8C765857B [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:供应、采购与履约 / 预售与到货；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-92BCA56C4C24 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:供应、采购与履约 / 预售与到货；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-974FE851C187 [closed] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：jzt-item-consumer:供应、采购与履约 / 供应计划与供货协同；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-A946BD32CB79 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:供应、采购与履约；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-C3624E9E2F3D [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:供应、采购与履约 / 批量采购与智能采购；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-D12D25244B0F [open] [medium] open_item：普通syncSend吞发送异常/失败状态，生产者true不能确认broker接受。价格批次、渠道与品牌局部catch可能终止本次剩余通知；本卡未找到统一补偿证明，需按变更入口补交付核验。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-E1B11158C7D7 [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:供应、采购与履约 / 预售与到货；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-E7C377362D7F [open] [medium] open_item：批审不再校验候选条件，存在筛选后状态变化风险。建单返回失败可被忽略，Web也不检查批审返回值；任务正常返回不能证明全部退库单生成。远端库存、框架调度和退库后续交付未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-E8349259C06E [open] [medium] open_item：缺参数会跳过相应校验；反射执行异常进入循环外catch并形成通用错误，不能等同全部校验已完成。远端调用、空数据和调用前配置读取异常需分别验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-F3AEAF2FF0F1 [open] [medium] open_item：主体吞掉Exception并返回失败，先前写入是否回滚取决于实际事务/下层异常标记；方法前段try外异常另行传播。qry跨组复用，仅配置组setCheckUserId，未配置组没有清空该值，存在继承上组审核人风险；需混合分组测试，运行结果未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
