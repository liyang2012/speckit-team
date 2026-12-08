"""Bridge a current agent session to the same team preflight and result checks.

Session metadata lives outside the project so review audits retain their exact
output allowance. This is a local handoff protocol, not an execution sandbox.
"""

import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import stat
import sys
import tempfile
from uuid import uuid4

try:
    import fcntl
except ImportError:
    fcntl = None


TEAM_DIR = Path(__file__).resolve().parent
TOKEN = re.compile(r"{{\s*(inputs\.[a-z_]+|context\.workflow_dir)\s*}}")
EXECUTOR_SKILL_DIRS = {"codex": ".agents/skills", "qoder": ".qoder/skills"}


def storage(feature):
    directory = Path(tempfile.gettempdir()) / f"speckit-team-{os.getuid()}"
    if directory.is_symlink():
        raise ValueError("会话执行记录目录不能为符号链接")
    directory.mkdir(mode=0o700, exist_ok=True)
    if directory.stat().st_uid != os.getuid() or directory.stat().st_mode & 0o077:
        raise ValueError("会话执行记录目录必须仅当前用户可访问")
    key = hashlib.sha256(str(feature).encode()).hexdigest()
    return directory, key


def read_record(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"会话执行记录缺失或路径不安全：{path}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("会话执行记录必须为 JSON 对象")
    return value


def create_record(path, value):
    # Exclusive creation also refuses dangling symlinks and preserves old runs.
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, default=str)
        handle.write("\n")


def ensure_idle(root, feature):
    directory, key = storage(feature)
    pending = directory / f"{key}.pending.json"
    if pending.exists() or pending.is_symlink():
        record = read_record(pending)
        raise ValueError(f"该需求有待校验的会话执行 {record.get('run_id')}，请先 --finish 或 --cancel")


def runtime_identity():
    files = [*TEAM_DIR.glob("*.py"), TEAM_DIR / "workflow.yml", *TEAM_DIR.glob("roles/*.md")]
    return {path.name if path.parent == TEAM_DIR else path.relative_to(TEAM_DIR).as_posix():
            hashlib.sha256(path.read_bytes()).hexdigest() for path in files
            if not path.name.startswith("test_") and path.name not in ("package.py", "rehearse.py")}


def render_request(command, root, *, executor="qoder"):
    import yaml  # Runtime dependencies are checked by run.py before dispatch.

    workflow = yaml.safe_load((TEAM_DIR / "workflow.yml").read_text(encoding="utf-8"))
    inputs = {"inputs." + name: definition["default"] for name, definition in workflow["inputs"].items()
              if "default" in definition}
    for index, argument in enumerate(command):
        if argument == "-i":
            key, _, value = command[index + 1].partition("=")
            inputs["inputs." + key] = value
    inputs["context.workflow_dir"] = str(TEAM_DIR)

    def render(value):
        # One pass: template text and user data containing braces stay literal.
        return TOKEN.sub(lambda match: inputs[match[1]], value)

    steps = workflow["steps"]
    for _ in range(4):  # Current workflow has at most three nested switches.
        if len(steps) != 1:
            raise ValueError("当前会话执行只支持单一阶段步骤，请核对 workflow.yml")
        step = steps[0]
        if step.get("type") != "switch":
            break
        selected = render(step["expression"])
        steps = step.get("cases", {}).get(selected, step.get("default", []))
    else:
        raise ValueError("阶段分支超出当前会话支持的工作流结构")
    if step.get("type") == "prompt":
        return render(step["prompt"])
    name = step.get("command")
    if name not in ("speckit.implement", "speckit.converge", "speckit.analyze"):
        raise ValueError("当前会话执行缺少受支持的阶段提示或原生命令")
    skill = resolve_native_skill(root, name, executor)
    return (f"先读取并执行 Spec Kit Skill：{skill}。下列团队范围优先约束其角色、目录和任务；"
            "直接在当前会话执行。\n\n"
            + render(step["input"]["args"]))


def invocation(root, feature, args, run_id, action):
    command = [sys.executable, "-B", str(TEAM_DIR / "run.py"), args.stage, str(feature),
               "--project-root", str(root), "--role", args.role, "--executor", args.executor, "--execute"]
    if args.executor == "codex":
        command.append("--in-session")
    if args.tasks:
        command += ["--tasks", *args.tasks]
    return shlex.join([*command, action, run_id])


def prepare(root, feature, args, state, command, env, identity):
    prompt = render_request(command, root, executor=args.executor)
    directory, key = storage(feature)
    run_id = uuid4().hex
    state_path = directory / f"{key}-{run_id}.json"
    prompt_path = directory / f"{key}-{run_id}.md"
    finish = invocation(root, feature, args, run_id, "--finish")
    cancel = invocation(root, feature, args, run_id, "--cancel")
    environment = {name: env[name] for name in (
        "SPECIFY_INIT_DIR", "SPECIFY_FEATURE_DIRECTORY", "SPECIFY_FEATURE_NO_PERSIST")}
    client = args.executor.capitalize()
    text = (f"# 当前 {client} 会话执行指令\n\n"
            f"项目根：{root}\n执行编号：{run_id}\n\n"
            "执行阶段内容前，在每个依赖 Spec Kit 上下文的终端调用中设置以下环境变量，"
            "清除继承的 SPECIFY_FEATURE；不要修改活动 feature 指针：\n\n"
            + shlex.join(["env", "-u", "SPECIFY_FEATURE", *(f"{key}={value}" for key, value in environment.items())])
            + "\n\n" + prompt + "\n\n"
            "阶段工作完成后，必须执行下列校验，校验成功才可报告阶段完成。"
            "不得改写执行记录、基线或入口回执；不得仅凭文件生成宣称完成。\n\n"
            f"```sh\n{finish}\n```\n\n"
            f"无法完成时保留现场并取消本轮：\n```sh\n{cancel}\n```\n")
    with prompt_path.open("x", encoding="utf-8") as handle:
        handle.write(text)
    record = {"schema_version": "1.0", "run_id": run_id, "status": "pending",
              "root": str(root), "feature": str(feature), "stage": args.stage,
              "role": args.role, "tasks": args.tasks, "executor": args.executor, "identity": identity,
              "runtime": runtime_identity(), "state": state,
              "prompt_sha256": hashlib.sha256(text.encode()).hexdigest()}
    create_record(state_path, record)
    create_record(directory / f"{key}.pending.json", {
        "run_id": run_id, "sha256": hashlib.sha256(state_path.read_bytes()).hexdigest()})
    print(f"{client} 执行已准备，尚未完成：{run_id}\n完整指令：{prompt_path}\n请完整读取指令，由当前会话执行后调用：\n{finish}", flush=True)


def complete(root, args, *, check_execution, finish_stage, validate_scope, template_identity):
    supplied = Path(args.feature)
    feature = supplied if supplied.is_absolute() else root / supplied
    if feature.is_symlink() or feature.parent.resolve() != root / "specs" or not feature.is_dir():
        raise ValueError("会话完成操作须指定当前项目 specs 下原需求目录")
    feature = feature.resolve()
    directory, key = storage(feature)
    run_id = args.finish or args.cancel
    if not re.fullmatch(r"[a-f0-9]{32}", run_id):
        raise ValueError("会话执行编号无效")
    with (directory / f"{key}.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("同一需求已有本机协作阶段运行") from error
        pending_path = directory / f"{key}.pending.json"
        pending = read_record(pending_path)
        path = directory / f"{key}-{run_id}.json"
        record = read_record(path)
        if pending.get("run_id") != run_id or pending.get("sha256") != hashlib.sha256(path.read_bytes()).hexdigest():
            raise ValueError("会话执行编号不匹配或执行记录已变化，拒绝登记")
        # Records created before Codex session support always belong to Qoder.
        if record.get("executor", "qoder") != args.executor:
            raise ValueError("本轮执行器与准备记录不匹配")
        expected = {"root": str(root), "feature": str(feature), "stage": args.stage,
                    "role": args.role, "tasks": args.tasks, "status": "pending"}
        if any(record.get(key) != value for key, value in expected.items()):
            raise ValueError("会话项目、需求、阶段、角色或任务范围与准备记录不匹配")
        if (args.reviewer or args.qa or args.reason or args.alternative or args.contracts
                or args.contracts_reason or args.contracts_alternative or args.dev_roles is not None
                or args.contract_confirmation_roles is not None):
            raise ValueError("会话完成操作不能修改确认人或门禁配置")
        result = 1
        try:
            if args.cancel:
                try:
                    check_execution(root, feature, args, record["state"])
                except (ValueError, OSError) as error:
                    print(f"取消时发现未通过的保护检查：{error}", flush=True)
                record["status"] = "cancelled"
                print("已取消本轮会话执行，现场与历史保留，未登记成功。", flush=True)
                return 0
            if record["runtime"] != runtime_identity():
                raise ValueError("会话执行期间团队运行包发生变化，请保留现场并重新准备")
            prompt_path = directory / f"{key}-{run_id}.md"
            if prompt_path.is_symlink() or hashlib.sha256(prompt_path.read_bytes()).hexdigest() != record["prompt_sha256"]:
                raise ValueError("会话执行指令在准备后发生变化")
            check_execution(root, feature, args, record["state"])
            validate_scope(root, str(feature), args.stage, args.role, args.tasks)
            if record["identity"] != template_identity(feature, args.stage, args.role):
                raise ValueError("会话执行期间模板或项目资产发生变化，未登记成功")
            record["state"].setdefault("remaining_tasks", None)
            result = finish_stage(root, feature, args, record["state"], 0)
            record["status"] = "completed" if result == 0 else "blocked"
            return result
        finally:
            if record["status"] == "pending":
                record["status"] = "failed"
            # Keep the immutable request and initial state; status is separate.
            create_record(directory / f"{key}-{run_id}.result.json", {
                "run_id": run_id, "status": record["status"], "returncode": result})
            pending_path.unlink()


def resolve_native_skill(root, name, executor):
    if executor not in EXECUTOR_SKILL_DIRS:
        raise ValueError(f"不支持的当前执行器，无法确定 Skill 备用目录：{executor}")
    relative = Path(name.replace(".", "-")) / "SKILL.md"
    candidates = dict.fromkeys((
        root / ".agents/skills" / relative,
        root / EXECUTOR_SKILL_DIRS[executor] / relative,
    ))
    for skill in candidates:
        if any(path.is_symlink() for path in (skill, *skill.parents)):
            raise ValueError(f"Spec Kit Skill 路径不安全：{skill}")
        try:
            mode = skill.stat().st_mode
        except FileNotFoundError:
            continue
        if not stat.S_ISREG(mode):
            raise ValueError(f"Spec Kit Skill 不是普通文件：{skill}")
        return skill
    raise ValueError("Spec Kit Skill 缺失；已检查：" + "、".join(str(path) for path in candidates))
