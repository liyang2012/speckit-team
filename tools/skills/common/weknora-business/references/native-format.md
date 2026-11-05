# 原生页面格式与独立核验记录

正文使用原生属性和Markdown；配置独立核验库后，CLI日常写入只发布新协议。迁移期间兼容旧内嵌记录，全部迁移验收后旧解析仅供历史定位与恢复。维护状态只记录在工作区 `tools/weknora/roadmap.md`，日常业务查询无需读取该文件。

## 类型与四类模板

保留编号、slug和有效链接。规则标题为“业务主题 — 规则编号”；summary用1–3句话说明条件、结果和主要例外，aliases保留真实词、问法和必要代码标识。当前部署搜索不查询aliases，必要词还须自然出现在标题、summary或正文。source_refs仅放真实知识文档ID，不填源码或核验页ID；普通编辑接口不接受page_metadata。

| 页面 | 类型 | 正文顺序 |
|---|---|---|
| 规则／前端动作 | concept | 结论与范围 → 对象／参数 → 行为分支 → 失败／完成 → 必要来源 → 核验摘要 |
| 生命周期／旅程 | synthesis | 范围 → 对象／入口 → 阶段／分支 → 失败／补偿／完成 → 阶段必要来源 → 核验摘要 |
| 能力／应用／别名导航 | summary | 可回答的问题／范围 → 场景入口 → 必要阅读 → 覆盖缺口 → 核验摘要 |
| 验证矩阵 | summary | 范围 → 场景／预期 → 实际执行证据及版本 → 未执行／未知 → 必要来源 → 核验摘要 |

简单页面可合并章节，不为填模板编造结论。共用对象须至少3页重复且定义实际核对一致后才抽出entity。日期增补归入当前说明，旧语义日期及原件定位保留。正文保留对象、参数、条件、传播、失败、完成及具体冲突；原记录遗漏的业务事实补入正文并标待审。技术指纹、基准、完整审校和关联绑定外置。

## 引用与读取

业务页短引用包含格式2、rule_id、capability、kind、scope、核验slug和版本。只在配置的独立库解析，不接受远端指定库、URL或凭据。核验页为可读说明＋未压缩JSON，保存目标页ID、slug、库ID、版本、内容及页面属性摘要和完整逻辑记录，不复制业务正文。

`verification_record`返回核验库ID、slug、页面ID及版本。身份、版本、完整内容和审校相关属性必须匹配；未被目标页引用的候选没有效力，普通跨库链接不证明绑定。请求内复用节点，不建本地正文索引；结尾重查业务页、核验页及源码输入。

正文取得而核验失败时保留导航正文，返回`partial`、`record_error`、`usage=navigation_only`和复核原因，退出码1。不能解释为无相关业务，read-set不把它计为有效必要来源。原生工具缺版本和输出裁剪仍独立处理。

## 配置、发布与恢复

配置`verification`只接受`kb_id`及专用`reader`、`writer`文件／环境引用。两库不能相同，凭据引用不得复用；原业务配置兼容。业务MCP和业务问答仍只选择业务库。

```bash
python3 -B .agents/skills/weknora-business/scripts/cli.py \
  migrate-format --manifest <临时批次JSON> --backup <精确ZIP>
python3 -B .agents/skills/weknora-business/scripts/cli.py \
  migrate-format --manifest <已审阅批次JSON> --backup <同一ZIP> --apply
```

清单包含`format_version=2`、`batch_id`、1–10个pages；每页绑定slug、version、input_sha256（read_set.snapshot）、candidate和candidate_sha256（canonical JSON SHA256）。candidate包含无核验记录的content和要改的title/summary/page_type/status/aliases。临时正文放私有临时目录；批次材料只保存差异、事实对照、摘要、回执和恢复定位。

整批预检／精确ZIP → 预览并审阅差异 → 独立新slug核验候选 → 业务页CAS短引用 → 两页回读。候选不覆盖旧引用记录；409回读比较，未知结果按唯一slug回读，不重复POST/PUT。完成且材料相同的清单再次执行为no-op。

纯存储迁移且正文及审校相关属性完全相同可保留旧状态。重排正文或改title/summary/type/aliases进入needs_recheck，保留旧日期、基准、审校和冲突；不自动更新关联指纹、分类或清告警。

配置核验库后的edit/evidence/review/audit也采用候选＋CAS＋两页回读。revert验证指定历史原绑定后按新协议重发并待复核，不恢复旧确认；withdraw精确备份后按新协议发撤回说明。旧内嵌提示修复只用于旧格式；新引用损坏转历史定位和重新核验。

## 验收边界

工具套件覆盖两库权限、混用、缺失／损坏／失配、并发、409、未知结果、幂等、回滚及历史恢复。通用变更执行原152题及前端26题，冻结题集、提词、配置、实现和两库输入。试点原生阅读字节中位数至少下降30%，另计两库总页次、HTTP和耗时，不将正文变短等同总成本下降。格式、语义、真实运行、独立真实问题及R02完整32题分别验收。

现行配置使用format_policy=external_only：误贴旧内嵌记录只能返回partial导航；显式migrate-format可迁移此类页面，归档／历史可定位与恢复。纯存储格式绑定将原生空aliases的null/[]视为等价，历史语义摘要不改写；其他属性变化仍须复核。

原生编辑造成引用丢失或失配时，先精确备份当前正文和差异，再按已知历史版本恢复有效引用，并以CLI重新应用经审阅的正文和实际审校；恢复不自动确认。新页应在首版显式初始化，已有历史或损坏引用不能冒充新页改身份。
