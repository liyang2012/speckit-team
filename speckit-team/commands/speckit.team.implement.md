---
description: 按用户选定的任务编号和角色，通过 Spec Kit Team 的评审与依赖检查后执行任务并记录实际验证结果。
argument-hint: FEATURE [stage options] [--in-session] [--executor codex|qoder] [--execute]
scripts:
  py: -B .specify/extensions/team/run.py implement --project-root . --in-session {ARGS}
---

# Implement selected role tasks

参数：FEATURE --role frontend|backend|qa --tasks T001 [T002 ...]。只执行当前配置适用且用户授权指定的角色任务。研发按 development_roles 放行：单端、双端均只要求当前研发角色评审通过，可在 QA plan/tasks/review 尚未准备时编码；显式 QA 前置依赖必须存在且完成。QA implement 仍须其当前 plan/tasks、QA 评审及上述适用研发评审有效。保留全部可达依赖、目标项目治理和实际自测要求。不把阶段执行授权扩为真实环境、数据操作、部署或 Git 写授权。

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

## 当前会话交回校验

- 入口返回执行编号和完整指令文件后，读取整个文件，按其中的模板、环境变量、角色和任务范围在当前会话执行。
- 需要原生 Skill 时，在当前会话读取指令给出的文件。入口优先查项目 `.agents/skills`，Qoder 缺少对应文件时再查 `.qoder/skills`。路径检查失败时报告具体错误。
- 完成阶段工作后，原样运行指令中的 `--finish <执行编号>`。以入口对本轮输入、修改范围和阶段产物的校验结果作为完成依据。无法完成时执行指令中的 `--cancel`，保留现场。
- 该编号绑定本次需求、阶段、执行器、角色和任务。请先交回或取消本轮，再为同一需求启动其他阶段。

当前需求如已显式登记 `contracts.status=not_applicable`，跳过共同契约设计及接口确认，可直接角色 plan。不存在的共享协作说明或契约不要求补空文件；完整需求、角色边界、治理、评审与适用验证仍执行。实际出现接口或跨边界协议变化时，先恢复契约适用性。
