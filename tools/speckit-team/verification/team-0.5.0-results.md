# Team 0.5.0 — 独立分析、交付影响范围与角色评审自测

日期：2026-11-05（Asia/Shanghai）。范围：`tools/speckit-team/` 维护源、本工作区安装副本、生成入口及必要治理/维护测试说明。

## 完成内容

1. 新增 `speckit.team.analyze`，默认分析适用研发角色，也可选 frontend/backend/qa。独立按需执行，不依赖接口确认、角色基线或评审回执，不作为编码前置。所选角色须有非空 plan/tasks；QA 尚未齐备或仅有空白骨架时，团队研发分析继续并报告覆盖限制。分析输出到会话，不写需求、代码、任务、报告、指针、基线或评审回执；复用现有最终状态审计，原生工作流仅允许本轮运行元数据，Qoder 请求状态位于项目外临时目录。
2. 研发实施实际加载交付模板，生成本角色 delivery.md 的技术交付说明。模板及实施组合指纹包含影响范围要求：实际项目/模块/接口/表字段/配置、适用 MQ/任务/ES/缓存/DataX、关联业务、回归范围及证据。根交付记录继续由相关负责人记录实际接受/发布决定。
3. 单端、双端研发均以本角色有效评审推进 implement/handoff，不再要求额外 team review。QA 保留自身及适用研发角色当前评审。按需 team review 兼容入口保留，既有阻塞/中断材料仍须当前角色复核，不伪造团队通过回执。

实际跨角色依赖继续检查存在、负责人、无环、完成及有效阶段映射；仅检查实际依赖，不恢复无关角色的统一评审前置。此检查复用了原有任务图与依赖闭包，避免取消团队评审时放过“已完成但属于提测/发布/future 的研发前置依赖”。无新增类、业务协议字段或真实环境测试门禁。

## 实际自测结果

全部使用临时虚构需求、隔离文件和进程替身；未调用真实模型或业务中间件。依赖由 uv 独立测试环境提供，`requests` 仅用于既有禁止联网测试中的 mock 目标，未加入运行依赖或修改系统 Python。

| 检查 | 实际结果 | 证据 |
| --- | --- | --- |
| Team 整体回归 | 615/615，通过，365.762 秒，无跳过 | [完整日志](../../../outputs/speckit-team-0.5.0/self-test/complete-tests.log) |
| 维护同步回归 | 48/48，通过，13.683 秒 | [维护日志](../../../outputs/speckit-team-0.5.0/self-test/maintenance-tests.log) |
| 原生阶段路由与交付提示 | 1 项专项通过，10.483 秒；真实 Spec Kit CLI 配合 Codex 进程替身，覆盖 strict/legacy、前后端 delivery 及独立 analyze 路由 | [路由日志](../../../outputs/speckit-team-0.5.0/self-test/native-routes.log) |
| analyze 聚焦回归（包含于整体） | 18/18，通过；未确认草稿、QA 后补/空白骨架、模板覆盖、Codex/Qoder 只读保护 | test_analyze.py |
| 角色放行及依赖聚焦回归（包含于整体） | 36/36 与 24/24，通过；本角色推进、QA、历史 team 问题、实际跨端依赖 | test_single_role_review.py；StrictDeliveryTests；DependencyClosureTests；ContractApplicabilityTests |
| 原生安装/打包回归（包含于整体） | 13/13，通过，10.283 秒 | test_extension.py |
| 完整离线演练 | legacy 22 步/15 项预期拒绝；strict 34 步/28 项预期拒绝，均通过；活动 feature 指针保留 | [演练结果](../../../outputs/speckit-team-0.5.0/self-test/rehearsal.json) |

整体命令：

```bash
cd tools/speckit-team
uv run --no-project --with-requirements requirements.txt --with requests python -B -m unittest discover -s . -p 'test_*.py' -f
```

维护命令（工作区根）：

```bash
uv run --no-project --with-requirements tools/speckit-team/requirements.txt python -B -m unittest discover -s tools/instruction-maintenance/tests -p 'test_*.py'
```

上述聚焦数是整体套件的子集，不累加为额外用例。独立审查发现并修复 QA 空白骨架误阻塞，以及自然语言“只读分析”被误当作仅预览的两项问题；相应回归已通过。

## 本机安装与分发

- 已通过原生 `specify extension add ... --dev --force` 安装 Team 0.5.0，生成 11 个共享 Codex/Qoder 可读入口，包括 `$speckit-team-analyze`；未恢复独立 Qoder 副本。
- `sync-speckit.py --check --check-team-source`：37 个生成输出无漂移，51 个安装运行文件与维护源一致；integration status 为 `ok`。
- 安装入口对临时草稿执行 analyze 预览通过，不要求确认、基线或评审，临时需求文件无变化。
- 安装前后 4,238 个保护文件摘要一致，包括既有需求、活动指针、治理、基础模板和其他生成 Skills；本轮未改历史需求、确认、回执或任务状态。
- [分发 ZIP](../../../outputs/speckit-team-0.5.0/speckit-team-0.5.0.zip)，含 52 个运行包文件（安装器不复制 `.extensionignore`）；SHA256：`65d49a50316e14a146c209469e6833e4fb1b2acc8a92889fdf64b39394d4c74e`。

本轮验证证明本机脚本、路由、文件保护与结果协议的行为；未评估真实模型分析内容质量、同事机器或实际业务运行。治理/模板实际变化仍按既有指纹规则要求核对当前角色产物，不迁移或追认历史评审。
