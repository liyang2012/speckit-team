# 固定脚本执行与批量页面采集

用于稳定路径脚本沉淀、批量页面采集以及解决“逐次点击截图过慢”。公共边界见 [公共规则](../../qa-plan/references/common-rules.md)。

## 执行路径选择

| 工作类型 | 优先路径 | 模型何时介入 |
|---|---|---|
| 数据筛选、JSON/集合/导出文件精确比对 | 已授权 CLI / API / DB 客户端 + 程序断言 | 识别数据条件与解释差异，不逐行肉眼判读 |
| 稳定页面查询、Tab 切换、DOM 与下载 | 首跑由 Agent 现场绑定定位与完成信号，跑通后沉淀脚本批量复跑 | 首次绑定、定位器失效或不确定交互 |
| 依赖前端动态签名的查询 | 保留页面正常请求链，脚本触发动作并有界等待匹配响应 | 仅在无法复用客户端时分析，不猜签名或抄写过期头 |
| 动态候选选择 | 可选受限辅助工具，超预算或不确定则转人工/诊断 | 不充当业务断言或人员确认 |

## 资产目录与会话规范

- **代码与依赖分离**：站点定位器、请求关联与数据绑定放在 feature 的 `qa/automation/`（或团队允许目录），不把业务站点 ID 写进通用技能；**Node/Python 运行依赖安装在项目工具目录（如 `.tools/qa-runtime`）**，不在 `specs/<feature>/` 内装 `node_modules` 或虚拟环境（防符号链接被团队路径检查拦截；旧目录冲突先报告迁移，不删历史资产）。
- **会话与等待**：单次登录态存储在受保护本机目录（不入库/提交包，验证码滑块由用户完成），同批只读操作按身份隔离复用；复用已登录浏览器执行读写前须校验目标窗口 `origin` 与当前登录主体，避免同名后台窗口误连其他环境（如 `fat/pre`）。有界等待加载遮罩/获取中文案消失及目标响应或业务主键落稳的双稳态（异常耗时单列记录），禁用固定 `sleep` 或盲等 `networkidle`；写操作中途超时或断连后先只读刷新盘点再决定重跑，防重复提交；默认串行验证，确认身份与副作用隔离后才开并发。
- **DOM 作用域与控件定位**：查询、计数与点击须限定在当前可见活动视图或最顶层可见弹窗容器内，排除 SPA `keep-alive` 缓存后台页、隐藏弹窗及表格固定列克隆节点（如左右固定列造成的重复行/按钮）；按钮与标签按去空白文本（`replace(/\s+/g, '')`）匹配并校验点击后状态变化（请求发出、弹窗显隐或勾选变化）；集合增删与跨页保持优先比对业务主键集合（$S_0 \to S_1$）及底层输入态，不单凭过渡动画样式或陈旧初始基线行数判错。
- **观察与正式验收区分**：诊断采集脚本可不带已确认 `manifest` 直接输出 `observations`（不判 `TC` 通过）；正式验收须对齐 `manifest.json` 产出 `run.json` 交汇总器核验。有可执行只读入口时直接取证，不循环停留在准备清单。
- **Cursor 等 IDE 发现**：项目 `.agents/skills/` 已链接 `.qoder/skills/`，无需额外复制 `.cursor/skills/`。

## 页面只读批量组件（`browser_batch.mjs`）

`../scripts/browser_batch.mjs` 提供零外部依赖的 `runReadOnlyBatch`，由项目已绑定的浏览器脚本导入调用（组件本身不启动浏览器或读取用户 Chrome 配置）。适配器须满足 `readOnly: true`、`identity()` 返回含账号/店铺/租户的主体标识、`observe(input)` 返回脱敏后的业务字段 `{identity, data}`：

```javascript
const result = await runReadOnlyBatch({
  adapter: boundAdapter,
  expectedIdentity: confirmedIdentity,
  cases: boundCases, // [{id:"TC-001", instanceId:"sample-1", input:{...}, observationGroup?, checks:[{id:"TC-001-A1", pointer:"/name", expected:"独立预期值"}]}]
  outputDir: freshEvidenceDirectory,
});
```

显式指定相同 `observationGroup` 时校验输入一致后复用观察；运行期间主体身份变化立即中止后续交互。输出 `observations.json`、逐实例脱敏证据与计时，再由正式执行脚本对齐独立 `manifest.json` 生成 `run.json`。
