# team 0.1.0 扩展交付验证

日期：2026-10-20。已完成可安装扩展封装、两项保护修复，并通过原生安装器安装到当前工作区。扩展版本为 0.1.0；当前验证基准为 Spec Kit 1.2.2 / Codex / macOS / Python 3.14.3，包声明 Python >=3.10，Linux 与其他受支持 Python 版本未在本轮单独运行。

## 最终交付

- 扩展 ID：`team`；唯一维护源码：`tools/speckit-team`；当前安装副本：`.specify/extensions/team`，已启用。
- 十个 `speckit.team.*` 命令已由原生安装器生成 Codex Skill；旧 `python3 tools/speckit-team/run.py …` 入口保留。默认预览，实际执行须传 `--execute`。
- 执行器显式区分项目根与包资源根，新增 `--project-root`；接口确认、角色门禁、任务依赖、历史证据和原生 completed 判定均保留。
- strict/legacy 都拒绝实施时额外勾选未选任务、重置已完成任务或改写任务定义；工作流未报错但所选任务未全完成时明确报告剩余项。
- review 审计扩展至项目根、嵌套仓及相关 Git 小型元数据；仅放行本轮报告和精确原生运行记录。失败及异常后也检查，不自动回滚。
- 维护同步仅处理已登记且启用的 team；使用原生命令渲染并保留无语义变化的 registry 原始字节，不在卸载或禁用后恢复入口。

## 实际验证

| 检查 | 最终结果 | 证据范围 |
| --- | --- | --- |
| 团队完整隔离回归 | **447/447 通过**，197.975 秒，无跳过 | 含原有能力、32 个新入口保护用例、25 个审计用例、11 个扩展封装用例及 13 个原生 CLI 用例 |
| 维护工具完整回归 | **27/27 通过**，3.687 秒，无跳过 | 原生登记形式、安装完整性、未安装/停用/卸载、原生渲染一致性及 registry 字节保护 |
| 旧模式离线演练 | 20 个成功步骤、15 个预期拒绝、50 个模拟产物 | 临时虚构需求，真实团队入口，派发替身 |
| 严格模式离线演练 | 35 个成功步骤、29 个预期拒绝、191 个模拟产物 | 角色/团队评审、依赖、实施、提测、报告和失败路径 |
| 当前工作区只读审计快照 | 42,110 个路径、10 个 Git 仓，6.033 秒，通过 | 包含工作区仓及九个独立项目；没有执行评审或启动 AI |
| 当前原生安装与预览 | 安装成功；十份 Skill 存在；安装副本 contracts 预览成功 | 对现有 1079765 仅预览，未执行阶段或改写真实需求 |
| 当前集成与维护 | integration status 为 OK；**36 项无漂移** | 核心与旧扩展维护输出、新十份团队 Skill 和登记 |
| 静态检查 | 18 个 Python 文件语法、用户文档链接及差异空白检查通过 | 不以静态检查替代实际 CLI 和行为测试 |

扩展用例实际运行本机 extension manager，覆盖带空格路径的临时项目、源码/安装布局、十个生成命令的真实调用、禁用/启用/重装/卸载、解压 ZIP 安装、模板身份一致及缺依赖拒绝。公开 review 的成功和越界失败链路实际执行 Spec Kit CLI 与工作流引擎，Codex 使用本地进程替身。

## 版本标识清理复核

按用户要求移除独立的旧执行器发布版本，对外版本统一由 `extension.yml` 的 `0.1.0` 提供；演练结果也统一记录 `extension_version`。原先兼作模板身份的值改为明确的 `STRICT_TEMPLATE_VERSION`，保留模板兼容编号，不改写历史证据。

本次清理后针对 `test_coordination`、`test_extension`、`test_native_cli` 重跑 **55/55 通过**，31.489 秒，无跳过；重新完成 legacy 20/15 和 strict 35/29 步离线演练。80 组模板身份及 6 组旧方案兼容身份与清理前完全相同。上表 447 项和 27 项为清理前完整回归基准，本次复用该基准并补跑上述受影响检查。首次尝试所选解释器缺少依赖，改用已有 Python 3.14.3 测试环境后通过，未自动安装依赖。

已重新构建 ZIP、通过原生 `--dev --force` 重装；45 个安装运行文件与分发包一致，集成检查为 OK，维护检查 36 项无漂移，1087 个需求及治理文件仍与实施前一致。未调用真实模型或业务环境。

## 文件与兼容保护

- 实施前记录的 **1087 个需求及治理文件**最终内容与集合均保持一致，包括全部现有 specs、根 AGENTS、Constitution、活动需求指针及 legacy 清单（存在时）。没有迁移或修复真实 feature。
- 原生安装仅为现有扩展登记增加 team，并在 `.specify/extensions.yml` 的 installed 列表增加 team；旧扩展元数据、设置及全部钩子值均保持原样。
- 安装前快照之后，另有一项预期维护源码变化：同步器对原生 Skill 布局的兼容修正。核心/旧扩展生成文件及其原有人工改动未被同步重写。
- 分发 ZIP 的 46 个文件中，`.extensionignore` 为安装控制文件，原生安装器按自身规则不复制它；其余 **45 个运行文件**与当前安装副本逐字节一致。
- 本次通用化修改了公共/后端角色说明与后端方案模板；相应旧基线/评审按既有指纹机制失效。历史回执和已发生的自测/交付事实保留，未伪造新的通过回执。

首次全量回归曾发现 4 个异常类型兼容问题，已恢复原先 RuntimeError 上抛约定并重跑最终 447 项。实际工作区快照也暴露 fsmonitor cookie 活动误报，已仅调整 Git 读取参数和运行缓存排除后验证通过。安装后的维护检查曾发现原生 Skill 渲染及 registry 尾换行差异，已修维护源并补回归；没有手工改写生成文件消除差异。

## 分发与复现

- [分发 ZIP](../../../outputs/speckit-team-extension-0.1.0/speckit-team-0.1.0.zip)
- [SHA256 文件](../../../outputs/speckit-team-extension-0.1.0/speckit-team-0.1.0.zip.sha256)
- SHA256：`96236559abb18b59a31a90f84d6d9e13c7a72c9c855af00d1f442caa17e1fd3f`
- [结构化检查和源码摘要](extension-0.1.0-checks.json)、[完整离线演练](extension-0.1.0-rehearsal-results.json)、[代码审查](extension-0.1.0-code-review.md)、[安装与使用说明](../README.md)

在工作区根复现：

```bash
python3 -B -m unittest discover -s tools/speckit-team -p 'test_*.py'
python3 -B -m unittest discover -s tools/instruction-maintenance/tests -p 'test_*.py'
python3 -B tools/speckit-team/rehearse.py
python3 -B tools/instruction-maintenance/sync-speckit.py --check
specify integration status --json
```

构建：`python3 -B tools/speckit-team/package.py --output-dir <显式输出目录>`。核验 SHA256 后先解压 ZIP，再从目标项目根执行 `specify extension add <解压目录> --dev`。本地更新使用独立包目录配合 `--dev --force`；扩展安装不代替同一运行解释器的依赖安装。

## 证据边界

Java 单元 mock 与 HTTP mock 对本次 Python 命令工具变更不适用；替代验证为 Python 行为测试、真实命令入口、原生 CLI/扩展生命周期及离线协议演练。

未调用真实模型、业务服务、数据库、Redis、ES、MQ 或部署工具；真实环境未验证。没有当前项目 Git 暂存、提交、推送、索引刷新或 group 同步。工具验证不证明生成内容语义质量、业务链路一致性、真实测试通过或业务接受。

写入检测比较前后最终状态，无法证明未发生修改后恢复原状的写入。明确排除的缓存内部未跟踪产物不审计；tracked 文件、缓存目录自身以及受保护的 Git 配置/钩子/引用仍纳入检查。详见代码审查的边界说明。
