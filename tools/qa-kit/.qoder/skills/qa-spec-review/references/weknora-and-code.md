# WeKnora 知识与业务源码接入

规定知识库（WeKnora）与业务源码的读取方式及向 `qa/research.md`（`R-xx`）、`qa/data-model.md`（`S-xx`）的承接规则。状态区分与权限边界见 [公共规则](../../qa-plan/references/common-rules.md)。

## 复用项目源码登记

先读项目 `docs/integrations/source-repositories.md` 或 `project_context` 指定的源码索引，直接复用已登记的 `.tools/source-worktrees/` 等授权路径与 commit 信息，缺失或失效时再询问；按页面/API 只选相关仓库子目录，不默认全仓扫描。

`locate_code.py` 无 `rg` 时自动回退 Python 遍历；显式授权目录不受父级 `.gitignore` 遮蔽，仍排除依赖/构建目录与越界路径。返回 `truncated=true` 时缩小模块范围或提高 `--max-files` 继续检索，不把截断零命中判为无实现。

## WeKnora 调用路径（CLI 优先）

优先读取项目配置、环境变量或用户指定的 profile 与授权 `kb_id`（不硬编码单一库 ID）。已有 `.tools/bin/weknora`（或 PATH 中的 `weknora`）登录态时直接只读调用，不读取/复制凭据文件：

```bash
.tools/bin/weknora --profile <profile名称> doctor --format json
.tools/bin/weknora --profile <profile名称> kb list --format json
.tools/bin/weknora --profile <profile名称> api \
  '/api/v1/knowledgebase/<已授权KB-ID>/wiki/search?q=<编码检索词>&limit=3' \
  -X GET --format json
.tools/bin/weknora --profile <profile名称> api \
  '/api/v1/knowledgebase/<相同KB-ID>/wiki/pages/<返回的真实slug>' \
  -X GET --format json
```

1. 抽取业务对象、动作、字段与状态枚举检索授权库；原始 `api` 调用始终显式 `-X GET`、无请求体。
2. 用搜索返回的 `data.pages[].slug` 读取完整页面 `data.content`，不凭标题或摘要定规则；记录 `kb_id / query / slug / title / version / updated_at / status / 正文哈希 / source_refs`（达 `limit` 时注明未穷尽）。
3. 提取**领域字典枚举、效期/状态计算口径、合法创建流程与验证矩阵**，写入 `qa/research.md` 并驱动 `qa/data-model.md` 配方；内容未变时按 [跨技能承接](evidence-handoff.md) 直接供下游复用。

## 材料与落点对照

| 实际材料 | 执行方式 | 落点 |
| --- | --- | --- |
| 授权源码/代码包 | `rg` / `locate_code.py` 定位；顺 Controller→Service→Mapper 查表字段、过滤条件与消费者；`capture_code_evidence.py` 固定哈希 | `qa/research.md` (`R-xx`)；结合知识库枚举形成 `qa/data-model.md` (`S-xx`) |
| 代码图谱 + 授权源码 | 图谱查 context/impact 后回源码核对未改共用方法、导出模板与消费者 | `qa/research.md` 间接影响列 → `qa/plan.md` 风险与批次 |
| 仅知识卡或研发摘要 | 核对来源、适用条件及与新 spec 关系，向研发补最小证据 | 标明“提供方记录，QA 未独立核源码”，列待核 `D-xx / S-xx` |
| 无源码权限 | 基于知识库字典与契约评审业务规则，设计独立预期与上游数据申请 | 标明文档评审边界 |

`specify / clarify / contracts / review` 阶段记入当前评审报告或 `qa/research.md`“数据源与连接边界”；`qa plan` 阶段统一固化到 `R-xx` 与 `S-xx`。
