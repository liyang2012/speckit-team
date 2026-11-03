# 从需求与提交定位代码

文件、符号与行号定位由 Agent 完成，不作为用户必填输入；无源码权限时只做文档/变更包核对并列明缺口，不扫描未授权仓库。公共边界见 [公共规则](../../qa-plan/references/common-rules.md)。

## 按阶段选线索与定位步骤

| 阶段 | 首选线索 | 核验重点 |
|---|---|---|
| 新需求（无新提交） | PRD 页面/交互、API 路径、字段/状态、既有知识 | 定位现行入口、旧条件与数据归属 |
| 已有研发 `plan/tasks` | 角色方案中的模块、接口、组件与交付点 | 作导航线索，回可读源码独立核实 |
| 提测 / 复测 | 需求 ID 关联 commit、已核实归属的 Bug 提交、PR diff、变更包 | 核实际改动，再追共用方法、调用方与上下游消费者 |
| 无源码权限 | 研发提交摘要、导出变更包、字段映射与脱敏证据 | 明确文档/变更包核验边界 |

1. 从需求提取高区分度检索词（业务对象、操作名、API 相对路径/路由片段、DTO 字段、状态枚举）。
2. 结合项目源码登记、契约与研发方案确定目标仓库与模块；仅缺仓库/服务范围时再询问用户。
3. 有提交记录时固定目标版本、需求前对照和上轮版本（裸数字、相似标题或单条 merge 不算完整变更，保留父提交关系与未归属提交；只读分析不切分支、不 pull/commit）。
4. 沿 `页面/Controller → 转换 → 校验 → 读写 → 返回/文件 → 消费者` 核对分支条件及未改共用路径，输出文件/符号/行号与版本依据，承接 `B/D/S/T/TC`。

## 定位工具（`locate_code.py`）

不调用 Git/远端平台 API，仅对已授权目录做有界索引检索（研发文档根加 `--kind developer_document`；保留截断、跳过与零命中状态）：

```bash
python3 <skills_dir>/qa-spec-review/scripts/locate_code.py \
  --root <实际授权源码模块> --term <操作/API/字段线索1> \
  --term <线索2> --output <新的定位候选.json>
```

有导出的提交变更包时可追加 `--requirement <真实需求号> --changes <包.json>`（已核实归属的关联缺陷传 `--related-bug <ID>`）。支持结构（兼容 `commits[].commit` 与 `endpoint_diffs` 区间文件清单；未带需求号或区间文件保持未核实归属状态，由 Agent 结合 PR/diff 判断）：

```json
{
  "scope": {"history_complete": false, "next_skip": 200},
  "commits": [{
    "id": "实际提交ID",
    "message": "提交说明",
    "parents": ["父提交ID"],
    "files": [{"path": "仓内路径", "status": "M"}]
  }]
}
```

定位并人工/Agent 读取核实后，再用 `capture_code_evidence.py` 固定关键代码片段。
