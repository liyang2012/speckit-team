# 多中心接入与商品域约定

本技能共用查询、完整阅读、核验与维护流程。多个中心、业务库可以共用一份配置、服务地址、MCP连接及实际有权限的API Key；各库的正文、核验绑定、导航与源码适用范围仍分别判断，不复制商品域规则作为其他中心默认规则。

## 选择当前中心

- 优先采用用户指定中心、当前工作区说明及会话已确认配置；仅剩多个合理目标时询问。没有配置的其他中心，不静默使用CLI的商品域默认配置。
- MCP先用当前连接的 `list_knowledge_bases` 查看实际授权库，用 `wiki_index`／`wiki_search` 确认导航和候选，再按知识库与slug精确阅读。同名页面跨库或跨中心先消歧。
- 不预设存在 `summary/system-map`、`summary/aliases` 或四类模板中的全部页面。缺少某类资料时保留缺口，不能推断没有该项业务；不自动创建导航或迁移旧资料。
- 多中心共用一个正式库时，结合页面scope、实际业务对象、应用、仓库及来源区分；这些是证据适用范围，不是服务端访问权限隔离。需要不同库或MCP端点时，使用已有授权连接，不自动申请或扩大权限。

## 使用现有配置能力

已有配置满足当前范围时直接复用并显式指定，不强制一中心一库或重复创建配置。多库使用[共享多库配置示例](../config/multi-library.example.json)，单库仍可使用[单库配置示例](../config/center.example.json)；示例地址和ID仅为占位，须填入实际值。配置可放在技能之外，所有CLI命令通过 `--config` 指定。

配置前先看[凭据用途与领取清单](connection.md#各种凭据分别做什么)：完整查询需要MCP认证和覆盖目标业务库／核验库的API读取权限。一个全库可读Key即可覆盖多个库，无需按库复制密钥；维护时只要求实际具备相应写权限。网页登录账号、MCP Token、API Key与知识库ID不能混用。

| 配置／上下文 | 填写依据与边界 |
|---|---|
| `base_url`、`kb_id`／`libraries` | 单库保留顶层kb_id；多库用libraries数组列出name、kb_id，不能两者同时设置。地址与MCP服务对应 |
| 顶层 `reader`、`writer` | 公共API凭据引用，各业务库默认继承；核验库未另配时也继承。仅查询无需提供writer实际文件，不在共享文件中保存密钥 |
| `mcp.url`、`mcp.token_file` | 当前中心专用MCP端点及个人凭据引用；仅供接入配置定位，CLI不会用它自动建立或切换Codex的MCP连接 |
| `verification` | 外置协议的独立核验库配置；顶层可共用一个核验库，或在每个libraries条目覆盖。仅kb_id必填，reader／writer可省略继承或显式覆盖；核验库ID不能与业务库相同 |
| `format_policy` | 示例沿用 `external_only`；新中心须先确认已采用该协议。不能为让旧页通过而删除策略或伪造核验记录 |
| `shared_repositories` | 当前中心实际维护、可在源码根下定位的仓库相对目录；不照搬商品域九仓，不因新增配置覆盖旧页已有基准 |
| `review_days` | 当前中心已明确的复核周期；示例90天沿用本技能现有默认，调整须有实际约定 |
| 导航、应用、源码根、GitNexus repo／group | 从当前工作区说明和远端目录取得；不是新增JSON字段，不能假定目录名就是GitNexus注册名 |

`libraries`每项必须提供唯一 `name`（可中文）与唯一 `kb_id`，可覆盖 `reader`、`writer`、`verification`、`shared_repositories`、`review_days`、`format_policy`；未覆盖时继承顶层。`verification`覆盖是整项替换，新项中省略的凭据继承该业务库实际reader／writer，不拼接旧核验库的Key。不同服务地址仍使用不同配置。

## 多库查询与精确补读

`query/status`不加 `--kb` 时处理配置中全部业务库；也可重复 `--kb`按名称或ID选择子集。多库结果逐库保留名称、ID与原有返回，不合并同名slug或规则编号。`query --limit`是每库候选条数，不是跨库统一排名；任一库读取失败或partial，整体partial／退出1，其他库结果仍可用，但不能把失败当作无命中。顶层completed只表示所选库的调用完成，不代表命中、业务已核验或运行完成。这里只覆盖所选配置库，不代表服务器全部授权库都已查询。

```bash
python3 -B .agents/skills/weknora-business/scripts/cli.py \
  --config /path/to/multi-library.json query '实际业务问题' --term '业务词' --view compact
python3 -B .agents/skills/weknora-business/scripts/cli.py \
  --config /path/to/multi-library.json --kb product --kb order status
python3 -B .agents/skills/weknora-business/scripts/cli.py \
  --config /path/to/multi-library.json --kb '<MCP命中的业务库ID>' \
  read '<实际页面slug>' --view compact
```

MCP先按已授权列表和本次问题明确适用业务库，搜索可传多个 `knowledge_base_ids`；阅读明确指定一个库。MCP裁剪时把命中库ID带入API的 `--kb`，逐库进行 `read/read-set` 与核验。具体页面读取、audit及所有维护命令只处理一个库，不支持对多个库批量写同名页；未明确选库时拒绝执行。MCP可访问范围由实际端点授权决定，配置libraries不会扩大服务端权限，也不自动更改已连接的MCP端点。

```bash
python3 -B .agents/skills/weknora-business/scripts/cli.py \
  --config /path/to/center.json status
python3 -B .agents/skills/weknora-business/scripts/cli.py \
  --config /path/to/center.json read '<实际页面slug>' --view compact
python3 -B .agents/skills/weknora-business/scripts/cli.py \
  --config /path/to/center.json --source-root /path/to/workspace \
  read-set '<实际规则ID或slug>' --task current --view compact
```

以上单库示例路径按技能实际安装位置调整；多库时另在子命令前加 `--kb`。`--config`／`--kb`均放在子命令前，补读、核验及获授权维护全程沿用同一目标。源码路径、基准、关联记录与版本的核验规则不变。

## 核验协议与接入边界

通用CLI已按配置访问业务库和独立核验库，但不代表任意其他中心已完成兼容或验收。先只读检查现有页的核验格式、绑定、版本、关联、日期及实际源码路径。没有记录、格式不兼容、记录损坏或缺少核验库访问权时，正文只作未核验资料，按现有失败／partial合同报告，不能标为已确认。

源码证据使用当前工具实际支持的指纹算法；Java可按已审明符号边界核验，Vue/JS及未支持符号提取的其他语言使用真实文件证据，不将Java符号算法套到其他技术栈。不支持的格式或缺少源码不能算已核验。

若中心尚未采用这套核验协议，可先用MCP查阅资料并保留“当前实现未复核／语义未核验”；协议接入、证据初始化、建库或迁移是另行明确的维护工作，不由查询自动执行。不能把商品域原生问答、测试、部署或运行成绩迁移成该中心已通过的证据。

默认MCP、裁剪自动API补读及外层分段规则见[查询细则](query.md#默认mcp阅读与api补读)。ChatGPT中只有MCP工具的连接器不会因安装本技能而自动获得API能力。

## 商品域现有约定

以下仅用于本工作区商品域任务，其他中心不继承其业务对象、范围或历史成绩：

- 默认配置为 `config/item-domain.json`，正式库为“商品域业务知识”，地址与库ID以该配置为准；部署和恢复见[商品域运维说明](operations.md)。不带 `--config` 的历史命令继续使用该配置。
- 导航先读 `summary/system-map`、`summary/aliases`。前端明确 `jzzc/fbbc/pop/pc`，再读 `summary/frontend/<app>/readme` 与对应动作、生命周期。规则编号沿用 `<能力前缀>-UI-<应用>-<序号>` 与 `repo/app/route` scope。
- 源码范围使用当前工作区AGENTS及配置中的九仓；跨仓GitNexus使用已配置的 `@item-domain`。九仓配置不批量改变旧七仓基准，不能按直接证据删掉原有基准。
- 一品多码读取 `summary/multiple-code/readme`、命中规则和 `summary/multiple-code/verification/lifecycle-cases`，区分原品、活动品与阶段完成。按规则声明的必要DB、Redis、ES、MQ及外围投影在正常处理或补偿后的一致性判断完成。
- 应用导航只覆盖已列动作；原生问答R02、完整前端页面、外部任务及运行结果分别验收，不按技能版本升级结论。
- 持续维护仅按用户要求启动，沿[现有维护路线](../../../../tools/weknora/roadmap.md)，每批5–10规则或一个完整场景组；连续两批没有可解释收益时停止扩大。后端及前端聚合规则中的商品示例、候选库、首批顺序和相关路径仅在商品域适用。
- 仅查询历史发布状态时，按[归档索引](../../../../archives/weknora/README.md)定位 `releases/v1.0.0/README.md` 等具名成员；本机归档仅追溯，不作现行正文。
