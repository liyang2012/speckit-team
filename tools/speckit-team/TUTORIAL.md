# speckit-team 使用教程：从共享需求到测试交付

适用于扩展 `team 0.5.1`，要求 POSIX、Python `>=3.10` 及已安装依赖；安装需要 Spec Kit `>=1.2.2`。默认 Codex 执行器需要 Codex 和 Spec Kit CLI，Qoder 当前会话执行不需要这两个命令参与运行。两者优先共用项目 `.agents/skills` 中的 Spec Kit 入口；原生阶段仅在对应文件不存在时回退到本次代理的默认技能目录。Qoder／qoder-cn 使用 `--executor qoder`，备用目录为 `.qoder/skills`；路径不安全或检查报错不回退。实际验证范围以 verification 记录为准。

本教程用虚构的“筛选结果导出”需求说明操作。它不代表任何现有需求、业务规则、接口能力或已执行结果。需求目录、任务编号、版本、环境、人员和证据路径均应替换为实际值；JSON 示例只展示协议，不能原样提交为完成证据。

## 1. 先理解分工与工作流

**共享需求 → 适用研发角色设计、指定确认角色确认契约 → 研发计划、任务与角色评审 → 研发编码、自测、审查 → 部署并提测 → QA 执行、复测、回归 → 测试报告 → 产品验收与发布决策。QA 的计划、任务和评审可在研发编码后补齐。**

```mermaid
flowchart TD
    A[产品需求 产研测共同澄清] --> B[共享 spec]
    B --> C[共同设计 OpenAPI 或非 HTTP 契约]
    C --> V[格式及本地引用校验]
    V --> P[指定确认角色实际确认]
    P --> D[适用研发角色 plan 和 tasks]
    D --> E[适用研发角色评审通过]
    D -. 按需 .-> X[analyze 只读分析报告]
    E --> F[本角色研发实现 审查 mock 自测]
    B --> Q[QA plan/tasks/review 可后补]
    E --> Q
    F --> G[部署测试环境并 handoff]
    G --> H[QA 核对版本及测试准入]
    H --> I[QA 执行 复测 回归]
    Q --> I
    H -->|条件不足| G
    I -->|修复后部署新版本重新提测| F
    I --> J[report 交付质量结论]
    J --> K[产品业务接受及发布决策]
```

analyze 是独立按需分析，不是角色评审或编码的新前置。图中分支表示独立准备材料，入口实际逐阶段、串行执行，不自动启动多个 Agent。部署、真实环境验证和发布分别需要对应授权，本教程展示的顺序不会自动授权这些操作。

| 角色 | 产物 | 交付边界 |
| --- | --- | --- |
| 产品 | 共享 `spec.md`，业务接受与发布决定 | 交接明确需求、验收标准及未决事项；最终决定业务是否接受 |
| 前端 | `frontend/plan.md`、`tasks.md`，实现、自测、审查及提测证据 | 完成适用自测和审查；指定版本部署后满足提测条件，继续负责缺陷修复 |
| 后端 | `backend/plan.md`、`tasks.md`，实现、自测、审查及提测证据 | 适用的单元 mock 与接口 mock 实际执行通过；完成审查和部署，继续负责缺陷修复 |
| QA | `qa/plan.md`、`tasks.md`，用例/脚本、批次结果及报告 | 对指定版本给出有证据的质量结论、缺陷复测与回归结果和未覆盖风险 |

新需求默认严格门禁，QA 默认必需并在需求阶段参与可验收性评审。只有调用者显式登记不适用、理由和替代检查后才可裁剪；不能用缺少 QA 目录免除。升级兼容清单内的旧短流程在明确迁移前仍可使用，不要求普通实现自动进行真实环境测试。

“研发自测通过”“研发提测完成”“QA 报告交付”“QA 测试通过”“业务接受”“发布”分别判断。QA 可以交付不通过报告；产品和相关负责人决定风险接受及发布，AI 不代签。

## Qoder 直接执行与无契约需求

Qoder 接入、当前会话执行和契约不适用配置见 [README 对应用法](README.md#qoder-当前会话用法)。以下未指定执行器的示例保留默认 Codex 路径；Qoder 的 AI 阶段追加 `--executor qoder`，按返回文件执行后调用 `--finish`，不能在准备指令后就报告完成。配置与实际接口接受仍为本地入口操作，不启动 AI。

当用户明确本次没有接口或跨边界协议变化时，可 `configure-gates --contracts not_applicable --contracts-reason '实际理由' --contracts-alternative '实际替代检查' --execute`，然后跳过下面的 contracts 和 accept-contracts，直接各角色 plan。无需空契约、共享协作说明或前后端确认人；现有人工资料不删除，角色边界记入角色方案。QA、评审、依赖、自测和交付证据独立判断。仅无 HTTP 但仍有 Dubbo/MQ 等协议时继续原流程。恢复 `--contracts required` 后实际设计和确认，不能沿用配置变更前的通过回执。

## 2. 首次准备

在已初始化 Codex 或 Qoder 集成的目标项目根运行，先核实当前目录含 `.specify/`。安装方式和 ZIP / SHA256 分发见 [README](README.md)。本地源码安装及显式依赖安装：

```bash
specify extension add /实际源码目录/tools/speckit-team --dev
python3 -m pip install -r .specify/extensions/team/requirements.txt
TEAM_PROJECT_ROOT="$PWD"
TEAM_ENTRY="$TEAM_PROJECT_ROOT/.specify/extensions/team/run.py"
python3 --version
specify version
command -v codex  # 仅默认 Codex 执行器需要
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" --help
```

入口使用 Python 3.10 及以上版本和 POSIX 文件锁。`--dev` 是复制安装，Codex 不链接源码；更新源码后重新 `extension add /包目录 --dev --force`。ZIP 先校验 SHA256 并解压，再从解压目录安装，不能把本地 ZIP 路径直接传给 `extension add`。Python 依赖须与运行入口使用同一解释器，工具不会自动安装；缺依赖时明确失败。

本教程后续终端例子复用 `TEAM_ENTRY` 与 `TEAM_PROJECT_ROOT`。从子目录运行时仍传已定位根的绝对路径，不能根据 feature 参数选择另一个项目。源码旧 CLI 可将 `TEAM_ENTRY` 改为源码检出的 `tools/speckit-team/run.py`；不改变 feature 或门禁。

Codex 中可使用 `$speckit-team-contracts specs/实际需求`、`$speckit-team-plan specs/实际需求 --role backend`，以及同名十阶段 Skill。CLI 默认预览；Codex 可以把当前项目、feature、阶段及角色任务范围的明确自然语言要求或有效会话授权转换为 `--execute`。只读、预览、授权撤回或范围不明时不加入该参数，授权不自动跨阶段。接口接受仍需要当前版本的真实确认与实际人员，QA 不适用仍需要明确选择及理由，不据阶段执行授权推断真实环境或 Git 操作授权。`$speckit-specify`、`$speckit-clarify` 继续负责共享需求。Skill 名称不是终端命令；直接普通 `$speckit-plan` 不提供团队角色模板。

执行时显示原生运行状态与编号。只有 `completed` 且产物检查通过才登记结果；`paused`、失败或坏结果保留现场，不自动回滚或直接绕过团队入口 resume。进程完成不代表真实环境或业务验收通过。

Constitution 共用工作区规则，不为每个角色复制。角色说明见 [roles/](roles/)，公共与角色模板见 [templates/](templates/)。

## 3. 产品主责，共同形成共享规格

产品提供 PRD/来源、业务目标、范围、原型和验收标准。导出示例至少明确：导出范围、字段口径、权限、重复操作、状态、失败反馈和下载方式；这些内容要有实际依据，不能由示例推断已有系统行为。

尚未建立正式 feature，可在 Codex 对话发送：

```text
$speckit-specify
读取本项目 .specify/extensions/team/roles/common.md 和四份角色说明。
依据本次提供的 PRD/来源，为当前需求建立共享业务规格。
产品主责，前端、后端与 QA 共同评审。
明确目标、范围、规则和可验收场景，未知问题保留待澄清。
本轮只维护共享规格，不生成角色计划或实施代码。
不要沿用其他需求的活动目录；不执行 Git 写操作。
```

已有正式 feature 时明确给出目录并维护原规格，不重复新建。`.specify/assessments/` 的评估材料不是团队执行目录。使用 `$speckit-clarify` 解决影响设计的疑问。

记下实际目录，在终端设置：

```bash
TEAM_FEATURE_DIR='specs/替换为实际需求目录'
test -f "$TEAM_FEATURE_DIR/spec.md"
```

所有阶段都传共享父目录，不传 `frontend/`、`backend/` 或 `qa/` 子目录。入口只接受当前工作区 `specs/` 下已有的直接子目录，不接受符号链接。新终端需重新进入工作区、设置变量。

### 新需求默认门禁与旧需求迁移

新需求无需开关即可严格执行，默认 `qa=required`。纯文档等确实没有 QA 职责时，由调用者明确选择并登记实际理由和替代检查：

```bash
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" configure-gates "$TEAM_FEATURE_DIR" \
  --qa not_applicable --reason '实际不适用理由' \
  --alternative '实际替代检查与证据安排' --execute
```

升级时一次性兼容清单中的旧需求沿用原模式。选择某个旧需求启用严格门禁：

```bash
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" configure-gates "$TEAM_FEATURE_DIR" --qa required
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" configure-gates "$TEAM_FEATURE_DIR" --qa required --execute
```

`configure-gates` 不调用 AI，预览不写文件。旧需求配置后不能继续走旧模式；不会批量改旧产物或清空历史结果。QA 不适用需要调用者的明确决定，不由 AI 或目录检测代选，也不删除已有 QA 内容。

配置变化后先核对共享契约；缺少 OpenAPI / 明确无 HTTP 声明时回到下一节共同 contracts，再实际执行 `accept-contracts`。按变化协调所需角色 plan/tasks，单端、双端均完成本角色当前 review 后推进本角色 implement/handoff；QA 在自己的 implement/report 前补齐 plan/tasks/review；保留有效旧方案及完成事实，缺失或失效的基线按入口提示处理。QA 必需意味着自身实施/报告前有规划与评审，不意味着必须早于研发编码，也不自动授权真实环境测试。兼容清单缺失时默认严格，不重新扫描并放宽新需求。

## 按需求配置研发角色

旧配置默认双端。只有后端工作的需求，在实际契约确认前按已明确范围执行：

```bash
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" configure-gates "$TEAM_FEATURE_DIR" --dev-roles backend --execute
```

仅前端使用 `--dev-roles frontend`；双端使用 `--dev-roles frontend backend`。未指定时保留原角色配置，且不改变 QA/契约适用性。裁剪后的角色不要求 plan/tasks/review，也不要求该角色的接口确认人；已有文件与历史保留。配置变化后按当前输入确认和评审，不通过删除目录推断裁剪。QA 默认 required，但可在研发开始编码后准备自己的 plan/tasks/review；其自身实施和报告门禁保留。

## 4. 共同设计并实际确认接口

适用研发角色共同设计，产品确认业务含义，QA 可提前参与可验证性检查：

```bash
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" contracts "$TEAM_FEATURE_DIR"
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" contracts "$TEAM_FEATURE_DIR" --execute
```

不加 `--execute` 只检查前置条件并预览，不写文件、不启动 AI。本阶段生成或按本轮范围协调：

| 文件 | 内容 |
| --- | --- |
| 根 `coordination.md` | 团队协作说明：项目边界、角色职责、子方案入口、QA 适用性、交接与环境责任 |
| `contracts/README.md` | 契约索引、需求/验收关联、调用顺序、兼容及未决事项；不重复字段定义 |
| `contracts/openapi.yaml` | HTTP 请求、响应、字段、鉴权、错误及示例的唯一接口定义 |
| 非 HTTP 协议文档（适用时） | 实际 Dubbo、MQ 或其他协议约定；混合协议与 OpenAPI 并存 |
| `contracts/http-not-applicable.json`（仅无 HTTP 时） | 明确实际理由和替代契约，与 openapi.yaml 二选一 |

`coordination.md` 使用共享协作模板，保留在需求根目录；各角色详细方案仍使用各自的 `plan.md`。只有根 `plan.md` 的已有需求继续读取并原位维护旧协作说明，不自动迁移。若根 `coordination.md` 与根 `plan.md` 同时存在，预览和执行都会拒绝，先核对人工内容并保留唯一共享来源，AI 不擅自删除或覆盖。Workflow 的 `coordination_file` 由入口绑定实际路径，各阶段按该路径读取和维护。

已有旧根 `plan.md` 且角色基线仍登记旧公共方案模板时，入口以保存的 0.3.0 公共模板及当前其他模板重算旧组合，完全匹配才接受；本次改名不要求重做这些角色 plan/tasks，其他变化仍按原门禁处理。后续生成统一使用新模板。角色说明变化会使原严格评审失效，因此须重新完成必需角色 review，不能直接沿用旧通过回执；旧报告、自测及交付事实保留。

HTTP 默认采用 [OpenAPI 3.1.0](https://spec.openapis.org/oas/v3.1.0.html)，也支持已有 3.0/3.1 契约。[OpenAPI 模板](templates/common/openapi.yaml) 是有效格式示例，里面的路径、鉴权及字段都是虚构的，不能复制作为当前接口。按本轮需求和当前证据生成真实定义，复杂业务规则继续在 spec 中维护，并在接口描述与 README 索引中引用对应 FR/AC。详细角色设计留到后续计划阶段。

例如拆分字段定义，可在 openapi.yaml 写 `$ref: './schemas/export-request.yaml#/ExportRequest'`，目标文件是本需求 `contracts/schemas/export-request.yaml`。引用只允许 contracts 内 YAML/JSON 文件及 JSON Pointer；拒绝远程 URI、越界文件和符号链接，不联网取文件。`$id`、`$anchor`、`$dynamicRef`、`$dynamicAnchor` 暂不支持，改用普通本地 `$ref`。

Link 的 operationRef/operationId 必须关联本契约真实声明的 paths、webhooks 或使用中的 callback 操作，不能指向普通字符串、扩展对象或孤立的外部 Operation。跨文件操作先纳入实际契约；security 名称须在本契约 components.securitySchemes 定义。这些引用检查不代替权限与调用顺序的业务评审。

3.1 普通 Reference Object 在本团队范围内只允许 `$ref`、`summary`、`description`，不要放其他附加字段；Schema `$ref` 的附加约束按 JSON Schema 处理。3.0 普通/Schema 引用附加字段按规范忽略，PathItem 的合法附加项单独处理。

上传请求的 `encoding.headers`、Header 内 Schema，以及 OpenAPI 3.1 的 `contentSchema` 同样检查本地引用及实际目标。缺失、远程、越界或坏引用不能登记或复用确认；合法本地目标参与指纹。`contentSchema` 只检查子 Schema 及引用，不自动解码字符串内容或把注解当作业务执行结果。

若本轮确实只有非 HTTP 协议，在保留真实协议文档后写明确声明。以下只是写法示例，须换成实际范围与文件：

```json
{
  "schema_version": "1.0",
  "reason": "本轮范围仅涉及已核验的 Dubbo 调用，不新增或变更 HTTP 接口",
  "alternative_contracts": ["dubbo.md"]
}
```

将声明保存为 `contracts/http-not-applicable.json`，被引用的 `contracts/dubbo.md` 须真实存在且非空。文档/格式类工作确实没有接口时，可引用真实的 `collaboration.md`，说明实际替代协作与检查；不编造接口。不能拿 README、approval.json、gates.json 或声明自身充当替代契约。OpenAPI 与不适用声明不能同时存在；缺少 YAML 不能自动视作无 HTTP，HTTP 不适用也不等于 QA 不适用。

入口在 contracts 执行成功后自动检查格式与引用，实际 accept-contracts 前及后续读取当前确认回执时再次检查。严格模式缺少二选一产物会拒绝；旧模式纯 Markdown 契约继续兼容，选择 YAML / 声明后同样校验。新运行 contracts 阶段，两种模式均默认采用上述产物约定。格式校验通过后仍须共同审阅业务语义、权限、异常、兼容和可验证性。

指定确认角色实际审阅同一版接口后，由用户记录真实确认：

```bash
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" accept-contracts "$TEAM_FEATURE_DIR" \
  --reviewer 'frontend=实际前端评审人' \
  --reviewer 'backend=实际后端评审人' \
  --reviewer 'qa=实际测试评审人' --execute
```

默认要求当前 development_roles 中全部研发角色；用户明确选择时，可先通过 configure-gates --contract-confirmation-roles backend（或其他参与角色的非空子集）独立配置确认角色，随后只要求指定角色的实际确认人。该配置不改变前后端研发范围、评审和任务依赖；配置变化使旧确认失效。QA 和 `product=实际产品评审人` 可选。该命令不调用 AI，保存操作者声明和文件指纹，不验证身份或自动证明语义正确。AI 不自行代签。

共享 spec、入口选定的协作说明（新根 `coordination.md` 或兼容旧根 `plan.md`）、contracts（包含 OpenAPI、本地引用文件或不适用声明）或严格角色/QA/契约适用性配置发生实质变化使旧确认失效，需实际重新评审确认。共享文件的路径与内容都参与指纹，手工改名后需重新确认和协调后续基线。影响两端实现的未决事项应在确认前处理，不能在个人方案里私自增加接口事实。OpenAPI 合法只说明结构和引用符合检查，不证明业务正确，不替代指定确认角色实际确认。

## 5. 使用角色模板分别生成计划

```bash
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" plan "$TEAM_FEATURE_DIR" --role frontend --execute
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" plan "$TEAM_FEATURE_DIR" --role backend --execute
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" plan "$TEAM_FEATURE_DIR" --role qa --execute
```

按 development_roles 只运行适用研发角色；各命令独立执行、审阅，双端无先后要求。上面的 QA plan 可后补，不是研发评审和编码的前置；QA tasks/review 同理。入口使用团队专用 prompt 实际读取公共计划结构和选中角色内容，预览展示模板身份，基线保存版本及指纹；不会调用工作区公共开发模板生成 QA 计划。

这里的公共计划结构是 `templates/common/plan.md`，它与 `templates/frontend/plan.md`、`templates/backend/plan.md` 或 `templates/qa/plan.md` 组合，生成角色目录的详细方案。它与生成根 `coordination.md` 的 `templates/common/coordination-plan.md` 职责不同，不改角色方案的文件名。

| 计划 | 审阅重点 |
| --- | --- |
| 前端 | 真实页面仓库、组件与状态、权限、接口适配、失败反馈、组件/交互和模拟接口验证、代码审查与提测条件 |
| 后端 | 服务/数据/业务规则、异常/幂等/兼容、适用投影链路、单元 mock 与接口 mock、自测证据、审查与提测条件 |
| QA | FR/AC 到测试的映射、范围/风险、层次、环境/数据、观察点、进入/退出条件、复测回归和报告责任 |

每份计划写明覆盖的验收条目、实际仓库、角色范围和依赖。前端不根据某个 Java 仓库名字带 `web` 推断页面归属。QA 不被机械要求业务实现、数据库模型或研发 mock 自测。

严格角色 plan 还会维护本角色 `governance.json`，例如：

```json
{
  "schema_version": "1.0",
  "repositories": ["jzt-item-cc/jzt-item-server"],
  "no_repository_reason": ""
}
```

按实际目标登记仓库或模块，不填写个人绝对路径；目录必须存在、唯一且没有符号链接。入口沿目录向上绑定模块、项目和根 AGENTS。纯文档或 QA 只在需求目录准备材料时，可以登记空数组，但须填写实际 `no_repository_reason`，由评审核对其与方案/任务一致。登记及适用规则纳入当前评审证据；新增、删除或修改规则须重评。登记只在 plan 阶段协调，其他阶段不能改它。

研发计划必须安排审查的时点、范围、执行者、适用检查项及 `verification/code-review.md`；采用目标项目 AGENTS / Constitution 指定的审查标准，Java 等项目专项要求继续生效。需求正文仍唯一保存在根 `spec.md`，接口唯一保存在共享 `contracts/`。

## 6. 拆任务、按需分析与角色评审

```bash
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" tasks "$TEAM_FEATURE_DIR" --role frontend --execute
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" tasks "$TEAM_FEATURE_DIR" --role backend --execute
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" tasks "$TEAM_FEATURE_DIR" --role qa --execute
```

任务用公共格式与对应角色内容生成。每条包含编号、唯一负责人、目标、路径、依赖、验证方式、证据和完成条件，研发必须有实际代码审查任务。严格模式明确提测前置、提测汇总、QA、报告、发布及 future 的工作边界，评审将实际编号映射到本轮 FR/AC；提测汇总不能成为自己的前置。QA 将准备、执行、缺陷复测/回归和报告分开；真实环境执行仅在用户明确要求该需求进行真实测试时纳入，默认先完成适用的准备和隔离验证。

下面是写法示例，并非实际任务清单：

```text
frontend/tasks.md:
- [ ] T001 [US1] 负责人=frontend；实现交互；路径：实际页面文件；依赖：已确认接口；验证：交互测试；证据：frontend/verification/self-test-results.md；完成条件：适用验证通过。

backend/tasks.md:
- [ ] T001 [US1] 负责人=backend；实现接口；路径：实际服务文件；依赖：已确认接口；验证：单元 mock 和接口 mock；证据：backend/verification/self-test-results.md；完成条件：两层实际通过。

qa/tasks.md:
- [ ] T001 [US1] 负责人=qa；设计用例；路径：qa/test-cases.md；依赖：已确认 FR/AC；验证：覆盖评审；证据：qa/verification/case-review.md；完成条件：预期可观察、可断言。
- [ ] T002 [US1] 负责人=qa；准备隔离脚本；路径：实际测试仓库；依赖：qa:T001；验证：mock 条件下真实运行脚本；证据：qa/verification/evidence/mock-run.md；完成条件：脚本有有效断言且实际执行。
```

同一角色文件内编号唯一，同行恰好一个 `负责人=当前角色`；严格模式的明确任务依赖用 `backend:T001`，同角色也带前缀，不使用裸编号。未得到其他角色实际编号时保留待对齐，不虚构依赖完成。根目录不新建汇总 `tasks.md`，旧根任务不自动拆分。

实施选择和完成历史采用同一任务语法，编号前的合法多空格或 Tab 不会造成漏识别。重新生成任务时，已完成任务被重置、删除或改写会返回失败并保留旧基线；初次生成与未完成任务协调仍可执行。失败后审阅实际文件差异，入口不自动回滚。对应历史修复证据保留在完整源码检出的 `verification/task-contract-repair-results.md`，不随运行包分发。

入口检查引用存在、唯一负责人及依赖图无环，即使全部任务已勾选也拒绝循环。研发前置任务不得依赖研发角色的提测汇总、QA、报告、发布或 future 阶段。研发角色被裁剪或 QA 不适用时不得引用该角色任务；QA 必需时可依赖提前准备任务，评审须确认其不要求先完成提测后的执行。

任务不等于用例。任务跟踪工作，用例描述前置数据、步骤和预期，报告记录执行结果；已有用例/缺陷平台可引用链接，不重复维护。

### 按需一致性分析

角色方案和任务齐备后，可独立运行 analyze：默认范围为适用研发角色，也可显式选择某一角色。它读取共享 spec、适用协作说明/契约及所选角色 plan/tasks；完整的 QA 方案/任务可作团队范围的参考。分析需求依据、必要性、重复、歧义、治理冲突、覆盖和跨角色依赖，输出问题位置、严重程度、覆盖摘要及最小修复建议。

```bash
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" analyze "$TEAM_FEATURE_DIR" --execute
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" analyze "$TEAM_FEATURE_DIR" --role backend --execute
```

analyze 不要求契约已确认或已有 review 通过回执；本阶段只读，不改输入、不修复问题、不生成评审回执，也不成为编码的新前置。缺少本次所选角色的核心 plan/tasks 时，先补齐该角色产物；未准备的 QA 资料不阻塞研发范围分析。分析发现的问题在后续独立步骤处理，不能把分析报告当成角色评审通过。

### 各角色评审

研发实施前按显式 `development_roles`，单端、双端均完成本角色 plan/tasks 和当前 role review 后推进本角色编码。以下为双端各自命令，单端只执行配置中的那一条角色 review；QA review 移到自己的实施/报告之前：

```bash
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" review "$TEAM_FEATURE_DIR" --role frontend --execute
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" review "$TEAM_FEATURE_DIR" --role backend --execute
```

严格 review 使用本地专用提示，逐项检查需求覆盖、契约一致性、适用治理、任务依赖和交付责任；研发增加提测映射；每个角色完整核对这些共享责任及清单，并按实际跨角色依赖检查接口、责任和需求覆盖。单端、双端均不额外强制 team review。它只写本轮评审 Markdown/JSON，入口生成回执；不改来源或自动修复问题。CRITICAL/HIGH、明确 blocking 风险及失败检查均阻塞并返回非零；无阻塞时自动放行，不增加人工审批。最近一次评审失败或中断不能复用旧通过，修复后重新 review。旧模式角色 review 仍为原生 analyze、团队 review 仍只读。评审不能代替真人接受和真实测试。

手动 team review 入口仍可使用，但不作为单端或双端实施的默认前置，也不自动生成或伪造团队通过回执。若角色评审后新增未通过或中断的 team review，须重新当前角色 review，按其上下文提供的既有团队材料核对未解决问题；本轮角色通过后即可继续，不要求再跑 team review。

严格评审还包含 `requirements_quality`，实际读取并绑定根 `checklists/` 与本角色清单；研发团队读取适用研发角色清单。清单未勾选不自动阻塞，只有相关明确阻塞且没有有效人工例外的事项阻塞依赖工作。新增、删除、正文实质变化或勾选变化使受影响评审失效；共享清单变化影响所有必需角色。实施也显式读取共享清单，不能因执行目录改为角色目录而漏读，不替评审人勾选。

每个研发评审 JSON 记录 `task_phases`（全部当前任务）、`delivery_scope`（FR/AC 对应任务）及 `common_task_ids`（共用前置任务），仅 pre_handoff 可进入提测集合。完整协议由严格评审模板提供，无需手写回执。QA required 时缺 plan/tasks 或 QA 回执，不阻塞无显式 QA 依赖的适用研发评审；QA 开始 implement/report 前须补齐。QA 目录缺失仍不代表不适用；显式 QA 依赖缺失或未完成时继续阻塞依赖它的工作。

首次评审输出路径若已存在人工报告而无有效入口归属记录，入口拒绝派发和覆盖。先保留原文，由操作者整理冲突，再重试；不要让 AI 删除或改名。入口管理的失败尝试可重跑。各阶段检查生成文件与目录，不接受符号链接，发现越界内容时不登记成功，也不自动删除实际变更。

## 7. 研发实施，QA 按实际时点补齐准备

选择实际任务清单中依赖已满足的编号：

严格模式检查全部直接和间接前置。所选任务本身可未完成；同一批次选择的前置任务不视为已完成，需要先执行并验证前置任务，再执行后继任务。

```bash
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" implement "$TEAM_FEATURE_DIR" --role frontend --tasks T001
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" implement "$TEAM_FEATURE_DIR" --role frontend --tasks T001 --execute
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" implement "$TEAM_FEATURE_DIR" --role backend --tasks T001 --execute
# QA 可在研发编码后补齐自己的 plan/tasks/review；以下先完成 QA 评审，再实施实际任务。
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" review "$TEAM_FEATURE_DIR" --role qa --execute
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" implement "$TEAM_FEATURE_DIR" --role qa --tasks T001 --execute
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" implement "$TEAM_FEATURE_DIR" --role qa --tasks T002 --execute
```

编号、负责人、基线及明确跨角色依赖由入口检查；严格模式检查本角色当前通过回执；QA 还须适用研发角色的有效评审。角色评审缺失、失效或依赖未完成时，暂停依赖它的实施。实际业务前置条件由实施 Skill 读取任务与证据核对。命令不自动接管其他角色，也不启动子代理。研发完成适用自测和代码审查；QA 可提前生成用例、准备脚本与专用数据方案，并完成明确范围的隔离验证。

在当前清单实际实施后，可做原生收敛检查：

```bash
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" converge "$TEAM_FEATURE_DIR" --role frontend --execute
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" converge "$TEAM_FEATURE_DIR" --role backend --execute
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" converge "$TEAM_FEATURE_DIR" --role qa --execute
```

converge 只按角色职责追加缺口任务，不实施新任务、不替代 QA 报告或全局验收。严格模式新增研发任务后重新进行受影响研发角色 review；QA 任务变化需要自己的评审，未被研发显式依赖的 QA 材料不使适用研发评审失效。随后用实际编号 implement。只勾选任务不使评审失效，任务定义、方案或依赖变化会使回执失效；执行证据放 verification，不往任务正文追加执行日志。

研发实施时读取 `templates/common/delivery.md`，同步维护 `frontend/delivery.md` 或 `backend/delivery.md` 的状态、版本、影响范围、验证摘要和未完成项。影响范围说明实际项目/模块、页面/接口、表/字段、配置，以及适用 MQ、任务、ES、缓存和 DataX 对象；区分直接变更与关联业务影响，列出需要回归的场景和依据/验证证据。不适用的类别写明理由，未核验项保留待核验，便于 QA 确定影响回归。根 `delivery.md` 汇总技术证据与实际业务接受/发布决定。

Mock 通过只支持对应验证层。后端适用的单元和接口 mock 实际通过、不适用层有依据与替代检查后可标记自测完成；未部署时不能标记提测完成。真实访问按项目环境和数据授权执行，`--execute` 不是部署、数据写入或真实测试授权。

## 8. 实际部署后，研发提测

部署由已经授权的责任人或部署方式完成，`handoff` 不执行部署。研发实施任务根据实际结果维护 `frontend/verification/handoff.json` 或 `backend/verification/handoff.json`，同时提供非空自测、审查及部署证据。

严格模式后端协议 1.1 示例；旧模式继续使用 1.0 且不含 task_ids：

```json
{
  "schema_version": "1.1",
  "role": "backend",
  "version": "v1",
  "environment": "dev",
  "deployed": true,
  "scope": ["FR-001"],
  "task_ids": ["T001", "T002", "T003"],
  "self_test": {
    "unit_mock": "passed",
    "interface_mock": "passed",
    "evidence": ["backend/verification/self-test-results.md"],
    "reason": ""
  },
  "code_review": {
    "status": "passed",
    "blocking_findings": 0,
    "evidence": ["backend/verification/code-review.md"]
  },
  "deployment_evidence": ["backend/verification/deployment.md"],
  "known_issues": [],
  "not_verified": ["mock 未覆盖的实际下游链路，由后续授权测试验证"]
}
```

`task_ids` 是本轮 scope 在已通过角色评审的 delivery_scope 中所映射任务与 common_task_ids 的并集，示例编号需替换。入口要求声明集合完全一致、无重复、负责人正确、全部完成且依赖有效；不得少列审查/自测，也不要求范围外 future 已完成。提测自身、QA、报告和发布不进前置集合。

`version` 应使用能够识别实际部署的制品、构建或版本标识。`deployed` 只能依据实际部署填写；证据须说明范围、实际执行和结果，不能只用空文件凑齐。前端按模板记录适用的组件、交互及模拟接口验证；无适用层时写实际理由和替代检查。

准备就绪后：

```bash
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" handoff "$TEAM_FEATURE_DIR" --role frontend --execute
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" handoff "$TEAM_FEATURE_DIR" --role backend --execute
```

入口检查就绪条件，缺少部署、自测、审查或证据时直接停止，保留已有自测结论。成功生成本角色 `verification/handoff.md` 与 `handoff-receipt.json`，记录共享基线、方案/任务定义、已评审必需集合及完成状态、输入及证据指纹。严格模式只勾选提测汇总任务不使回执失效；前置任务重新打开、映射变化或新版本证据需重新核对。该工具记录不能代替 QA 的实际准入核对、系统验证或身份认证，也不能手改绕过检查。

提测检查本轮必需集合的全部可达前置依赖，回执以 `closure_completion` 绑定其角色、编号和完成状态。比如后端依赖前端、前端又依赖 QA 准备，QA 准备重开会使后端提测及关联环境报告失效；无关 future 和 QA 报告任务可以未完成。修复前没有该字段的严格提测回执需据当前证据重新 handoff，再重新生成关联环境报告；当前有效评审可复用，不因勾选变化要求重评。历史与完成事实保留，外部提测协议仍为 1.1。

QA 据提测记录核对版本、环境、范围、依赖、测试数据和已知问题。仍缺准入条件时记录阻塞原因并反馈研发；可以继续独立准备任务。

## 9. QA 执行、复测和回归，维护批次结果

用户明确要求真实测试并明确环境、服务、数据和副作用范围后，QA 才将对应实际执行任务纳入并运行 `implement --role qa --tasks <实际编号>`。通常默认 dev；FAT/TAT 需要明确指定。未要求真实测试时，保留适用的准备与 mock 结论，不将真实验证作为普通自测完成门禁。

执行结果保存在 `qa/verification/test-results.json`。`validation_layer=mock` 记录隔离验证。`validation_layer=environment` 时，`versions` 列出本批实际验证的角色和版本，`environment` 填实际环境。报告的 `scope` 可以只取这些角色已经提测的部分需求。涉及交付范围外的回归时，在 `regression` 中单独记录结果和证据。`batch_id` 区分批次。

下面展示一个“有条件通过”的协议示例；条件接受必须来自真实记录，不能照抄姓名或证据：

```json
{
  "schema_version": "1.0",
  "batch_id": "batch-001",
  "environment": "dev",
  "validation_layer": "environment",
  "versions": {"frontend": "v1", "backend": "v1"},
  "scope": ["FR-001"],
  "cases": [
    {"id": "C001", "requirement": "FR-001", "status": "passed", "evidence": ["qa/verification/evidence/c001.md"], "reason": ""},
    {"id": "C002", "requirement": "FR-001", "status": "not_run", "evidence": [], "reason": "实际未执行原因及影响"}
  ],
  "defects": [],
  "regression": {"status": "passed", "evidence": ["qa/verification/evidence/regression.md"], "reason": ""},
  "conclusion": "conditional",
  "test_finished": true,
  "conditions": [
    {"description": "实际允许遗留的条件、影响及后续安排", "accepted_by": "实际接受责任人", "evidence": ["qa/verification/evidence/risk-acceptance.md"]}
  ]
}
```

字段规则：

| 字段 | 允许值与要求 |
| --- | --- |
| `cases[].status` | `passed`、`failed`、`blocked`、`not_run`；后两者填写原因，执行项关联实际证据 |
| `defects[]` | ID、`open/fixed/closed`、是否阻塞、负责人、证据、`retest`；复测值为 `passed/failed/not_run/not_applicable` |
| `regression.status` | `passed/failed/not_run/not_applicable`；不适用须有实际理由，执行结果须有证据 |
| `conclusion` | `passed/failed/conditional`，分别对应通过、不通过、有条件通过 |
| `test_finished` | 是否满足本批次结束条件；不通过报告可在测试尚未结束时交付 |
| `conditions[]` | 有条件结论的条件、真实接受者和接受证据，不由 AI 编造签认 |

本地证据路径相对于共享 feature，必须在该范围内、实际存在且非空；HTTPS 可作为引用，但入口只检查引用形式，不联网验证内容。报告声明与哈希不能自行证明实际部署、外部系统结果或人的身份。

缺陷修复后，研发重新自测、审查并部署新版本，重新 handoff；QA 用新 `batch_id` 和新版本执行复测与影响回归。保留旧批次输入与输出的独立副本/索引，再更新当前结果，不能直接把旧报告当作新版本通过。实现缺陷通常不改变共享接口；需求或接口变化另按第 11 节处理。

## 10. 交付报告与业务验收

```bash
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" report "$TEAM_FEATURE_DIR" --role qa
python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT" report "$TEAM_FEATURE_DIR" --role qa --execute
```

report 基于当前 `test-results.json`、需求、QA 计划/任务和提测记录生成 `qa/verification/test-report.md` 与 `test-report.json`。入口检查版本、批次、证据与结论条件；严格模式还检查 QA 自身及适用研发角色当前通过回执，报告任务自身勾选不使记录失效。不执行新的测试，不自动认定产品已验收或可以发布。

handoff 和 report 两阶段在实际派发前保存已有汇总正文及回执原始字节，包含首次人工报告、人工接收备注或格式损坏的旧回执。快照位于本角色 `verification/history/summary-attempts/<内容指纹>/`，只供追溯恢复，不是当前通过记录。派发失败或中断仍保留快照，不自动回滚当前文件；已有快照冲突或残缺时先核对，不让 AI 删除、补写或覆盖历史。默认预览不生成快照。

| 结论 | 最低检查条件 |
| --- | --- |
| 通过 | 用例全部通过、无 open 缺陷、阻塞缺陷已关闭、fixed/closed 缺陷复测通过、回归通过或有理由的不适用，满足测试结束条件 |
| 有条件通过 | 本批交付范围内至少有一条用例实际通过，并满足测试结束条件。其余未执行项或非阻塞遗留问题须有真实风险接受记录。失败用例、未关闭的阻塞缺陷、未复测通过的修复以及未通过的必要回归均阻塞此结论 |
| 不通过 | 如实记录失败、阻塞、未执行和风险；报告可以交付，`test_finished` 可为 false |

报告应注明实际版本/环境/层次、范围、执行统计、缺陷与复测、回归、未覆盖风险、结论和接受条件。Mock 报告即使通过，也只表示相应 mock 层通过。

产品按共享 spec 和报告记录业务接受；相关负责人记录发布决定，可使用交付模板汇总研发角色 `delivery.md` 中的影响范围和技术证据，维护根 `delivery.md`。工具没有产品签认或自动发布入口。报告交付和测试通过分开，阻塞缺陷未解决不能视为需求可发布。

## 11. 输入、模板或版本变化后如何继续

| 情况 | 处理方式 |
| --- | --- |
| 共享需求/协作计划/接口实质变化 | 产品明确变更 → 共同调整接口 → 实际重新确认 → 协调受影响角色 plan/tasks/用例 → 评审后继续 |
| 已有严格需求缺少 OpenAPI / 明确无 HTTP 声明 | 共同 contracts 补真实契约 → 格式校验 → 实际 accept-contracts → 协调角色 plan/tasks → 角色 review；历史完成事实保留 |
| 单个角色计划实质变化 | 通过该角色 plan 对齐，随后重新 tasks；严格模式重新角色 review，其他角色不受影响时无需重做方案 |
| 仓库/模块治理登记实质变化 | 通过本角色 plan 协调 governance.json，再 tasks 和角色 review；不能手改登记后跳过 plan |
| 已登记项目治理规则新增、删除或实质修改 | 核对影响，必要时协调 plan/tasks，再重做受影响角色 review |
| 共享或角色质量清单实质变化（含勾选） | 检查相关明确阻塞项及有效例外，再重做受影响角色 review；共享清单影响全部必需角色 |
| 模板版本/内容变化 | 审阅升级差异，通过本角色 plan/tasks 协调，保留人工内容和历史证据；不批量覆盖旧 feature |
| 只勾选任务完成 | 严格评审仍有效；提测前置任务重新打开会使提测失效，提测/报告自身勾选不使记录失效 |
| 任务定义、依赖或新增任务 | 严格模式重新受影响角色 review；实际跨角色依赖变化时核对受影响角色，独立 QA 材料变化不影响有效研发评审；不改编号或重置已完成事实 |
| 研发角色、契约确认角色或 QA/契约适用性变化 | 调用者 configure-gates 明确登记 → 契约 required 时实际重新确认接口 → 协调所需 plan/tasks → 适用角色 review |
| 执行证据补充 | 记录 verification，按最终输入及版本重新核对提测/报告 |
| 修复版本、提测输入/证据变化 | 旧提测记录/报告失效；修复部署后重新 handoff，新批次 results 再 report |
| 阶段失败/中断 | 核对已写文件和原生运行状态，修复具体问题，再由同一入口重跑阶段 |
| 汇总人工内容、坏旧回执或快照冲突 | 查看 summary-attempts 原文备份及当前文件；备份不授予通过，冲突或残缺先核对，不手改有效回执绕过校验 |

方案内容及相关基线不变时，重跑 plan 保留有效 tasks 关联；实质变化后再协调 tasks。输入只按 README 0.4.0 说明归一化明确格式差异，不对文字改写、代码块、缩进或清单状态作同义推断。旧原字节摘要不能追认已发生的格式变更；回执和实际证据仍逐字节核验。保留任务编号、人工内容、勾选、来源和证据，不手改基线或提测完成记录规避检查。

原生运行记录位于 `.specify/workflows/runs/`，可用 `specify workflow status` 查看。当前入口未封装安全恢复上下文，不脱离入口直接使用原生 resume。

## 12. 常见问题与速查

| 提示或现象 | 处理 |
| --- | --- |
| 需求目录不合法/缺少 spec | 传当前工作区 `specs/` 下正式 feature 父目录，不传角色目录或 assessment |
| 接口未确认/共享基线变化 | 先实际评审，由用户记录当前版本确认，再协调角色计划和任务 |
| 严格接口缺少 YAML / 明确无 HTTP 声明 | 回共同 contracts 按实际范围补产物；不能只用目录缺失免除 HTTP |
| OpenAPI 格式、引用或不适用声明失败 | 修正真实定义、JSON Pointer、contracts 内文件或实际理由；不要以人工确认绕过格式检查 |
| 缺少 OpenAPI 校验依赖 | 在执行入口的同一个 Python 环境显式安装 requirements.txt；入口不会自动安装 |
| 方案或模板基线失效 | 通过本角色 plan 再 tasks 协调差异，保留既有内容 |
| 治理登记缺失、非法或基线变化 | 严格角色 plan 补实际目标目录或无仓库理由，再协调 tasks；不手改基线 |
| 治理或需求质量 evidence 不完整 | 实际读取并引用本轮所有治理输入或清单；不以共享 spec 一项替代 |
| 任务负责人、编号或依赖不匹配 | 检查唯一编号、唯一负责人、角色前缀及实际依赖证据 |
| QA 默认必需但缺产物/回执 | 研发没有显式 QA 前置依赖时可先编码；QA implement/report 前补齐自己的 plan/tasks/review。确实不适用由调用者配置理由/替代检查；不删人工内容 |
| 当前角色评审缺失或失效 | 单端、双端均完成本角色当前 review；QA 实施/报告另须自己的及适用研发角色的 review。修复阻塞或输入实质变化后重评 |
| 提测 task_ids 不一致或前置任务未完成 | 按已通过映射计算本轮 scope 并集与 common_task_ids，完成实际任务，不手写回执绕过 |
| 提测就绪条件不满足 | 检查实际部署、自测、审查和非空证据，不把自测通过直接当成提测完成 |
| 旧版本报告或提测记录失效 | 核对当前版本/输入/证据，研发重新提测，QA 新批次复测回归后再报告 |
| 结论不能通过检查 | 核对失败/未执行用例、阻塞问题、复测、回归和实际风险接受记录 |
| 汇总备份冲突或残缺 | 核对已有快照原文与元数据，保留人工文件；不要让 AI 删除或覆盖历史 |
| 同一需求已有本机阶段运行 | 等运行结束，不删除锁来强行并发 |

所有命令都接在 `python3 -B "$TEAM_ENTRY" --project-root "$TEAM_PROJECT_ROOT"` 后；不加 `--execute` 预览：

| 命令形式 | 用途 |
| --- | --- |
| `contracts FEATURE` | OpenAPI / 无 HTTP 声明、契约索引及根 `coordination.md` 协作说明（旧需求原位维护根 `plan.md`）；执行成功后校验 |
| `configure-gates FEATURE --qa required` / `--qa not_applicable --reason 理由 --alternative 替代检查` | 明确严格模式与 QA 适用性；旧需求迁移 |
| `accept-contracts FEATURE --reviewer 'frontend=姓名' --reviewer 'backend=姓名'` | 用户记录真实接口确认 |
| `plan FEATURE --role backend` | 对应角色计划；frontend/qa 同理 |
| `tasks FEATURE --role backend` | 对应角色任务；frontend/qa 同理 |
| `analyze FEATURE [--role backend]` | 独立按需只读分析；默认适用研发角色，frontend/qa 同理；不生成评审回执 |
| `review FEATURE --role backend` / `review FEATURE` | 严格角色评审 / 按需兼容团队评审及入口回执；旧模式只读 |
| `implement FEATURE --role backend --tasks T001` | 指定角色任务实施；frontend/qa 同理 |
| `converge FEATURE --role backend` | 当前角色缺口检查；frontend/qa 同理 |
| `handoff FEATURE --role backend` | 根据实际证据提测；frontend 同理 |
| `report FEATURE --role qa` | 指定批次质量报告 |

## 附录：工具辅助记录和兼容范围

| 自动记录 | 用途 |
| --- | --- |
| `contracts/approval.json` | 用户声明的接口评审人与共享输入指纹 |
| 各角色 `spec.md` | 共享需求引用入口，适配原生 Skill；不能另写业务事实 |
| 严格角色 `governance.json` | plan 登记实际仓库/模块或无仓库理由，评审绑定其适用治理规则 |
| `contracts/gates.json` / `.specify/team-gates/legacy-features.json` | 明确 QA 适用性 / 升级时的旧需求名单，不运行时扫描免除 |
| 角色 `verification/review.md/json` 和 `review-receipt.json` | 当前角色严格评审输入、检查、发现与入口结论 |
| 根 `verification/team-review.md/json` 和 `team-review-receipt.json` | 按需兼容团队严格评审当前基线；不作为默认实施前置 |
| 各角色 `.team-baseline.json` | 共享输入、方案与任务对应关系、模板版本及来源指纹 |
| 研发 `verification/handoff-receipt.json` | 当前提测版本、输入和证据指纹 |
| QA `verification/test-report.json` | 当前测试输入、版本、层次、结论和证据记录 |

工具明确设置工作区和角色执行目录，并用 `SPECIFY_FEATURE_NO_PERSIST=1` 保护活动 feature 指针。没有修改普通业务 feature 的公共模板或原生 Skill；implement/converge 保持原生协议，plan/tasks 和严格 review 在团队局部生成。当前 `common/plan.md` 为 0.4.2、`common/coordination-plan.md` 为 0.4.4，`common/contracts.md`、`common/openapi.yaml` 保持 0.4.1，`common/delivery.md` 为 0.5.0，`common/review.md` 为 0.5.2，其余模板保留各自身份；扩展版本以 extension.yml 为唯一来源；首版通用化改变的角色说明/后端模板按内容指纹重新协调，未变模板不会随包升级自动失效。已有严格需求下次需补新契约并重新实际确认，旧模式纯 Markdown 继续兼容；不批量迁移，不撤销已记录自测和交付事实。

角色说明限制本轮职责但不构成文件权限沙箱，本机锁不代表跨机器锁。预览无写入，实际执行后仍需审阅产物和证据。入口回归与虚构需求演练在完整源码检出的 `test_*.py`、`rehearse.py` 和 `verification/` 维护，不进入运行包；真实 AI 内容质量、部署、外部链路和业务验收未被这些隔离检查证明。

配置参考见 [README](README.md)，执行逻辑见 [run.py](run.py)，阶段指令见 [workflow.yml](workflow.yml)。历史角色计划与门禁设计依据位于完整源码检出的 `PLAN.md` 和 `GATES-PLAN.md`。
