---
name: qa-scenario-automation
description: 按 qa/plan.md 的 D-xx 与 qa/data-model.md 的 S-xx 准备依赖和样本（qa/verification/preparation.md），按 qa/test-cases.md 执行采证、核验结果并诊断异常，结果写入 qa/verification/runs/、test-results.json 与 test-report.md。用于“准备依赖和数据”“造测试数据”“接口脚本”“场景自动化”“AI执行测试”“核验结果”“排查脚本/接口异常”；不替人员确认。
---
# 数据准备与场景执行

先读 [公共规则](../qa-plan/references/common-rules.md) 与 [团队适配](../qa-plan/references/speckit-team.md)，再只读取当前模式和所选 TC/D/S/R，复用本需求已有调查、数据定义和准备记录。

| 当前任务 | 必读 | 产物 |
|---|---|---|
| prepare：找数、核条件、构建适配器 | [准备](references/prepare.md) | `qa/verification/preparation.md` |
| run：正式首跑或复跑 | [执行](references/run.md) | `qa/verification/runs/<run-id>/` |
| verify / report：核验与汇总 | [结果核验](references/verify.md) | 固定 JSON 与测试报告 |
| diagnose：定位异常 | [诊断](references/diagnostics-and-nonfunctional.md) | 相关原始请求、样本及代码路径 |

按需再读：选择数据方法或使用 HTTP/合成工具读 [执行适配](references/automation-adapters.md)；脚本沉淀、批量页面读 [固定脚本与批量页面](references/fixed-script-execution.md)；独立模式清单读 [执行契约](references/execution-contract.md)；研发自测材料按 [研发证据复用](../qa-plan/references/cross-role-planning.md#研发自测证据如何复用)。独立产出记录按 [技能证据](../qa-spec-review/references/run-evidence.md)，团队运行复用入口记录。

## 执行要点

- 缺入口、样本或能力时，先在授权范围内定位和有界筛选，再一次列出实际缺口；不要求用户挑代码行或写选择器。
- 首跑可直接用已有工具；稳定路径优先复用脚本。API/文件字段精确比较交给程序；页面只做必须实际观察的动作，同一轮同一身份的有效观察可承接多个断言。
- 真实造数前核对字段持有方和副作用，记录原值或新建对象标识及清理方式；复用浏览器先锁目标域名与身份，单次脚本异常先记待核实并经只读复核后再定性产品缺陷；每轮新目录，脚本不代签 C1/C2/C3。
- 提测准备在现有 preparation 集中记录缺口及影响范围，缺研发报告不等同于产品缺陷或全部不可测。交付只对实际版本与已验证范围下结论。
