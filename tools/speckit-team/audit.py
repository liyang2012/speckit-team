"""Compare workspace contents around a review without changing or restoring files.

This is a final-state audit, not a sandbox or a record of every write event.
Git ignore rules do not exclude source files. Only explicit cache directories
are pruned, and tracked files inside those directories are still captured.
Regular Finder/IDE personal metadata and fetch bookkeeping are ignored. Git
references are compared logically, excluding remote-tracking refs and tags;
local branches, HEAD, index entries, configuration and unusual filesystem types
stay protected.
"""

from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess


CACHE_DIRECTORIES = frozenset({
    ".gitnexus", "node_modules", ".venv", "venv", "__pycache__",
    ".gradle", ".cache", ".pytest_cache", ".mypy_cache", ".ruff_cache",
})
NATIVE_FILES = frozenset({"workflow.yml", "state.json", "inputs.json", "log.jsonl"})
NATIVE_TEMP = re.compile(r"\.(?:state|inputs)\.json\.[^/]+\.tmp\Z")
RUN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}\Z")
GIT_RUNTIME_DIRECTORIES = frozenset({"objects", "logs", "fsmonitor--daemon"})


def _signature(info, directory=False):
    identity = (info.st_dev, info.st_ino, info.st_mode)
    if directory:
        return identity
    return identity + (info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _relative(parts):
    return "/".join(parts) if parts else "."


def _kind(info):
    for predicate, name in ((stat.S_ISREG, "file"), (stat.S_ISDIR, "directory"),
                            (stat.S_ISLNK, "symlink"), (stat.S_ISFIFO, "fifo"),
                            (stat.S_ISSOCK, "socket"), (stat.S_ISCHR, "character"),
                            (stat.S_ISBLK, "block")):
        if predicate(info.st_mode):
            return name
    return "other"


def _changed(path):
    return ValueError(f"工作区扫描期间路径发生变化：{path}")


def _git_parts(path):
    parts = Path(path).parts
    return parts[parts.index(".git") + 1:] if ".git" in parts else ()


def _ordinary_ref_path(parts):
    """Git silently skips hidden/lock paths; those must keep byte protection."""
    return parts[:1] == ("refs",) and all(
        part and not part.startswith(".") and not part.endswith((".", ".lock"))
        and ".." not in part and "@{" not in part
        and not any(ord(char) <= 32 or ord(char) == 127 or char in "~^:?*[\\" for char in part)
        for part in parts[1:]
    )


def _metadata_candidate(path):
    path = Path(path)
    git = _git_parts(path)
    return (path.name == ".DS_Store"
            or path.parts[-2:] == (".idea", "workspace.xml")
            or git in (("FETCH_HEAD",), ("FETCH_HEAD.lock",), ("packed-refs.lock",))
            or (git[:2] in (("refs", "remotes"), ("refs", "tags")) and path.name.endswith(".lock")
                and _ordinary_ref_path((*git[:-1], git[-1][:-5]))))


def is_ignored_metadata(path, info=None):
    """Ignore exact ordinary background files, never same-named links/directories."""
    if not _metadata_candidate(path):
        return False
    if info is None:
        try:
            info = Path(path).lstat()
        except FileNotFoundError:
            return False
    return stat.S_ISREG(info.st_mode)


def _ref_storage(path):
    git = _git_parts(path)
    return git == ("packed-refs",) or _ordinary_ref_path(git)


def _same_storage_entry(path, old, new):
    """Physical ref creation/removal is covered by the logical Git snapshot."""
    if old == new:
        return True
    if _ref_storage(path) and (old is None or new is None):
        record = old if new is None else new
        return ((record["type"] == "file" and "sha256" not in record)
                or (record["type"] == "directory" and _git_parts(path) != ("packed-refs",)))
    return False


def _same_git_state(old, new):
    if old is None or new is None:
        return old == new
    metadata = {"gitdir_metadata", "common_metadata"}
    if {k: v for k, v in old.items() if k not in metadata} != {k: v for k, v in new.items() if k not in metadata}:
        return False
    for key in metadata:
        left, right = old.get(key, {}), new.get(key, {})
        if any(not _same_storage_entry(Path(".git", path), left.get(path), right.get(path))
               for path in left.keys() | right.keys()):
            return False
    return True


def _directory_signature(descriptor, parts=()):
    """Track identity and members, excluding ordinary background/ref file churn."""
    identity = _signature(os.fstat(descriptor), directory=True)
    names = set(os.listdir(descriptor))
    for name in tuple(names):
        path = Path(*parts, name)
        if _metadata_candidate(path) or _ref_storage(path):
            # Unknown disappearing types still fail instead of hiding a link.
            info = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
            if is_ignored_metadata(path, info) or (_ref_storage(path) and stat.S_ISREG(info.st_mode)):
                names.remove(name)
    return identity, tuple(sorted(names))


def _open_directory(name, *, dir_fd=None):
    return os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=dir_fd)


@contextmanager
def _parent(root_fd, parts):
    descriptor = os.dup(root_fd)
    try:
        for component in parts[:-1]:
            child = _open_directory(component, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
        yield descriptor
    finally:
        os.close(descriptor)


def _capture(parent_fd, name, info, relative):
    record = {"type": _kind(info), "mode": stat.S_IMODE(info.st_mode)}
    if record["type"] == "file":
        descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=parent_fd)
        try:
            if _signature(os.fstat(descriptor)) != _signature(info):
                raise _changed(relative)
            digest = hashlib.sha256()
            for block in iter(lambda: os.read(descriptor, 1024 * 1024), b""):
                digest.update(block)
            if _signature(os.fstat(descriptor)) != _signature(info):
                raise _changed(relative)
            record["sha256"] = digest.hexdigest()
        finally:
            os.close(descriptor)
    elif record["type"] == "symlink":
        record["target"] = os.readlink(name, dir_fd=parent_fd)
    directory = record["type"] == "directory"
    if (_signature(os.stat(name, dir_fd=parent_fd, follow_symlinks=False), directory=directory)
            != _signature(info, directory=directory)):
        raise _changed(relative)
    return record


def _git_metadata(directory, names, references):
    """Read only selected small Git metadata, including external worktree dirs."""
    entries = {}
    descriptor = _open_directory(directory)

    def visit(parent_fd, name, parts):
        relative = _relative(parts)
        path = Path(".git", *parts)
        try:
            info = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        except FileNotFoundError:
            return
        if is_ignored_metadata(path, info):
            return
        covered_ref = relative in references and not references[relative][1]
        derived_ref = (parts == ("packed-refs",)
                       or parts[:2] in (("refs", "remotes"), ("refs", "tags")) or covered_ref)
        if _ref_storage(path) and stat.S_ISREG(info.st_mode) and derived_ref:
            record = {"type": "file", "mode": stat.S_IMODE(info.st_mode)}
        else:
            # for-each-ref omits dangling symbolic refs. Preserve their bytes
            # and existence, as well as paths Git does not recognize as refs.
            record = _capture(parent_fd, name, info, relative)
        entries[relative] = record
        if record["type"] == "directory":
            child_fd = _open_directory(name, dir_fd=parent_fd)
            try:
                before = _directory_signature(child_fd, (".git", *parts))
                if before[0] != _signature(info, directory=True):
                    raise _changed(relative)
                with os.scandir(child_fd) as children:
                    child_names = sorted(child.name for child in children)
                for child in child_names:
                    visit(child_fd, child, (*parts, child))
                if _directory_signature(child_fd, (".git", *parts)) != before:
                    raise _changed(relative)
            finally:
                os.close(child_fd)

    try:
        for name in names:
            visit(descriptor, name, (name,))
        return entries
    finally:
        os.close(descriptor)


def _git_state(executable, directory, relative):
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    environment["GIT_OPTIONAL_LOCKS"] = "0"

    def read(arguments, accepted=(0,), *, clean_stderr=False):
        result = subprocess.run(
            [executable, "--no-optional-locks", "-c", "core.fsmonitor=false",
             "-C", str(directory), *arguments],
            env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            timeout=30,
        )
        if result.returncode not in accepted or (clean_stderr and result.stderr):
            raise ValueError(f"无法读取仓库审计状态：{relative}")
        return result.stdout

    index = read(["ls-files", "--stage", "-z"])
    tracked = []
    for row in index.split(b"\0"):
        if not row:
            continue
        header, separator, filename = row.partition(b"\t")
        if not separator or len(header.split()) != 3:
            raise ValueError(f"仓库索引格式无效：{relative}")
        path = Path(os.fsdecode(filename))
        if path.is_absolute() or ".." in path.parts or not path.parts:
            raise ValueError(f"仓库索引路径无效：{relative}")
        tracked.append(path.parts)
    references = {}
    for row in read(["for-each-ref", "--format=%(refname)%00%(objectname)%00%(symref)"], clean_stderr=True).splitlines():
        fields = row.split(b"\0")
        if len(fields) != 3:
            raise ValueError(f"仓库引用格式无效：{relative}")
        name, object_id, target = fields
        if not name.startswith((b"refs/remotes/", b"refs/tags/")):
            # Qoder persists this snapshot as JSON between prepare and finish.
            references[os.fsdecode(name)] = [object_id.decode("ascii"), os.fsdecode(target)]
    state = {
        "head": read(["rev-parse", "--verify", "--quiet", "HEAD"], (0, 1)).decode("ascii").strip(),
        "branch": os.fsdecode(read(["symbolic-ref", "-q", "HEAD"], (0, 1))).strip(),
        "index_sha256": hashlib.sha256(index).hexdigest(),
        "references": references,
    }
    git_directory = Path(os.fsdecode(read(["rev-parse", "--absolute-git-dir"])).strip()).resolve()
    common_directory = Path(os.fsdecode(read(["rev-parse", "--git-common-dir"])).strip())
    if not common_directory.is_absolute():
        common_directory = directory / common_directory
    common_directory = common_directory.resolve()
    names = ("HEAD", "config", "config.worktree", "commondir", "gitdir", "refs", "packed-refs", "hooks")
    state["gitdir_metadata"] = _git_metadata(git_directory, names, references)
    if common_directory != git_directory:
        state["common_metadata"] = _git_metadata(
            common_directory, ("config", "config.worktree", "refs", "packed-refs", "hooks"), references
        )
    return state, tracked


def workspace_manifest(root):
    """Return content/type/mode and small Git-state baselines; never follow links.

    Root and nested repositories are discovered without consulting ignore rules.
    Missing Git for an encountered repository, unreadable paths, or observable
    changes during the snapshot raise ValueError rather than reducing coverage.
    """
    root = Path(root).resolve()
    entries, signatures, directories, repositories = {}, {}, {}, []
    root_fd = None
    active_path = "."

    def remember(parts, record, info, pruned=False, logical_ref=False):
        relative = _relative(parts)
        if relative in entries and entries[relative] != record:
            raise _changed(relative)
        entries[relative] = record
        directory = pruned or record["type"] == "directory"
        if not logical_ref:
            signatures[parts] = (_signature(info, directory=directory), directory)

    def walk(descriptor, parts):
        nonlocal active_path
        before = _directory_signature(descriptor, parts)
        directories[parts] = before
        with os.scandir(descriptor) as children:
            names = sorted(child.name for child in children)
        for name in names:
            child_parts = (*parts, name)
            active_path = _relative(child_parts)
            try:
                info = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
            except FileNotFoundError:
                if (_metadata_candidate(active_path) or _ref_storage(active_path)) and name not in before[1]:
                    continue
                raise
            if is_ignored_metadata(active_path, info):
                continue
            git_internal = ".git" in parts
            kind = _kind(info)
            skipped_index = git_internal and name == "index" and stat.S_ISREG(info.st_mode)
            logical_ref = _ref_storage(active_path) and stat.S_ISREG(info.st_mode)
            pruned = (kind == "directory"
                      and (name in CACHE_DIRECTORIES
                           or (git_internal and name in GIT_RUNTIME_DIRECTORIES)))
            if skipped_index or pruned or logical_ref:
                record = {"type": kind, "mode": stat.S_IMODE(info.st_mode)}
            else:
                record = _capture(descriptor, name, info, active_path)
            remember(child_parts, record, info, pruned=pruned or skipped_index, logical_ref=logical_ref)
            if name == ".git":
                if record["type"] not in ("file", "directory"):
                    raise ValueError(f"仓库标记不能是符号链接或特殊文件：{active_path}")
                repositories.append(parts)
            if record["type"] == "directory" and not pruned:
                child_fd = _open_directory(name, dir_fd=descriptor)
                try:
                    if (_signature(os.fstat(child_fd), directory=True)
                            != _signature(info, directory=True)):
                        raise _changed(active_path)
                    walk(child_fd, child_parts)
                finally:
                    os.close(child_fd)
        if _directory_signature(descriptor, parts) != before:
            raise _changed(_relative(parts))

    try:
        root_fd = _open_directory(root)
        info = os.fstat(root_fd)
        remember((), {"type": "directory", "mode": stat.S_IMODE(info.st_mode)}, info)
        walk(root_fd, ())
        executable = shutil.which("git") if repositories else None
        if repositories and executable is None:
            raise ValueError("工作区包含 Git 仓库，但 PATH 中没有 git；不能完成写入审计")
        git = {}
        for repository in repositories:
            active_path = _relative(repository)
            state, tracked = _git_state(executable, root.joinpath(*repository), active_path)
            git[active_path] = state
            # Capture tracked content even inside a pruned cache directory.
            for tracked_parts in tracked:
                parts = (*repository, *tracked_parts)
                if _relative(parts) in entries:
                    continue
                unavailable = False
                for length in range(1, len(parts)):
                    parent_parts = parts[:length]
                    parent_name = _relative(parent_parts)
                    if parent_name in entries:
                        if entries[parent_name]["type"] != "directory":
                            unavailable = True
                            break
                    else:
                        with _parent(root_fd, parent_parts) as parent_fd:
                            try:
                                parent_info = os.stat(parent_parts[-1], dir_fd=parent_fd, follow_symlinks=False)
                            except FileNotFoundError:
                                unavailable = True
                                break
                            parent_record = _capture(parent_fd, parent_parts[-1], parent_info, parent_name)
                            remember(parent_parts, parent_record, parent_info, pruned=True)
                            if parent_record["type"] != "directory":
                                unavailable = True
                                break
                if unavailable:
                    continue
                active_path = _relative(parts)
                with _parent(root_fd, parts) as parent_fd:
                    try:
                        tracked_info = os.stat(parts[-1], dir_fd=parent_fd, follow_symlinks=False)
                    except FileNotFoundError:
                        # Existing worktree deletions are a valid dirty baseline.
                        continue
                    if is_ignored_metadata(active_path, tracked_info):
                        continue
                    record = _capture(parent_fd, parts[-1], tracked_info, active_path)
                    remember(parts, record, tracked_info, pruned=record["type"] == "directory")
        # Recheck metadata after hashing so later changes to earlier files fail.
        for parts, (expected, pruned) in signatures.items():
            active_path = _relative(parts)
            if not parts:
                current = os.fstat(root_fd)
            else:
                with _parent(root_fd, parts) as parent_fd:
                    current = os.stat(parts[-1], dir_fd=parent_fd, follow_symlinks=False)
            if _signature(current, directory=pruned) != expected:
                raise _changed(active_path)
        for parts, expected in directories.items():
            active_path = _relative(parts)
            if not parts:
                current = _directory_signature(root_fd, parts)
            else:
                with _parent(root_fd, parts) as parent_fd:
                    descriptor = _open_directory(parts[-1], dir_fd=parent_fd)
                    try:
                        current = _directory_signature(descriptor, parts)
                    finally:
                        os.close(descriptor)
            if current != expected:
                raise _changed(active_path)
        for repository in repositories:
            active_path = _relative(repository)
            if not _same_git_state(_git_state(executable, root.joinpath(*repository), active_path)[0], git[active_path]):
                raise _changed(f"{active_path}/.git")
        return {"root": str(root), "entries": entries, "git": git}
    except (OSError, subprocess.SubprocessError) as error:
        raise ValueError(f"无法完整读取工作区审计路径：{active_path}") from error
    finally:
        if root_fd is not None:
            os.close(root_fd)


def _allowed_relative(root, value):
    path = Path(value)
    if path.is_absolute():
        try:
            path = path.relative_to(root)
        except ValueError as error:
            raise ValueError("允许写入路径必须位于当前工作区") from error
    if ".." in path.parts or not path.parts:
        raise ValueError("允许写入路径必须是工作区内的明确文件")
    return path.as_posix()


def compare(before, after, *, allowed_paths=(), native_run_id=None):
    """Return relative paths and change kinds outside the exact output allowance.

    Only regular reports, the new native run's known metadata, and newly-created
    required ancestor directories are allowed. Existing ancestors stay protected.
    """
    if before["root"] != after["root"]:
        raise ValueError("不能比较不同工作区的审计快照")
    root = Path(before["root"])
    allowed = {_allowed_relative(root, value) for value in allowed_paths}
    ancestors = set()
    for relative in allowed:
        for manifest in (before, after):
            record = manifest["entries"].get(relative)
            if record is not None and record["type"] != "file":
                raise ValueError(f"允许写入的报告路径必须是普通文件：{relative}")
    native = None
    if native_run_id is not None:
        if not isinstance(native_run_id, str) or not RUN_ID.fullmatch(native_run_id):
            raise ValueError("原生运行编号无效")
        native = f".specify/workflows/runs/{native_run_id}"
        if any(name == native or name.startswith(native + "/") for name in before["entries"]):
            raise ValueError("本轮原生运行目录在执行前已经存在")
        allowed.update(f"{native}/{name}" for name in NATIVE_FILES)
    for relative in allowed:
        ancestors.update(parent.as_posix() for parent in Path(relative).parents if parent.as_posix() != ".")
    for relative in ancestors:
        for manifest in (before, after):
            record = manifest["entries"].get(relative)
            if record is not None and record["type"] != "directory":
                raise ValueError(f"允许写入路径的父目录不能是符号链接或文件：{relative}")

    changes = []
    for relative in sorted(before["entries"].keys() | after["entries"].keys()):
        old, new = before["entries"].get(relative), after["entries"].get(relative)
        if _same_storage_entry(relative, old, new):
            continue
        native_temp = (native is not None and str(Path(relative).parent) == native
                       and NATIVE_TEMP.fullmatch(Path(relative).name))
        if (relative in allowed or native_temp) and (new is None or new["type"] == "file"):
            continue
        if old is None and new["type"] == "directory" and relative in ancestors:
            continue
        if old is None:
            kind = "added"
        elif new is None:
            kind = "deleted"
        elif old["type"] != new["type"]:
            kind = "type_changed"
        elif old["mode"] != new["mode"]:
            kind = "mode_changed"
        else:
            kind = "modified"
        changes.append({"path": relative, "kind": kind})
    for repository in sorted(before["git"].keys() | after["git"].keys()):
        if not _same_git_state(before["git"].get(repository), after["git"].get(repository)):
            relative = ".git" if repository == "." else f"{repository}/.git"
            changes.append({"path": relative, "kind": "git_changed"})
    return changes
