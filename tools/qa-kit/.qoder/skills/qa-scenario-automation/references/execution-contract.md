# 执行与结果契约

此契约用于记录与汇总。业务步骤/预期由 TC 维护，验证策略与测试工作由 qa/plan.md、qa/tasks.md 维护，产品实现与提供能力由研发 plan/tasks 维护；运行报告不重复维护计划。

跨仓的主计划分别由对应研发维护，业务口径、契约和联调责任共同对齐。用限定 feature/角色的引用区分任务；本 JSON 的 TC 指当前测试基线，不用它混合不同仓的同名任务 ID。

## 状态与确认

| 对象 | 状态/依据 | 由谁确认 |
|---|---|---|
| 用例设计 C1 | 草案 / 待确认 / 已确认；业务及必需断言基线 | 产品决定口径，研发确认限制，测试审核设计 |
| 自动化实现 | 未实现 / 已实现未运行 / 入口已校验；关联 QAT 或保留的原建设主任务 | 测试开发/研发按任务交付 |
| 执行条件 C2 | 计划中 / 部分就绪 / 指定范围已就绪；版本、自测、工具、数据证据 | 研发交接，测试确认实际可测范围 |
| 断言与运行 | passed / failed / not_run / blocked / inconclusive | 实际 runner/工具取证，测试核验 |
| 人工复验 | not_required / pending / passed / failed；范围与证据 | 指定人员实际复验 |
| 结果确认 C3 | 未确认 / 指定范围已确认；实际结论及残余风险 | 测试确认；发布由既有责任人决定 |

已有字段含义混杂时保留历史，说明待澄清，不凭旧“通过”生成 C1/C3 或人工复验记录。

## 用例需要的最小执行信息

每个 TC 关联固定的必需断言 ID、业务依据、真实/Mock 边界、数据和完成信号、证据要求、复验触发条件及指定复验断言。默认验收预期均为必需；可选观察项另列，不能事后降级失败断言。

人工步骤可仅包含上游造数/同步触发/受限账号提供，随后交回 AI 验证下游 API、UI 和文件。要求复验时人员独立核对指定源数据、断言或结果，不必重复全部操作。

需要产品答复的口径交 qa-spec-review/clarify；脚本、账号、故障注入、上游配合、CI 等验证工作由 QA tasks 承接，产品能力引用研发任务。没有真实外部编号时使用明确 EXT 待办，不能编造 T ID。可在 run 附 QAT 引用，任务完成与用例结果分别判断。

## 运行记录与保留

优先适配已有平台的结构化报告；转换为此 JSON 时保留原始报告引用。保存为当前 feature 的 `qa/runs/<run-id>/run.json`；汇总入口为 `qa/report.md`，旧需求沿用其已有结果文件。

下面是**格式示例，不是实际执行结果**。单个用例为便于展示只含一个必需断言；实际清单必须覆盖 C1 基线的全部预期。

```json
{
  "schema_version": "1.0",
  "run_id": "format-example-only",
  "target": {"build": "example-build", "environment": "example-test-env"},
  "baseline": {"spec": "example-spec-version", "cases": "example-case-version"},
  "scope": ["TC-028"],
  "cases": [{
    "id": "TC-028",
    "mode": "human_ai",
    "boundary": {"real": ["upstream", "downstream"], "mock": []},
    "data_refs": ["isolated-example-data"],
    "expected_assertions": ["TC-028-A1"],
    "assertions": [{
      "id": "TC-028-A1",
      "status": "not_run",
      "expected": "已确认预期的引用或实际值",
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

- `scope` 来自本轮明确选定的 TC 范围，不能只列已成功的用例。范围内没结果的 TC 由脚本计为 not_run。
- `expected_assertions` 来自已确认用例（`qa/cases.md` 的必查断言），不能从本次已执行断言反推。可用下面的独立 manifest 核对清单；它仍不能证明 C1 本身设计完整或有人实际签字。
- `mode` 为 `ai` / `human_ai` / `human`。`boundary.real/mock` 和 `data_refs` 均为字符串列表，Mock 使用写明具体依赖。
- 自有HTTP执行器要求显式`target.validation_layer`，团队原始运行同时携带实际`target.versions`，含义遵循团队固定协议。HTTP调用成功不证明上下游都真实，离线注入transport不得产出environment结论；能力声明及版本仍须C2材料核对。
- 断言 `status` 为 `passed` / `failed` / `not_run` / `blocked` / `inconclusive`。`expected` 和 `actual` 可用 JSON 值；未执行时 actual 可为 null，passed 的 actual 不得缺省。
- `evidence` 是实际文件路径、可访问报告/日志链接或 runner 产物引用，不存账号密钥/令牌。引用存在及格式合理仍须核验内容和归属。
- `human_review.required` 必须为布尔值。为 true 时 `required_assertions` 非空且属于必需断言，status 为 pending/passed/failed；为 false 时 status 为 not_required，并提供 `reason` 说明依据。
- 复验 passed/failed 记录实际 reviewer、reviewed_at、checked_assertions 和 evidence；passed 必须覆盖 required_assertions。复验人员/时间来自真实记录，不由 AI 编造。
- 可附缺陷 ID、原始报告、服务版本、时间和前次运行 ID。每次复测/重试保留独立 run_id；缺陷去重不改变用例结果。
- 约定范围外/书面豁免单独在汇总列出责任人、理由及风险，不能写成 passed；本脚本不处理自动豁免。

## 聚合规则与工具

独立执行清单由已确认用例导出并保留版本，在运行前固定，不能为了汇总通过改成运行中成功的子集。例子仍为格式样例：

```json
{
  "schema_version": "1.0",
  "manifest_id": "format-example-manifest",
  "baseline": {"spec": "example-spec-version", "cases": "example-case-version"},
  "scope": ["TC-028"],
  "cases": [{
    "id": "TC-028",
    "expected_assertions": ["TC-028-A1"],
    "human_review": {"required": true, "required_assertions": ["TC-028-A1"]}
  }]
}
```

manifest 核对本轮范围、spec/用例版本、必需断言 ID、人工复验要求及范围；不逐值比对 expected/actual，不证明清单的业务覆盖或内容真实性。为 false 的复验要求用 `{"required": false}`，依据仍保留在用例中。

```bash
python3 <skills_dir>/qa-scenario-automation/scripts/summarize_results.py /absolute/path/to/run.json --manifest /absolute/path/to/manifest.json
```

工具使用 Python 标准库，输出 JSON 统计与每条 TC 的派生状态。结构错误返回退出码 2；结构有效返回 0，**退出码 0 不代表测试通过**，CI 需显式判断结果且遵循项目门禁。

兼容不传 manifest 的原有调用，但输出 `baseline_check=not_checked` 与警告；这种结果不能宣称已核对独立基线。匹配时为 `matched_manifest`，仍不代表验收/发布批准。

| 顺序 | 条件 | 派生结果 |
|---|---|---|
| 1 | 任一必需断言 failed 或人工复验 failed | failed |
| 2 | 必需断言 blocked | blocked |
| 3 | 必需断言漏记/not_run，或 TC 没有结果记录 | not_run |
| 4 | 必需断言 inconclusive；或 passed 缺实际值/证据；或复验 passed 未覆盖要求 | needs_review |
| 5 | 必需断言全 passed 且证据引用齐全，要求的人工复验 pending | pending_human：AI 执行通过，待人工复验（人工主导时为执行通过待复验） |
| 6 | 必需断言及适用的人工复验满足记录要求 | passed：本次执行记录通过 |

统计从一份记录生成，不能手改头部总数覆盖真实状态。工具识别遗漏的计划断言，但不访问服务、不运行用例、不读取证据内容，不证明复验真实发生，也不签署 C1/C2/C3 或批准发布。needs_review、not_run、blocked、pending_human 均不计为通过。

失败优先级不会丢弃其他未完成状态：每条 TC 输出全部问题原因及未完成断言 ID。人工与 AI 结论冲突时保留原 AI 断言，最终派生失败并记录差异。

同一 TC 的参数化/并发/重复实例保留在真实 runner 报告中，转换为汇总前按确认规则聚合全部必需实例，不能只保留最后一次通过。此工具不计算负载分位、实际样本覆盖或清理状态；这些证据另行核验，断言记录通过不能代替它们。

修改汇总器后可运行合成记录回归：`python3 -B -m unittest discover -s <skills_dir>/qa-scenario-automation/scripts -p 'test_*.py'`。这些检查不连接产品环境，不是医保码用例执行证据。
