# speckit-team 内置 QA 资产包（`tools/speckit-team/qa-kit`）

本目录随 `tools/speckit-team` 一起维护并自动打入扩展包，包含项目级 QA 技能、8 份 QA 模板与 `.specify/team-assets.json` 配置。

## 一键融合到现有项目

对于任何已初始化 Spec Kit（存在 `.specify/` 目录）的现有项目，只需执行**一条命令**即可同时完成：
1. 安装/更新 `speckit-team` 扩展（生成 `.specify/extensions/team/` 与 10 个 `.agents/skills/speckit-team-*` 阶段命令）；
2. 同步 4 个 QA 技能（`.qoder/skills/qa-*` 与 `.agents/skills/qa-*`）、8 份 QA 模板（`.specify/templates/qa-*-template.md`）与 `.specify/team-assets.json`。

```bash
# 1. 先预览将要写入的内容（不修改文件）
python3 /Users/a1-6/PycharmProjects/item-wiki/tools/speckit-team/qa-kit/install.py \
  --target /path/to/your-project \
  --force

# 2. 确认无误后加 --execute 实际执行融合
python3 /Users/a1-6/PycharmProjects/item-wiki/tools/speckit-team/qa-kit/install.py \
  --target /path/to/your-project \
  --force --execute
```

> 若目标项目已通过 `specify extension add` 安装了本扩展，也可以直接在目标项目根目录执行：
> ```bash
> python3 .specify/extensions/team/qa-kit/install.py --force --execute
> ```

## 包含内容

1. **配置入口**：`.specify/team-assets.json`（仅挂载 `qa.*` 与 `team.contracts/review` 技能，完全不侵入 `frontend` / `backend` 基线）
2. **8 份 QA 模板**（`.specify/templates/qa-*-template.md`）：
   - `qa-plan-template.md`、`qa-research-template.md`、`qa-data-model-template.md`
   - `qa-tasks-template.md`、`qa-cases-template.md`
   - `qa-data-preparation-template.md`、`qa-run-template.md`、`qa-report-template.md`
3. **4 个 QA 技能**（`.qoder/skills/`）：
   - `qa-spec-review`、`qa-plan`、`qa-design`、`qa-scenario-automation`
