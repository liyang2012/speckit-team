---
name: qa-scenario-automation
description: 按 qa/plan.md 的批次与门禁 D-xx、qa/data-model.md 的数据配方 S-xx 落实准备（写入 qa/verification/preparation.md），按 qa/test-cases.md 使用已有工具执行采证、核验结果并诊断异常，按需沉淀复跑脚本，结果写入 qa/verification/runs/ 下的运行目录、qa/verification/test-results.json 和 qa/verification/test-report.md。用于“准备依赖和数据”“造测试数据”“生成接口脚本”“场景自动化”“AI执行测试”“运行用例”“核验结果”“排查脚本/接口异常”；不替人员确认。
---
# 数据准备与场景执行

按选定任务工作，复用本需求已有调查、数据定义和准备记录。业务预期来自确认的规格及独立源数据；接口当前返回、源码现状和页面截图不能自行定义正确结果。

| 当前任务 | 读取与产物 |
|---|---|
| prepare：找数、核条件、构建适配器 | [准备](references/prepare.md) → `qa/verification/preparation.md` |
| run：正式首跑或复跑 | [执行](references/run.md) → `qa/verification/runs/<run-id>/` |
| verify / report：核验与汇总 | [结果核验](references/verify.md) → 固定 JSON 与测试报告 |
| diagnose：定位异常 | [诊断](references/diagnostics-and-nonfunctional.md)，读取相关原始请求、样本及代码路径 |

只读取当前模式和所选 TC/D/S/R。缺少入口、样本或能力时先完成授权范围内的定位与存量筛选，再一次列出实际缺口；不要求用户挑代码行或编写选择器。已有登录、确认和样本证据仍有效时沿用。

首次可以使用已有工具执行；稳定路径优先复用脚本。API/文件字段精确比较用程序；页面只做需要实际页面观察的动作，同一轮同一身份的有效观察可承接多个断言。按 [执行适配](references/automation-adapters.md) 使用已有 HTTP/合成数据工具，按 [固定脚本与批量页面](references/fixed-script-execution.md) 复用组件。

按访问渠道分别核权：数据库只读仅允许查询该库，不否定另行获准的页面/接口创建能力，也不能据此推定已获写入授权。真实造数核对字段持有方和副作用，修改已有数据记录必要原值，新建数据记录对象标识及清理方式。Mock 与真实链路分开。每轮使用新目录，保留失败、阻塞和未测；脚本不代签 C1/C2/C3。团队边界见 [团队适配](../qa-plan/references/speckit-team.md)。独立产出记录按 [技能证据](../qa-spec-review/references/run-evidence.md)，团队运行复用原记录。

## 提测准备与真实结果

按 [准备](references/prepare.md) 核对本批实际条件，在现有 preparation 中集中记录缺口及影响范围。按 [研发证据复用](../qa-plan/references/cross-role-planning.md#研发自测证据如何复用) 处理自测材料，不把缺报告等同于产品缺陷或所有测试不可执行。

交付按 [结果核验](references/verify.md) 对齐实际执行、证据及缺陷状态；仅对实际版本与已验证范围下结论，不用任务勾选或研发自测代替 QA 实测。
