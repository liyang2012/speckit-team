# product-pool 覆盖率扫描报告

- schema_version: 2
- wiki_revision: 9
- 规则数: 5
- 生命周期数: 1
- 验证案例数: 9

## 人工审校概况

- 已审校: 5
- 未审校: 0
- 需要复核: 0

## Gap

## 风险整改概况

- 已登记: 5
- 需要复核: 0

- COV-062B9E3B6765 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:630: - 店铺商品池列表页面查询；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-16A42040094C [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:650: | `ItemThirdStoreInfoController#thirdFindItemStoreList` | `item2/jzt-item-web/jzt-item-api/src/main/java/com/jzt/zhcai/item/third/store/controller/ItemThirdStoreInfoController.java` | 三方店铺商品池列表入口 |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-30137DED11EB [open] [medium] open_item：多次查询不是此方法声明的单一数据库快照；并发变更可能导致各计数观察时点不同。不能据上下架过滤推断首营计数的供应商隔离。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-5ABACD271D9E [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:625: - 众采后台商品池、众采商品池；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-6E95BDF12D80 [open] [medium] open_item：独立预检不等于所有导出入口的总量硬门禁；searchAfter 参数支持也不等于内存安全或并发快照保证。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-A0E30E0349B6 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:628: - 商品池导出、众采后台商品池导出；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-A50C2EEC241B [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:626: - 店铺后台商品池、店铺商品池；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-AD20B5EDE034 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:651: | `ItemStoreInfoApi#findItemPoolCount` | `item2/jzt-item-cc/jzt-item-client/src/main/java/com/jzt/zhcai/item/store/api/ItemStoreInfoApi.java` | 商品池 Tab 数量统计 Dubbo 合同 |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-B4286E442281 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:624: - 商品池；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-B4D49A598BF5 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:658: 商品池 众采商品池 店铺商品池 全量商品池 自营商品池 合营商品池 ItemStoreInfoController findItemStoreList findItemPoolCount ItemStoreInfoV2Controller ItemThirdStoreInfoController thirdFindItemStoreList jzzcDownload；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-B569F7C0ECE4 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:635: 1. **众采后台**：平台统揽视角，支持跨店铺聚合查询全量商品池、自营商品池（`businessModel=1`）、合营商品池（`businessModel=2`），并支持基于 ES V2 引擎的查询与游标导出；；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-BB484FCFC285 [open] [medium] open_item：针对三方店铺商品池特定业务差异补充专属子规则 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-C0C850A78775 [open] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:627: - 全量商品池、自营商品池、合营商品池、三方商品池；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-C2610CC40462 [open] [medium] open_item：当前方法不证明可信身份绑定；不得将 supplierId 非空识别等同于授权。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-CC096B3F6E81 [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:629: - 商品池 Tab 数量统计、商品池计数；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-D80D505DDDFE [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:33: | 商品池、众采后台商品池、店铺后台商品池、全量商品池、自营商品池、合营商品池、商品池导出、商品池Tab统计 | 商品池 | 已确认导航 | `jzt-item-web`、`jzt-item-cc` |；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-E1E817904BFC [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:634: 商品池是门店商品（`item_store_info`）在管理后台面向运营、商户及供应商的聚合呈现与管理视图：；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-E1F75CDABB4C [closed] [low] candidate_not_promoted：aliases.md 中存在未提升为规则证据的候选导航。 证据：aliases.md:620: ## 商品池（众采后台与店铺后台）；建议：按业务规则维护流程复核候选入口，确认后再写入规则卡或生命周期。
- COV-E793398910A4 [open] [medium] open_item：“最多 2 万条”的异常文案与检查 pageIndex 的实现口径不同；不能据文案推导条数限制。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
- COV-FBB9EDBC1B1F [open] [medium] open_item：串行和逐商品外调会影响耗时；辅助系统异常可能阻断当前列表响应，未进行运行压测或故障注入。 证据：facts.json；建议：回到 Markdown 源文档关闭待办或明确保留原因。
