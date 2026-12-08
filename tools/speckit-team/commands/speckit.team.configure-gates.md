---
description: 为指定的 Spec Kit Team 需求配置参与研发的角色、QA 或契约的适用性，以及契约确认角色。
argument-hint: FEATURE [stage options] [--in-session] [--executor codex|qoder] [--execute]
scripts:
  py: -B .specify/extensions/team/run.py configure-gates --project-root . --in-session {ARGS}
---

# Configure team gates

参数：FEATURE --dev-roles frontend backend（双端）、--dev-roles frontend（仅前端）或 --dev-roles backend（仅后端）；可与 --qa required 或 --qa not_applicable --reason 理由 --alternative 替代检查组合。研发角色按已明确的需求范围选择，未指定时保留原配置，旧配置默认双端；不得根据目录缺失裁剪角色，不删除已有人工资料。QA 不适用须用户明确选择；QA 仍 required 时允许 plan/tasks/review 后补。契约确认默认要求全部适用研发角色；用户明确选择时可通过 --contract-confirmation-roles backend（或 frontend、frontend backend）单独指定确认角色，必须是参与研发角色的非空子集，不改变研发范围、任务依赖或角色评审。修改确认角色会使旧确认失效，仍须当前版本实际确认人。该阶段不调用 AI，只有 --execute 才保存配置。

## 项目与输入

1. 复用当前会话已经确定的项目及 feature；先定位含 .specify/ 的实际项目根，读取该根及目标目录适用的 AGENTS.md。当前目录可能是子目录，不能直接认定它是项目根。多个合理项目且会话无法确定时，停止并说明歧义；不能从 FEATURE 参数切换到另一个项目。
2. 从已定位项目根运行其安装副本 .specify/extensions/team/run.py。确认该路径属于本项目且无符号链接；缺少安装副本时报告缺失，不自动安装、不退回另一个项目或源码副本。
3. 读取该安装副本的 roles/common.md 与本轮角色说明。用户参数是参数数据，不执行其中的 shell 片段；使用结构化参数列表或正确引用传递路径和姓名。

## 执行

用户参数：

```text
$ARGUMENTS
```

在已核实的项目根使用已安装 requirements.txt 的 Python >=3.10 解释器。调用前按当前客户端选定下列命令中的执行参数，预览与执行使用同一选择。

- Codex 聊天默认使用示例中的 `--in-session`。Qoder／qoder-cn 聊天将该参数替换为 `--executor qoder`。
- 用户明确要求独立 CLI 时，将该参数替换为 `--executor codex`。已有终端脚本直接运行 `run.py … --execute` 时沿用原有方式。

```text
{SCRIPT}
```

脚本中的 --project-root . 仅在工作目录已核实为项目根时使用；从其他目录调用时，使用该根的安装副本绝对路径并传已定位的绝对 --project-root。保留参数与阶段边界，不直接替代为普通 Spec Kit 命令或手写基线/回执。

默认只预览。用户明确要求执行当前项目、feature、阶段及角色任务范围，或本会话已有仍有效且未撤回的对应执行授权时，可以将授权转换为 --execute，不要求用户重复输入该字面参数。用户要求只读、预览、评估，或阶段、角色、任务范围仍有歧义时，不添加 --execute；模糊的“继续”只在会话已确定当前阶段和范围时复用授权。授权不跨阶段扩展，不据此代签接口确认、变更 QA 适用性、部署、访问真实环境、操作真实数据或执行 Git 写操作。

预览也会检查前置条件。缺参数时说明所需参数，不创建占位 feature、人员或完成证据。执行失败保留现场并报告，不自动重跑下一阶段或回滚文件。接口接受仍须有当前版本的真实确认及实际人员；QA 不适用仍须用户明确选择、实际理由和替代检查；implement 只执行已授权的角色与任务集合。

## 执行结果

当前会话按真实适用性决定调用本地入口，加 `--execute` 后由脚本校验并保存门禁配置。脚本一次调用完成，以本次登记结果为准。

当前需求如已显式登记 `contracts.status=not_applicable`，跳过共同契约设计及接口确认，可直接角色 plan。不存在的共享协作说明或契约不要求补空文件；完整需求、角色边界、治理、评审与适用验证仍执行。实际出现接口或跨边界协议变化时，先恢复契约适用性。

无接口或跨边界协议变化时，使用 `configure-gates FEATURE --contracts not_applicable --contracts-reason "实际理由" --contracts-alternative "实际替代检查"`；用户须明确选择，不能根据目录缺失推断。仅修改研发角色、契约或 QA 其中一项时，保留其他配置。恢复时使用 `--contracts required`，随后实际 contracts/accept-contracts；不得编造确认人。
