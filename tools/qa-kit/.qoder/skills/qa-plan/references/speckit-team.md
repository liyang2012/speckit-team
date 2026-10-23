# QA Kit 与团队入口

QA Kit 独立维护技能和模板，团队通过 `.specify/team-assets.json` 加载固定版本的项目副本。当前阶段和选定任务决定工作范围；技能不授予额外访问或写入权限。

- 团队运行目录优先为当前项目 `.specify/extensions/team/`；仅源码开发项目可使用实际存在的 `tools/speckit-team/`。先定位真实入口，`qa_results.py` 和结果协议均从该目录读取。
- 正式 Plan、Task、Case 分别使用 `qa/plan.md`、`qa/tasks.md`、`qa/test-cases.md`。调查/数据定义为 `qa/research.md`、`qa/data-model.md`；动态样本与状态写 `qa/verification/preparation.md`；运行证据写 `qa/verification/runs/<run-id>/`。历史路径只读兼容。
- 新 QA 任务在单行中增加 `类型=design/prepare/run/verify` 之一：设计、准备（含脚本建设）、执行、汇总。此标记仅用于按需加载，授权及准入继续按既有门禁判断。混合任务加载所需内容的并集；旧任务或未知类型保留完整上下文。
- implement 不改已评审的 plan/research/data-model/governance；纯动态绑定不触发重新规划。review 只写指定评审报告；report 只汇总固定输入。范围/规则改变才回相应阶段。
- C1 确认用例预期，C2 确认本批执行条件，C3 确认结论，沿用真实人员决定；不补签、不反复要求仍有效的确认。缺条件仅影响相关范围。
- 安装、生成、观察、正式验证分别记录。研发复用不计入 QA 实测；失败/未测/待复核保留原始证据，不通过缩减清单消除。

任务行格式、完整阶段表及清单/报告命令按需读取 [团队阶段细则](team-stages.md)。团队入口是唯一阶段记录，不再生成独立技能调用台账。单独调用 QA 技能可做评审、设计和调查；正式团队清单与结果投影需要实际 team 适配器。
