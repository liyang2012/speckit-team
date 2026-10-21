# speckit-team 0.4.0 门禁补充实施计划

本轮目标是补齐“当前角色与团队评审通过再实施、本轮提测前置任务完成、QA 必需或由调用者明确不适用”。本地 0.4.0 改造完成后，整体复核发现传递依赖遗漏、公开回归命令漏项及解析不一致，已补修；当前结论见[修复与自测](verification/gates-repair-results.md)、[独立复核](verification/gates-repair-code-review.md)及[离线演练](verification/gates-repair-rehearsal-results.json)。首轮[实施记录](verification/gates-implementation.md)、[114 项自测](verification/gates-self-test-results.md)和[独立审查](verification/gates-code-review.md)保留为历史。原 0.3.0 角色改造记录在 [PLAN.md](PLAN.md)。

后续整体审查补修项目治理输入、共享质量清单及汇总人工原文保护，当前新增边界结论见 [修复与自测](verification/review-inputs-repair-results.md)、[独立复核](verification/review-inputs-repair-code-review.md)及 [离线演练](verification/review-inputs-repair-rehearsal-results.json)；前述报告保留为对应修复范围的历史证据。

## 1. 默认行为与兼容

- 新需求默认 strict，QA 默认 required；缺少 QA 目录不能自动免除。
- 升级一次性保存现有需求目录的独立兼容清单，运行时不扫描并自动归类旧需求。清单外或清单缺失默认严格。
- 调用者以 configure-gates 显式选择 QA required，或提供 not_applicable、reason、alternative；该操作不调用 AI，旧需求执行后启用严格模式且不能降回旧模式。
- 配置纳入接口确认与评审指纹，变化后实际重新确认接口，再按需协调角色方案/任务并评审。
- 门禁首轮保留原14模板的0.3.0身份；后续共享契约模板单独更新至0.4.1并新增OpenAPI示例，其余原13模板不变。工具版本与模板版本分离，不批量迁移旧产物或撤销历史完成事实。

## 2. 评审、实施与交付

- Workflow 新增 gate_mode/review_context；严格 review 使用专用 prompt，旧角色 analyze/团队只读评审分支保留。
- 专用评审只允许指定 Markdown/JSON 输出，保护源文件。入口校验本轮 run_id、role、范围、完整输入指纹、全部必查项、检查完成及问题严重性，再计算回执；AI 不写回执。
- 需求覆盖、契约一致性、需求质量清单、适用治理、任务依赖、交付责任为必查；研发增加提测映射。CRITICAL/HIGH 或明确 blocking 风险、失败检查均阻塞，无阻塞自动放行。
- 严格角色 plan 登记 governance.json 的实际仓库/目标模块或无仓库理由；指纹及治理 evidence 绑定登记和适用项目/模块 AGENTS。登记变化须先协调 plan/tasks，项目规则新增、删除或修改须重评，不批量改造 legacy。
- 共享及角色 checklists 完整正文和勾选参与严格评审，新增 requirements_quality 必查项并覆盖实际清单证据；实施显式补读共享清单，保持相关明确阻塞及有效人工例外语义，未勾选本身不成为通用门禁。
- 先各必需角色 review，再 team review。严格 implement/handoff/report 要求当前角色与团队通过回执；plan/tasks/review/converge 不要求通过回执，允许修复。
- 评审只忽略任务勾选变化。方案、配套设计、任务正文/编号/负责人/依赖/顺序/新增任务变化使回执失效；执行记录写 verification。
- 研发映射包含 task_phases、delivery_scope、common_task_ids，全部提测前置任务需被 scope 或 common 覆盖，团队核对映射语义。
- 严格 handoff 协议1.1增加 task_ids，与本轮scope映射和common并集完全一致、任务完成且依赖有效；提测自身、QA、报告、发布和范围外future不在前置集合。
- 提测记录绑定任务定义、必需集合与完成状态；后续勾选提测自身或报告不使记录失效，前置任务重开、映射或版本证据变化要求重新核对。
- 保留自测/代码审查/部署证据及QA结论协议，环境层报告匹配有效提测版本环境；不增产品验收与发布审批。
- handoff/report 派发前保全已有正文及回执原始字节，失败或中断也保留；快照冲突或残缺拒绝派发，备份只用于追溯、不授予当前通过身份。

## 3. 验证与完成标准

保留适配原70项回归，新增角色/团队回执缺失与过期、伪报通过、阻塞等级、结构缺项、源文件越界、勾选与定义变化、QA缺产物/不适用缺理由、提测少列/未完成/范围外任务、旧模式兼容与显式迁移测试。

离线演练覆盖一次完整通过流程及拒绝路径，验证真实入口参数绑定、Workflow结构、预览无写入、受保护记录/历史及活动feature指针不变。模拟下游执行不证明AI内容质量、真实部署或业务运行行为。

验收标准：新需求不能跳过当前角色与团队评审实施，不能遗漏已评审的提测前置任务，不能以缺少QA目录代替适用性决定。

本轮不修改原生生成Skill、活动feature指针、业务feature内容；不执行Git写操作、部署或真实系统访问。运行工作流不自动派生Agent或跨机器调度。

## 4. HTTP 契约格式补充

共同 contracts 阶段默认维护 OpenAPI YAML 和索引；离线格式与本地引用校验通过后，再由实际人员确认。严格模式不能以缺 YAML 自动免除 HTTP：须明确无 HTTP 理由及真实替代契约，且与 YAML 二选一。旧模式纯 Markdown 保持兼容，采用新格式后同样校验。契约或引用变更使原确认及后续评审失效，保留旧实施与交付事实。

当前范围与结果见 [OpenAPI 改造验证](verification/openapi-results.md)、[独立复核](verification/openapi-code-review.md)及[离线演练](verification/openapi-rehearsal-results.json)；工具版本仍为0.4.0，不改原生生成流程。
