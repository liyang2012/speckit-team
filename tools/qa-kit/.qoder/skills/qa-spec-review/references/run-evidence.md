# Codex 技能使用与量化证据

四个 QA 技能在 `qa-kit` 中维护，安装至项目 `.qoder/skills/` 并由 `.agents/skills/` 链接发现（版本与文件指纹见 `.specify/qa-kit.lock.json`）。推荐用 `$qa-spec-review` 等显式调用以便对齐范围与记录。

## 独立模式调用回执（`record_run.py`）

**团队模式**直接以 `speckit-team` 的运行目录、state 与资产指纹作为唯一记录，不调用本脚本。**独立模式**产出正式文档或试点量化时，先 `start` 再 `finish`（简短问答不建记录）：

```bash
python3 <skills-dir>/qa-spec-review/scripts/record_run.py start \
  --skill qa-spec-review --input <本次spec文件> \
  --input <本次契约文件> --output-root <已授权的运行证据目录>

python3 <skills-dir>/qa-spec-review/scripts/record_run.py finish \
  --run <start返回的receipt.json> --status completed \
  --artifact <实际产出文件> --step '读取共享规格和契约，按条款处置旧问题'
```

- 状态取 `completed`（工作结束，不等于测试通过）、`partial` 或 `failed`；结束后不覆盖，重试另建记录；输入文件变化会记录在回执中。
- `steps` 为 Agent 自述；已有获准导出的 Codex CLI JSONL trace 时可加 `--trace` 绑定，不擅自读取全局聊天日志。

## 量化指标与人工耗时比对

`wall_seconds` 仅为起止墙钟间隔（含等待间隙），不等于纯模型耗时或节省人力。评估技能效果时在同一模型、权限、输入基线和评价范围下对照：

| 指标 | 口径与边界 |
| --- | --- |
| 产出规模 | 实际评审条款、用例/断言与执行清单（文件数不等于质量） |
| 问题有效性 | 去重后问题及真实人员处置（接受/拒绝/部分接受/另行处理；澄清数 ≠ 缺陷数） |
| 覆盖与执行 | 复用 `coverage.py`、`manifest.json` 与 `summarize_results.py`（引用覆盖 ≠ 业务覆盖） |
| 人工耗时变化 | 同等范围的人工基线分钟 vs AI 辅助后人工准备/复核/修订分钟；无基线记 `null` |
| 工作流稳定性 | 同基线下的失败、重试、人工介入与遗漏次数 |

需记录人工耗时对比时通过 `--measurement` 传入 JSON（两份来源文件必须实际存在，比例按 `(baseline - assisted) / baseline` 计算，不补造历史数据）：

```json
{
  "baseline_human_minutes": 60,
  "assisted_human_minutes": 40,
  "baseline_source": "<人工基线记录路径>",
  "assisted_source": "<AI辅助人工投入记录路径>"
}
```
