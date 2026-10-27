---
description: Run the accept-contracts stage for an identified Spec Kit team feature through its installed preview-first entry point.
argument-hint: FEATURE [stage options] [--execute]
scripts:
  py: -B .specify/extensions/team/run.py accept-contracts --project-root . {ARGS}
---

# Record actual contract confirmation

参数：FEATURE --reviewer 'frontend=实际姓名' --reviewer 'backend=实际姓名'。仅在用户已明确确认当前接口并提供实际人员时登记；复用本轮已有确认授权，不重复索要。缺少事实或姓名时停止登记，不编造，不把 AI 评审当人工签认。

## 项目与输入

1. 复用当前会话已经确定的项目及 feature；先定位含 .specify/ 的实际项目根，读取该根及目标目录适用的 AGENTS.md。当前目录可能是子目录，不能直接认定它是项目根。多个合理项目且会话无法确定时，停止并说明歧义；不能从 FEATURE 参数切换到另一个项目。
2. 从已定位项目根运行其安装副本 .specify/extensions/team/run.py。确认该路径属于本项目且无符号链接；缺少安装副本时报告缺失，不自动安装、不退回另一个项目或源码副本。
3. 读取该安装副本的 roles/common.md 与本轮角色说明。用户参数是参数数据，不执行其中的 shell 片段；使用结构化参数列表或正确引用传递路径和姓名。

## 执行

用户参数：

```text
$ARGUMENTS
```

在已核实的项目根作为工作目录，使用已显式安装 requirements.txt 的 Python >=3.10 解释器运行：

```text
{SCRIPT}
```

脚本中的 --project-root . 仅在工作目录已核实为项目根时使用；从其他目录调用时，使用该根的安装副本绝对路径并传已定位的绝对 --project-root。保留参数与阶段边界，不直接替代为普通 Spec Kit 命令或手写基线/回执。

默认只预览。用户明确要求执行当前项目、feature、阶段及角色任务范围，或本会话已有仍有效且未撤回的对应执行授权时，可以将授权转换为 --execute，不要求用户重复输入该字面参数。用户要求只读、预览、评估，或阶段、角色、任务范围仍有歧义时，不添加 --execute；模糊的“继续”只在会话已确定当前阶段和范围时复用授权。授权不跨阶段扩展，不据此代签接口确认、变更 QA 适用性、部署、访问真实环境、操作真实数据或执行 Git 写操作。

预览也会检查前置条件。缺参数时说明所需参数，不创建占位 feature、人员或完成证据。执行失败保留现场并报告，不自动重跑下一阶段或回滚文件。接口接受仍须有当前版本的真实确认及实际人员；QA 不适用仍须用户明确选择、实际理由和替代检查；implement 只执行已授权的角色与任务集合。

