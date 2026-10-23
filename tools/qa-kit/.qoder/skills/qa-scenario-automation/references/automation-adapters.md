# 数据准备与执行适配

按prepare/implement/run所需小节读取。借鉴ai-testing-workflow的执行规格、有限模板、对象绑定及留痕方法，使用本项目既有Case、B/D/S、C1/C2/C3与断言协议；不引入其review.json、ERP数据库或额外授权台账。

## Agent直接首跑

已有浏览器/API等工具可在原授权与实际准入内直接按Case执行，无需先生成下文HTTP配置或专用脚本。先记录实际动作/对象/预期/结果，跑通后再沉淀稳定脚本。下文是适用工具路径，不是所有Case的强制流水线；用例正文不要求先填全部技术台账。

复用已有需求先对齐[当前准备](../../qa-plan/references/evidence-and-invalidation.md#继续已有需求时先更新当前准备)。页面工具沿实际已登录页面执行时，不要求先把登录态导出给独立HTTP客户端；只有真正选择独立接口执行时才补它的认证/签名条件。只读数据筛选优先有界查询已知店铺/商品及实际持有字段，不因同名字段或ID相同假定来源/路由一致；找不到先列精确条件和当前检索边界，不无限扩表扫描或反复索取同一资料。

## 数据准备

按代码/契约事实提取字段来源、状态、身份及必要依赖，再为S项选择：

| 方式 | Agent工作 | 结果与边界 |
|---|---|---|
| 存量筛选 | 有界查询授权API/只读DB，核对独立源条件 | 候选不是预留资源；执行前重查，绑定真实对象与源版本 |
| 业务构造 | 通过已核验页面/API或脚本准备前置，保留业务动作 | 保存实际返回对象、完成信号、原值和恢复；不直接写库替代被测动作 |
| 上游协作 | 给提供方明确对象、条件、时点、同步入口和完成检查 | 缺少能力时只阻塞相关范围；不拿固定sleep证明同步完成 |
| 合成/Mock | 生成边界、空值、重复和受控失败输入 | 明确隔离层；不代表真实商品、权限、同步或文件链路 |

每步说明关联S/D/批次、真实入口与身份、输入输出、成功检查、未知结果对账和清理。先给推荐与备选，再只索取当前所需资料；已有授权/决定继续沿用，不新增第二套确认。模板见项目`.specify/templates/qa-data-preparation-template.md`。

合成输入工具：

```bash
python3 <skills_dir>/qa-scenario-automation/scripts/data_catalog.py \
  --recipes <本需求配方.json> --output <新样本目录.json>
```

配方结构：`schema_version:1.0`，`samples:[{instance_id,data_ref,input,expected,expected_source}]`。input支持普通JSON、`{"$repeat":{"text":"x","count":25}}`及`{"$concat":[...]}`；有界执行，不eval代码。expected为独立给定的具体值，不由工具从input或被测逻辑生成。示例在`../assets/synthetic-recipes.json`；输出标明synthetic_fixture及未核验真实就绪。

## 用例到执行配置

用户明确授权数据库准备前置时可以使用，不将“不能替代业务动作”误解为禁止一切库内造数。先核字段持有者、目标身份/对象及过滤/可达链，限定行数，保存原值和恢复方式，再经被测入口验证消费；结论不包含绕过的维护/同步。外部服务拥有的名称、鉴权或网络故障不能靠改本库同名字段伪造；库内候选须在目标查询条件下核实，不因ID相同就假定路由/可见范围一致。

```bash
python3 <skills_dir>/qa-scenario-automation/scripts/api_scenarios.py draft \
  <实际feature路径> --batch B1 --cases-file qa/test-cases.md \
  --output <新的配置草案.json>
```

团队模式用`--cases-file qa/test-cases.md`，并按入口约定将配置/证据放允许目录。draft固定spec/Case内容哈希并提取真实TC、断言、D/S；它不生成已确认manifest、不猜接口、不填人员签认，不执行测试。未知请求/样本/观察点保持空，state为draft。不能把全部某批用例都硬套HTTP适配器：内部预算、页面、文件等按真实能力实现其他脚本。

适配器只维护执行参数、对象、观察点及用例引用；业务语义唯一维护在Case。Case改变后重新核对相应C1与配置，旧运行保留原基线。

## 只读HTTP配置与执行

本工具适合契约查询和精确JSON值断言，支持GET或声明为查询的POST，不执行造数写入/导出任务/任意代码、不重试、不跟随重定向。路径必须是相对当前环境origin的明确路径。请求身份与业务对象需要检查，不能将“声明为只读”作为接口实际无副作用的证明。

完成配置时需要：

- `state:ready`、实际`feature`、`baseline_files`与对应内容哈希、真实`target.build/environment`、明确`base_url`。新草案的baseline采用`sha256:<摘要>`；兼容旧配置的裸摘要，但配置与清单都必须逐项匹配当前实际文件，输出run沿用独立manifest的格式，不改写原清单。
- `target.validation_layer`必须明确为`mock`或`environment`；旧ready配置需补齐，不能因调用了HTTP就默认为真实环境验证。团队模式另填`target.versions:{backend:实际版本,frontend:实际版本}`，仅列本轮涉及且实际已交接的角色；执行器核验结构，真实版本和边界由C2证据支持。注入测试transport拒绝声明environment，真实HTTP也可用于明确的mock层。
- `preflight:{ready:true,evidence:[需求内文件]}`与`scope_authorization:{operation:read_only_query,evidence:需求内文件}`引用既有C2与授权记录，不能补签。
- `headers_env`映射header到本机变量名，不存令牌；例如zhcaiToken→本机变量。每个请求的`query_env`同样支持本机变量。签名算法未知时保持阻塞；动态逐请求签名用实际客户端适配，不能重复过期签名或猜算法。
- `instance_scope:{file,sha256}`指向本轮执行前固定的参数实例清单，内容为`{"TC-001":["sample-a","sample-b"]}`；引用已确认数据矩阵，不删未测实例。它补充runner的参数覆盖，不替代断言manifest或新增人员确认。
- `cases:[{id,data_refs,requests:[{instance_id,method,path,body,query_env,checks}]}]`。每个实例必须包含该TC全部必查断言；需多步/不同层观察的场景交对应脚本，不将本工具局限反向改成业务范围。
- 每个check有`id`、实际观察JSON Pointer、`expected_source:{file,sha256,pointer}`。观察对象为`{"http_status":...,"body":...}`；独立预期数据文件须在需求目录内，工具只读。预期文件的来源、语义及独立性仍须审读，哈希只证明内容相同。

使用既有执行前独立manifest。团队入口生成方式沿用qa-results-protocol；独立模式按execution-contract由已确认Case固定清单，不生成“已确认”假数据。原始统计仍由已有summarize_results计算，人工复核保持pending直到真实记录到达。

```bash
python3 <skills_dir>/qa-scenario-automation/scripts/api_scenarios.py check \
  --config <实际配置.json> --manifest <独立manifest.json>

python3 <skills_dir>/qa-scenario-automation/scripts/api_scenarios.py run \
  --config <实际配置.json> --manifest <独立manifest.json> \
  --output <feature/qa/verification/runs/新run-id> --allow-network
```

`check`只核对本地配置、引用、基线、C1记录、人工复核范围及完整实例/断言，不证明C2就绪或人员身份。`--allow-network`是显式网络执行开关，不能扩大人已授权的范围；只在任务本身要求实际执行且C2成立时使用。

输出包含run.json、manifest.json副本、summary.json和每个参数实例证据；证据为实际观察的必要字段及状态，避免保存完整认证数据。失败、漏字段、网络阻塞和所有实例分别保留，不能只保留最后一次成功。旧输出拒绝覆盖；中断后检查已保存证据，新尝试用新运行目录，不重放未知业务写入。

参数化不等于任意场景都能合并进本执行器：仅观察字段/实例值变化且检查路径一致的查询适用。多步状态转换、页面/最终文件和逐请求动态签名仍需真实适配。通用summarize与团队report只验断言汇总，并不独立读取instance_scope重核全部实例；交接时保留本工具check/run及实例原始报告，其他runner也要提供对应的实例覆盖核验。

## 页面、文件、真实造数与其他工具

这些继续由Agent调用已有受控浏览器、文件解析、业务工具或经过审查的脚本完成：实际登录身份与目标对象绑定、动作和断言分开、独立预期、成功完成信号、恢复范围及维护责任。新的商品适配须覆盖关键反例后才能交付。人工体验/外部协作/重要复验按原用例执行。

没有DB MCP时用已授权接口/页面或研发脱敏材料，不假称已查数据库；WeKnora是知识来源。复用当前CLI/MCP接入，不导入只接受HTTPS/X-API-Key的旧WeKnora客户端。无代码权限时保留文档核验边界，不访问文档中嵌入的未授权源码路径。

本轮新增工具不自动投影team test-results.json、不代签C3或发布，也不把用户提供的交付摘要当实际run。团队implement仅在所选任务范围使用；report继续只读已有实际输入。

## 工具行为回归

```bash
python3 -B -m unittest discover -s <skills_dir>/qa-scenario-automation/scripts -p 'test_*.py'
python3 -B -m unittest discover -s <skills_dir>/qa-spec-review/scripts -p 'test_*.py'
```

回归使用隔离临时目录和注入的虚构transport，覆盖错误对象、漏断言/实例、版本变化、网络阻塞、人工复验、证据脱敏和输出保护；它不是产品测试。具体缺陷修复继续复用同条件反例，不能以改预期、删除反例或降低断言作为优化。

## 同轮查询复用与计时

请求可显式增加 `observation_group: "当前快照名"`。仅当身份、请求内容及观察时点相同且业务允许共享快照时使用；工具在发送前拒绝同组不同请求。默认不复用，状态转换、刷新、缓存一致性和时效性验证不能共享旧响应。缓存只活在本次进程/运行内；同组失败同样保留给各实例，不暗中重试。每个实例仍逐断言比较独立预期并留证。

`run.json.metrics` 记录 requests_sent、observations_reused、execution_seconds；每份实例证据保留 observed_at、observation_group、observation_reused。这是脚本实际耗时，不是模型或人工节省时间。
