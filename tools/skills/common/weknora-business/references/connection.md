# 服务器连接

业务正文和核验记录保存在当前中心配置指向的原生 WeKnora。先按[中心选择与配置](centers.md)确认知识库和连接，再按 [SKILL.md](../SKILL.md) 读取该中心已有导航及所需规则；本文件仅在首次接入或排查连接故障时使用。

## 配置与凭据

- 当前中心配置包含服务地址、业务库和核验库ID、个人凭据位置及源码核验范围；可从[通用配置示例](../config/center.example.json)复制并填入实际值。
- CLI默认从自身技能目录定位商品域 `config/item-domain.json`，不依赖当前工作目录。其他中心须全程用 `--config <配置文件>` 指定，不自动沿用商品域默认；此参数不负责建立或切换MCP连接。
- 网页、CLI和MCP使用当前中心的实际地址；本机须满足其网络访问条件。商品域目前通过 `http://10.6.12.18` 直连，SSH隧道已废弃；该地址和历史接入方式不自动适用于其他中心。
- 网页登录账号、REST API凭据和MCP凭据分别申请与配置。MCP使用管理员提供的专用端点路径，不能将网页首页当作MCP连接地址。
- 凭据只保存在个人私有文件或环境变量中，配置仅保留引用。个人文件权限须为0600；实际有全库权限的API Key可共用于业务库和核验库，按需单独覆盖，不向同事分发本人密钥。

CLI支持HTTP和HTTPS，拒绝在URL中携带凭据、查询参数或片段，并拒绝重定向以免转发凭据。HTTP连接的凭据和请求内容为明文传输；地址按当前中心实际部署选择。

## 各种凭据分别做什么

网页登录账号与MCP、API认证分开。下表是5种使用角色，不表示必须申请5个不同密钥：当前通常发放可访问全部知识库的权限，一个API Key可以承担多个库的读取角色，具备实际写权限时也可用于writer。`reader`／`writer`是CLI使用角色，不是服务端角色或密钥格式；权限由实际部署及管理员签发配置决定。

| 凭据 | 用来做什么 | 使用入口／请求头 | 配置位置 | 谁需要准备 |
|---|---|---|---|---|
| 网页登录账号、密码或部署支持的登录方式 | 人在浏览器打开WeKnora、阅读或按权限编辑 | 网页登录；不是CLI的API Key | 不填入本技能JSON | 需要使用网页的人；仅CLI查询不要求网页登录 |
| MCP访问Token | 让Codex或ChatGPT访问指定MCP端点，搜索和阅读已授权业务库 | MCP连接；本技能现有接入用 `Authorization: Bearer <Token>` | `mcp.token_file`；实际MCP客户端还须配置对应连接 | 默认MCP查询需要；只手动运行CLI可不配 |
| 业务库API读取Key | 读取业务正文、目录及版本，供裁剪补读和日常核验 | REST；`X-API-Key: <Key>` | 顶层 `reader.file` 或 `reader.env` | Codex完整查询流程需要 |
| 核验库API读取角色 | 读取业务页引用的核验记录，检查身份、版本、内容绑定及审校状态 | REST；`X-API-Key: <Key>`，目标是独立核验库 | 默认继承当前reader；也可用 `verification.reader.file` 或 `verification.reader.env` 覆盖 | 外置协议核验需有该权限；可共用业务库的全库Key |
| 业务库API维护Key | 经授权保存、撤回、回滚业务页及更新业务页核验引用 | REST；`X-API-Key: <Key>` | 顶层 `writer.file` 或 `writer.env` | 执行获授权的写入操作时需要；日常查询不需要 |
| 核验库API维护角色 | 经授权保存核验候选、证据、语义审校及共享检查记录 | REST；`X-API-Key: <Key>`，目标是独立核验库 | 默认继承当前writer；也可用 `verification.writer.file` 或 `verification.writer.env` 覆盖 | 外置协议写入需有该权限；可共用已获相应权限的Key |

业务库保存规则和页面正文；独立核验库保存对应证据与审校记录。共用同一API Key不等于混用库ID：仍分别请求业务库与核验库，核对目标页身份、版本及摘要。MCP即使可见全部库，业务检索也只选择实际业务库，不把核验记录混成业务正文；CLI按所选verification配置读核验记录。

配置的继承顺序为：业务库使用顶层reader／writer，libraries中的同名字段可覆盖；核验库省略reader／writer时继承该业务库实际引用，也可分别覆盖。共用Key时引用同一个私有文件即可，不必复制四份。管理员确认实际权限、租户及库范围；只读CLI仍拒绝写请求，客户端约束不代替服务端授权。

## 按使用场景领取

| 场景 | 需要哪些凭据 | 能完成到哪一步 |
|---|---|---|
| 只在WeKnora网页看资料 | 网页登录账号及对应访问权 | 网页阅读；不自动完成本技能核验 |
| 只在ChatGPT连接MCP看资料 | MCP端点地址＋MCP访问Token，或管理员指定的实际MCP认证方式 | 受MCP工具和输出预算限制；没有本机CLI/API补读和独立核验能力 |
| 在Codex使用本技能完整查询 | MCP认证＋一个覆盖所选业务库和核验库的API读取Key；分库授权时才另配Key | 默认MCP、裁剪API补读及原有核验；多业务库可共用，不要求领取写Key |
| 手动使用CLI/API查询和核验 | 一个覆盖所选业务库和核验库的API读取Key；或按实际权限分别配置 | REST完整读取及核验，不依赖MCP连接 |
| 在Codex维护采用外置协议的知识库 | 在查询凭据基础上具备目标两库的实际维护权限，使用公共writer或库级覆盖；有权限的同一API Key也可复用 | 明确选一个库执行预览、版本保护写入与回读；持有Key本身不是写入授权 |

上表核验库要求针对现有 `external_only` 协议。新中心尚未接入协议时，按[中心接入边界](centers.md#核验协议与接入边界)报告未核验，不能通过缺配凭据或删除核验配置跳过门禁。

普通 `read/query/read-set`、只读 `audit` 及未加 `--apply` 的维护预览使用reader；实际 `--apply` 或 `audit --record --shared-baseline` 使用writer。外置协议写入会为两库选择实际writer引用，维护人员须有两库写权限，但不要求两个不同Key。只读人员可省略writer或保留未创建的文件引用；verification只需kb_id，省略凭据即继承，不能省略必要核验库本身。

## 向管理员领取时说清什么

说明当前中心、正式业务库、独立核验库，以及自己是“仅查询”还是“需要经授权维护”。请管理员分别提供：

- 实际网页地址及个人登录方式，需要网页时才申请。
- 实际MCP端点、个人MCP认证方式及Token，确认允许访问的业务库和只读工具；网页首页不能代替MCP端点。
- 覆盖目标业务库与核验库的API读取Key，确认实际可访问范围。已有全库可读Key时直接复用，不必按库或角色重新领取。
- 仅维护人员确认两库的实际写权限；已有Key具备相应权限时可复用，否则申请公共维护Key或需要的单库维护Key。

在部署对应的管理入口创建／签发，具体菜单由管理员按当前版本说明；不要把网页登录密码、模型供应商Key或其他中心Key当作上述凭据试用。本技能无需领取服务器SSH密码、数据库密码或部署的 `JWT_SECRET`。

## 保存位置与配置对应

全库共用时优先参考[多库配置示例](../config/multi-library.example.json)：MCP Token放 `shared-mcp.key`，API读取Key放 `shared-reader.key`，核验库只配ID即继承reader；writer按实际维护权限配置，可指向具备相应权限的同一API Key文件。下表保留分离配置的字段对应供少数单独授权场景使用，不要求创建全部文件。

| 配置字段 | 建议个人文件 | 文件中保存什么 |
|---|---|---|
| `mcp.token_file` | `~/.config/weknora-business/your-center-mcp.key` | 原始MCP Token |
| `reader.file` | `~/.config/weknora-business/your-center-reader.key` | 原始业务库API读取Key |
| `verification.reader.file` | `~/.config/weknora-business/your-center-audit-reader.key` | 需要单独授权时的原始Key；通常省略字段继承公共reader |
| `writer.file` | `~/.config/weknora-business/your-center-writer.key` | 原始业务库API维护Key，仅维护人员准备 |
| `verification.writer.file` | `~/.config/weknora-business/your-center-audit-writer.key` | 需要单独授权时的原始Key；通常省略字段继承公共writer |

完整字段结构见[通用配置示例](../config/center.example.json)。每个文件只放对应密钥原值，不加引号、JSON、`Bearer ` 或 `X-API-Key:` 前缀；读取程序负责组成请求头。`base_url` 是API服务地址，`kb_id` 和 `verification.kb_id` 是库标识，均不是Key；`mcp.url` 是专用端点，不能替代Token，也不要把带访问标识的端点当作可公开分享的普通网址。

API凭据也可用 `{"env":"YOUR_CENTER_READER_KEY"}` 等环境变量引用替代 `{"file":"..."}`，同一凭据配置只选一种。`verification` 内的两项同样支持此形式。当前 `mcp.token_file` 是文件路径约定，不支持据此推定MCP客户端也接受相同JSON；MCP实际连接应在客户端支持的设置中单独配置。只在JSON填了 `mcp.url`／`token_file`，不会自动建立Codex或ChatGPT连接。

创建个人目录并设为仅本人访问；将所需密钥通过私密编辑方式存入对应文件后，再设置已存在文件的权限。例如全库共用的查询人员通常只有2个文件：

```bash
mkdir -p ~/.config/weknora-business
chmod 700 ~/.config/weknora-business
# 先私密保存本人领取的MCP Token与API Key，再执行；不要把真实密钥写进命令或聊天
chmod 600 ~/.config/weknora-business/shared-mcp.key \
  ~/.config/weknora-business/shared-reader.key
```

维护人员如另有维护Key文件，也设置 `0600`。分享技能目录或配置示例时只分享凭据引用，不附带这些文件；更换或吊销由管理员按实际权限处理，替换本机对应文件后分别复测MCP、业务API与核验API。

## 常见混淆

| 现象 | 优先核对 |
|---|---|
| 网页能登录，CLI报401 | 网页账号不等于API Key；检查配置选中的reader／writer与请求入口 |
| MCP能检索，API补读失败 | MCP Token不能填到API reader；核对业务库API Key及所选中心配置 |
| 正文可读，核验失败／403 | 检查 `verification.reader`、独立核验库ID及访问权；不能据正文可读就说已核验 |
| 预览正常，`--apply`失败 | 核对所选业务库与核验库实际writer的写权限；它们可继承同一Key，不要误用只有读权限的Key |
| Key保存在文件但仍提示无效 | 检查文件路径、0600权限及是否误存了字段名／请求头前缀；不要打印文件内容排查 |
| 修改配置后MCP仍访问旧库 | `--config`只影响CLI/API；核对客户端实际MCP连接，必要时重新连接或新建会话 |

## 只读连通检查

以下为商品域兼容示例；其他中心加 `--config` 并使用已定位的实际页面slug：

```bash
python3 -B .agents/skills/weknora-business/scripts/cli.py read summary/system-map --view compact
```

读取成功仅说明本次远端页面可达；仍需检查页面版本、语义日期、源码门禁和读取完整性。401先核对所用凭据与端点身份，403表示权限或范围不足，502/连接失败先核对内网或VPN、连接地址与服务器。远端不可用时明确失败，不用归档正文替代。

Codex长会话不保证热加载MCP连接配置。配置已更新但旧连接仍失败时，重新连接或新建会话；不要更换认证以绕过权限边界。

## 维护与历史

各中心服务器版本、部署、备份和恢复边界以其运维材料为准；本技能中的[运维说明](operations.md)记录商品域部署，只在相应维护任务中读取，不作为其他中心的运行证据。

商品域清理前的本地资料保存在[归档索引](../../../../archives/weknora/README.md)所列ZIP中。它用于历史追溯和恢复，不参与日常业务检索。
