# WeKnora 商品域 Wiki 使用说明

面向使用商品域 Wiki 的开发同事。推荐通过 `weknora-business` 技能查询业务入口、规则、生命周期和影响范围，再按提示结合 GitNexus 与当前源码核验。

本文只说明接入与用法；业务正文以服务器上的“商品域业务知识”原生 Wiki 为准，具体执行规则见 [SKILL.md](SKILL.md)。

## 1. 选择使用入口

| 入口 | 适合做什么 | 使用要求 |
|---|---|---|
| [Wiki 网页](http://10.6.12.18) | 浏览目录、阅读资料、搜索关键词 | 使用自己的账号；页面里的旧审校信息仍须结合本次核验结果判断 |
| Codex＋本技能 | 业务分析、开发排障、前后端契约及影响分析 | 推荐用法；由 Codex 选源、完整阅读并核对当前源码 |
| 薄 CLI | 检索、精确阅读、查看信任状态与读取缺口 | 需要个人业务库和核验库读取凭据 |
| 只读 MCP | 发现目录、搜索和阅读业务页 | 可选；直接 MCP 阅读后仍需通过 CLI 判断信任状态，长页可能裁剪 |

截至 **2026-10-15**，服务器处于资料服务阶段：页面阅读、手工维护与关键词搜索已开放，原生智能问答、导入处理和自动 Wiki 生成暂缓。原生问答 R02 尚未通过验收，后续状态以[运维说明](references/operations.md)为准。

## 2. 首次接入

### 准备技能与源码

1. 准备 **Python 3.10 或以上版本**；CLI 使用 Python 标准库，不需要额外安装第三方 Python 包。
2. 将完整的 `weknora-business` 目录放在工作区的 `.agents/skills/` 下，保留 `SKILL.md`、`scripts/`、`config/` 和 `references/`。只复制 `SKILL.md` 无法运行配套查询与核验。
3. 在能识别本技能的 Codex 会话中使用。分析当前实现时，还需准备对应仓库源码、Git 和可用的 GitNexus 查询入口。
4. 核验源码时，工作区根目录应包含配置中列出的仓库目录，例如 `jzt-item-cc/`、`jzt-item-consumer/`、`micro-item-ui/`。缺少相关仓库或基准不匹配时，应保留未核验提示；单纯查阅资料不要求先准备所有仓库。

下文命令均在**工作区根目录**执行，源码路径通过 `--source-root .` 指定，不使用其他同事的个人绝对路径。

### 领取个人访问权限

向管理员申请自己的网页登录账号和所需 API 凭据。日常查询只需要读取权限，维护权限另行申请。

默认配置为 [config/item-domain.json](config/item-domain.json)，凭据文件位于个人主目录：

| 用途 | 默认文件 | 是否需要 |
|---|---|---|
| 业务库 REST 读取 | `~/.config/weknora-business/item-domain-reader.key` | CLI 查询必需 |
| 独立核验库 REST 读取 | `~/.config/weknora-business/item-domain-audit-reader.key` | CLI 核验必需，与业务库凭据分开 |
| 只读 MCP 连接 | `~/.config/weknora-business/item-domain-mcp.key` | 使用 MCP 时配置 |
| 业务库及核验库写入 | 配置中的两个 `writer` 引用 | 日常查询不需要 |

凭据文件中只保存管理员提供的对应凭据，权限设置为 `0600`。例如，在文件已保存后执行：

```bash
chmod 600 ~/.config/weknora-business/item-domain-reader.key \
  ~/.config/weknora-business/item-domain-audit-reader.key
```

共享配置只保存凭据引用。分发技能时，不附带个人密钥、私有部署配置或含凭据的备份。MCP 只访问业务库；独立核验库由 CLI 使用专用读取凭据访问。

### 建立连接并检查

网页、CLI和MCP统一直连内网服务器 `http://10.6.12.18`。先确保本机可通过公司内网或VPN访问该地址，再按[连接说明](references/connection.md)配置个人凭据。无需SSH密钥或本地端口转发。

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

前端问题请区分 `jzzc`、`fbbc`、`pop`、`pc`；故障问题尽量提供接口、时间、环境和已有日志。没有命中时，应先调整业务词、别名或代码标识，不能直接推断 Wiki 或系统中不存在该能力。

## 4. 手动查询与阅读

### 第一步：读取导航

```bash
python3 -B .agents/skills/weknora-business/scripts/cli.py \
  read summary/system-map --view compact
python3 -B .agents/skills/weknora-business/scripts/cli.py \
  read summary/aliases --view compact
```

按导航选择能力和别名。前端问题再读取 `summary/frontend/<应用>/readme`；一品多码问题还需读取 `summary/multiple-code/readme` 及对应验证矩阵。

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
| 页面出现“保存成功”，结论仍待复核 | 保存与审校分别判断；按当前核验输出处理 |

## 7. 维护与进一步阅读

发现文档与代码冲突时，记录问题、规则编号或 slug、页面版本、相关源码和预期差异，交由维护者处理。不要为消除提示批量改确认状态、语义日期或源码基准。

需要维护时，先阅读[版本绑定维护流程](references/workflow.md)；写权限、精确备份、预览、版本保护、审校与关联回读分别落实。日常查询不需要执行写入、回滚或共享检查保存命令。

本技能的信任标记不自动授权真实中间件访问、请求重放、数据修改、Git 写入、索引刷新、group 同步、额外 Agent 或定时任务；这些操作按当前任务授权执行。

- [技能执行规范](SKILL.md)
- [连接与凭据说明](references/connection.md)
- [查询、信任与完整阅读细则](references/query.md)
- [维护与恢复说明](references/operations.md)
- [原生格式与两库协议](references/native-format.md)
