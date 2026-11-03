# speckit-team 团队模式规范与阶段衔接

`<team-runtime>` 指项目 `.specify/extensions/team`（仅源码仓回退 `tools/speckit-team`）；升级 `qa-kit` 与升级 `team` 互不覆盖。对历史 `qa/cases.md` 与 `QAT` 编号保持只读兼容，不自动迁移旧结果。

## 阶段职责与标准产物

完整顺序：PRD → `speckit-specify` → `qa-spec-review`（调查、提澄清与 `checklists/` 阻塞项）→ `speckit-clarify` 回写真实答复 → `team contracts` / `accept-contracts` → 三方 `plan` → `tasks` → `review` → `implement` → `report`。

| 阶段 | 注入技能与模板 | 唯一规范产物与边界 |
|---|---|---|
| `team contracts` / `team review` | `qa-spec-review` | 核对契约、调用链、跨服务字段归属与可测性；`review` 只写入口指定评审报告 |
| `qa plan` | `qa-plan` + 三份计划模板 | `qa/plan.md`（范围、风险、批次 `Bn`、前置 `D-xx`）、`qa/research.md`（`R-xx`）、`qa/data-model.md`（`S-xx`）；严格模式含 `qa/governance.json` |
| `qa tasks` | `qa-plan` + `qa-tasks` 模板 | `qa/tasks.md`：严格单行格式 `T001 [B1] 负责人=qa`，按 `design → prepare → run → verify` 收敛 |
| `qa review` | `qa-plan` + `qa-design` | 审查职责边界、覆盖安排、数据配方、独立预期与确认点；只写指定 `review.md/json` |
| `qa implement` | `qa-design` + `qa-scenario-automation` | 1. `design` → `qa/test-cases.md`（业务正文 + 文末 `## 关联索引`）与 `qa/coverage.md`；<br>2. `prepare` → `qa/verification/preparation.md`（真实样本 ID、源值快照与版本）；<br>3. `run` → `qa/verification/runs/<run-id>/{manifest.json,run.json,run.md,evidence/}`；<br>4. `verify` → `qa/verification/test-results.json` |
| `qa converge` | `qa-plan` + `qa-scenario-automation` | 只追加未完成工作任务，不重写既有任务正文 |
| `qa report` | `qa-scenario-automation` + `qa_results.py` | 只读 `test-results.json`、原始运行与 `manifest.json`，输出 `qa/verification/test-report.md` |

## 任务、确认与结果协议

1. **任务单行格式**：每行恰好一个 `负责人=qa`，任务依赖带角色前缀（`qa:T001`、`backend:T002`、`frontend:T003`），外部事项写 `EXT:` 及提供方：
   ```text
   - [ ] T001 [B1] 负责人=qa 类型=run 目标=按B1范围执行接口与页面验证；文件=qa/verification/runs/；依赖=qa:T002, backend:T003, D-01, S-01；验证=独立manifest与summarize_results核验；证据=qa/verification/runs/<run-id>/；完成条件=所选TC必查断言与证据完整落盘
   ```
2. **人员确认（C1 / C2 / C3）**：`C1` 记录于 `qa/test-cases.md` 头部 `已确认（姓名，YYYY-MM-DD）`；`C1/C2/C3` 不混入 `D-xx`，AI review 与 `approval.json` 不代替 C1/C2/C3。
3. **原始运行与团队报告强校验（`assertion_manifest`）**：
   - 执行前由 `<team-runtime>/qa_results.py` 从已登记 `C1` 的 `qa/test-cases.md` 生成批次 `manifest.json`；
   - 执行产出断言级 `run.json` 落入 `qa/verification/runs/<run-id>/`（不导出外部 `dist/` 工单包）；
   - 汇总任务运行：
     ```bash
     python3 -B <team-runtime>/qa_results.py <feature> \
       --run qa/verification/runs/<run-id>/run.json \
       --manifest qa/verification/runs/<run-id>/manifest.json \
       --assessment qa/verification/assessment.json \
       --export-team-results qa/verification/test-results.json
     ```
     `<feature>` 为位置参数，其余路径相对该目录；`assessment.json` 记录真实缺陷、回归与风险接受；必查断言及必要人工复验全通过才映射 `passed`，`needs_review / pending_human / inconclusive` 映射 `blocked`，多需求用例自动展开为 `<TC-ID>:<FR-ID>`；
   - `report` 入口调用 `qa_results.py` 与 `summarize_results.py --manifest` 强校验基线哈希、批次范围、断言与版本投影，遵循 `<team-runtime>/qa-results-protocol.md`。
