# Spec Kit Team 扩展

扩展 ID 为 **team**，版本 **0.6.2**。要求 **POSIX、Python >=3.10** 及 requirements.txt 中的依赖。安装使用 **Spec Kit >=1.2.2**。Codex 执行器需要 Spec Kit 和 Codex CLI，Qoder 可在当前会话内执行。已在 Spec Kit 1.4.5 和 1.4.8 下验证扩展安装、阶段调度和结果登记，验证使用临时项目和本地 Codex 进程替身。首次使用请阅读 [使用教程](TUTORIAL.md)。

角色说明规定责任，模板规定产物内容，Workflow 规定阶段与依赖。扩展提供十一个 Codex / Qoder 阶段入口，均调用本项目安装副本的 `run.py`，Codex 保留原生 Spec Kit 工作流，两种执行器共用现有团队门禁及结果校验。源码仍位于 `tools/speckit-team/`，旧 CLI 保留。私有 `workflow.yml` 按路径执行，不另外注册 workflow，不覆盖核心命令或公共 plan/tasks 模板。

## 安装、分发与更新

在已初始化 Spec Kit 并安装 Codex 或 Qoder 集成的目标项目根运行。先核实它包含 `.specify/`；不要根据 feature 参数切换项目。本机源码安装：

```bash
specify extension add /实际源码目录/tools/speckit-team --dev
python3 -m pip install -r .specify/extensions/team/requirements.txt
```

`--dev` 复制包到 `.specify/extensions/team/`，安装器按已安装集成生成 Codex `.agents/skills/speckit-team-*/SKILL.md` / Qoder `.qoder/skills/speckit-team-*/SKILL.md`；它不链接源码、不热加载。Python 依赖须在运行入口的同一解释器中显式安装，扩展安装不会安装 pip 依赖。清单中的工具声明不代替运行时检查。只读预览不会自动调用 AI；Codex 执行 AI 阶段要求 `specify` 与 `codex` 可用；Qoder 读取入口生成的指令并在当前会话执行。

原生生成的命令可能优先选择项目 `.venv/bin/python`；以生成 Skill 中实际展开的解释器为准。若它与终端的 `python3` 不同，使用该解释器执行上面的依赖安装步骤。

在源码检出中构建可复用 ZIP 与 SHA256：

```bash
python3 -B tools/speckit-team/package.py --output-dir /显式制品输出目录
```

ZIP 根包含 `extension.yml`，排除测试、历史验证、演练与构建器。先核验附带 SHA256，再解压到独立目录，在目标项目根执行 `specify extension add /解压后的目录 --dev`。Spec Kit 1.2.2 的 extension CLI 不直接安装本地 ZIP 路径；已有 HTTPS 制品时可用 `specify extension add team --from https://实际制品地址/team.zip`。

本地源码或解压包更新使用 `specify extension add /包目录 --dev --force`；必须是独立源目录，不能把 `.specify/extensions/team` 自身当源。原生 `extension update team` 只从已配置 catalog 查找更新，不会重新读取 dev 源目录。更新不自动迁移 feature、确认或回执，变更的角色/模板指纹按现有门禁重新协调。

```bash
specify extension disable team
specify extension enable team
specify extension remove team
```

卸载由原生管理器删除安装包和生成命令，不删除源码、业务 feature 或历史证据。`--keep-config` 仅保留顶层 `*-config.yml` / `*-config.local.yml`；默认卸载将此类配置备份到 `.specify/extensions/.backup/team/`。不在安装目录保存独立人工资料。项目维护同步只处理已安装的 team，不因源码保留而重新安装。

## 0.6.2 角色字段约束的任务引用与评审

角色目录有 `data-model.md` 时，任务生成、独立分析和评审按本角色本次实现、消费和兼容职责核对字段。项目自定义任务与评审布局同样适用。完整规则见[角色字段约束](templates/common/field-constraints.md)。

角色模型存在时，任务模板组合及适用严格评审的指纹随规则更新。已登记旧版模板基线的角色在下次依赖执行前重新协调 tasks、完成适用评审。仅有历史或物理快照时可说明本项不适用。没有角色模型时，原模板组合继续适用。旧产物、确认及交付历史按原记录保留。

## 0.6.1 忽略 Git 标签变化

- `refs/tags/*` 的新增、更新和删除不再阻止评审/分析登记，覆盖松散标签、packed-refs、嵌套仓库及 linked-worktree 的共享 Git 目录；合法标签路径的普通锁文件也按后台元数据处理。
- HEAD、暂存区、本地分支、其他自定义引用、源码、配置及 hooks 继续保护；标签路径的权限、链接、特殊文件或非法路径变化不因此放开。此修正不改变阶段依赖或已有业务评审结论。

## 0.6.0 独立配置契约确认角色

- 契约确认角色默认仍是全部 `development_roles`；用户明确指定后，可用 `configure-gates FEATURE --contract-confirmation-roles backend --execute` 将 `contracts.confirmation_roles` 配置为参与研发角色的非空子集。
- 该配置不裁剪研发范围，不免除前后端各自评审、实际任务依赖或 QA 要求。确认角色变化参与输入指纹，旧确认失效；仍须通过 `accept-contracts` 登记当前版本的实际确认人，不能由 AI 代签。
- 不提供新参数时保留已有配置，修改 QA 或契约适用性也保留确认角色。旧配置无需迁移；删减研发角色时，若已有确认角色不再参与，须同时显式调整确认角色。

## 0.5.1 修复文件保护与 Git 审计误报

- 文件保护和输入指纹排除普通文件 `.DS_Store` 和 `.idea/workspace.xml`，后者按精确路径匹配，避免 Finder 和 IDE 自动更新阻塞阶段登记或使契约确认失效。
- Git 审计容许后台 fetch 更新 `FETCH_HEAD` 和远端跟踪引用，以及不改变引用内容的存储重排。0.5.1 当时仍保护标签；0.6.1 已追加标签豁免，当前规则见下文。保护检查失败时列出变化路径。

## 0.5.0 按需分析、研发影响范围与角色独立评审

- 新增独立 `analyze FEATURE`：默认分析适用研发角色，也可通过 `--role frontend/backend/qa` 选择角色。读取共享 `spec.md`、适用协作说明/契约和实际角色 `plan.md/tasks.md`，检查需求依据、必要性、重复、歧义、治理、覆盖及跨角色依赖。已有完整 QA 方案/任务可作参考。仅输出分析报告，不修改文件、不生成通过回执；不要求接口已经确认或角色已通过 review，也不成为编码的新前置。
- 单端、双端均各自完成角色 `plan/tasks/review` 后推进本角色实施；取消额外强制 team review。各角色继续核对共享契约、需求覆盖、治理、清单、实际跨角色依赖和提测映射；QA 实施/报告仍须自己的当前评审及适用研发角色的有效评审。按需兼容 team review 入口保留，已有未解决阻塞须在后续角色评审中核对，不伪造团队通过回执。
- 研发实施读取 `templates/common/delivery.md`，维护本角色 `delivery.md` 的实际版本、生命周期、影响范围、验证及未完成项。影响范围覆盖实际项目、模块、接口、表/字段、配置和适用的 MQ、任务、ES、缓存、DataX，说明关联业务和回归范围，并引用依据/验证证据。根 `delivery.md` 汇总角色技术证据及实际业务接受/发布决定。

以下版本小节保留当时行为；当前评审与分析规则以上述 0.5.0 及后续使用说明为准。

## 0.4.1 单端角色评审后直接编码

严格模式按显式 `development_roles` 判断：仅前端或仅后端时，该角色完成当前有效的 plan/tasks/review 即可编码，不再要求重复 team review；双端仍须各自角色评审及 team review。单端角色评审完整检查共享需求、契约、治理、清单、任务依赖、交付责任及提测映射，必要门禁不减少。handoff、QA implement/report 与已有回执复用均采用同一研发评审规则；QA 仍须自己的当前评审。

手动 team review 入口继续保留，但不为单端自动生成或伪造团队通过回执。若角色评审后又进行了未通过或中断的 team review，须重新进行当前角色评审并核对既有问题，通过后即可继续，无须再做 team review。已有报告与历史保留。

## 0.4.0 角色裁剪、QA 后补与格式等价输入

- `configure-gates --dev-roles backend` 选择仅后端；`--dev-roles frontend` 选择仅前端；`--dev-roles frontend backend` 恢复双端。未提供该参数时保留当前配置，旧配置默认双端。按已明确的需求范围配置，不根据目录缺失裁剪，不删除已有角色文档或历史证据。
- 严格评审只要求适用研发角色：单端完成自己的 plan/tasks/review 后即可编码，双端另须 team review。QA 即使仍为 required，其 plan/tasks/review 也可后补。QA 的 implement/report 仍要求自己的当前评审及有效研发评审（单端角色评审，双端角色和团队评审）；环境层报告继续匹配适用研发角色的实际提测。
- 显式任务依赖继续检查存在、负责人、无环和完成状态；引用被裁剪角色会拒绝。研发任务若明确依赖 QA 准备任务，仍须先准备且完成该任务，不能借 QA 后补跳过依赖。未被依赖的 QA 材料新增或变化不使有效研发评审失效。
- 契约 required 时，由当前适用研发角色实际确认，不要求为被裁剪角色虚构确认人。角色裁剪不免除协议设计、实际确认、治理、审查、自测或交付证据。
- 输入比较仅支持可证明的格式等价：Markdown 的 CRLF/LF，以及不含代码块等字面内容结构时的文末换行；不包含段落、列表或缩进的改排。JSON 可归一对象键序和缩进；YAML 仅在没有实际注释且数据类型兼容受支持 JSON 类型时归一对象键序和缩进。含实际注释的 YAML 保守按原字节比较，避免注释移动到不同字段时误认等价；字符串中的 `#` 不算注释。不确定或不支持的数据类型保留原字节比较。保留 Markdown 硬换行、代码块、清单勾选、任务定义，以及结构化数组顺序和标量类型，不把文字改写自动判断为同义。
- 归一化适用于共享需求/协作说明/契约、角色方案/任务/治理登记/清单及项目治理文档。模板、角色指令、项目资产、运行包、执行保护、评审输出和实际证据继续强绑定。方案内容及其相关基线不变时，重跑 plan 保留有效 tasks 关联；实质变更仍按门禁协调。
- 旧回执只有原字节摘要时不能追认已经发生的格式变化，不自动迁移或改写历史记录；原字节一致时沿旧比较方式保留，下次实际确认/评审建立新输入指纹。

## 0.4.3 共享优先与当前代理目录回退

- 原生 implement/converge/analyze 逐文件优先查找项目 `.agents/skills/<技能名>/SKILL.md`；只有目标文件不存在时，才查本次执行器对应代理的默认技能目录。
- 当前执行器映射为 `codex` → `.agents/skills`、`qoder` → `.qoder/skills`。Qoder／qoder-cn 的当前会话执行沿用 `--executor qoder`；项目默认集成为 Codex 不会改变本次 Qoder 的备用目录。
- 不遍历其他代理目录；共享文件存在但不是普通文件、路径含符号链接或检查报错时直接报告错误，不用备用文件掩盖问题。两处均缺失时报告已检查路径，不创建或复制 Skill。

## 0.4.2 共享 Spec Kit Skills（当时行为，当前回退规则见 0.4.3）

- Qoder 的 implement、converge 和旧模式角色 review 统一读取项目 `.agents/skills/speckit-*/SKILL.md`，与 Codex 共用当前入口，不再依赖 `.qoder/skills` 中的副本。
- 缺少共享入口或路径含符号链接时直接报告错误；不自动恢复旧目录、不启动 Codex，也不绕过既有角色、任务和结果门禁。

## 0.3.0 Qoder 与契约适用性

- 新增 `--executor qoder`：准备本轮指令和输入快照 → 当前 Qoder 会话执行 → `--finish <执行编号>` 共用结果校验。默认执行器仍为 `codex`，原有命令和 Workflow 调用保留。
- Qoder 不启动另一个模型或 CLI。0.3.0 的 implement/converge/旧模式角色 review 原来读取本项目 `.qoder/skills/`；0.4.2 起改为上文的共享 `.agents/skills/`。其余阶段直接复用 workflow.yml 的完整阶段提示和模板。
- 同一需求待完成时，入口拒绝执行其他阶段；`--cancel <执行编号>` 释放当前执行，保留现场和历史，不登记成功。记录位于当前用户临时目录的 `speckit-team-<uid>/`，仅支持同机交回校验；系统清理临时目录后不能续用旧编号，应核对现场并重新准备。
- 无接口或跨边界协议变化时，用户显式 `configure-gates --contracts not_applicable --contracts-reason ... --contracts-alternative ...`，跳过契约设计与接口确认，不要求空契约、coordination.md 或前后端确认人。角色边界在角色方案中说明；现有文件不删除，完整共享 spec 和适用性配置仍绑定基线及评审。
- 仅配置 QA 时保留契约配置，仅配置契约时保留 QA；默认契约 required、QA required。恢复 `--contracts required` 后重新走实际设计/确认和后续门禁。无 HTTP 但存在 Dubbo/MQ 协议仍采用原契约流程。
- 角色模板及结果协议保留；严格补充模板只调整契约适用性说明，适用角色评审及双端团队评审仍必需。变更的模板及角色指纹按原规则要求重新核对基线与评审，不批量修改历史需求或确认。

## 0.2.2 入口授权调整

- Codex 阶段命令可以复用明确且仍有效的会话授权，将自然语言执行要求转换为 `--execute`；只读或预览要求继续优先，不自动推进下一阶段。
- CLI 保持默认预览；接口接受、QA 不适用、真实环境及 Git 操作仍分别遵循其授权与证据要求。模板、角色、运行状态机和回执协议不变。
- 源码与安装副本由工作区维护入口的 `--check --check-team-source` 只读比较；差异通过原生安装器重装处理，不由同步器部署。

## 0.2.1 修复

- QA 结果导出要求显式提供缺陷、回归和风险接受记录；缺少这些事实时拒绝导出，不再自动声明无缺陷或回归不适用。CLI 使用需求内 `--assessment` JSON，详见 [QA 结果协议](qa-results-protocol.md)。
- 独立导出与团队入口共用项目资产配置和脚本路径校验；HTTPS 证据保留引用语义，不访问远端内容。
- 运行包缺少资产或结果校验模块时直接失败，不静默省略门禁。
- QA 桥接单测使用包内明确标识的测试替身，运行包不包含替身。无需安装可选 QA Kit 即可验证桥接协议；真实 QA Kit 的兼容性和实际 QA 执行需另行验证。

## 可选 QA Kit 接入

QA 技能与增强模板独立维护、独立发布，本扩展不内置 `qa-kit/`。源码仓的 QA 包位于同级 `tools/qa-kit/`；按其 README 将固定版本安装到目标项目。安装器只同步 QA 资产，通过 `.specify/team-assets.json` 挂载；team 继续负责阶段调度、门禁和结果协议校验。

team 更新不覆盖项目的 `.qoder/skills/qa-*` 和 QA 模板；QA Kit 更新不安装或更新 team。项目安装版本记录在 `.specify/qa-kit.lock.json`，运行基线继续按现有资产指纹规则核对。未配置 QA Kit 的项目仍使用扩展原有模板。

## 协作顺序与交付边界

**共享需求 → 适用研发角色共同设计、指定确认角色确认契约 → 适用研发角色 plan/tasks 与角色评审 → 研发实施、审查和 mock 自测 → 部署并提测 → QA 执行、复测和回归 → 测试报告 → 产品验收与发布决策。QA plan/tasks/review 可并行准备或在研发编码后补齐，开始 QA implement/report 前须就绪。**

| 角色 | 主责与主要产物 | 交付边界 |
| --- | --- | --- |
| 产品 | PRD/来源、业务目标、范围、规则、验收标准；共享 `spec.md` | 交接确认的需求和未决事项；最终记录业务接受结论 |
| 前端 | 共同设计接口；`frontend/plan.md`、`tasks.md`，页面、交互和验证证据 | 完成适用自测、代码审查，版本部署到约定测试环境且满足提测条件；继续负责缺陷修复 |
| 后端 | 共同设计接口；`backend/plan.md`、`tasks.md`，服务、数据和验证证据 | 适用的单元 mock 与接口 mock 实际通过，完成审查，版本部署并满足提测条件；继续负责缺陷修复 |
| QA | 提前检查可验收性；`qa/plan.md`、`tasks.md`、用例/脚本、执行结果和报告 | 对指定版本交付有证据的质量结论，列明缺陷、回归和未覆盖风险 |

研发“自测完成”和“提测完成”分别判断；QA“报告已交付”“测试结束”和“测试通过”分别判断；产品及相关负责人决定业务接受和发布。进程退出成功、任务勾选或指纹一致均不能代替这些结论。

**新需求默认严格门禁，契约和 QA 默认必需。** 纯文档、无对应验证职责等情况由调用者显式 `configure-gates --qa not_applicable --reason ... --alternative ...` 登记，不根据 QA 目录缺失自动裁剪。升级时一次性清单中的旧需求保留原流程，明确配置后迁移为严格模式；不自动增加真实环境测试门禁。性能、安全、兼容等验证按实际风险确定适用范围。

接口确认后，适用研发角色和 QA 都读取同一共享需求和契约，独立设计；单端需求不补另一端的空方案，QA 方案和任务不统一前置于研发编码。角色提示不是文件权限沙箱，生成内容仍需审阅。同一需求保留本机串行锁，入口不自动启动多个 Agent。

## 产物组织与角色模板

文件随阶段生成，业务规格唯一维护在根 `spec.md`，接口唯一维护在共享 `contracts/`：

```text
specs/<实际需求>/
├── spec.md                         产品主责，共享业务规格
├── coordination.md                 协作安排、项目边界、角色入口和交接责任
├── contracts/
│   ├── README.md                   契约索引、需求关联、调用顺序和未决事项
│   ├── openapi.yaml                HTTP 接口定义的唯一来源（HTTP 适用时）
│   ├── http-not-applicable.json     无 HTTP 时明确理由及替代协议文档；与上项二选一
│   └── approval.json               实际接口确认记录，由用户通过入口登记
├── verification/                   按需团队评审报告、入口回执及历史
├── frontend/
│   ├── plan.md                     前端详细方案
│   ├── tasks.md                    前端任务
│   ├── delivery.md                 前端技术交付、影响及回归范围
│   └── verification/               自测、审查和提测证据
├── backend/
│   ├── plan.md                     后端详细方案
│   ├── tasks.md                    后端任务
│   ├── delivery.md                 后端技术交付、影响及回归范围
│   └── verification/               自测、审查和提测证据
├── qa/
│   ├── plan.md                     测试方案
│   ├── tasks.md                    准备、执行、复测和报告任务
│   ├── test-cases.md                用例或已有用例平台/脚本索引
│   └── verification/               测试批次、执行证据和质量报告
└── delivery.md                     业务接受、剩余事项和发布决定
```

脚本放实际测试仓库，在 QA 产物中引用；缺陷可引用已有缺陷平台。研发角色 `delivery.md` 记录技术交付与影响范围，根 `delivery.md` 由产品及相关负责人汇总证据并记录实际接受/发布决定，工具不会代替人工决定。

根 `coordination.md` 是团队协作说明，在 `contracts` 阶段维护；它覆盖各角色分工、依赖及交接责任，所以保留在需求根目录。`frontend/plan.md`、`backend/plan.md`、`qa/plan.md` 仍分别表示详细方案。`templates/common/plan.md` 是各角色方案复用的公共结构，与对应角色模板组合使用；共享协作说明使用 `templates/common/coordination-plan.md`。

仅有根 `plan.md` 的已有需求继续将它作为旧版协作说明读取和原位维护，不自动改名或迁移。根 `coordination.md` 和根 `plan.md` 同时存在时，入口拒绝执行，须先核对人工内容并明确唯一来源；不能由 AI 擅自覆盖或删除其中一份。入口通过 Workflow 的 `coordination_file` 传入实际共享协作说明的绝对路径，各阶段使用同一来源。

旧根 `plan.md` 下已登记的 0.3.0 公共方案模板基线，仅在入口重算的旧组合指纹完全一致时兼容，不因本次改名强制重做角色方案和任务；其他模板变化不在豁免范围。后续实际生成使用新模板。角色约定已更新，已有严格评审回执会因此失效，需按当前研发角色范围重新评审后研发实施（单端、双端均为适用角色各自评审）；QA 开始自身实施/报告前完成自己的当前评审；历史报告和回执保留。旧模式仍沿其既有行为。

HTTP 接口默认使用 [OpenAPI 3.1.0](https://spec.openapis.org/oas/v3.1.0.html) YAML；入口也支持已有 3.0/3.1 契约。`contracts/openapi.yaml` 维护请求、响应、字段、鉴权、错误和示例，README 引用定义，复杂业务规则继续维护在共享 spec。Dubbo、MQ 等采用对应协议文档；混合协议可以并存，不把非 HTTP 接口写成虚构 HTTP API。

契约 required 时，严格模式必须具有有效 OpenAPI，或明确的 `http-not-applicable.json`：`schema_version=1.0`、实际 `reason`、非空 `alternative_contracts`，后者引用 contracts 内真实非空的协议/协作约定文档。README、确认记录、门禁配置和声明自身不能充当替代契约。无 HTTP 声明与 OpenAPI 同时存在会拒绝；HTTP 不适用与 QA 不适用分别判断。旧模式未选择上述文件时仍兼容原 Markdown 契约；选择任一新格式后同样执行校验。新运行 contracts 阶段，两种模式都采用 YAML / 明确不适用的产物约定。

入口在 contracts 执行成功后、实际确认前和后续读取当前确认回执时校验格式及本地引用。`$ref` 只允许 contracts 内 YAML/JSON 文件和 JSON Pointer；禁止远程 URI、目录逃逸和符号链接，不联网获取文件。JSON Schema 的 `$id`、`$anchor`、`$dynamicRef`、`$dynamicAnchor` 暂不支持，应改用普通本地 `$ref`。这些校验检查格式和关联，业务语义仍由共同设计、评审和实际人员确认负责。

Link 的 `operationRef` / `operationId` 限制为本契约真实声明的 paths、webhooks 或使用中的 callback 操作；外部孤立 Operation 对象须先纳入实际契约。鉴权名称须在本契约 `components.securitySchemes` 定义。入口检查机械关联，不决定操作与权限是否符合业务。

这是团队的离线支持范围：3.1 普通 Reference Object 只使用 `$ref`、`summary`、`description`，其他附加字段拒绝；Schema 的 `$ref` 附加约束按 JSON Schema 处理。3.0 普通引用及 Schema 引用的附加字段按其规范忽略，PathItem 的合法附加项单独处理。格式支持范围不等于完整的业务或风格检查规则。

[templates/](templates/) 采用公共结构与角色专用内容组合：

| 模板 | 重点 |
| --- | --- |
| 共享协作说明 | 需求根 `coordination.md` 的角色职责、项目边界、跨角色依赖、环境及交接责任 |
| 角色方案公共结构与任务 | `templates/common/plan.md` 与角色模板组合生成详细方案；共用输入版本、FR/AC 映射、范围、依赖、风险、验证、进入/退出条件及证据；任务编号与唯一负责人 |
| 共享契约入口与 OpenAPI 示例 | HTTP 定义使用 YAML，README 只建索引；无 HTTP 时明确实际理由和替代协议，不复制示例 API |
| 前端计划 | 页面和组件、交互状态、权限、接口适配、失败反馈、组件/交互及模拟接口验证 |
| 后端计划 | 服务、数据、规则、异常/幂等/兼容、适用投影链路、单元 mock 与接口 mock、审查和提测 |
| QA 计划、用例及报告 | 需求覆盖、风险、数据/环境、观察点、进入/退出条件、缺陷复测、回归、实际结果和质量结论 |
| 提测与交付记录 | 角色 delivery.md 的版本、影响对象、关联业务、回归范围与证据；提测自测/审查/部署证据、已知问题；根交付质量结论与业务接受分别记录 |

产品复用共享规格模板，不另外生成产品实现 plan/tasks。研发计划必须安排代码审查的时点、范围、执行者、检查项和 `verification/code-review.md` 落点，任务必须拆出审查；审查标准由目标项目 AGENTS / Constitution 指定，项目已有的 Java 等专项规则继续适用。QA 计划不机械套用 Java/DataX 实现、数据库建模和研发 mock 自测要求。

团队 `plan/tasks` 是专用生成步骤，直接读取公共和对应角色模板，预览显示模板身份，基线记录模板版本与指纹。团队产物边界与目标项目 Constitution 一同检查；普通 Spec Kit feature 继续使用公共 overrides，团队角色方案与任务使用本目录的专用模板。`implement/converge` 继续采用原生 Skill 所需的 plan/tasks 协议；严格 `review` 使用专用提示并产出可校验报告，旧模式角色 `review` 保留原生 analyze。模板身份与扩展版本分开维护：`common/plan.md` 为 0.4.2，`common/coordination-plan.md` 为 0.4.4；`common/contracts.md`、`common/openapi.yaml` 保持 0.4.1；`common/delivery.md` 为 0.5.0，`common/review.md` 为 0.5.2；其余模板保留各自身份。扩展版本以 extension.yml 为准。评审模板明确单端、双端各自角色评审放行及 QA 后补的阶段边界。首版通用化更新了公共/后端角色说明与后端方案模板，内容指纹变化会使对应旧基线或评审失效；未变模板不自动失效。

模板升级不自动覆盖旧方案、任务编号、完成勾选、人工内容或历史证据。执行前检查现有产物，保留有效内容并协调差异。

## 使用入口

终端从工作区根运行。共享父目录必须是已有的 `specs/` 直接子目录；先替换占位值，所有阶段都传同一个父目录：

```bash
TEAM_PROJECT_ROOT="$PWD"  # 仅在已核实为目标项目根时设置
TEAM_ENTRY="$TEAM_PROJECT_ROOT/.specify/extensions/team/run.py"
TEAM_FEATURE_DIR='specs/替换为实际需求目录'
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" --help
python3 -B "$TEAM_ENTRY" contracts "$TEAM_FEATURE_DIR" --project-root "$TEAM_PROJECT_ROOT"
```

源码旧入口 `python3 tools/speckit-team/run.py ... --project-root /实际项目根` 仍可用。项目根优先采用显式参数，再采用已有项目环境/当前目录发现；歧义或不能定位时拒绝，不从 feature 参数跳转项目。

Codex 可使用 `$speckit-team-contracts specs/实际需求`、`$speckit-team-plan specs/实际需求 --role backend` 等十一个阶段 Skill；Skill 名称不是终端命令。扩展命令保留用户参数；当前项目、feature、阶段和角色任务范围已有明确执行授权时，Codex 可以加入 `--execute`。只读、预览或评估请求不加入，授权不自动延伸到其他阶段。

终端 CLI 默认只预览，不写文件、不启动 AI；传入 `--execute` 才执行当前阶段。Codex 可根据上述有效授权传入该参数，不要求用户重复输入。预览也检查前置条件，不能用空文件冒充已经完成的产物。默认 Codex AI 阶段需要终端可找到 `specify` 和 `codex`；Qoder 使用下述当前会话执行协议；OpenAPI 校验依赖见 [requirements.txt](requirements.txt)，由开发者在执行入口的 Python 环境中显式安装，缺失时入口明确拒绝且不会自动安装。Python 要求及安装方式见教程。

| 阶段 | 作用与边界 |
| --- | --- |
| `contracts FEATURE` | 准备 OpenAPI / 明确无 HTTP 声明、契约索引及根 `coordination.md` 协作说明（旧需求原位维护根 `plan.md`），执行成功后校验；不记录人工接受 |
| `configure-gates FEATURE --qa required` / `--qa not_applicable --reason 理由 --alternative 替代检查` | 登记严格门禁和 QA 适用性，不调用 AI；旧需求执行后启用严格模式 |
| `accept-contracts FEATURE --reviewer 'frontend=姓名' --reviewer 'backend=姓名'` | 用户记录真实接口确认，不调用 AI；QA/product 可追加 |
| `plan FEATURE --role frontend/backend/qa` | 按对应角色模板生成或协调该角色方案 |
| `tasks FEATURE --role frontend/backend/qa` | 基于当前方案生成或协调任务；保护现有编号、勾选和证据 |
| `analyze FEATURE [--role frontend/backend/qa/team]` | 按需只读分析共享需求、契约及角色方案/任务；不生成回执，不作为实施前置 |
| `review FEATURE --role frontend/backend/qa` | 严格模式生成本角色评审报告并校验回执；旧模式原生 analyze 只读 |
| `review FEATURE` | 按需兼容团队评审，核对当前角色结果、跨角色覆盖、依赖及映射；不构成默认实施前置；旧模式只读 |
| `implement FEATURE --role frontend/backend/qa --tasks T001 T002` | 严格模式检查本角色当前评审与实际任务依赖；QA 另检查适用研发角色评审；再原生 implement 执行指定任务 |
| `converge FEATURE --role frontend/backend/qa` | 原生 converge 在本角色范围检查缺口，按原生规则追加任务 |
| `handoff FEATURE --role frontend/backend` | 根据实际版本和证据准备/核对提测记录；不承担部署 |
| `report FEATURE --role qa` | 基于指定批次和版本的实际结果交付测试报告；不自动判定可发布 |

### Qoder 当前会话用法

Qoder 优先读取项目 `.agents/skills` 下的 `speckit-team-plan` 等共享 Skill，以及原生 implement/converge/analyze 对应入口。原生阶段按技能文件判断是否缺失，缺失时回退到本次 Qoder 代理的 `.qoder/skills`，不因共享目录存在就跳过回退。本工作区保持 Codex 为安装器的当前集成，通过已有维护入口生成共享 Skills；已有共享入口时无需维护第二份副本，也不自动恢复已删除的目录。

命令源会指导 Qoder 追加 `--executor qoder`；它完整读取执行指令，在当前会话完成该阶段，再调用指令给出的 `--finish`。已有明确会话授权可复用，不要求反复确认。终端也可显式调用：

```bash
python3 -B .specify/extensions/team/run.py plan specs/实际需求 --project-root . --role backend --executor qoder --execute
```

入口返回指令路径、执行编号和完成命令。尚未 finish 时仅为准备就绪；失败不登记基线或通过回执。严格 review 与 Codex 路径一样比较整个工作区、Git 状态和指定输出范围；不要在评审期间同时修改其他工作。两阶段快照是最终状态检查，不是权限隔离，也不能识别改写后又完全恢复的操作。

完全不涉及接口或跨边界协议变化时，先显式配置（可以预览，追加 --execute 才记录）：

```bash
python3 -B .specify/extensions/team/run.py configure-gates specs/实际需求 --project-root . --contracts not_applicable --contracts-reason '本次仅调整内部逻辑，无接口或跨边界协议变化' --contracts-alternative '按实际影响检查调用方并执行适用的隔离测试' --execute
```

随后直接 plan。契约配置与角色适用性独立；前后端通过 `--dev-roles` 选择，QA 通过 `--qa` 配置。纯无 HTTP 场景和完全无协议变化分别判断，不能因没写契约文件就自动跳过。

具体提测/报告参数和证据字段见 [教程](TUTORIAL.md)。CLI 没有 `--role product`；产品通过共享 spec 与业务验收记录参与。每次只运行选定阶段，不自动进入下一阶段、不部署、不发布、不执行 Git 写操作。

任务使用本地 `T001` 等编号，同行只允许一个 `负责人=当前角色`。同一编号可在不同角色文件中出现；严格模式的明确任务依赖写 `backend:T001` 等形式，同角色也带前缀。任务不是测试用例：QA 任务跟踪设计、准备、执行和交接，用例描述数据、步骤和预期，报告记录实际结果。

## 严格门禁与旧需求兼容

| 检查点 | 严格模式行为 |
| --- | --- |
| 共享接口 | 默认必须有有效 OpenAPI 或明确无 HTTP 声明及真实替代契约；格式/引用失败不能登记或复用确认。用户明确登记 contracts not_applicable 时跳过设计和确认，其他门禁保留 |
| 角色/团队评审 | 必查需求、契约、治理、任务依赖、交付责任；研发还检查提测映射。缺项、格式错误、未完成、输入变化或阻塞问题不能放行 |
| 实施 | 单端、双端均要求本研发角色当前通过回执及实际前置依赖满足，不要求额外团队回执。缺失、失效或未解决的阻塞问题均拒绝；QA 实施另须自己的当前评审及适用研发角色评审 |
| QA 参与 | 默认 required；plan/tasks 和角色评审可后补，QA implement/report 前必须完成。研发编码只等待实际显式 QA 前置依赖；明确不适用仍须登记理由、替代检查 |
| 提测任务 | 依据已通过评审的范围映射计算前置任务集合，协议 1.1 的 task_ids 必须完全一致，任务全部完成且依赖有效 |
| 报告 | 各角色评审有效。mock 报告可在部署前交付。环境报告按本批声明的角色核对提测版本、环境和交付范围，额外回归单列。整批未执行可以交付报告，结论填 `failed` |
| 执行后保护 | 评审只写指定 Markdown/JSON。收敛只可向本角色 `tasks.md` 追加缺口任务。结束时如发现范围外变化，入口保留现场并报告失败 |

角色 `plan.md` 有正文才能登记基线和拆任务。配置自定义模板或技能的项目，新基线按相对路径和内容识别资产，同一份检出可以换目录继续。旧基线含本机路径摘要时，可在原目录核对后重跑该角色 `plan` 以更新基线。已经换目录且旧摘要无法核实时，按入口提示重新协调该角色的方案、任务和适用评审。

严格 review 在派发前后比较工作区及 Git 状态；新增、删除、改写、类型和权限变化或分支状态变化会阻止成功登记。该检查是结束时检测，不是权限沙箱；写入后恢复原状的行为不能由最终快照证明。缓存目录按明确规则裁剪，Git 对象与索引不逐文件扫描，Git 配置、hooks、refs 与实际状态纳入核对。失败或中断仍执行检查，保留文件现场，不自动回滚。

文件保护、共享／评审输入及项目技能资源指纹明确排除普通文件 `.DS_Store`、精确路径 `.idea/workspace.xml`：目录显示元数据与 IDE 个人状态更新不会使契约确认失效或阻止阶段登记。此规则不使用 `.gitignore`，不排除整个 `.idea`、其他隐藏文件、同名目录中的内容或符号链接；已跟踪个人状态文件的暂存区变更仍受保护。

Git 审计允许普通 `FETCH_HEAD`、远端跟踪引用 `refs/remotes/*` 和标签 `refs/tags/*` 的新增、更新及删除，以及受保护引用逻辑不变时的 `packed-refs`／松散引用存储重排。其余引用按名称、对象 ID、符号引用目标比较，继续保护 HEAD、当前分支、暂存区、本地分支、其他自定义引用、配置和 hooks；fetch 更新标签不再阻塞，更新受保护的本地分支或自定义引用仍会阻塞。引用存储同路径的权限变化、类型转换、链接及特殊文件仍检查，单次扫描发生无法确认类型或未遍历目录的竞态仍拒绝；只豁免普通 `FETCH_HEAD.lock`、`packed-refs.lock`、远端引用锁和标签锁，不放开 `index.lock`、`config.lock` 或本地分支锁。相同规则覆盖嵌套仓库及外部 linked-worktree 的共享 Git 目录。文件保护失败会列出实际变化路径；不自动清理、回滚或放行其他差异。

AI 无阻塞时入口自动生成通过回执；CRITICAL/HIGH、明确 blocking 的问题及失败检查均阻塞，正常退出和 AI 自报通过不能替代结构与当前输入检查。最新评审尝试 pending 或 blocked 时不复用旧通过回执，修复后重新 review。plan/tasks/review/converge 可以在回执缺失时修复问题，代码审查和自测仍在实施阶段完成。

严格角色 plan 同时维护 `governance.json`，明确实际仓库及目标模块的工作区相对目录；入口绑定登记和目标目录各级 AGENTS、Constitution、适用审查标准。没有目标仓库的纯文档工作须写明理由，不能用空登记免除治理。治理检查证据覆盖全部登记及适用治理文件，项目规则新增、删除或修改会使旧评审失效。已有严格需求先重新 plan 补齐登记，再协调 tasks 并 review；不撤销原有自测或交付事实，legacy 不强制该文件。

严格评审另有 `requirements_quality` 检查，绑定共享及当前角色清单，按需团队评审绑定适用研发角色清单。清单正文及勾选状态参与输入指纹，新增、删除或实质修改须重评；仅任务勾选归一化。实施明确读取共享和角色清单，沿用原生“相关、明确阻塞且没有有效人工例外才暂停依赖工作”的规则，不把所有未勾选项一律阻塞，不代替评审人勾选或接受风险。

handoff/report 在派发前保存已有正文与回执的原始字节，包含未托管人工报告和后补备注，快照位于本角色 `verification/history/summary-attempts/`。失败或中断也保留备份，不自动回滚当前文件；已有快照冲突、残缺或路径不安全时拒绝派发，不能覆盖历史。备份只供追溯恢复，不作为提测完成或测试通过证据；当前回执仍须按本轮输入校验。预览不创建备份。

评审输入支持上述有限格式归一化，另沿用任务勾选归一化。任务正文、编号、负责人、依赖、顺序、新增任务或方案实质变化要求重新评审；执行日志写 verification。提测前置集合不含提测自身、QA、报告、发布或范围外 future；只勾选提测汇总或报告任务不使既有记录失效，重新打开前置任务则使提测失效。

入口检查明确依赖的存在、唯一负责人和有向无环，全部勾选也不能掩盖循环。研发前置任务不能依赖研发角色的非前置阶段；角色被裁剪或 QA 不适用时拒绝对该角色的依赖。所需 QA 准备依赖允许，评审负责确认其语义及实际准备时点。首次评审遇到没有有效入口归属记录的人工 `review.md/json` 会拒绝覆盖，由操作者保留并整理原文后重试。各阶段生成的文件和目录均检查路径边界，不接受符号链接。

严格实施检查所选任务的全部可达前置依赖；实施任务本身可以尚未完成，但其直接或间接前置必须完成。提测回执同时绑定本轮前置任务与全部可达依赖的角色、编号及完成状态；间接依赖重新打开也会使提测与关联环境报告失效。无关未来任务不加入完成集合。严格评审、实施和提测共用任务依赖解析；如 `docs/backend:T001.java`、URL 路径中的 `/backend:T001` 等带文件后缀或路径边界的文本，不作为任务依赖。明确依赖仍使用完整 `角色:T001`。

本次依赖检查修复前生成的严格提测回执缺少 `closure_completion`，需要据当前证据重新执行 handoff，再重新生成关联环境报告；当前有效角色评审可以复用。原完成事实和历史记录保留，协议仍为 1.1，旧模式行为不变。

升级时一次性记录现有需求目录，运行时不重新扫描归为旧模式。清单之外或清单缺失默认严格模式；显式 `configure-gates` 为准，不提供降回旧模式的开关。旧模式可以继续跳过评审，这是兼容行为。已有严格需求缺少新契约产物时，下次先共同运行 contracts 协调 YAML / 无 HTTP 声明，再实际 accept-contracts，协调适用研发角色 plan/tasks 并完成角色 review；QA 按自身阶段补齐。迁移不批量重写旧产物，也不撤销历史自测/交付事实。

## 项目治理与升级

扩展不携带某个业务工作区的技术栈或治理正文。读取目标项目和模块的 AGENTS、Constitution 与适用审查标准；已有项目的 Java、数据库或其他专项约束继续生效。

严格评审指纹包含宪章内容，因此旧角色及团队通过回执在治理输入实质变化后失效；后续依赖该回执的执行前，按当前规则复核受影响方案/任务，再重新完成适用角色 review。仅在实际方案变化时协调 plan/tasks，不手改回执或基线，也不把文档升级当作接口重新接受。历史自测、交付结果和人工内容保留；旧模式仍按既定兼容流程。原源码工作区的历史治理验证位于 `tools/instruction-maintenance/verification/`，不作为新项目验证证据。

## 提测、报告与缺陷返回路径

研发提测要求版本明确、适用自测实际通过、审查问题处理、部署与测试入口可用，并交接 mock 未覆盖链路。部署还未发生时，保留已有的自测通过结论，不伪造提测完成。

QA 报告绑定实际版本、环境和测试批次，说明范围、实际执行、缺陷复测、回归及未覆盖项，给出“通过 / 不通过 / 有条件通过”。报告可以已交付且结论为不通过；阻塞缺陷未解决、关键用例未执行或所需复测/回归缺失时，不得标记通过。有条件通过须列条件、影响和实际接受责任人，AI 不代签。

| 变化 | 返回路径 |
| --- | --- |
| 实现缺陷 | QA 记录复现和预期 → 研发修复、审查和适用自测 → 部署修复版本并重新提测 → QA 复测及影响回归 |
| 接口缺口 | 回到共同接口阶段，实际重新确认，协调受影响角色的 plan/tasks/用例 |
| 需求变更 | 产品澄清并更新共享 spec，评估接口、方案、用例和旧结果的影响 |
| 修复版本变化 | 保留历史批次，新的结果绑定新版本，旧报告不自动成为新版本通过证据 |
| 环境/依赖阻塞 | 记录原因、影响和负责人，继续独立场景；阻塞不能记为通过 |

输入指纹证明绑定范围符合当前比较规则，测试证据支持执行结论，人工声明记录接受决策；三者不能互相替代。真实环境访问、测试数据操作和部署必须已有对应授权；`--execute` 本身只启动阶段。默认配置改造和普通自测不自动启动真实 dev、FAT/TAT、端到端或灰盒测试。

## 工具记录与原生兼容边界

| 工具记录 | 作用 |
| --- | --- |
| `contracts/approval.json` | 保存适用研发角色的实际评审人、时间、共享输入指纹；通过 `accept-contracts` 更新 |
| 各角色 `spec.md` | 工具生成的共享需求引用入口，适配原生 Skill；业务正文仍读取根 spec |
| `contracts/gates.json` / `.specify/team-gates/legacy-features.json` | 调用者 QA/契约适用性与固定旧需求列表；不用目录缺失推断免除 |
| 角色/团队评审报告与回执 | 本轮运行身份、当前输入指纹、检查和阻塞结果；AI只写报告，入口写回执 |
| 各角色 `.team-baseline.json` | 记录共享输入、方案/任务对应关系及模板身份；不手改绕过检查 |
| 提测和测试报告记录 | 将版本、批次与实际证据关联；具体位置及字段见教程 |

接口指纹包含根 `spec.md`、入口选定的共享协作说明（新文件 `coordination.md`，兼容旧根 `plan.md`）和共享 `contracts/` 中除确认记录以外的文件，严格模式还包含研发角色、QA 与契约适用性及契约确认角色配置。契约 not_applicable 时允许缺少共享协作说明和协议文件，但现有共享文件及适用性配置仍参与绑定。共享文件的路径和内容参与绑定，手工改名也需要重新确认及协调后续基线；新增、删除和实质内容变化使旧确认失效，有限格式归一化按 0.4.0 说明处理。日志与报告不要放进 `contracts/`。重新运行角色 plan 时，内容和相关基线不变则保留有效 tasks 关联；实质变化仍需协调 tasks。

入口明确设置 `SPECIFY_INIT_DIR` 为工作区、`SPECIFY_FEATURE_DIRECTORY` 为当前角色执行目录、`SPECIFY_FEATURE_NO_PERSIST=1`，保护现有活动 feature 指针。它只协调本机入口运行，没有跨机器锁或文件权限隔离。失败后核对原生 `.specify/workflows/runs/` 状态与已写文件，再通过入口重跑阶段；当前未封装安全恢复上下文，不脱离入口直接 resume。

入口读取 `specify workflow run --json` 的原生运行结果。只有退出码为 0 且结果明确为 `completed` 时，才继续产物校验及基线/回执登记；原生 `paused` 也可能返回 0，因此不能只依据退出码。暂停、失败、结果缺失或无法解析均不登记阶段完成，继续核对受保护文件并保留现场。终端显示原生状态、运行编号及错误，AI 进度仍实时输出；`completed` 本身不替代团队门禁或业务验收。

旧需求继续沿用升级兼容清单指定的流程，迁移操作见教程；无 QA 短流程在明确迁移前仍可使用。已存在 QA 内容需保持完整，不为通过检查删除人工内容。旧无模板元数据的基线仍兼容；更早共享 plan/tasks 模式先明确迁移范围，保留原文、编号和证据。

## 配置与验证

- [workflow.yml](workflow.yml)：阶段、角色上下文、模板加载与写入范围。
- [run.py](run.py)：路径、基线、证据检查和执行入口；[direct.py](direct.py) 负责 Qoder 当前会话执行的指令、快照与交回校验；[gates.py](gates.py) 负责严格门禁与评审协议，[contracts.py](contracts.py) 负责离线 OpenAPI 与明确无 HTTP 契约校验。
- [roles/](roles/)：公共约定及产品、前端、后端、QA 的职责。
- [templates/](templates/)：公共和角色专用产物模板。
- [extension.yml](extension.yml) 与 [commands/](commands/)：原生扩展清单和十一个薄入口；无自动 hooks/events。
- 源码检出中的 `test_*.py`、`rehearse.py` 和 `verification/`：隔离回归、真实本机 CLI/Codex 替身检查及历次验证记录；不进入运行 ZIP。`rehearse.py` 依赖源码的 `test_gates.py`，只在完整源码检出中运行。
- 本机 1.2.2 的历史适配、自测与复核位于源码工作区 `tools/instruction-maintenance/verification/speckit-1.2.2-results.md`；此前配置设计依据位于源码 `PLAN.md`、`GATES-PLAN.md`。历史记录只支持其声明范围，不证明新安装或本轮业务交付。

```bash
python3 -B -m unittest discover -s tools/speckit-team -p 'test_*.py'
```

该命令仅在完整源码检出中运行，发现并运行全部 `test_*.py`，包括原流程、严格门禁及后续补充回归；单独运行 `test_run.py` 只包含原有的 70 项，不是全部门禁回归。

该验证支持入口与协议行为，虚构需求演练支持模板装配和阶段交接；二者不能证明 AI 最终内容质量、真实部署、外部链路或业务验收。实际验证范围与未执行项以 `verification/` 中的记录为准。

QA Kit 0.2.0 可配置 `contexts` 按选定任务的 `类型=design/prepare/run/verify` 加载内容。该标记只减少提示上下文，不改变任务、确认和结果门禁；旧任务保留完整上下文。更新 QA Kit 0.2.0 前先将已安装 team 升级到本版。
