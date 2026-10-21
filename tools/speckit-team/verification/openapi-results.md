# 团队 OpenAPI 契约改造与验证

日期：2026-10-10。工具版本保持 speckit-team 0.4.0；共享契约模板组独立使用 0.4.1。仅改团队配置工具、模板、说明和隔离验证，不修改实际 feature 或原生 Skill。

## 最终行为

- HTTP 契约默认由共同 contracts 阶段生成 `contracts/openapi.yaml`，默认 OpenAPI 3.1.0，入口支持 3.0.x / 3.1.x。请求、响应、字段、鉴权、错误和示例唯一维护在结构化契约中，README 仅维护索引、需求引用、调用顺序及未决事项。
- 本轮确无 HTTP 时，用 `contracts/http-not-applicable.json` 明确 `schema_version=1.0`、实际 `reason`、非空 `alternative_contracts`，引用 contracts 内实际非空的协议或协作文档。不能用 README、approval、gates 或声明自身充当替代契约；声明与 OpenAPI 不能共存。该选择与 QA 适用性独立，业务合理性仍须共同审阅。
- contracts 成功退出后、accept-contracts 确认前，以及后续获取当前确认回执时执行离线校验。AI 返回零、文件存在、伪造匹配指纹均不能绕过格式校验。实际接口确认仍由前后端人员审阅后登记，AI 不代签。
- 校验使用成熟 OpenAPI 元规范、结构与语义校验器，并解析实际本地引用，检查外部 Schema 和非 Schema 对象。先校验原文结构，避免引用展开洗掉不合法的 `$ref` 位置；展开仅用于进一步检查本地组件。
- YAML 拒绝重复键、非 JSON 数据值和循环别名；JSON 文件按严格 JSON 解析。`$ref` 仅允许 contracts 内 YAML/YML/JSON 文件和 JSON Pointer，支持合法递归 Schema、跨文件 Schema 和目录内相对路径。拒绝远程、绝对、越界、符号链接、缺失或坏引用；解析器只能读取预加载的本地契约，不自动联网。
- 为保证离线可核验，暂不支持 JSON Schema `$id`、`$anchor`、动态/递归锚点及自定义方言，明确报错而不部分解析。标准 3.1 方言可用。URL 元数据如 servers/contact/externalDocs 不访问；外部示例只允许 contracts 内真实文件。
- Link 的 operationRef/operationId 只关联本契约真实 paths、webhooks 或使用中的 callback 操作；外部孤立 Operation 须先纳入实际契约。security 名称须匹配本契约实际定义的 securitySchemes。入口核对机械关联，操作适用性、权限正确性和业务调用顺序仍由实际评审判断。
- 团队范围内 3.1 普通 Reference Object 只允许 `$ref`、`summary`、`description`，额外字段拒绝；3.1 Schema 引用保留附加约束，3.0 普通及 Schema 引用附加字段按规范忽略。PathItem 合法附加项按其上下文处理，业务字段名及示例/default 字面数据不能被当作规范引用。

依据：[OpenAPI 官方规范](https://spec.openapis.org/oas/v3.1.2.html)。入口检查结构和版本关联，不证明业务语义、实现兼容或运行结果。

## 实现与兼容

入口：[run.py](../run.py)；离线校验：[contracts.py](../contracts.py)；阶段提示：[workflow.yml](../workflow.yml)；依赖：[requirements.txt](../requirements.txt)。

共享模板：[契约索引](../templates/common/contracts.md)、[有效虚构 OpenAPI 示例](../templates/common/openapi.yaml)。实际派发包含完整 YAML 示例及模板 SHA 身份；示例不可当作现有系统契约。其他原 13 份模板及严格模板保持内容与身份，工具版本不使它们自动失效。

旧模式纯 Markdown 契约继续兼容；主动采用 YAML 或不适用声明后同样校验。新运行 contracts 阶段，两模式均采用新产物约定。已有严格需求缺产物时，回 contracts 协调实际契约 → 实际重新 accept-contracts → 协调角色 plan/tasks → 角色及团队 review。原需求、任务完成、自测、审查、部署和交付记录不批量改写或撤销；旧评审不能当作新契约的放行依据。

依赖在本机入口 Python 环境已存在；本轮未自动安装。其他开发者依 [使用说明](../README.md) 显式安装；缺依赖时清晰拒绝，不降级为“通过”。

## 实际验证

以下结果来自最终稳定实现；全量回归和完整演练结束后只补充本验证记录，没有再改实现。

| 检查 | 实际结果 |
|---|---|
| 全量回归 | **284/284 通过**，142.990 秒，无跳过；保留原有回归并加入契约和入口检查 |
| 契约模块聚焦回归 | **79/79 通过**，1.153 秒；包含允许与拒绝路径 |
| 独立复核 | **102/102 通过**（模块 88、真实入口 14）；原始输入文件字节不变，四类网络读取哨兵实际调用总数为 **0** |
| 原生 Workflow 参数绑定 | 严格／旧模式 **2/2 通过**；实际解析并展开最新完整 YAML 模板、0.4.1 模板身份及真实路径，无未展开参数 |
| 旧模式完整离线演练 | **16 个成功步骤、6 个预期拒绝路径**，记录 50 个虚构产物指纹 |
| 严格模式完整离线演练 | **31 个成功步骤、20 个预期拒绝路径**，记录 191 个虚构产物指纹 |
| 演练隔离 | 两模式均保留活动 feature 指针，结束后清除临时 feature |
| 语法及模板 | 10 个 Python 文件语法通过；新 OpenAPI 模板通过实际严格契约校验；原生 Workflow info 解析成功，工具版本仍为 0.4.0 |
| 原生集成完整性 | integration status 为 **ok**；22 个托管文件无缺失、无修改，清单无非法路径或未检查项 |
| 历史与边界保护 | **1007 个受保护文件指纹全部未变**，包括实际需求、原生 Skill、.specify、根 AGENTS、审查基准和其他既有模板 |
| 文档链接 | 7 份更新说明中的 **74 个本地链接均有效** |

专项问题及重检证据见 [独立审查报告](openapi-code-review.md)，完整允许和拒绝流程见 [离线演练结果](openapi-rehearsal-results.json)。离线流程验证的是实际入口及门禁逻辑，虚构产物不构成真实接口、自测、部署或业务验收证据。

## 验证边界

测试实际运行入口、格式校验、文件指纹和回执检查，仅替换最终 AI 派发。离线演练使用 SIMULATION ONLY 虚构产物；没有运行真实 AI 生成或实际业务接口，没有 Git、部署、真实中间件操作或人员身份验证。原生集成状态只说明托管文件完整性，不能代替语义评审、业务验收或发布决定。
