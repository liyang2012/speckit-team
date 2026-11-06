# WeKnora 业务 Wiki 使用说明

面向各业务中心使用 WeKnora 的同事。推荐通过 `weknora-business` 技能查询业务入口、规则、生命周期和影响范围，再按提示结合 GitNexus 与当前源码核验。

本文只说明接入与用法；业务正文以当前中心配置和授权范围内的原生 Wiki 为准，具体执行规则见 [SKILL.md](SKILL.md)。本工作区仍保留商品域默认配置；其他中心或跨库查询可用[共享多库配置](config/multi-library.example.json)，具体见[多中心接入](references/centers.md)。

## 1. 选择使用入口

| 入口 | 适合做什么 | 使用要求 |
|---|---|---|
| 当前中心的 Wiki 网页 | 浏览目录、阅读资料、搜索关键词 | 使用自己的账号；页面里的旧审校信息仍须结合本次核验结果判断 |
| Codex＋本技能 | 业务分析、开发排障、前后端契约及影响分析 | 推荐用法；默认MCP读取，遇裁剪自动通过API补读；保留CLI核验及适用的源码复核 |
| 薄 CLI | 检索、精确阅读、查看信任状态与读取缺口 | 需要个人业务库和核验库读取凭据 |
| 只读 MCP | 默认用于发现目录、搜索和阅读业务页 | 长页或外层输出裁剪时由本技能自动切API补读；直接MCP阅读后仍需通过CLI判断信任状态 |

商品域截至 **2026-10-15** 的历史资料服务阶段说明及后续部署状态见[商品域运维说明](references/operations.md)。原生问答 R02 等验收状态仅属于相应中心和证据范围，不作为其他中心的状态。

## 2. 首次接入

### 准备技能与源码

1. 准备 **Python 3.10 或以上版本**；CLI 使用 Python 标准库，不需要额外安装第三方 Python 包。
2. 将完整的 `weknora-business` 目录放在工作区的 `.agents/skills/` 下，保留 `SKILL.md`、`scripts/`、`config/` 和 `references/`。只复制 `SKILL.md` 无法运行配套查询与核验。
3. 在能识别本技能的 Codex 会话中使用。分析当前实现时，还需准备对应仓库源码、Git 和可用的 GitNexus 查询入口。
4. 核验源码时，源码根应包含当前中心配置和页面证据中列出的仓库相对目录；GitNexus注册名与group以该工作区实际配置为准。缺少相关仓库或基准不匹配时，应保留未核验提示；单纯查阅资料不要求先准备所有仓库。

下文保留商品域命令示例，在该**工作区根目录**执行，源码路径通过 `--source-root .` 指定。其他中心可使用[单库示例](config/center.example.json)或[共享多库示例](config/multi-library.example.json)，填入实际值后在CLI子命令前加 `--config <配置路径>`；多库具体页面读取、核验和维护再加 `--kb <名称或ID>`。导航、业务词、规则ID和源码根换为实际值。这些参数只选择CLI/API目标，不会自动配置或切换MCP连接。

### 领取个人访问权限

目前通常按可访问全部知识库的权限发放，完整查询可准备 **MCP认证＋一个覆盖业务库和核验库的API读取Key**，多个库共用即可；不要求为每库或每个角色重复领Key。维护时还须有相应实际写权限，可使用有该权限的共用Key或单独writer配置。网页登录账号另算。用途、继承规则、保存方式和排错详见[凭据完整说明](references/connection.md#各种凭据分别做什么)。

本工作区商品域仍保留 [config/item-domain.json](config/item-domain.json) 的分离凭据配置，以下是该旧配置的文件对应；新多库配置可共用顶层reader／writer，各库及verification默认继承，不需要创建下面所有文件。共用是本人已授权Key跨库使用，不是把个人密钥发给同事。

| 用途 | 配置字段 | 商品域默认文件 | 是否需要 |
|---|---|---|---|
| 只读MCP连接 | `mcp.token_file` | `~/.config/weknora-business/item-domain-mcp.key` | 默认MCP查询需要；不用于REST API |
| 业务库REST读取 | `reader.file` | `~/.config/weknora-business/item-domain-reader.key` | API补读与核验需要 |
| 核验库REST读取 | `verification.reader.file` | `~/.config/weknora-business/item-domain-audit-reader.key` | 可单独配置；省略时继承业务库reader，实际权限须覆盖核验库 |
| 业务库REST维护 | `writer.file` | `~/.config/weknora-business/item-domain-writer.key` | 仅经授权写入时需要 |
| 核验库REST维护 | `verification.writer.file` | `~/.config/weknora-business/item-domain-audit-writer.key` | 仅外置协议的经授权写入时需要 |

凭据文件只保存对应密钥原值，不加 `Bearer `、`X-API-Key:`、引号或JSON；程序负责添加请求头。API使用 `X-API-Key`，当前MCP接入使用Bearer Token，不能混填。只读人员不必领取或创建writer密钥文件。文件权限设置为 `0600`；例如，在旧商品域查询文件已私密保存后执行（共享多库配置按实际文件名设置即可）：

```bash
chmod 600 ~/.config/weknora-business/item-domain-mcp.key \
  ~/.config/weknora-business/item-domain-reader.key \
  ~/.config/weknora-business/item-domain-audit-reader.key
```

共享配置只保存凭据引用。分发技能时，不附带个人密钥、私有部署配置或含凭据的备份。业务检索只选业务库，核验记录由CLI按所选verification库读取，共享API Key不改变页面绑定检查。库ID不是密钥；MCP端点不是网页首页，配置文件中的MCP信息也不会自动建立客户端连接。管理员按实际部署确认权限；共用Key就引用同一私有文件，不用复制成多个文件假装权限分离。

本技能默认MCP阅读；API凭据仍用于裁剪后的完整补读及原有核验，不能只配置MCP就宣称具备完整能力。自动补读由Codex执行，检查页面版本并分段读完；只有MCP工具的ChatGPT连接器不会因此获得API能力。具体见[默认MCP阅读与API补读](references/query.md#默认mcp阅读与api补读)。

### 建立连接并检查

网页、CLI和MCP使用所选中心的实际服务地址与各自个人凭据。先通过MCP确认可访问的正式库，再检查API配置指向同一正式库。商品域当前直连 `http://10.6.12.18`，其他中心不自动沿用该地址，详见[连接说明](references/connection.md)。

先检查远端目录和页面是否可读：

```bash
python3 -B .agents/skills/weknora-business/scripts/cli.py status
python3 -B .agents/skills/weknora-business/scripts/cli.py \
  read summary/system-map --view compact
```

成功返回只表示本次连接与读取成功，页面仍可能显示待复核。若使用个人配置，将 `--config` 放在子命令前；源码核验同样需要明确工作区根目录。

首次接入建议用一个自己熟悉的真实问题完成查询，确认能够读取正文和核验记录、识别待复核提示，并回到对应源码检查。更换连接配置后，已有 Codex 长会话可能需要重新连接或新建会话。

## 3. 在 Codex 中怎样提问

明确业务对象、动作和应用；分析当前实现时说明目标仓库。以下提问可以直接使用，再替换成自己的具体问题：

```text
使用 weknora-business，分析活动品限购和限销分别怎样投影。
结合当前源码说明入口、处理条件和完成边界，列出依据及未验证项。
```

```text
使用 weknora-business，分析 micro-item-ui 的 jzzc 自营商品池导出动作。
追踪页面参数、后端接口、任务提交和文件交付边界；只做只读分析。
```

```text
使用 weknora-business，分析修改这个方法会影响哪些调用方和业务规则。
方法是：<提供实际仓库、文件或符号>。结合 GitNexus 和当前源码核验。
```

上述为商品域问题示例，其他中心使用自己的业务对象、仓库和应用。前端问题请明确实际应用，故障问题尽量提供接口、时间、环境和已有日志。没有命中时，应先调整业务词、别名或代码标识，不能直接推断 Wiki 或系统中不存在该能力。

## 4. 手动查询与阅读

以下为手动CLI示例，走REST API，也用于自动裁剪补读和原有核验；Codex默认先使用MCP检索、阅读。

共享多库配置的 `query/status` 默认处理配置中全部业务库，可重复 `--kb`选择子集；具体页面读取、read-set、audit及维护明确选一个库。例：

```bash
python3 -B .agents/skills/weknora-business/scripts/cli.py \
  --config /path/to/multi-library.json query '实际业务问题' --term '业务词' --view compact
python3 -B .agents/skills/weknora-business/scripts/cli.py \
  --config /path/to/multi-library.json --kb '<MCP命中的库ID>' \
  read '<实际页面slug>' --view compact
```

跨库结果分组保留来源，单库失败使整体partial，不把失败算无资料；同名slug／规则编号不自动合并。API补读必须携带MCP命中的库ID。详细字段、继承和库级覆盖见[多库查询说明](references/centers.md#多库查询与精确补读)。

### 第一步：读取导航

```bash
python3 -B .agents/skills/weknora-business/scripts/cli.py \
  read summary/system-map --view compact
python3 -B .agents/skills/weknora-business/scripts/cli.py \
  read summary/aliases --view compact
```

按当前中心已有导航选择能力和别名，名称不要求与示例相同。商品域前端问题再读取 `summary/frontend/<应用>/readme`；一品多码问题还需读取 `summary/multiple-code/readme` 及对应验证矩阵。其他中心不要求读取这些商品域页面。

### 第二步：按业务词检索候选

```bash
python3 -B .agents/skills/weknora-business/scripts/cli.py --source-root . \
  query "活动品限购和限销分别怎样投影？" \
  --term "限购按经营类型" --term "LIMIT_SALE" \
  --task dev --detail summary --view compact
```

`--term` 可重复，需提供 1～12 个非空词；多个子问题分别提词。`--task` 可选 `general`、`dev`、`troubleshoot`、`impact`、`test`、`current`，用于标明查询场景，不会自动提升结果可信度。

### 第三步：读取必要正文

```bash
python3 -B .agents/skills/weknora-business/scripts/cli.py --source-root . \
  read MC-RESTRICT-001 --task dev --view compact
python3 -B .agents/skills/weknora-business/scripts/cli.py --source-root . \
  read-set MC-RESTRICT-001 MC-LIMIT-001 --task dev --view compact
```

规则编号和明确的页面 slug 均可作为读取参数。示例仅展示用法，实际必要来源须按问题补齐能力入口、直接规则、生命周期和矩阵。

`compact` 保留完整业务正文与关键判断字段，只省略明细诊断；同一命令改为 `--view diagnostic` 可查看省略项。`read-set` 默认最多尝试 12 篇必要正文、返回 250000 个正文 UTF-8 字节；超过范围时分批读取。终端或工具仍可能截断输出，未实际看到的内容不能算已读。

## 5. 怎样判断结果能否使用

| 输出或状态 | 含义与处理 |
|---|---|
| 检索命中、`matched` | 找到候选；继续读必要正文，不直接据摘要下结论 |
| `requires_source_check=true`、`needs_recheck` | 按列出的原因复核源码、语义或关联资料；正文可用于定位 |
| `requires_source_check=false` | 仅询问已维护事实时，可在所列适用基准内据正文回答；当前代码、开发、排障与影响分析仍需复核源码 |
| `evidence_check=current` | 声明的源码指纹一致，不代表业务语义或真实运行已确认 |
| `baseline_check=mismatch` | 当前分支、提交或覆盖范围与记录基准不同；不等于正文必然错误，也不能覆盖共享检查 |
| `partial`、必要页缺失或输入失效 | 本次读取未完整完成，需补齐或报告缺口；不能按成功使用 |
| `declared_sources_complete=true` | CLI 已完整取得声明清单中的正文；不保证选源完备、答案正确或调用方实际看全 |
| 日期为空、运行未验证 | 明确标记“未核验”或“运行行为未验证”，不使用页面更新时间替代 |

业务结论应能指出规则 ID、页面版本、`semantic_verified_at`、源码检查时间和适用基准，并说明必要未读、裁剪、冲突及未知范围。局部方法、单个应用或单个阶段的结论不能外推全系统。

当前版本适合辅助开发与查阅。待复核不等于正文全部错误；发布版本、工具测试和固定检索通过，也不代表全库语义审校或运行验收通过。

## 6. 常见问题

| 现象 | 排查方式 |
|---|---|
| 提示配置、输入或协议无效 | 核对 Python 版本、配置路径和所需凭据文件；不要把密钥贴入聊天排查 |
| HTTP 401 | 核对凭据是否有效，以及是否用于正确端点 |
| HTTP 403 | 核对个人权限及业务库、核验库范围，不改用他人的高权限凭据 |
| 502、连接失败或超时 | 检查内网或VPN、连接地址和服务；远端不可用时明确失败，不用旧归档代替当前正文 |
| 找不到源码或基准不匹配 | 核对 `--source-root` 是否指向包含仓库目录的工作区根，确认所需仓库与实际分支 |
| 整句搜索没有命中 | 从导航提取业务词、别名和代码标识后重试；无命中只代表本次检索范围 |
| MCP 能读，CLI 失败 | 两者使用不同凭据与权限；核对业务 REST 读取和独立核验库读取配置 |
| MCP 提示正文被裁剪或外层输出截断 | Codex自动通过API重新取得该页并分段读完，保留原有核验；API失败时明确报告缺口，不把片段算全文 |
| 页面出现“保存成功”，结论仍待复核 | 保存与审校分别判断；按当前核验输出处理 |

## 7. 维护与进一步阅读

发现文档与代码冲突时，记录问题、规则编号或 slug、页面版本、相关源码和预期差异，交由维护者处理。不要为消除提示批量改确认状态、语义日期或源码基准。

需要维护时，先阅读[版本绑定维护流程](references/workflow.md)；写权限、精确备份、预览、版本保护、审校与关联回读分别落实。日常查询不需要执行写入、回滚或共享检查保存命令。

本技能的信任标记不自动授权真实中间件访问、请求重放、数据修改、Git 写入、索引刷新、group 同步、额外 Agent 或定时任务；这些操作按当前任务授权执行。

- [技能执行规范](SKILL.md)
- [多中心接入与商品域约定](references/centers.md)
- [连接与凭据说明](references/connection.md)
- [查询、信任与完整阅读细则](references/query.md)
- [维护与恢复说明](references/operations.md)
- [原生格式与两库协议](references/native-format.md)
