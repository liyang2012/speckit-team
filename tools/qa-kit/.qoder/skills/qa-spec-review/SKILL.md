---
name: qa-spec-review
description: 从测试视角评审产品 PRD/spec、前后端规格与契约、知识库（WeKnora）及源码，收敛旧疑问并提取产品澄清项、调查事实（R-xx）与测试数据依赖（S-xx）；交付后核验实现，业务确认后回写共享 spec。用于“需求评审”“结合后端输出评审”“多份spec对照”“产品待澄清”“知识库结合代码核验”“需求变更同步”；不代答业务规则，不替研发做实现 plan。
---

# qa-spec-review：需求审查、知识库/代码调查与回写

先读 [公共规则](../qa-plan/references/common-rules.md) 与 [团队适配](../qa-plan/references/speckit-team.md)，再按本次任务选读参考，不默认全量读取：

| 当前任务 / 场景 | 按需读取 | 产出与承接 |
|---|---|---|
| review：首次需求审查、提澄清 | 本文件；需查数据/规则时读 [只读调查](references/readonly-discovery.md) | 评审记录、产品待澄清、`checklists/` 阻塞项；事实承接 `R-xx / S-xx` |
| review：前后端交付包/多份规格综合评审 | [跨产物综合评审](references/cross-artifact-review.md) | 对照收敛旧问题，区分已解释待验证、研发补证与剩余产品决定 |
| review：存量改动、跨仓影响或交付后核验实现 | [需求与提交定位代码](references/requirement-code-discovery.md) → [代码核验](references/code-grounded-review.md) | 固定源码/变更证据（`capture_code_evidence.py`），核对符合性与间接影响 |
| backfill：业务答复或测试发现后回写 | 本文件 `backfill` 节 + [跨技能承接](references/evidence-handoff.md) | 回写 `spec.md` 并同步受影响的 QA 产物与确认状态 |

涉及知识库（WeKnora）或项目源码登记时读 [WeKnora 与源码接入](references/weknora-and-code.md)；独立正式产出需留存调用回执时按 [技能证据](references/run-evidence.md) 执行 `record_run.py`（团队模式复用入口记录）。

## 读取与调查尺度

1. 读取当前 feature 的 `spec.md`、澄清、可取得的 PRD/原型/契约及既有问题；`backfill` 另读现有 `qa/test-cases.md`（兼容历史 `qa/cases.md`）、`qa/plan.md`、`qa/data-model.md` 和运行证据。记录来源与版本，缺失材料如实标明；多仓材料冲突时列出双方依据，不默认本仓优先。
2. 调查规模按 [先判断调查是否必要](references/readonly-discovery.md#先判断调查是否必要) 收敛：先提取候选场景（“谁在什么业务条件下做什么操作、应得什么结果”），只调查会影响预期、数据获取或执行入口的未知项。
3. 涉及页面时，从截图、可访问页面或已读源码核对真实入口、对象、按钮和字段原词，区分现状与需求目标；缺新控件只影响首跑绑定，不阻塞业务设计。
4. 联动分工：**WeKnora 知识库**取业务字典、状态/效期口径与合法创建流程；**授权源码**顺 Controller→Service→Mapper 查表字段、关联键、`WHERE` 条件、字段持有方及受影响消费者（用 `locate_code.py` 定位、`capture_code_evidence.py` 留证，不让用户挑文件行号）；结果固化为 `qa/research.md`（`R-xx`）和 `qa/data-model.md`（`S-xx`，确需查库且表字段有依据时才写 SQL）。

## review：问题三类归口

每个问题记录：ID、类别（口径 / 研发事实 / 依赖 D / 数据 S）、出处、具体问题、建议答复角色、影响范围、状态。用户只要“产品待澄清”时，仅输出第 1 类（附最新条款、互斥选择/最小反例与责任人）：

1. **业务口径问题**（影响“预期是什么”）：由产品决定，真实答复交 `speckit-clarify` 回写 `spec.md`；阻塞实施的未决项同步登记 `checklists/`。
2. **研发事实与设计问题**（字段来源、调用条件、契约缺字段或方案冲突）：先查授权源码，查不到交研发补证或调整设计；已交付实现违背有效规格走缺陷修复复测，不改 `spec.md` 迎合实现。
3. **前置依赖与测试数据问题**（影响“怎么测、怎么拿数”）：环境版本/权限/上游能力归 `qa/plan.md`（`D-xx`）；筛数 SQL、业务造数、跨服务数据申请与合成配方归 `qa/data-model.md`（`S-xx`）。

## backfill：确认后回写

| 发现分类 | 处理规则 |
|---|---|
| 需求缺口或口径冲突 | 请业务责任人决定；已答复记录答复人、来源、日期后改条款，未答复标 `[NEEDS CLARIFICATION: …]` |
| 产品缺陷 | 记缺陷并跟进修复复测，不改 `spec.md` |
| 样本或环境状态变化 | 只更新 `qa/verification/preparation.md`；仅当 D/S 定义改变时交 `qa-plan` 按阶段更新 |
| 用例或脚本问题 | 修正对应受影响用例（重核相应 C1）或脚本，保留历史运行 |
| 跑通后的表字段与筛数/造数经验 | 整理至 `qa/research.md` 沉淀区，经业务确认后回写知识库复用 |

确认后只同步存在且受影响的下游文件；团队模式回到对应阶段入口更新，不在受限阶段越界修改。
