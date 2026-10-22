#!/usr/bin/env python3
"""One-step installer: integrate speckit-team + QA skills, templates, and team-assets.json into an existing project."""

import argparse
import os
import shutil
import subprocess
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent
TEAM_DIR = KIT_DIR.parent
SKILLS = ("qa-spec-review", "qa-plan", "qa-design", "qa-scenario-automation")


def copy_clean_tree(src, dst):
    if dst.exists() or dst.is_symlink():
        if dst.is_symlink() or dst.is_file():
            dst.unlink()
        else:
            shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "test_*.py"))


def default_target():
    # When invoked from <project>/.specify/extensions/team/qa-kit/install.py, default to <project>.
    if len(KIT_DIR.parents) >= 4 and KIT_DIR.parents[2].name == ".specify" and KIT_DIR.parents[1].name == "extensions":
        return KIT_DIR.parents[3]
    return Path.cwd()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, default=default_target(),
                        help="已初始化 Spec Kit（含 .specify）的目标项目根目录（默认当前目录或所属项目根）")
    parser.add_argument("--skip-extension", action="store_true",
                        help="仅同步 QA 技能/模板/配置，跳过 specify extension add")
    parser.add_argument("--force", action="store_true", help="覆盖已存在的扩展、QA 技能、模板与 team-assets.json")
    parser.add_argument("--execute", action="store_true", help="实际写入；默认仅预览")
    args = parser.parse_args()

    target = args.target.expanduser().resolve()
    if not (target / ".specify").is_dir():
        parser.error(f"目标项目缺少 .specify 目录，请先在目标项目执行 specify init：{target}")

    has_team_source = (TEAM_DIR / "extension.yml").is_file() and (TEAM_DIR / "run.py").is_file()
    install_ext = has_team_source and not args.skip_extension and TEAM_DIR != (target / ".specify/extensions/team").resolve()

    planned = []
    config_src = KIT_DIR / ".specify/team-assets.json"
    config_dst = target / ".specify/team-assets.json"
    planned.append(("file", config_src, config_dst))

    for tpl_src in sorted((KIT_DIR / ".specify/templates").glob("qa-*.md")):
        planned.append(("file", tpl_src, target / ".specify/templates" / tpl_src.name))

    for skill in SKILLS:
        planned.append(("dir", KIT_DIR / ".qoder/skills" / skill, target / ".qoder/skills" / skill))
        planned.append(("symlink", Path("../../.qoder/skills") / skill, target / ".agents/skills" / skill))

    conflicts = [str(dst.relative_to(target)) for _, _, dst in planned
                 if (dst.exists() or dst.is_symlink()) and not args.force]
    print(f"目标项目：{target}")
    if install_ext:
        print(f"计划安装扩展：speckit-team（源目录：{TEAM_DIR}）")
    print(f"计划同步资产：{len(SKILLS)} 个 QA 技能、{len(planned) - 1 - len(SKILLS) * 2} 份 QA 模板、.specify/team-assets.json 及 .agents/skills 软链")
    if conflicts:
        parser.error("以下目标路径已存在（追加 --force 覆盖）：\n  " + "\n  ".join(conflicts))
    if not args.execute:
        print("仅预览，未写入文件；追加 --execute 实际执行。")
        return 0

    if install_ext:
        specify_bin = shutil.which("specify") or str(Path.home() / ".local/bin/specify")
        if Path(specify_bin).is_file():
            cmd = [specify_bin, "extension", "add", str(TEAM_DIR), "--dev"]
            if args.force:
                cmd.append("--force")
            env = dict(os.environ, SPECIFY_INIT_DIR=str(target))
            subprocess.run(cmd, cwd=str(target), env=env, check=True)
            print("已完成 specify extension add 安装 speckit-team 扩展。")
        else:
            ext_dst = target / ".specify/extensions/team"
            ext_dst.parent.mkdir(parents=True, exist_ok=True)
            copy_clean_tree(TEAM_DIR, ext_dst)
            print(f"未检测到 specify CLI，已直接同步运行时到 {ext_dst}。")

    for kind, src, dst in planned:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if kind == "file":
            if dst.is_symlink():
                dst.unlink()
            shutil.copy2(src, dst)
        elif kind == "dir":
            copy_clean_tree(src, dst)
        elif kind == "symlink":
            if dst.exists() or dst.is_symlink():
                if dst.is_dir() and not dst.is_symlink():
                    shutil.rmtree(dst)
                else:
                    dst.unlink()
            dst.symlink_to(src)
    print("speckit-team 与 QA 资产融合完成。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
