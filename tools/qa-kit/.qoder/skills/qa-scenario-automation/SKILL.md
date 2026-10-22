---
name: qa-scenario-automation
description: 按 qa/plan.md 的批次与门禁 D-xx、qa/data-model.md 的数据配方 S-xx 落实准备（写入 qa/verification/preparation.md），按 qa/test-cases.md 实现脚本、执行采证、核验结果并诊断异常，结果写入 qa/verification/runs/ 下的运行目录、qa/verification/test-results.json 和 qa/verification/test-report.md。用于“准备依赖和数据”“造测试数据”“生成接口脚本”“场景自动化”“AI执行测试”“运行用例”“核验结果”“排查脚本/接口异常”；不替人员确认。
---

# qa-scenario-automation：数据准备、场景执行与结果核验

只有仓库、数据库和知识库读权限时，按 [只读调查与样本准备](../qa-spec-review/references/readonly-discovery.md) 直接读取 `qa/research.md`（`R-xx`）的代码表字段事实与 `qa/data-model.md`（`S-xx`）的筛数 SQL / 造数配方，筛选并重查存量样本。无写权限不执行库内造数；跨服务缺状态时按 `qa/data-model.md` 的《上游数据准备请求单》跟进提供方，继续不依赖它的范围。

首跑按 [产物内容收敛](../qa-plan/references/output-review.md) 核对所选 Case 的实际入口、身份、样本和独立预期，一次说明可执行范围及具体缺口；Agent 先完成定位、存量筛选和样本绑定，不到页面后反复索取选择器或猜数据。

生成脚本配置、合成样本或适配接口时读取 [数据与执行适配](references/automation-adapters.md)：自带 `data_catalog.py`（结合知识库真实业务语料生成有界合成输入）、`api_scenarios.py draft/check/run`（生成 Case 关联配置、校验独立清单并执行只读 HTTP 查询）。正式产出或试点量化按 [Codex 调用与执行证据](../qa-spec-review/references/run-evidence.md) 记录。

## speckit-team 接入与统一产物路径

先读 [团队模式适配](../qa-plan/references/speckit-team.md)。根据任务选择 `prepare / implement / run / verify / diagnose`，统一维护以下规范产物（不再导出多版外部 `dist/` 离线工单包；历史需求的 `qa/cases.md` 与 `qa/runs/` 保持只读兼容）：

| 产物路径 | 对应模板 / 协议 | 产生阶段与职责 |
|---|---|---|
| `qa/verification/preparation.md` | `.specify/templates/qa-data-preparation-template.md` | `prepare`：按 `qa/data-model.md`（`S-xx`）绑定真实商品 ID、源值快照、部署版本与 `D-xx` 就绪状态（不改动 `plan/data-model` 基线） |
| `qa/verification/runs/<run-id>/` | `.specify/templates/qa-run-template.md` + [执行与结果契约](references/execution-contract.md) | `run`：存放批次独立清单 `manifest.json`、逐断言结果 `run.json`、`run.md` 及 `evidence/`（每次执行/复测新建目录） |
| `qa/verification/test-results.json` | 团队适配中实际 `<team-runtime>/qa-results-protocol.md` | `verify`（汇总任务）：从原始 `run.json` 与 `manifest.json` 投影生成的团队固定交换记录 |
| `qa/verification/test-report.md` | `.specify/templates/qa-report-template.md` | `report`：经 `qa_results.py` 与 `summarize_results.py --manifest` 强校验后输出的测试报告 |

实际准备、变更复评、带副作用执行或跨轮报告时，按阶段读 [材料、准备与证据衔接](../qa-plan/references/evidence-and-invalidation.md)、[结合代码的核验](../qa-spec-review/references/code-grounded-review.md)、[固定脚本执行](references/fixed-script-execution.md) 及 [诊断与非功能验证](references/diagnostics-and-nonfunctional.md)。

## prepare：按 `qa/data-model.md` 落实样本绑定与门禁核对

继续或重启时先按 [当前准备更新](../qa-plan/references/evidence-and-invalidation.md#继续已有需求时先更新当前准备) 与 [跨技能证据承接](../qa-spec-review/references/evidence-handoff.md) 收敛旧记录，并按 [研发交付与验证对应关系](../qa-plan/references/cross-role-planning.md) 核对所选批次的交付版本与自测边界：

1. 读取 `qa/plan.md`、`qa/research.md`、`qa/data-model.md`、`qa/tasks.md`、`qa/test-cases.md` 和对应研发交付。
2. **核对门禁依赖（`D-xx`）与制品版本**：逐项按 `qa/plan.md` 的“就绪信号”实际检查环境、版本、账号权限与上游能力，写入 `qa/verification/preparation.md`。
3. **执行数据准备与样本绑定（`S-xx`）**：
   - **存量筛选**：执行 `qa/data-model.md` 中的有界只读筛选 SQL，记录查到的真实样本 ID、源表字段快照和查询时间，按“确认 `spec.md` + `qa/research.md` 知识库规则”算出独立正确预期，并在被测入口核实当前账号可见性；
   - **业务造数**：存量无对应状态时，按 `qa/data-model.md` 的业务入口步骤（Playbook）在已授权页面/API 构造，保存返回对象、生效信号、原值和恢复方式；
   - **上游申请**：跨服务缺数据时，核对 `qa/data-model.md` 的《上游数据准备请求单》完成状态，未就绪只阻塞对应分支；
   - **合成/Mock**：用 `data_catalog.py` 生成边界样本，显式标明 `mock/synthetic` 隔离层。
4. **试跑执行能力**：试跑本批所需的 CLI/API、只读数据库或浏览器/文件入口，区分实际可执行与未试跑，供人员确认 `C2`。

## implement：复用或沉淀稳定脚本

没有现成脚本时，优先在既有授权与 `C2` 准入内由 Agent 使用可用工具（CLI/API 或 IDE 浏览器）按 `qa/test-cases.md` 直接首跑采证；跑通后再将稳定且有复跑价值的路径沉淀为固定脚本：

1. 按 `qa/tasks.md` 选定任务（`Txxx`）实现或更新脚本，关联稳定 `TC-xxx / A1` 编号与 `qa/verification/preparation.md` 的绑定参数，不重写第二套业务预期。
2. 过滤、排序、权限、字符串和导出文件必须用程序断言实际值/范围/文件内容；截图仅作辅助证据。
3. 明确初始化、隔离、可重复执行与清理；输出脚本路径、验证状态及维护方式。

## run：生成独立清单、执行采证并留痕

1. **生成批次独立清单**：在已登记 `C1` 的前提下，按团队适配定位实际 `<team-runtime>/qa_results.py`，生成 `qa/verification/runs/<run-id>/manifest.json`，锁定 `spec.md` 与 `qa/test-cases.md` 的 SHA256 基线及必查断言范围。
2. **真实执行与逐断言记录**：无论通过无界面 CLI/API 执行器还是 IDE 浏览器交互执行，均在 `qa/verification/runs/<run-id>/` 下生成符合 [执行与结果契约](references/execution-contract.md) 的 `run.json`、`run.md` 与 `evidence/`。中断或阻塞的断言如实记为 `not_run` 或 `blocked`，严禁删断言、改预期或跳过失败凑通过。
3. **失败分类与副作用清理**：失败分类为产品、脚本、环境/数据、待核实；涉及造数或导出任务创建的操作按约定清理并记录恢复证据。

## verify：汇总校验、结果投影与报告

1. 使用 [汇总脚本](scripts/summarize_results.py) 强校验原始运行与独立清单：
   ```bash
   python3 <skills_dir>/qa-scenario-automation/scripts/summarize_results.py \
     specs/<feature>/qa/verification/runs/<run-id>/run.json \
     --manifest specs/<feature>/qa/verification/runs/<run-id>/manifest.json
   ```
2. 核对必要的人工复验记录（`human_review`）：AI 断言通过但必需人工复验未完成时为 `pending_human`，在团队 `test-results.json` 中保守映射为 `blocked`，不得映射为 `passed`。
3. 在授权的汇总任务中使用 `qa_results.py --export-team-results` 一键导出 `qa/verification/test-results.json`（含 `execution.run`、`execution.manifest`、`execution.batches` 及 `<TC-ID>:<FR-ID>` 映射），再由团队 `report` 阶段校验并输出 `qa/verification/test-report.md`。由真实人员完成 `C3` 结论。

## diagnose：以证据缩小异常根因

独立诊断不要求先有完整 plan；读取原始请求、响应、脚本、日志及 `qa/research.md` 的代码路径，按“业务基线 → 请求与身份 → 数据条件 → 脚本状态 → 实际调用链 → 服务与负载”用最小对照缩小原因。未证实根因前分列已观察事实与待取证项。

## 调用示例

- “使用 qa-scenario-automation prepare，按 `qa/data-model.md` 筛选并绑定 B1 样本，核对版本与 D-xx 就绪状态，更新 `qa/verification/preparation.md`。”
- “使用 qa-scenario-automation run，为 B1 生成独立 `manifest.json`，在已确认环境执行所选 TC 并写入 `qa/verification/runs/<run-id>/`。”
- “使用 qa-scenario-automation verify，用 `summarize_results.py --manifest` 核验本轮运行，生成 `qa/verification/test-results.json`。”
