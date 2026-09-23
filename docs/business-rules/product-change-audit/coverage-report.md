# product-change-audit 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 13
- 规则数: 5
- 生命周期数: 2
- 验证案例数: 12

## 人工审校概况

- 已审校: 5
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 4
- 需要复核: 0

- COV-358398ADAC4B [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-cc:商品变更与审核；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-53247396D01E [open] [medium] open_item：仅确认当前静态查询逻辑，ES投影新鲜度与运行故障未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-82E156C1B72D [open] [medium] open_item：直调CC不走Web范围检测、查重写入存在竞争窗口；本轮未查真实数据库约束或验证并发。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-885C64088FA4 [open] [medium] open_item：外部/OCR异常与文件超限共用驳回文案，排障需原异常证据；不能据空敏感词或SYSTEM证明外部识别覆盖完整。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-AF7F52054A6B [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:43: | 商品变更审核、变更状态锁定、审核后置操作、经营范围审核配置、敏感词驳回、变更日志过滤 | 商品变更与审核 | 已确认导航，词组源自规则卡 | `jzt-item-cc`、`jzt-item-web` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-C9CDD5B6077D [open] [low] candidate_not_promoted：GitNexus Wiki 发现未提升为规则证据的低可信候选。 证据：item2/jzt-item-web:商品变更与审核；建议：使用 GitNexus query/context/impact 和源码复核后再决定是否提升。
- COV-D74EBA7EDCBE [closed] [medium] open_item：冲突：旧文档与当前源码的差异已按本文更正；尚未取得运行证据。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-E5E02DB4EFA4 [open] [medium] open_item：查询后提交存在竞争窗口；当前证据不足以声明所有入口或数据库唯一性保障，实际并发重复未运行验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-F19FDBD4670F [open] [medium] open_item：版本条件更新零行仍可能继续后置操作；委托业务返回失败也未统一阻断审批提交。当前仅源码风险，实际发生情况未验证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
