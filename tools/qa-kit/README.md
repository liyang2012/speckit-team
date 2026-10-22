# QA Kit

QA Kit 独立维护测试技能、参考资料、脚本和八份 QA 模板。当前版本见 `manifest.json`。本源码仓中它与 `speckit-team` 同级：

```text
tools/
├── qa-kit/          QA 能力源码、独立安装器与打包器
└── speckit-team/    团队流程、阶段入口及结果协议适配
```

QA Kit 是唯一维护源；目标项目中的技能和模板是固定版本的安装副本。四个技能分别负责需求评审、测试规划、用例设计、数据准备与执行。它们继续遵守需求范围收敛、只读筛数和先首跑后沉淀脚本的规则。

## 安装到项目

要求 Python >=3.10、支持符号链接的文件系统，目标项目已有 `.specify/`。安装器只使用 Python 标准库，不调用模型、Git、网络、Spec Kit CLI 或业务系统，也不安装 team。

```bash
# 在本源码仓执行；--target 换成实际项目路径
python3 tools/qa-kit/install.py --target /path/to/project
python3 tools/qa-kit/install.py --target /path/to/project --execute

# 核对版本、技能入口及文件是否与该源包一致
python3 tools/qa-kit/install.py --target /path/to/project --check
```

安装内容：
- 四个技能及资源 → `.qoder/skills/qa-*`，对应 `.agents/skills/qa-*` 为项目内入口链接。
- 八份模板 → `.specify/templates/qa-*-template.md`。
- 团队挂载 → 合并 `.specify/team-assets.json`，保留前后端配置和已有团队评审辅助技能。
- 安装记录 → `.specify/qa-kit.lock.json`，记录独立版本及所安装文件的哈希。

重复安装相同内容不改写文件。更新未被项目改动的已管理文件可直接执行；发现同路径定制时先报告冲突。确需替换时追加 `--force`，原文件备份至 `.specify/backups/qa-kit/`。安装器不会整目录删除技能，不删除未管理的扩展文件；已管理的退役文件会按原哈希检查后移除。写入失败会恢复本次已经改动的文件。

## 与 speckit-team 配合

先独立安装所需 team 扩展，再安装 QA Kit；两个包分别更新。team 通过项目内真实路径加载资产，无需复制 QA Kit 到其安装目录，也不跨项目读取可随时变化的全局技能目录。

team 按 `tools/speckit-team/README.md` 使用 Spec Kit 原生安装命令；本仓库仅保存工具源码，不在仓库根自动初始化或安装。QA Kit 的安装成功不表示 team 已安装、阶段已运行或业务测试已通过。

单独调用 QA 技能可以做需求评审、计划、用例和数据调查；团队清单生成、固定结果投影与门禁仍使用实际 team 运行目录中的适配器。该边界见技能的 `qa-plan/references/speckit-team.md`。需要完整团队执行时，两者均须就绪。

## 分发与维护

```bash
python3 tools/qa-kit/package.py --output-dir dist/qa-kit
```

输出 `qa-kit-<version>.zip` 与 SHA256 文件。ZIP 保留隐藏的 `.qoder/` 和 `.specify/` 资产，不含 team 运行时、测试、业务需求及凭据。解压后运行其中的 `install.py --target ...`，不要求收件人具有本源码仓的目录结构。

修改技能、参考资料和模板时只改本包，再通过安装器同步当前项目；正式分发升级 `manifest.json` 中的版本。项目确需定制时先保留差异，再将通用改进合回源包。不要在源包与项目副本中分别维护相同改动。

业务需求的 Plan、Task、Case、样本和运行记录仍在各项目 `specs/<feature>/qa/`，不进入 QA Kit 发布包；源码缓存与 worktree 也不进入本包。
