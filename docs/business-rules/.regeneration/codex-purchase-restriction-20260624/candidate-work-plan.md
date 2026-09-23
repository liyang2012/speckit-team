# 限购候选重生成执行计划

**目标：** 基于 2026-06-24 当前源码生成仅供审查的限购候选，不修改正式知识库或业务代码。

## 任务 1：建立并核验候选基线

- [x] 使用 `batch_regenerate.py init --capability purchase-restriction` 创建候选副本。
- [x] 运行 `wiki_incremental.py diff`，确认直接受影响规则为 `PR-SYNC-001`；复核 `ItemStoreInfoApiImpl` 的变更与限购无关。
- [x] 保留既有 7 个 `PR-*` 规则、2 个生命周期文档和 46 条验证案例。

## 任务 2：按当前代码纠正限购事实

- [x] 在候选 `PR-SYNC-001` 与冲突报告中保留已确认的 ES 删除残留和活动品覆盖风险；明确全量重发已直接核验。
- [x] 在候选 `PR-CHANNEL-001`、生命周期和验证矩阵中记录两类批量采购导入路径：名称/自定义导入会在开关开启时调用 `getCustCartNum`，商品编码/订单号导入当前不调用该校验；业务策略是否应一致标为待确认。
- [x] 不新增与既有 `PR-V-023` 重复的客户关系案例；不将相同的 `cust_type_code` 重复赋值写成业务数据错误。

## 任务 3：形成候选审查交付

- [x] 新增候选 `full-scan-summary.md`，列出扫描范围、已确认风险、待确认项、排除项和本次未发现的代码漂移。
- [x] 运行 `batch_regenerate.py check` 与 `report`；不执行 `apply`、`wiki_release.py` 或 `snapshot`。
