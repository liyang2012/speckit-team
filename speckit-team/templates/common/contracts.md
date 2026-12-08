# [需求名称] — 共享契约入口

> 模板身份：speckit-team/common/contracts；模板版本：0.4.1。
> 本模板用于 contracts/README.md。HTTP 接口定义唯一维护在 contracts/openapi.yaml，默认 OpenAPI 3.1.0；支持已有 OpenAPI 3.0/3.1 契约。README 引用定义，不重复字段表。配套 openapi.yaml 只是有效格式示例，不代表已有系统能力，不能复制其中的虚构接口充当实际契约。

## 需求与调用方

- 需求/验收/规则引用：[spec 条目和当前规则依据；复杂业务规则仍在共享 spec.md 中维护]。
- provider / consumer：[实际仓库、入口、网关路径及调用顺序；跨仓须当前证据核验]。
- 当前契约版本：[实际版本/指纹；人工确认由用户 accept-contracts 记录]。

## 契约索引

| 协议 | 定义入口 | 需求/验收关联 | 负责人 |
| --- | --- | --- | --- |
| HTTP（适用时） | [openapi.yaml](openapi.yaml)：[实际 operationId / 方法与路径] | [实际 FR/AC] | [实际负责人] |
| Dubbo / MQ / 其他（适用时） | [实际非 HTTP 协议文档] | [实际 FR/AC] | [实际负责人] |

HTTP 请求、响应、字段类型、必填、空值/默认、枚举、分页/排序、鉴权、错误与示例写入 OpenAPI，并引用实际业务规则；不得照抄示例的 API、鉴权或错误约定。异步状态、幂等、隔离、超时与兼容约定按实际范围补充，在此索引其所在定义或 spec 条目。非 HTTP 契约使用对应协议文档，不强行伪装为 HTTP。

OpenAPI `$ref` 只使用当前 contracts/ 内的本地文件及 JSON Pointer；不使用远程 URL、工作区外文件或符号链接。JSON Schema 的 `$id`、`$anchor`、`$dynamicRef` 和 `$dynamicAnchor` 暂不支持，改用普通本地 `$ref`。入口校验结构和本地引用，校验通过不等于业务含义正确，也不替代实际人员确认。

Link 的 operationRef/operationId 只指向本契约实际声明的 paths、webhooks 或使用中的 callback 操作；外部孤立 Operation 对象须先纳入实际契约。security 引用本契约 components.securitySchemes 中实际定义的方案，不能只写一个未定义名称。操作和鉴权的业务适用性仍须评审核对。

3.1 普通 Reference Object 只使用 `$ref`、`summary`、`description`；Schema `$ref` 附加约束按 JSON Schema 处理。3.0 普通及 Schema 引用附加字段按规范忽略，PathItem 的合法附加项单独处理。业务字段和示例字面值按数据处理，不能当作规范引用。

## HTTP 不适用（仅确实没有 HTTP 接口时）

明确核对本轮需求范围后，维护 contracts/http-not-applicable.json：

```json
{
  "schema_version": "1.0",
  "reason": "替换为本轮确实没有 HTTP 接口的实际理由",
  "alternative_contracts": ["替换为实际非 HTTP 协议文档.md"]
}
```

理由须说明实际范围；alternative_contracts 引用 contracts/ 内已存在、非空的非 HTTP 协议或协作约定文档，不能拿 README、approval.json、gates.json 或声明自身充当替代契约。缺少 OpenAPI 不能自动判定不适用。此声明与 openapi.yaml 二选一，不能同时存在；混合 HTTP 与其他协议时保留 OpenAPI，并在契约索引中引用其他协议文档，不写不适用声明。HTTP 不适用与 QA 不适用分别判断。

## 验证与未决事项

- 验证：[实际前后端和 QA 验证入口、可观察验收条件；引用 OpenAPI operationId / spec 条目，不重复字段定义]。
- 兼容：[实际旧客户端范围、调用顺序或协议变化及处理责任]。
- 未决项：[影响、负责人、处理时点；影响实现的事项须在实际确认前解决]。

发现缺口回共同接口阶段，实际确认后更新受影响产物。AI 不填 approval.json、不执行实际确认、不编造评审人；已有人工内容和历史证据按本轮差异保留。
