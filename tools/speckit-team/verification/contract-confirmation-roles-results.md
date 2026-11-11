# 独立契约确认角色验证（2026-11-11）

- 维护源版本：0.6.0；Python 3.14.3，隔离测试不调用真实 AI、业务系统或中间件。
- 新能力：`configure-gates --contract-confirmation-roles` 独立选择参与研发角色的非空子集；未配置时沿用全部研发角色。研发范围、角色评审、任务依赖和 QA 要求不变。
- 新增 5 个回归用例：双端保留且仅后端确认、其他配置变更保留确认角色、非法角色拒绝、配置不代替实际确认及旧确认失效、裁剪研发角色不能静默留下失效确认角色。
- 初次聚焦 `test_role_gates.py`：22 项通过。
- 全量 `python3 -B -m unittest discover -s tools/speckit-team -p 'test_*.py'`：652 项，651 通过，1 项错误。错误为运行期间更新角色说明触发评审输入指纹变化（`test_three_role_implementation_checks_qa_preparation_ancestor`），未修改保护逻辑以放宽该检查。
- 文件稳定后，重跑 `test_gates.DependencyClosureTests` 和 `test_role_gates`：32 项全部通过（81.821 秒），覆盖上述失败用例。其余无失败项；最终实现没有未闭合测试失败。
- 文本差异检查通过。当前 1063986 的前端 feature 文件单独保存指纹，正式配置、确认和基线必须通过安装入口执行；此离线结果不代表业务实现、正式评审或运行验收完成。
