# 执行与结果契约

规定原始运行记录 `run.json`、独立必查清单 `manifest.json` 与汇总器 `summarize_results.py` 的结构与派生规则。公共边界见 [公共规则](../../qa-plan/references/common-rules.md)。

## 确认责任与最小执行信息

| 对象 | 状态取值 | 确认责任 |
|---|---|---|
| 用例设计 `C1` | 草案 / 待确认 / 已确认 | 产品定口径，研发核限制，测试审设计 |
| 自动化实现 | 未实现 / 已实现未运行 / 入口已校验（关联 `Txxx`，兼容历史 `QAT`） | 测试开发 / 研发按任务交付 |
| 执行条件 `C2` | 计划中 / 部分就绪 / 指定范围已就绪 | 研发交接，测试确认可测范围 |
| 断言与运行 | `passed / failed / not_run / blocked / inconclusive` | 实际 runner 取证，测试核验 |
| 人工复验 | `not_required / pending / passed / failed` | 指定人员独立核对源数据、断言或结果 |
| 结果确认 `C3` | 未确认 / 指定范围已确认 | 测试确认结论与残余风险；发布由发布责任人决定 |

每条 `TC` 绑定固定的必查断言 ID、真实/Mock 边界、数据引用、证据路径及人工复验要求（默认验收断言均为必查，不事后降级失败项；书面豁免单列责任人与风险，不标 `passed`）。

## `run.json` 与 `manifest.json` 规范

新运行保存在 `qa/verification/runs/<run-id>/run.json`，报告输出 `qa/verification/test-report.md`（对历史 `qa/runs/`、`qa/report.md`、`qa/cases.md` 保持只读兼容）。以下仅为结构示例：

```json
{
  "schema_version": "1.0",
  "run_id": "format-example-only",
  "target": {"build": "example-build", "environment": "example-test-env", "validation_layer": "environment"},
  "baseline": {"spec": "sha256:...", "cases": "sha256:..."},
  "scope": ["TC-028"],
  "cases": [{
    "id": "TC-028",
    "mode": "human_ai",
    "boundary": {"real": ["upstream", "downstream"], "mock": []},
    "data_refs": ["S-01"],
    "expected_assertions": ["TC-028-A1"],
    "assertions": [{
      "id": "TC-028-A1",
      "status": "not_run",
      "expected": "已确认预期值",
      "actual": null,
      "evidence": []
    }],
    "human_review": {
      "required": true,
      "required_assertions": ["TC-028-A1"],
      "status": "pending",
      "checked_assertions": [],
      "reviewer": "",
      "reviewed_at": "",
      "evidence": []
    }
  }]
}
```

- `scope` 为本轮选定批次的全部 `TC`（缺结果项由汇总器计 `not_run`）；`expected_assertions` 来自已确认 `qa/test-cases.md`（兼容 `qa/cases.md`）。
- `mode` 取 `ai / human_ai / human`；团队模式 `target` 同时携带已交接角色 `versions`；`passed` 断言的 `actual` 与脱敏 `evidence` 路径不得缺省。
- `human_review.required` 为布尔值：`true` 时 `required_assertions` 非空且属必查断言，复验 `passed/failed` 须填真实 `reviewer / reviewed_at / checked_assertions / evidence`（`passed` 须全覆盖 `required_assertions`）；`false` 时 `status:"not_required"` 并附 `reason`。

运行前从已确认用例导出并固定独立 `manifest.json`（不需要人工复验时填 `{"required": false}`）：

```json
{
  "schema_version": "1.0",
  "manifest_id": "format-example-manifest",
  "baseline": {"spec": "sha256:...", "cases": "sha256:..."},
  "scope": ["TC-028"],
  "cases": [{
    "id": "TC-028",
    "expected_assertions": ["TC-028-A1"],
    "human_review": {"required": true, "required_assertions": ["TC-028-A1"]}
  }]
}
```

## 汇总与状态派生规则（`summarize_results.py`）

```bash
python3 <skills_dir>/qa-scenario-automation/scripts/summarize_results.py \
  /absolute/path/to/run.json --manifest /absolute/path/to/manifest.json
```

退出码：`2` 结构或清单不匹配错误，`0` 结构校验完成（退出码 `0` 仅代表 JSON 合法，CI 须检查派生结果；不传 `--manifest` 时标 `baseline_check="not_checked"`，匹配时为 `matched_manifest`）。单条 `TC` 按以下优先级派生（同时保留全部未完成原因；人工与 AI 结论冲突时派生 `failed`；参数化/重复实例须按全部必查实例聚合后再汇总）：

| 优先级 | 条件 | 派生结果 |
|---|---|---|
| 1 | 任一必查断言 `failed` 或人工复验 `failed` | `failed` |
| 2 | 存在必查断言 `blocked` | `blocked` |
| 3 | 必查断言漏记/`not_run`，或 `TC` 无记录 | `not_run` |
| 4 | 必查断言 `inconclusive`，或 `passed` 缺 `actual`/`evidence`，或复验 `passed` 未覆盖要求 | `needs_review` |
| 5 | 必查断言全 `passed` 且证据齐全，但人工复验 `pending` | `pending_human` |
| 6 | 必查断言与适用人工复验全部通过 | `passed` |
