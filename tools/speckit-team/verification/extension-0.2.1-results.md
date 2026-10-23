# team 0.2.1 修复与本机安装验证

日期：2026-10-23。用户授权修复审查发现的问题并安装。当前工作区扩展已从 0.1.0 升至 0.2.1；Spec Kit CLI 保持 1.2.2。运行验证环境为 macOS、Codex、Python 3.14.3；未验证其他操作系统或 Python 版本。

## 修改与审查

- 修复 QA 导出缺省无缺陷、无需回归而生成通过结论的问题；API 必须显式提供 defects/regression/conditions，CLI 增加必需的 --assessment 文件。
- 独立导出复用项目资产配置及脚本路径校验；HTTPS 证据遵守原报告的引用协议，不访问远端内容。
- 缺失校验模块直接失败，测试运行副本包含完整模块；清理依赖同事本机配置和可选 QA Kit 的测试。
- QA 桥接测试采用明确标记且不随运行包安装的协议替身；更新版本及参数说明。
- [独立代码复核](extension-0.2.1-code-review.md)通过，未发现剩余阻塞问题。

## 验证结果

| 检查 | 实际结果 |
| --- | --- |
| 全量 unittest discovery | 492 项全部通过，237.573 秒；无失败、错误或跳过 |
| QA 桥接聚焦测试 | 30 项通过；真实桥接模块执行，汇总依赖为协议替身 |
| 项目资产聚焦测试 | 14 项通过 |
| 原生安装、打包及完整性测试 | 12 项通过；覆盖缺模块拒绝、测试夹具排除、安装替换及十个入口 |
| 新旧模式离线演练 | strict / legacy 均 passed；活动 feature 指针保留 |
| 原生安装 | specify extension add tools/speckit-team 的绝对路径 --dev --force 成功，登记 0.2.1 且启用 |
| 安装后入口检查 | 10 个生成 Skill 的实际命令帮助均成功；导出帮助包含 --assessment |
| Spec Kit 集成健康 | status=ok，无 missing/modified/invalid managed files |
| 本地指令定制 | 36 个输出检查通过，无漂移，无需重写 |
| 文件保护 | 2,279 个既有 specs、配置、技能、AGENTS 等文件指纹一致；其他扩展登记不变 |
| 分发与安装一致性 | 48 个运行/说明文件逐字节匹配已验证 ZIP；测试期间源码无变化 |

安装器按设计不复制 `.extensionignore` 本身，因此 ZIP 包含 49 文件而安装副本匹配 48 文件；已核对本机 Spec Kit 1.2.2 的 `ExtensionManager._load_extensionignore` 实现。首次比对将这一分发元数据差异当作失败，按安装器定义修正检查后通过；未修改运行文件来绕过检查。

## 产物与备份

统一目录：[本次输出](../../../outputs/speckit-team-upgrade-20261023T082359Z/)。

- [全量测试日志](../../../outputs/speckit-team-upgrade-20261023T082359Z/tests.log)、[离线演练](../../../outputs/speckit-team-upgrade-20261023T082359Z/rehearsal.json)、[安装日志](../../../outputs/speckit-team-upgrade-20261023T082359Z/install.log)。
- [安装后结构化检查](../../../outputs/speckit-team-upgrade-20261023T082359Z/post-install-checks.json)。
- [升级前备份](../../../outputs/speckit-team-upgrade-20261023T082359Z/before-install.tar.gz)：包含 .specify、Spec Kit Skills 和 AGENTS；恢复前应逐项核对后续人工修改。
- [0.2.1 分发包](../../../outputs/speckit-team-upgrade-20261023T082359Z/speckit-team-0.2.1.zip)与 [SHA256](../../../outputs/speckit-team-upgrade-20261023T082359Z/speckit-team-0.2.1.zip.sha256)。SHA256 为 `7696e074e983f70978bf9068aa0aeec787f46ca8faf8a86b5dcfe450d78bb119`。

## 证据边界

当前项目未配置 team-assets.json，也未安装可选 QA Kit；现有默认流程保持可用。测试替身不代表真实 QA Kit 兼容、AI 内容质量或业务测试通过，后续接入实际 QA Kit 时需要独立验证。此次未启动真实 AI 工作流、业务服务或中间件，未改写真实 feature 的基线/确认/回执，未提交或推送 Git。
