# 数据准备与执行适配

按 `prepare / run` 需要选读小节；公共边界见 [公共规则](../../qa-plan/references/common-rules.md)。已连接浏览器/API 工具可在授权内直接首跑并留证，跑通稳定后再沉淀脚本；继续已有需求先对齐 [当前准备](../../qa-plan/references/evidence-and-invalidation.md#继续已有需求时先更新当前准备)，仅在真正采用独立 HTTP 客户端时才补认证与动态签名。

## 四类数据准备方式与合成工具

| 方式 | 适用动作 | 边界 |
|---|---|---|
| 存量筛选 | 有界查询授权页面/API/只读 DB（聚焦已知店铺/商品与实际持有字段） | 候选非预留资源，执行前重查并核对目标入口可见性 |
| 业务构造 | 经授权页面/API 或明确获准的前置库表准备状态（限定行数，留原值与恢复） | 不替代被测业务动作本身，外部服务字段不改本库同名列伪造 |
| 上游协作 | 给出目标状态、关联键、时点、同步入口与生效信号 | 不用固定 `sleep` 证明同步完成，缺能力仅阻塞对应范围 |
| 合成 / Mock | 用 `data_catalog.py` 生成边界、空值、重复与受控异常输入 | 标明 `synthetic_fixture` 与隔离层 |

合成输入生成（配方结构：`schema_version:"1.0"`，`samples:[{instance_id,data_ref,input,expected,expected_source}]`；`input` 支持 `{"$repeat":{"text":"x","count":25}}` 与 `{"$concat":[...]}` 有界展开，`expected` 由独立规则给定，示例见 `../assets/synthetic-recipes.json`）：

```bash
python3 <skills_dir>/qa-scenario-automation/scripts/data_catalog.py \
  --recipes <本需求配方.json> --output <新样本目录.json>
```

## 只读 HTTP 配置草案与执行器（`api_scenarios.py`）

适用于单请求契约查询与精确 JSON 值断言（支持 `GET` 或声明为只读查询的 `POST`，不执行写入/导出、不重试、不跟随重定向；多步状态转换、文件下载、页面交互或逐请求动态签名交对应脚本处理）：

```bash
python3 <skills_dir>/qa-scenario-automation/scripts/api_scenarios.py draft \
  <实际feature路径> --batch B1 --cases-file qa/test-cases.md \
  --output <新的配置草案.json>

python3 <skills_dir>/qa-scenario-automation/scripts/api_scenarios.py check \
  --config <实际配置.json> --manifest <独立manifest.json>

python3 <skills_dir>/qa-scenario-automation/scripts/api_scenarios.py run \
  --config <实际配置.json> --manifest <独立manifest.json> \
  --output <feature/qa/verification/runs/新run-id> --allow-network
```

`draft` 固定 `spec / test-cases` 哈希并提取 `TC`、必查断言与 `D/S`（`state:"draft"`）。转 `state:"ready"` 执行前须补齐：
- `feature`、`baseline_files` 与匹配当前文件的 `baseline`（`sha256:<摘要>`，兼容历史裸摘要）、明确 `base_url` 及相对路径；
- `target.build`、`target.environment`、`target.validation_layer`（显式填 `mock` 或 `environment`，注入测试 transport 拒绝声明 `environment`；团队模式另带已交接角色的 `target.versions:{backend,frontend}`）；
- `preflight:{ready:true,evidence:[需求内文件]}` 与 `scope_authorization:{operation:"read_only_query",evidence:"需求内文件"}` 引用真实 `C2` 与授权记录；
- `headers_env` 与请求级 `query_env` 映射本机环境变量名，不落盘凭据；
- `instance_scope:{file,sha256}` 指向参数实例清单 `{"TC-001":["sample-a","sample-b"]}`（通用汇总器只核断言级结果，交接时保留本工具实例证据）；
- `cases:[{id,data_refs,requests:[{instance_id,method,path,body,query_env,checks}]}]`：每个实例覆盖该 `TC` 全部必查断言；每个 `check` 含 `id`、观察对象 `{"http_status", "body"}` 上的 JSON Pointer，以及需求目录内只读 `expected_source:{file,sha256,pointer}`。

`--allow-network` 仅在任务要求实际执行且 `C2` 成立时开启；输出含 `run.json`、`manifest.json` 副本、`summary.json` 及脱敏后的逐实例证据。

## 同轮查询复用与工具自测

同一运行内，仅当身份、请求报文与观察时点完全一致且业务允许共享快照时，请求可显式声明 `observation_group:"快照名"`（同组请求不一致会被发送前拦截；状态转换、刷新与缓存时效性验证禁用）。`run.json.metrics` 记录 `requests_sent / observations_reused / execution_seconds`，实例证据记录 `observed_at / observation_group / observation_reused`。

修改脚本后运行离线工具自测（非产品测试）：

```bash
python3 -B -m unittest discover -s <skills_dir>/qa-scenario-automation/scripts -p 'test_*.py'
python3 -B -m unittest discover -s <skills_dir>/qa-spec-review/scripts -p 'test_*.py'
```
