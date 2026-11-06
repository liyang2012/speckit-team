# WeKnora 维护与恢复

## 当前部署

采用**官方原生 WeKnora＋薄 CLI**，服务端及页面均不加载业务治理补丁。2026-10-15 已迁至内网服务器，网页入口 [http://10.6.12.18](http://10.6.12.18)；2026-11-05 将 app/UI/docreader 从0.8.3升级至 **0.9.0**。本轮停写基线、验收及恢复定位见[升级记录](../../../../outputs/weknora/upgrade-v090-20261105/README.md)。迁机历史见[迁移记录（归档成员：server-migration-2026-10-15/README.md）](../../../../archives/weknora/README.md)。正式库 ID、直连地址和个人凭据引用在 `.agents/skills/weknora-business/config/item-domain.json`；共享文件不存凭据或个人绝对路径。

服务器使用固定的 AMD64 镜像，官方镜像来源摘要为：

- app：`wechatopenai/weknora-app@sha256:0497efa4dbe365e0f99d25fa386c9034346f095a95facddf2fade02edc16bccd`
- UI：`wechatopenai/weknora-ui@sha256:93deb6a1b281381afafdd4231d98b4cab644e0f513e63531ddb9d1a65934522a`
- docreader：`wechatopenai/weknora-docreader@sha256:16f688d246af299d9d46f30695526596e59a4ccbc33e7deb430a020a2fb68eab`
- PostgreSQL：`paradedb/paradedb@sha256:07356fcbfdf68c446a964dd378b6d89af901b7737de6f514da5c2b81a0c23118`
- 对应源码基线：`f17ee8a8da901bd658a4cb25f40b5fd41adbfdd7`，数据库迁移版本134、dirty=false。镜像离线导入并核对配置与层摘要后，Compose固定服务器装载后的实际镜像ID，并禁止自动拉取；来源、离线包和装载ID对应关系见升级记录。PostgreSQL、Redis、Neo4j和Ollama镜像沿用升级前版本。

私有部署配置在服务器 `/opt/weknora/compose.json`，数据在 `/data/weknora`；业务数据库为 `weknora_v090`，原 `weknora_v083` 库保留。备份目标须读取应用的 `DB_NAME`；PostgreSQL容器的初始化变量 `POSTGRES_DB` 仍为 `weknora_v083`，不能用它选择当前业务库。保留原 `JWT_SECRET`，关闭自动迁移和dirty自动恢复。0.9.0官方入口以appuser运行；挂载内容相同的 `/opt/weknora/config-v090.yaml`，其所有者为root、组为1000、权限0640；原root专用配置保留。恢复配置时保留该应用组读取权限。个人专用凭据仍在私有目录、权限0600；业务读取、维护及独立核验库权限继续分开。MCP只开放列表、目录、搜索和阅读四工具。2026-11-04起网页、CLI和MCP统一通过 `http://10.6.12.18` 直连内网服务器；其他成员使用个人网页登录账号及所需API/MCP凭据接入，具体步骤见[连接说明](connection.md)。SSH隧道接入已废弃，归档迁移记录中的隧道步骤仅供历史追溯。

2026-11-05升级按现场状态恢复队列：8个已注册队列中，`question`、`low`、`memory`暂停，`default`、`postprocess`、`summary`、`sync`、`wiki`未暂停；全部11个队列的暂停标记均与停写前一致。自动housekeeping继续关闭，遗留任务未清空或重投。模型配置和服务沿用现场；本轮不验证模型网络、问答、导入处理、自动生成及新增自动化能力。2026-10-15的模型验收基线为服务器CPU派生Ollama 0.40.4和1024维 `bge-m3:567m`，不将该历史基线当作本轮模型实测。

旧补丁及构建输入封存于 `archives/weknora/server-extension-retired-2026-10-08.zip`，按配套清单定位。数据库中旧版本的 `page_metadata` 列暂保留，官方代码忽略它；这保留迁移前治理历史，不做破坏性删列。不再通过该列或自定义接口维护新记录。

## 原生接口与核验流程

CLI 只调用原生 `pages/search/revisions` 等接口，不使用 `/business`。查询从远端读取正文，不保存本地知识副本。核验记录已迁移为独立核验库：业务页短引用、核验页完整JSON与版本绑定，配置后CLI日常写入采用独立候选和业务CAS；详见[格式协议](native-format.md)。未迁移页及历史恢复仍兼容旧内嵌记录，旧 `page_metadata.business` 只作为迁移来源，不能直接认定当前已确认。

CLI 的写入携带 `version`；原生 CAS 冲突409。回滚由 CLI 读历史后带当前版本 PUT，原生回滚接口没有 `expected_version` 参数。页面、REST、Agent、原生问答均不强制业务治理，直接编辑或自动生成后由 Codex 使用 CLI 检查；不能宣称所有写入路径都防绕过。

[原生双入口维护实测（归档成员：repairs-version-2026-10-10/native-maintenance/README.md）](../../../../archives/weknora/README.md)已验证页面旧版本保存冲突、CLI与页面双向可见、原生历史回滚及恢复。冲突提示提供“加载最新版本”和“覆盖保存”；正常协作选择加载最新版本后重新合并，覆盖保存会主动绕过冲突。原生回滚没有当前版本保护，需要此保护时采用薄CLI回滚。回滚后重新读取动态信任状态，不能把恢复的旧日期当成新核验。本次使用撤回夹具，未知源码/基准仍保持待复核，未确认业务。

本机 CLI 对正文、页面字段、证据、90天语义日期、共享基准和多层关联进行检查。有源码根目录时，关联页的当前源码漂移、缺失及未知状态会传递复核提示；循环去重，64页（含当前页）／256条关联边超限明确要求复核。共享检查只说明截至该基准和采集时间，个人分支只影响本次读取；`audit` 默认只读，显式 `--record --shared-baseline` 才保存检查。源码与页面不属于共同事务，提交后的变化仍需查询时重新检查。

新建业务页不会被全量检查遗漏，通过 `evidence --initialize` 一次性初始化身份；仍须建立证据和实际审校。批量检查逐页返回保存、跳过和错误回执，单页失败继续处理后续页，部分处理退出码1。写入结果不明时不自动重试，先回读；损坏记录不自动覆盖。详细字段及操作见 [维护流程](workflow.md)。

核验记录机器载荷完整、审校依据完整且可读依据与机器记录一致，仅前导提示不同的页面，可用 `repair-record <slug> --version N --backup <新的私有ZIP>` 先预览，再追加 `--apply`。载荷或依据损坏、缺失、冲突时拒绝修复，按精确备份与原生历史重新定位审校；不从当前正文推测旧结论。写前ZIP须匹配精确页，版本冲突409先回读比较，未知写入或回读失败不盲重试。修复保留正文、原机器载荷、日期和风险；它不确认业务，也不代替源码复核。

复核队列是 `audit` 的输出，不新增服务端问题 API；已有原生问题及状态保留。当前证据与运行事实分别判断。原生 MCP 阅读受输出预算限制，长页会保留头尾、裁剪中段，不能保证完整返回原文及核验说明；Codex 须用 CLI 完整读取并判断记录是否仍适用。原生问答没有强制信任过滤，详见[N7实测（归档成员：record-preview-2026-10-09/README.md）](../../../../archives/weknora/README.md)。

原生历史按原有数量策略裁剪，不再永久保护关键版本。转换前历史的治理元数据保存在旧列和私有备份，原生历史 API 不返回该字段；回滚到没有正文核验记录的旧版本时，重新建立证据，不套用当前日期。

## 备份与恢复

2026-11-05升级的最终停写备份位于服务器私有目录 `/opt/weknora/upgrade-v090-20261105/backup-final/`，与 `/data/weknora` 数据卷分开，包含数据库、角色、文件、Redis完整持久化目录、Neo4j数据及离线dump、部署配置和校验清单。数据库、文件、Redis及Neo4j均实际完成隔离恢复验证；[本轮回执](../../../../outputs/weknora/upgrade-v090-20261105/verification.json)保留摘要和验证范围，不保存正文或凭据。旧库、旧镜像和历史备份继续保留。

本轮已开放0.9.0写入。后续故障须先停写并保存最新数据，不能直接把旧库或旧镜像切回来覆盖新编辑；恢复使用与快照匹配的镜像、数据库、文件和Redis状态。本轮未演练开放新写入后的跨版本回退。

### 2026-10-15迁机历史备份

本次迁移完整备份位于本机私有目录 `~/.local/share/weknora-business/backups/server-20261015T093253Z/`，服务器的数据档案副本在 `/data/weknora/backups/server-20261015T093253Z/`。包含停写业务库、文件、Redis 完整持久化目录及 Neo4j dump；部署、原客户端配置与凭据只存私有目录。升级后的补充数据库备份和当前服务器配置位于 `/data/weknora/backups/server-v083-20261015T1000Z/`；它是补充快照，不能单独替代完整备份。原本机容器、卷及备份至少保留至2026-10-22，不自动删除。

迁机停写备份工具 `tools/weknora/migration_backup.py` 已补齐Redis、Neo4j与实际本机配置，并在2026-10-15迁机时实际使用。该次恢复在隔离的新库和新卷上执行，使用匹配镜像；该次0.8.3升级后有新编辑时，反向恢复也须使用0.8.3，不能直接切回旧0.8.2数据。完整校验及故障适配见迁移记录。

以下是迁移前的本机备份入口，保留用于历史恢复；脚本默认操作本机 Docker，**不能作为当前服务器的完整备份命令**：

```bash
python3 -B tools/weknora/backup.py --output <新的本机私有备份目录> \
  --restore-check-db weknora_restore_<唯一名称>
```

旧脚本备份数据库、文件卷、私有部署配置、专用凭据和 Codex MCP 片段，不含 Redis／Neo4j 完整状态。恢复检查不覆盖在线库；对正式库正文、原生版本、问题和目录比较完整行摘要，并验证文件恢复。恢复索引限制并行维护，避免容器共享内存不足。

切换前完整备份与切换后正式库补充快照位于个人数据目录 `~/.local/share/weknora-business/backups/`，共享验收记录只保存摘要与相对定位。恢复时先核对摘要，将全服务备份恢复到新数据库／文件卷，再应用匹配的正式库补充快照，使用所列官方镜像和相同私有配置启动。

真实事故覆盖在线数据库需另行明确授权、停写并核对目标；本轮隔离恢复演练不代表线上灾难切换已验证。升级前备份并验证原生编辑、历史、搜索、CLI 核验记录和原有 MCP 权限范围。

## 历史及已有限制

旧正文、审校、失败、答卷、评分和发布工具在 `archives/weknora/legacy-2026-10-08.zip`，按 `legacy-manifest.json` 定位。可用 `tools/weknora/restore_legacy.py --target <新的空目录>` 核对原件；归档不作为当前知识来源。

GitNexus 的 `jzt-item-cc`、`item-front-server` 两个 group 快照在2026-10-08修复验收时过期、workspace-check为FAIL，详见[当时修复摘要（归档成员：native-transition/cli-repair-checks.json）](../../../../archives/weknora/README.md)；这是历史结果，当前维护状态以[路线记录](../../../../tools/weknora/roadmap.md)和实际检查为准，索引仅获明确授权后刷新。2026-10-09本桌面会话已加载正式库四项只读MCP工具，并实测阅读；不代表其他成员或新会话自动配置完成。CLI、MCP协议及原生问答验收仍分别判断。

## 独立核验库维护

配置verification包含核验库ID及两枚专用凭据引用，私有文件权限0600；业务凭据、业务问答和MCP不扩大权限。现行格式策略external_only拒绝沿用现行内嵌确认，归档／历史只定位和恢复。日常写入先创建独立候选，再CAS业务引用并回读两页；未知结果不盲重试。关键核验页与业务页共同精确备份，本轮恢复定位见[格式迁移验收（归档成员：native-format-2026-10-12/README.md）](../../../../archives/weknora/README.md)。

## 2026-10-15 首版MCP恢复

本机凭据过期导致401时，先核对端点身份和范围；受限维护Key的403不能当作管理授权。经用户提供有效凭据，当前配置已切至专用“Codex 商品域只读”端点，保持四只读工具和唯一业务库，核验库/其他端点权限未改。私密文件与Codex配置回读一致，8次在线验收通过；原失败、配置差异与恢复定位见[v1.0.0材料（归档成员：releases/v1.0.0/README.md）](../../../../archives/weknora/README.md)。当前运行中的长会话不保证热加载新MCP工具目录；必要时新会话连接，不把文件更新当成已运行会话自动恢复的证据。

## 原生旧业务提示与当前复核

2026-10-15，旧扩展生成的264条business-audit/business_review提示已按用户选择标ignored，原3条resolved保留；没有删除问题或修改页面/核验记录。真实风险以独立核验库和薄CLI为准，原生待修0不表示全库审校通过。原生其他问题功能保留，不新增双向同步。精确备份、逐条回执、记录条目分类与恢复步骤见[本批材料（归档成员：native-issues-2026-10-15/README.md）](../../../../archives/weknora/README.md)。恢复状态须先核对issue身份、当前状态及后续改动；原生状态接口无版本保护，未知结果先回读，不盲重试。
