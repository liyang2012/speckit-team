# 限购候选重跑总结

## 运行范围

- 运行 ID：`codex-purchase-restriction-20260624`
- 模式：候选重生成；正式业务规则、代码和配置均未修改。
- 复核仓库：`jzt-item-web`、`jzt-item-cc`、`jzt-item-consumer`、`item-front-server`、`item-front-web`。
- 基线：正式限购 Wiki revision 8；外部规则 `MC-RESTRICT-001` 已捕获 hash 且未漂移，未标记为人工接受。

## 增量判定与补齐

`wiki_incremental.py diff` 将 `PR-SYNC-001` 标记为直接受影响。复核后确认 `ItemStoreInfoApiImpl` 的基线后变更是首销时间阈值参数传递，不改变限购修复或投影行为。其余未映射变更属于 ES8 浏览记录迁移、构建或本地配置，未写入限购事实。

本次直接核验了 `SyncTaskApiImpl#syncRestrictToEs`，关闭了全量重发入口未验证项；同时补齐批量采购的导入类型差异，并新增 `PR-V-047`。既有 `PR-V-023` 已覆盖 `batchUpdateItemRestrictAndCust` 不写客户关系的行为，因此未重复登记。`cust_type_code` 的两段相同 SQL 赋值不改变结果，未写为业务风险。

## 待办状态

| 状态 | 项目 | 下一步 |
|---|---|---|
| `confirmed-risk` | DSC-PR-001、DSC-PR-002 | 修复后分别回查 ES 删除清理和活动品 DB、Redis、ES 投影。 |
| `deferred` | DSC-PR-003 | 补限购消息重试 SLA、死信或人工重放及 DB/ES 回查证据。 |
| `deferred` | DSC-PR-004 | 以运行证据确认超 500 客户关系时前台 DB 回查链路。 |
| `resolved` | DSC-PR-005 | 全量重发入口已核验；保留 PR-V-032 的异步批次回查。 |
| `deferred` | DSC-PR-006 | 业务确认商品编码/订单号导入是否应采用名称导入的限购数量校验。 |

没有 `dismissed` 项。候选检查通过不表示可直接发布。

## 发布边界

本轮只能运行候选 `check/report`。禁止执行 `apply`、`wiki_release.py` 或 `wiki_incremental.py snapshot`；正式发布需要单独授权并通过完整发布门禁。
