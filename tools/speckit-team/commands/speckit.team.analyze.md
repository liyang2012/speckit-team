---
description: Run an optional read-only consistency analysis for an identified Spec Kit team feature through its installed preview-first entry point.
argument-hint: FEATURE [stage options] [--executor codex|qoder] [--execute]
scripts:
  py: -B .specify/extensions/team/run.py analyze --project-root . {ARGS}
---

# Analyze team or role artifacts on demand

参数：FEATURE [--role frontend|backend|qa|team]，默认 team。独立按需执行，只读分析共享 spec、已有协作说明和契约、所选角色 plan/tasks 的必要性、重复、歧义、覆盖与跨角色一致性。team 覆盖显式适用研发角色，QA plan/tasks 完整时参考；缺失 QA 材料如实说明，不阻塞研发分析。角色范围只判断该角色与实际依赖，不宣称全需求已覆盖。

所选角色须已有非空 plan.md/tasks.md；不要求接口已接受、角色基线或评审通过。只输出会话分析报告与最小修复建议，不修改文件、任务、代码、指针、报告、基线、回执或历史，不自动修复，不推进下一阶段，也不增加编码门禁。已有具体风险仍按实际影响报告。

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

CLI 默认只预览。用户要求实际分析、只读检查或评估已明确的当前项目和 feature 产物，即授权执行本次只读分析，可以转换为 --execute，不要求用户重复输入该字面参数。只有用户明确仅预览入口、查看命令，或目标及分析范围仍有歧义时，不添加 --execute；模糊的“继续”只在会话已确定当前阶段和范围时复用授权。授权仅用于本阶段只读分析，不扩展到修复、接口确认、QA 适用性、部署、真实环境、数据操作或 Git 写操作。

预览也会检查前置条件。缺参数时说明所需参数，不创建占位 feature、人员或完成证据。执行失败保留现场并报告，不自动重跑下一阶段或回滚文件。接口接受仍须有当前版本的真实确认及实际人员；QA 不适用仍须用户明确选择、实际理由和替代检查；implement 只执行已授权的角色与任务集合。


## 当前 Qoder 会话执行

若当前客户端为 Qoder，在上面的入口参数中追加 `--executor qoder`（预览也一样）；Codex 保持原有默认，不追加即可。根据用户明确的当前阶段要求或会话已有授权决定 `--execute`，不因用户只补充业务信息就撤销仍有效的执行授权，不要求重复 go/no-go。

- `configure-gates`、`accept-contracts` 为本地操作，入口直接校验并记录，仍须真实适用性决定及实际确认人。
- 其他阶段加 `--execute` 后，入口返回本轮执行编号和完整指令文件；这只表示准备就绪。完整读取该文件，在当前 Qoder 会话按其中的模板、环境上下文、角色和任务范围完成阶段；不启动 Codex，也不调用 `specify workflow run`。
- 涉及原生 implement/converge/analyze 时，读取指令指定的 Skill：逐文件优先查项目 `.agents/skills/speckit-*/SKILL.md`，不存在时才查当前代理的默认技能目录；Qoder／qoder-cn 使用 `--executor qoder`，备用目录为 `.qoder/skills`。路径不安全或检查报错时直接停止，不转查其他代理目录，也不改用 Codex 执行器。
- 阶段工作结束后，原样运行指令中的 `--finish <执行编号>` 命令，让入口核对本轮输入、保护范围、任务历史和结果；analyze 只校验本轮只读范围，不生成基线或评审回执。校验失败不能报告完成，不能手写这些记录。无法完成时使用本轮 `--cancel`，保留现场，不自动进入下一阶段。
- 待完成执行期间，同一需求不能另开 Team 阶段；编号不可用于另一需求、角色或任务集合。analyze 全程只读，报告仅输出到当前会话；不得写评审正文、结果或分析文件。

当前需求如已显式登记 `contracts.status=not_applicable`，跳过共同契约设计及接口确认，可直接角色 plan。不存在的共享协作说明或契约不要求补空文件；完整需求、角色边界、治理、评审与适用验证仍执行。实际出现接口或跨边界协议变化时，先恢复契约适用性。
