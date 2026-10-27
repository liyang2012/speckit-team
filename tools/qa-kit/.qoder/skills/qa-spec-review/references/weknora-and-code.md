# WeKnora 知识与业务源码接入

本参考规定知识库（WeKnora）与业务源码的获取依据、核验方式及向 `qa/research.md`（`R-xx`）和 `qa/data-model.md`（`S-xx`）的承接规则，不维护第二份业务规格或用例台账。

## 先确认实际能力

- **知识库**：优先读取项目配置、环境变量或用户指定的服务与授权 `kb_id`（不硬编码假定单一固定库 ID）。已有 CLI 登录或 MCP 连接优先；区分“配置存在”“doctor 通过”“指定库检索成功”“全文已读”。
- **业务源码**：记录用户允许的源码路径、代码包或研发提供的变更片段及版本依据。无权限时继续材料评审并列缺口，不擅自扫描未授权仓库。

## 复用项目源码登记

先读取项目已有 `docs/integrations/source-repositories.md` 或 project_context 指定的源码索引，复用其中已授权的 `.tools/source-worktrees/` 等路径；索引缺失或路径失效时再询问。核对实际路径、HEAD 与环境部署版本，登记 FAT 分支不等于已部署版本。按页面/API 选择相关仓库与子目录，避免默认扫描全部仓库。

`locate_code.py` 缺少 `rg` 时自动使用 Python 遍历；显式授权目录中的源码不受父级 Git 忽略规则遮蔽，仍排除依赖、构建目录及越界路径。结果 `truncated=true` 表示未检索完整：按仓库/模块缩小范围继续查，或在限制内提高 `--max-files`；不能把截断后的零命中当成不存在实现。检索只给导航线索，读取并核实后才能作为代码事实。

## WeKnora 的调用路径（CLI 优先）

若本机已配置 `.tools/bin/weknora`（或 PATH 中的 `weknora`）且登录有效，直接使用 CLI 只读检索，不读取/复制凭据文件、不重放聊天历史中的密码：

```bash
.tools/bin/weknora --profile <profile名称> doctor --format json
.tools/bin/weknora --profile <profile名称> kb list --format json
.tools/bin/weknora --profile <profile名称> api \
  '/api/v1/knowledgebase/<已授权KB-ID>/wiki/search?q=<编码的需求检索词>&limit=3' \
  -X GET --format json
.tools/bin/weknora --profile <profile名称> api \
  '/api/v1/knowledgebase/<相同KB-ID>/wiki/pages/<搜索实际返回的slug>' \
  -X GET --format json
```

1. 从需求抽取业务对象、动作、字段、状态枚举和边界，带明确授权的 `kb_id` 检索 Wiki 或文档分块；原始 API 调用始终显式 `-X GET`、无请求体。
2. 搜索得到候选后，用返回的真实 `slug` 读取完整页面正文（CLI JSON 下搜索结果为 `data.pages`，页面正文为 `data.content`）；不能仅凭标题或摘要片段当作已读完整规则。
3. 记录 `kb_id`、`query`、`slug/title/version/updated_at/status`、正文哈希与 `source_refs`。`published` 是知识页状态，不等于本需求 `C1` 确认；命中达到 `limit` 时注明未穷尽。
4. **提取找数/造数与预期规则**：从知识库正文中提取**领域字典枚举、效期/状态计算口径、合法业务创建流程及验证矩阵**，作为 `qa/research.md` 的规则依据和 `qa/data-model.md` 的筛数/造数配方输入。

已经取得且内容未变的知识库与代码材料按 [跨技能证据承接](evidence-handoff.md) 写入 `qa/research.md` 供下游直接复用，避免每个阶段重复查全库。

## 与代码核验衔接

| 实际材料 | 执行方式 | 在 `qa/research.md` / `qa/data-model.md` 的落点 |
| --- | --- | --- |
| 授权本地源码/代码包 | `rg` 或 `locate_code.py` 定位页面/API/字段；顺 Controller→Service→Mapper 读表名、字段、过滤条件、远程调用和消费者；用 `capture_code_evidence.py` 固定文件哈希 | 写入 `qa/research.md` 的 `R-xx` 行；表字段 + 知识库枚举合成 `qa/data-model.md` 的 `S-xx` 筛选 SQL 或造数配方 |
| 可调用代码图谱 + 授权源码 | 定位 context/impact，再核对对应源码与未直接修改的共用方法/导出模板/消费者 | 写入 `qa/research.md` 间接影响列，并承接到 `qa/plan.md` 风险与批次 |
| 仅知识卡或研发分析摘要 | 审读来源、适用条件及与新 spec 的关系，向研发补最小代码/契约证据 | 标明“提供方事实记录，QA 未独立复核源码”，给出待核实的 `D-xx / S-xx` |
| 无源码权限 | 继续业务/契约/交互评审，基于知识库字典与契约设计独立预期与上游数据申请单 | 明确文档评审边界，不声称代码已审查 |

## 接入结果落点

- 在 `specify / clarify / contracts / review` 阶段：写入当前评审报告或 `qa/research.md` 的“数据源与连接边界”表；
- 在 `qa plan` 阶段：统一固化到 `qa/research.md`（`R-xx`）和 `qa/data-model.md`（`S-xx`），下游 `qa-design` 和 `qa-scenario-automation` 直接读取。
