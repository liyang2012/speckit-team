#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

GITNEXUS_ROOT_OVERRIDE="${GITNEXUS_ROOT:-}"
CHECK_ONLY=false
PRINT_ROOT=false
CREATE_BACKUP=true

usage() {
  cat <<'EOF'
为当前机器已安装的 GitNexus 自动应用匹配版本的本地补丁。

用法：
  ./apply-patch.sh
  ./apply-patch.sh --root /path/to/gitnexus
  ./apply-patch.sh --check
  ./apply-patch.sh --print-root

选项：
  --root <path>  显式指定 GitNexus 包目录
  --check        只检查补丁状态，不修改文件
  --print-root   只输出自动定位到的 GitNexus 包目录
  --no-backup    应用补丁前不创建备份
  -h, --help     显示帮助

也可以通过 GITNEXUS_ROOT 环境变量指定 GitNexus 包目录。
EOF
}

fail() {
  printf '错误：%s\n' "$*" >&2
  exit 1
}

canonical_dir() {
  node -e '
    const fs = require("fs");
    const path = require("path");
    const target = process.argv[1];
    try {
      const real = fs.realpathSync(target);
      if (!fs.statSync(real).isDirectory()) process.exit(2);
      process.stdout.write(real + "\n");
    } catch {
      process.exit(1);
    }
  ' "$1"
}

is_gitnexus_root() {
  local candidate="$1"
  [ -f "$candidate/package.json" ] &&
    node -e '
      try {
        const pkg = require(process.argv[1]);
        process.exit(pkg.name === "gitnexus" ? 0 : 1);
      } catch {
        process.exit(1);
      }
    ' "$candidate/package.json"
}

root_from_binary() {
  local binary="$1"
  node -e '
    const fs = require("fs");
    const path = require("path");
    let current;
    try {
      current = path.dirname(fs.realpathSync(process.argv[1]));
    } catch {
      process.exit(1);
    }
    for (let depth = 0; depth < 12; depth += 1) {
      const packageJson = path.join(current, "package.json");
      try {
        const pkg = JSON.parse(fs.readFileSync(packageJson, "utf8"));
        if (pkg.name === "gitnexus") {
          process.stdout.write(current + "\n");
          process.exit(0);
        }
      } catch {}
      const parent = path.dirname(current);
      if (parent === current) break;
      current = parent;
    }
    process.exit(1);
  ' "$binary"
}

find_gitnexus_root() {
  local candidate=""
  local binary=""
  local package_root=""

  if [ -n "$GITNEXUS_ROOT_OVERRIDE" ]; then
    candidate="$(canonical_dir "$GITNEXUS_ROOT_OVERRIDE" 2>/dev/null || true)"
    [ -n "$candidate" ] || fail "指定的 GitNexus 目录不存在：$GITNEXUS_ROOT_OVERRIDE"
    is_gitnexus_root "$candidate" || fail "指定目录不是 GitNexus 包：$candidate"
    printf '%s\n' "$candidate"
    return
  fi

  binary="$(command -v gitnexus 2>/dev/null || true)"
  if [ -n "$binary" ]; then
    candidate="$(root_from_binary "$binary" 2>/dev/null || true)"
    if [ -n "$candidate" ] && is_gitnexus_root "$candidate"; then
      printf '%s\n' "$candidate"
      return
    fi
  fi

  if command -v npm >/dev/null 2>&1; then
    package_root="$(npm root -g 2>/dev/null || true)"
    if [ -n "$package_root" ] && is_gitnexus_root "$package_root/gitnexus"; then
      canonical_dir "$package_root/gitnexus"
      return
    fi
  fi

  if command -v pnpm >/dev/null 2>&1; then
    package_root="$(pnpm root -g 2>/dev/null || true)"
    if [ -n "$package_root" ] && is_gitnexus_root "$package_root/gitnexus"; then
      canonical_dir "$package_root/gitnexus"
      return
    fi
  fi

  fail "找不到已安装的 GitNexus。请先安装 GitNexus，或使用 --root 指定包目录"
}

read_version() {
  node -e '
    const pkg = require(process.argv[1]);
    process.stdout.write(String(pkg.version || "") + "\n");
  ' "$1/package.json"
}

patch_state() {
  local root="$1"
  local patch_file="$2"
  local path=""
  local pending=false

  if (cd "$root" && git apply --reverse --check "$patch_file" >/dev/null 2>&1); then
    printf 'applied\n'
    return
  fi
  if (cd "$root" && git apply --check "$patch_file" >/dev/null 2>&1); then
    printf 'applicable\n'
    return
  fi

  # Recognize complete known releases before accepting a same-file upgrade.
  # Arbitrary partial hunks still fail without writing anything.
  local plus_legacy="$SCRIPT_DIR/patches/legacy/gitnexus@${GITNEXUS_VERSION}-before-mybatis-plus.patch"
  local plus_upgrade="$SCRIPT_DIR/patches/gitnexus@${GITNEXUS_VERSION}-mybatis-plus-upgrade.patch"
  if [ -f "$plus_legacy" ] && [ -f "$plus_upgrade" ] &&
    (cd "$root" && git apply --reverse --check "$plus_legacy" >/dev/null 2>&1) &&
    (cd "$root" && git apply --check "$plus_upgrade" >/dev/null 2>&1); then
    printf 'upgrade-mybatis-plus\n'
    return
  fi
  local legacy_patch="$SCRIPT_DIR/patches/legacy/gitnexus@${GITNEXUS_VERSION}-before-frontend-http.patch"
  local upgrade_patch="$SCRIPT_DIR/patches/gitnexus@${GITNEXUS_VERSION}-frontend-http-upgrade.patch"
  if [ -f "$legacy_patch" ] && [ -f "$upgrade_patch" ] &&
    (cd "$root" && git apply --reverse --check "$legacy_patch" >/dev/null 2>&1) &&
    (cd "$root" && git apply --check "$upgrade_patch" >/dev/null 2>&1); then
    printf 'upgrade-frontend-http\n'
    return
  fi

  # A previous release may already have applied some complete file patches.
  # Check every file before allowing an incremental application; never use
  # --reject, which could leave a conflicting installation partially modified.
  while IFS= read -r path; do
    if (cd "$root" && git apply --reverse --check --include="$path" "$patch_file" >/dev/null 2>&1); then
      continue
    fi
    if (cd "$root" && git apply --check --include="$path" "$patch_file" >/dev/null 2>&1); then
      pending=true
    else
      printf 'conflict\n'
      return
    fi
  done < <(awk '$1 == "diff" && $2 == "--git" {print substr($3, 3)}' "$patch_file")

  if $pending; then
    printf 'applicable\n'
  else
    printf 'conflict\n'
  fi
}

apply_pending_patch() {
  local root="$1"
  local patch_file="$2"
  local path=""
  local -a pending_args=()

  while IFS= read -r path; do
    if ! (cd "$root" && git apply --reverse --check --include="$path" "$patch_file" >/dev/null 2>&1); then
      pending_args+=("--include=$path")
    fi
  done < <(awk '$1 == "diff" && $2 == "--git" {print substr($3, 3)}' "$patch_file")

  [ "${#pending_args[@]}" -gt 0 ] || fail "没有待应用的文件补丁"
  (cd "$root" && git apply --check "${pending_args[@]}" "$patch_file") ||
    fail "待应用文件存在冲突，未写入补丁"
  (cd "$root" && git apply "${pending_args[@]}" "$patch_file")
}

create_backup() {
  local root="$1"
  local patch_file="$2"
  local version="$3"
  local stamp=""
  local backup_dir=""
  local backup_file=""
  local path=""
  local -a existing_paths=()

  stamp="$(date +%Y%m%d%H%M%S)"
  backup_dir="$root/.gitnexus-patch-backups"
  backup_file="$backup_dir/gitnexus-$version-before-item-domain-$stamp.tar.gz"

  while IFS= read -r path; do
    if [ -e "$root/$path" ]; then
      existing_paths+=("$path")
    fi
  done < <(awk '$1 == "diff" && $2 == "--git" {print substr($3, 3)}' "$patch_file")

  [ "${#existing_paths[@]}" -gt 0 ] || fail "补丁中没有可备份的已有文件"
  mkdir -p "$backup_dir"
  (cd "$root" && tar -czf "$backup_file" "${existing_paths[@]}")
  printf '%s\n' "$backup_file"
}

verify_patch() {
  local root="$1"
  local patch_file="$2"
  local path=""

  (cd "$root" && git apply --reverse --check "$patch_file") ||
    fail "补丁应用后无法通过完整性检查"

  while IFS= read -r path; do
    case "$path" in
      *.js) node --check "$root/$path" >/dev/null ;;
    esac
  done < <(awk '$1 == "diff" && $2 == "--git" {print substr($3, 3)}' "$patch_file")
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --root)
      [ "$#" -ge 2 ] || fail "--root 需要目录参数"
      GITNEXUS_ROOT_OVERRIDE="$2"
      shift 2
      ;;
    --check)
      CHECK_ONLY=true
      shift
      ;;
    --print-root)
      PRINT_ROOT=true
      shift
      ;;
    --no-backup)
      CREATE_BACKUP=false
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      fail "未知参数：$1"
      ;;
  esac
done

command -v node >/dev/null 2>&1 || fail "未找到 node"
command -v git >/dev/null 2>&1 || fail "未找到 git"

GITNEXUS_ROOT_RESOLVED="$(find_gitnexus_root)"

if $PRINT_ROOT; then
  printf '%s\n' "$GITNEXUS_ROOT_RESOLVED"
  exit 0
fi

GITNEXUS_VERSION="$(read_version "$GITNEXUS_ROOT_RESOLVED")"
PATCH_FILE="$SCRIPT_DIR/patches/gitnexus@$GITNEXUS_VERSION.patch"

[ -f "$PATCH_FILE" ] ||
  fail "当前工具不支持 GitNexus ${GITNEXUS_VERSION}：缺少 patches/gitnexus@${GITNEXUS_VERSION}.patch"

STATE="$(patch_state "$GITNEXUS_ROOT_RESOLVED" "$PATCH_FILE")"

printf 'GitNexus 目录：%s\n' "$GITNEXUS_ROOT_RESOLVED"
printf 'GitNexus 版本：%s\n' "$GITNEXUS_VERSION"

case "$STATE" in
  applied)
    verify_patch "$GITNEXUS_ROOT_RESOLVED" "$PATCH_FILE"
    printf '补丁已经应用，无需重复修改。\n'
    ;;
  applicable|upgrade-mybatis-plus|upgrade-frontend-http)
    if $CHECK_ONLY; then
      printf '补丁尚未全部应用，可以安全补齐；已应用的文件会跳过。\n'
      exit 2
    fi

    if $CREATE_BACKUP; then
      BACKUP_FILE="$(create_backup "$GITNEXUS_ROOT_RESOLVED" "$PATCH_FILE" "$GITNEXUS_VERSION")"
      printf '备份文件：%s\n' "$BACKUP_FILE"
    fi

    if [[ "$STATE" == upgrade-* ]]; then
      UPGRADE_PATCH="$SCRIPT_DIR/patches/gitnexus@${GITNEXUS_VERSION}-${STATE#upgrade-}-upgrade.patch"
      (cd "$GITNEXUS_ROOT_RESOLVED" && git apply --check "$UPGRADE_PATCH") ||
        fail "旧版升级补丁存在冲突，未写入补丁"
      (cd "$GITNEXUS_ROOT_RESOLVED" && git apply "$UPGRADE_PATCH")
    else
      apply_pending_patch "$GITNEXUS_ROOT_RESOLVED" "$PATCH_FILE"
    fi
    verify_patch "$GITNEXUS_ROOT_RESOLVED" "$PATCH_FILE"
    printf 'GitNexus %s 补丁应用并验证通过。\n' "$GITNEXUS_VERSION"
    ;;
  conflict)
    fail "补丁既不能应用，也不是已应用状态。当前安装可能被修改过，或补丁与该构建不兼容"
    ;;
esac
