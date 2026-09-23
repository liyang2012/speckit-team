# 限购业务规则语义审校记录（2026-09-11）

本次审校针对 `purchase-restriction`（限购业务规则）已接受基线进行 v3.3.0 结构化语义核验与周期抽查。全部 7 条本地规则均已完成当前源码逐项核验并录入结构化审校报告（`review.json`）。规则卡的语义核验日期（`semantic_verified_at`）与 `.wiki-state.json` 的快照日期分别维护。

## 已完成的核验

详细变化说明、逐项检查结论、源码证据及其指纹已保存在 [review.json](review.json) 对应规则的结构化报告中；旧审校记录完整保留在 `history` 中。

| 规则 | 本次核验结论与边界 |
|---|---|
| **PR-AUDIT-001** | 核验 `CONTROL_SALES_CHANGE` 审核配置与 `isUnderReview` 前置锁定；`ItemChangeAuditApiImpl.audit` 事务内回调 `controlSalesChange` -> `addItemRestrict`；订单侧同步已从事务移至 `afterCommit` 消息消费端；明确 `/item/restrictRecord` 新明细入口不经审核直接写入 DB。 |
| **PR-CHANNEL-001** | 核验标准前台稳定委派 011 查询并返回普通与特殊总量列表；购物中心旧接口标记废弃且 CC 返回 null（Web 端解引用有 NPE 风险）；批量采购 `matchingProducts` 仅在品名/规格/模板导入且 `purchaseLimitLtQty=2` 时通过 `getCustCartNum` 校验日/月已购量，不校验周/次/单笔。 |
| **PR-CUST-001** | 核验单笔 `addItemRestrict` 事务内先删后写及变更记录；批量 `batchUpdateItemRestrictAll` 受 Redis 乘积限流（`custSize * itemListSize <= 10000`）但旧关系删除被注释存在残留风险；新明细客户关系存入 `item_restrict_record`，合营/三方先删历史客户标签/单位明细；ES 客户范围投影改由新明细查询（<500 条写 `custIds`，>=500 条仅写 `isCustRef=true`）；020 关联分类（`relationId`）。 |
| **PR-QUOTA-001** | 核验 7 维度额度匹配；普通限购同商品取非空最小值，总量维度按关联分类及有效日期逐条返回；`HasRestrictedListener` 聚合新明细 7 维度最小值回写旧主表并置 `hasRestricted=1`；自营/合营维护收敛至 `ItemRestrictRecordController`，三方保留 `ItemThirdRestrictController`；ERP 来源明细按导单系数换算并在变化时由 `ItemRatioSyncErpRestrictRecordListener` 重算。 |
| **PR-STEP-001** | 核验起订量（`startNum`）、最小可售单位（`minUnit`）、大中包装拆零及小数标志的步长算法；新明细查询通过 `findRestrictByItemStoreIdsWithStartNum` 从旧 `item_restrict` 补充起订量与最小单位；库存不足时置 `effectiveStatus=8`；020 总量不参与步长计算；`checkMinUnitFailReason` 校验。 |
| **PR-SYNC-001** | 核验全链路最终一致完成条件（DB、Redis、ES、runtime、活动品）；runtime 刷新使用核心 RocketMQ 广播 Topic 并通过公平读写锁序列化全量与增量；`HasRestrictedListener` 统一回写旧主表并同步订单 Redis；`initItemRestrictRecordJobHandler` 与 `delItemRestrictRecordJobHandler` 负责旧表初始化与逻辑删除明细物理清理；导单系数变化重算；各异步重发入口异常吞掉留痕。 |
| **PR-THIRD-001** | 核验三方独立入口 `ItemThirdRestrictController` 和独立审核服务；额度采用 `type + count` 周期模型并由 Excel 模板映射；客户类型使用大分类 `custBigTypeNo`；导入上限 5000 行；旧 `/add` 仅接受 `businessModel=3`；`updateItemRatio` 仅三方可维护导单系数，联动 ERP 明细 `orderCount = ERP数量 ÷ 系数`（FLOOR）换算。 |

## 验证与发布

- 运行 `wiki_cli.py audit --capability purchase-restriction` 显示待办数已清零（`pending_count: 0`）。
- 各规则逐项 evidence 并集严格覆盖规则声明的全部代码证据文件。
- 全部维度（`rule`、`transaction`、`ordering`、`exceptions`）均有确切源码核验结论与定位支撑。
