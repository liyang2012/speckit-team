# speckit-team 团队模式规范与阶段衔接

QA 能力由独立 `qa-kit` 包提供，项目中的 `.qoder/skills/qa-*` 与 QA 模板是安装副本；`speckit-team` 通过 `.specify/team-assets.json` 加载这些资产，负责阶段调度、门禁与团队结果协议。升级 QA Kit 不安装或升级 team，升级 team 不覆盖项目 QA 技能。

先按本次任务检查是否使用团队入口。团队模式读取项目中实际存在的 `.specify/extensions/team/run.py`，仅在源码开发项目中才回退到 `tools/speckit-team/run.py`；下文 `<team-runtime>` 指该入口所在目录。团队清单/结果适配器是 `<team-runtime>/qa_results.py`，固定协议是同目录 `qa-results-protocol.md`，不要假设每个目标项目都有 `tools/speckit-team/` 源码。

单独调用 QA 技能可完成需求评审、计划、用例、数据调查及诊断，沿用相同产物路径和编号。当前团队 manifest 生成与固定结果投影仍依赖上述适配器；未安装时明确这一具体缺口，不自行复制整套 team、不伪造阶段回执。对历史 `qa/cases.md` 或 `QAT` 编号保持只读兼容，不自动迁移历史结果。

## 阶段职责与标准产物

完整顺序：PRD → `speckit-specify` → `qa-spec-review`（独立理解、知识库与代码调查、提澄清及 `checklists/` 阻塞项）→ `speckit-clarify` 写真实答复 → `team contracts` 与 `accept-contracts` → 三方 `plan` → `tasks` → `review` → `implement` → `report`。

| 阶段 | 注入技能与模板 | 唯一规范产物与边界 |
|---|---|---|
| `team contracts` / `team review` | `qa-spec-review` | 核对契约、代码调用链、跨服务字段归属与可测性；`review` 只写入口指定评审报告 |
| `qa plan` | `qa-plan` + `qa-plan/research/data-model` 模板 | 产出三件套：`qa/plan.md`（范围、风险、批次 `B`、门禁前置 `D-xx`）、`qa/research.md`（代码/知识库/表结构事实 `R-xx`）、`qa/data-model.md`（测试数据定义与筛数/造数配方 `S-xx`）；严格模式含 `qa/governance.json` |
| `qa tasks` | `qa-plan` + `qa-tasks` 模板 | 产出 `qa/tasks.md`：严格单行格式 `T001 [B1] 负责人=qa`，按 `[设计] → [准备] → [批次执行] → [汇总]` 收敛工作 |
| `qa review` | `qa-plan` + `qa-design` | 审查职责边界、覆盖安排、数据配方、独立预期与人工确认点；只写指定 `review.md/json` |
| `qa implement` | `qa-design` + `qa-scenario-automation` | 按所选任务执行：<br>1. **设计任务** → `qa/test-cases.md`（纯业务正文 + 文末 `## 关联索引` 表）及 `qa/coverage.md`；<br>2. **准备任务** → 按 `qa/data-model.md` 筛数/造数，将绑定的真实样本 ID、源值快照与版本写入 `qa/verification/preparation.md`；<br>3. **执行任务** → 无界面 CLI/API 或 IDE 浏览器执行，统一写入 `qa/verification/runs/<run-id>/{manifest.json,run.json,run.md,evidence/}`；<br>4. **汇总任务** → 生成固定交换记录 `qa/verification/test-results.json` |
| `qa converge` | `qa-plan` + `qa-scenario-automation` | 只追加实际未完成工作的任务，不重写既有任务正文 |
| `qa report` | `qa-scenario-automation` + `qa_results.py` 强校验 | 只读 `test-results.json`、原始运行与 `manifest.json`，输出 `qa/verification/test-report.md` |

团队 `plan / research / data-model / governance / tasks` 定义绑定已评审基线。`implement` 阶段不修改它们（动态样本 ID、就绪状态与运行结果全部写 `qa/verification/`）；若需改变测试策略、批次或数据定义，回到 `plan / tasks` 并重新 `review`。

## 任务、确认与结果协议

1. **任务格式**：统一使用 `T001`，每行恰好一个 `负责人=qa`，任务依赖带角色前缀（`qa:T001`、`backend:T002`、`frontend:T003`）；`D-xx / S-xx` 是前置与数据条件，外部事项写 `EXT:` 及提供方：
   ```text
   - [ ] T001 [B1] 负责人=qa 类型=run 目标=按B1范围执行接口与页面验证；文件=qa/verification/runs/；依赖=qa:T002, backend:T003, D-01, S-01；验证=独立manifest与summarize_results核验；证据=qa/verification/runs/<run-id>/；完成条件=所选TC必查断言与证据完整落盘
   ```
2. **人员确认（C1 / C2 / C3）**：
   - `C1`（确认用例与预期，记录于 `qa/test-cases.md` 头部 `已确认（姓名，YYYY-MM-DD）`）、`C2`（确认批次版本、环境与数据就绪）、`C3`（确认结果与残余风险）均只记录真实人员决定，不混入 `D-xx`，AI review 与接口 `approval.json` 不代替 C1/C2/C3。
3. **原始运行与团队报告强校验（`assertion_manifest`）**：
   - 执行前由 `qa_results.py` 从已登记 `C1` 的 `qa/test-cases.md`（支持文末 `## 关联索引` 表及旧行内格式）生成批次 `manifest.json`；
   - 执行产出断言级 `run.json`（无论通过 CLI/API 还是 IDE 浏览器交互运行，均直接落入 `qa/verification/runs/<run-id>/`，不再导出外部多版 `dist/` 工单包）；
   - 汇总任务直接使用 `python3 -B .specify/extensions/team/qa_results.py <feature> --run qa/verification/runs/<run-id>/run.json --manifest qa/verification/runs/<run-id>/manifest.json --assessment qa/verification/assessment.json --export-team-results qa/verification/test-results.json` 导出 `qa/verification/test-results.json`（`<feature>` 为需求目录位置参数，其余路径相对于该目录；assessment 必须记录真实缺陷、回归与风险接受情况）（所有必查断言及必要人工复验通过才映射 `passed`；`needs_review / pending_human / inconclusive` 保守映射 `blocked`；多需求用例展开为 `<TC-ID>:<FR-ID>`，无需 AI 临时手写转换脚本）；
   - `report` 入口强制调用 `qa_results.py` 与 `summarize_results.py --manifest` 核验基线哈希、批次范围、断言与版本投影，读取实际 `<team-runtime>/qa-results-protocol.md`，不另维护一份协议副本。
