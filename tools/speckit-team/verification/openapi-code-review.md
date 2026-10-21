# speckit-team OpenAPI 契约门禁独立复核

日期：2026-10-10。方式：独立代理只读审查最终实现、模板、Workflow 和教程，在临时工作区运行专项；只写入本报告。

结论：本轮共同接口设计已接入 OpenAPI YAML、离线规范及本地引用检查和实际人员确认门禁。复核发现的四类缺口已经修复，稳定实现的 **102 个独立专项及 2 组真实原生 Workflow 参数绑定全部通过**。综合评级：**良好**。

## 审查范围和证据口径

范围为 `contracts.py`、`run.py`、`workflow.yml`、接口模板、新增回归及 README/TUTORIAL。参照 [工作区审查基准](../../../docs/java-review-standards.md) 的问题定位、风险、优先级和评级格式；本轮是 Python 工作流工具及契约模板，没有 Java、Mapper、SQL、Gradle 或业务服务修改，22 项 Java 业务规则均不适用。

独立验证使用当前工作区 Python 和已安装的成熟 OpenAPI 校验器；需求、人员、接口和交付证据均明确为 SIMULATION ONLY。真实入口执行时只替换 AI 派发，实际运行其路径、格式、指纹、角色保护和确认逻辑。原生绑定使用当前 `specify` CLI 所属解释器，仅解析 Workflow 并展开提示，不启动 AI、Workflow 执行、业务系统、真实测试、部署或 Git。

本报告的 102 个专项为模块 88 项和入口 14 项，不并入统一回归数量。全量回归、完整离线演练、受保护文件检查和集成状态统一见 [本轮实现与验证记录](openapi-results.md) 和 [演练结果](openapi-rehearsal-results.json)；之前组合的通过结果不冒充最终组合。

## R1：提前展开引用可能掩盖原始格式错误

- 问题定位：初版 `contracts.py` 的引用展开；最终保护位于 [原始引用目标检查](../contracts.py:371)、[规范结构预检](../contracts.py:571)。风险中，优先级 P2／2 级。
- 问题描述：在所有对象位置直接展开并移除 `$ref`，可能把不允许 Reference Object 的根、info、operation 洗成合法结构，导致错误契约进入实际确认。
- 优化建议：先按官方规范验证原始位置，再验证合法引用目标和展开后的完整结构；不使用 AI 退出码或自报成功替代入口校验。
- 实际修复：正式原始结构检查保留不合法位置的 `$ref`；本地目标按实际 OAS 对象上下文检查。PathItem 的 `$ref` 作为其专有字段单独检查，合法附加项保留，重叠项明确拒绝以避免合并歧义。
- 独立重检：初版实际接受的根、info、operation 三种错误引用，稳定实现均拒绝。真实入口的模拟 AI 以 0 退出却删除或写坏 OpenAPI，仍返回失败且不改写原确认回执；伪造与错误 YAML 匹配的 accepted 回执也无法进入角色规划。
- 状态：已修复。

## R2：OpenAPI 3.0 和 3.1 引用附加字段语义混用

- 问题定位：最终 [上下文展开](../contracts.py:394)、[Schema 拷贝](../contracts.py:431)、[default 校验](../contracts.py:511)。风险中，优先级 P2／2 级。
- 问题描述：3.0 普通 Reference Object 的附加字段应忽略，初版合并为真实字段；Schema 附加字段也可能被错误校验。3.1 Schema 的附加约束应保留，不能沿用 3.0 忽略规则。
- 优化建议：按版本及对象种类处理，保留 PathItem 专有语义；default 使用成熟 OAS 校验器和只读本地 Registry 验证，再把已检查的 default 从 SpecValidator 私有内存副本移除，避免其把字面业务 `$ref` 误作规范引用。
- 实际修复与重检：3.0 response 和 Schema 的无效忽略字段不再造成误拒；3.0/3.1 PathItem 合法附加项通过；3.1 response 的合法 description 覆盖通过，Schema 中真正错误的 type 附加约束拒绝。有效递归 Schema 和跨文件递归 Schema 均通过。
- 支持范围：3.1 普通 Reference Object 在本团队只允许 `$ref`、`summary`、`description`，其他字段明确拒绝，已经写入教程和模板。这是成熟规范校验器与团队采用的支持子集；不声称所有规范允许但工具忽略的附加字段均受支持。Schema 仍按相应 JSON Schema 约束处理。参考 [OpenAPI 3.1.2 引用对象](https://spec.openapis.org/oas/v3.1.2.html#reference-object)。
- 状态：已修复，支持边界明确。

## R3：指针存在不等于链接和鉴权引用有效

- 问题定位：最终 [机械关联检查](../contracts.py:482)。风险中，优先级 P2／2 级。
- 问题描述：初版允许 Link.operationRef 指向普通字符串或非 Operation JSON，允许不存在的 operationId 和 securityScheme 名称；成熟基础格式校验本身没有覆盖这些关联。
- 优化建议：检查当前契约的实际 Operation 来源、目标结构及 operationId 唯一性/存在性，检查 security 引用当前声明的 securitySchemes；具名 discriminator 应匹配真实 component，否则按受限本地引用解析。
- 实际修复与重检：字符串和外部非 Operation 目标、不存在的 operationId、根或 Operation 引用未定义的 securityScheme 均拒绝；当前真实 operationId、真实内部 operationRef、已使用本地 PathItem 中的外部 Operation 和已声明的 securityScheme 均通过。真实 discriminator component 名称通过，Missing、Cat.yaml、./Cat.yaml 等不存在的目标拒绝；实际本地文件映射通过并绑定指纹。
- 支持范围：Link.operationRef/operationId 限当前契约的 paths、webhooks 及其已使用的本地 PathItem/Callback 中的真实 Operation，不自动导入另一套未参与本契约的接口定义。README、教程及模板已注明。这是团队安全支持范围，不代表实现全标准的所有语义和风格检查。[规范对映射名和 URI 的说明](https://spec.openapis.org/oas/v3.1.2.html#discriminator-object)也区分真实 component 名称与引用。
- 状态：已修复。

## R4：业务字段名和示例字面值被误当规范关键词

- 问题定位：最终 [上下文扫描](../contracts.py:212)、[上下文分类](../contracts.py:305)及对应展开、Schema 拷贝。风险中，优先级 P2／2 级。
- 问题描述：按所有字典键扫描会把合法 properties 中的 operationRef、externalValue、$id、$ref 业务字段名，或 Schema.example 中的同名字面值，误当外部引用或资源标识。
- 优化建议：区分 OAS 对象、Schema 节点、Schema 映射容器和字面数据；规范位置继续严格检查，业务字段及示例、default、Example.value 保持原值。
- 实际修复与独立重检：最后新增的 8 个实际允许场景全部通过，输入原文不变。Schema properties 中的四类业务字段及 Schema.example 中的四类字面值不会触发引用读取；真正 Schema 的 $id/动态引用、自定义方言以及真正 Example.externalValue 和 Link.operationRef 继续检查，未通过放宽所有字典来绕过安全门禁。
- 状态：已修复。

## 最终独立专项

| 专项 | 实际结果 |
|---|---|
| 校验模块 | **88/88**，每项校验前后完整输入文件字节不变 |
| 网络读取哨兵 | socket connect、socket create_connection、urllib urlopen、requests Session.request 四类实际调用总数 **0** |
| 真实入口 | **14/14**，包含严格缺失/错误契约、无 HTTP 明确声明、旧模式 Markdown、预览无写入、0 退出伪报成功、伪造匹配回执和角色派发越界修改 |
| 真实原生绑定 | **2/2**，严格/旧模式，CLI 输入解析 → Workflow 输入解析 → 实际 contracts 提示展开；校验 errors=[] |
| 最终提示 | 包含完整 YAML 模板、独立 0.4.1 模板身份、实际 feature 路径、HTTP/无 HTTP 规范及不代签要求，无未展开的 `{{` |

模块专项覆盖 OpenAPI 3.0/3.1、合法循环 Schema、本地文件及 JSON Pointer 转义、嵌套 ../ 仍在 contracts 内、远程/绝对/编码越界/符号链接拒绝、非 Schema 循环拒绝、重复键、非 JSON YAML 值、错误方言、严格 JSON 文件、本地 discriminator、Link/security 关联、业务字段名及无 HTTP 替代声明。无 HTTP 声明不能使用 README、approval、gates 或声明自身作为替代契约，不能与 OpenAPI 同时存在。

接口模板独立使用 0.4.1 身份；工具和未变化模板保留既有身份。旧模式纯 Markdown 在未主动生成新契约前继续兼容；已有严格需求缺新产物时须回共同接口阶段补齐、真人重新确认并协调角色方案/任务和评审，不批量迁移，也不改写原有自测或交付事实。

## 评级与实际边界

综合评级：**良好**。本轮缺失格式门禁、原文位置和引用目标检查、基础版本语义、字段命名误判均有实际允许和拒绝路径验证，未发现尚未处理的高／中风险阻塞。独立验证只检查已确认范围，未将高级业务语义或全标准所有 lint 规则扩为强制新增工作。

自动检查负责可机械判断的格式、支持的本地引用、目标结构、名称关联、适用性声明和输入版本一致性。业务规则、权限是否合理、字段口径、错误语义、兼容承诺、真实 provider/consumer 以及接口设计完整性继续由角色/团队评审和实际人员确认；有效 YAML 不等于业务正确。实际人员姓名登记不构成身份认证或替代本人审阅，角色提示也不是操作系统权限沙箱。

优化总结：

1. 规范原文、引用目标和业务字面数据分别按实际对象上下文验证。
2. 版本兼容同时覆盖允许与拒绝路径，公开团队的受限支持范围。
3. 引用只读取已批准本地目录，校验器不保留默认网络或任意文件回退。
4. 生成、格式通过、实际确认与角色/团队评审分别记录，不合并为单个通过结论。
5. 使用同一稳定组合的回归证据，保留历史记录，不以离线产物代表真实部署和业务验收。
