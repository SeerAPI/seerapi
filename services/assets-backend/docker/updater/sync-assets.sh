#!/bin/sh
# 资源仓库与补丁仓库定时同步 + 原子版本物化脚本（assets-updater 容器入口）。
#
# 运行模型（同步期物化）：
#   - DATA_ROOT（默认 /data）与 assets-server 共享同一宿主机目录：
#       /data/upstream  —— 上游纯净资源镜像（SeerAPI/seer-unity-assets，永不手改）
#       /data/patches   —— 可选的补丁源镜像（SeerAPI/patch-sources，只读 PATCH_SUBDIR）
#       /data/served    —— 物化产物：releases/<rev>/ + 相对软链 current -> releases/<rev>
#   - 未被补丁命中的上游文件以硬链接方式进入 releases/<rev>（零额外磁盘占用），
#     被补丁命中的文件独立复制并刷新 mtime，随后原子切换 current 软链。
#   - 单次同步或物化失败时仅记录状态、保留现有 current 指向的旧版本继续服务。
set -eu

DATA_ROOT="${DATA_ROOT:-/data}"
UPSTREAM_DIR="${UPSTREAM_DIR:-${DATA_ROOT}/upstream}"
PATCH_REPO_DIR="${PATCH_REPO_DIR:-${DATA_ROOT}/patches}"
SERVED_DIR="${SERVED_DIR:-${DATA_ROOT}/served}"
STATE_DIR="${STATE_DIR:-/state}"

ASSETS_BRANCH="${ASSETS_GIT_REF:-main}"
PATCH_REPO_URL="${PATCH_REPO_URL:-}"
PATCH_BRANCH="${PATCH_GIT_REF:-main}"
PATCH_SUBDIR="${PATCH_SUBDIR:-assets}"
PATCH_STRICT="${PATCH_STRICT:-false}"
KEEP_RELEASES="${KEEP_RELEASES:-2}"

INTERVAL="${PULL_INTERVAL:-600}"
GIT_DEPTH="${GIT_DEPTH:-1}"
RUN_ONCE="${RUN_ONCE:-false}"

# 禁止 git 交互式索要凭据：私有仓库没配 token 时应快速失败而不是挂起
export GIT_TERMINAL_PROMPT=0
export HOME="${HOME:-/tmp}"

mkdir -p "$DATA_ROOT" "$STATE_DIR"
# 健康检查阈值：允许连续失败两次
echo $(( INTERVAL * 3 + 60 )) > "$STATE_DIR/max_age"

log() {
  printf '[%s] %s\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$*"
}

if [ -d "$DATA_ROOT/.git" ]; then
  log "错误：检测到 $DATA_ROOT 根目录存在旧版 .git 仓库（非版本物化目录结构）。请迁移或清空 ASSETS_HOST_DIR 后重启。"
  exit 1
fi

depth_args=""
[ "$GIT_DEPTH" != "0" ] && depth_args="--depth $GIT_DEPTH"

# 针对指定仓库 URL 构造临时 git 认证参数，不污染全局配置或磁盘文件。
run_git_for_repo() {
  repo_url="$1"
  token="$2"
  shift 2
  if [ -n "$token" ]; then
    case "$repo_url" in
      https://*)
        basic="$(printf 'x-access-token:%s' "$token" | base64 | tr -d '\n')"
        GIT_CONFIG_COUNT=1 \
        GIT_CONFIG_KEY_0="http.${repo_url}.extraHeader" \
        GIT_CONFIG_VALUE_0="Basic $basic" \
          git "$@"
        return $?
        ;;
    esac
  fi
  git "$@"
}

sync_git_repo() {
  repo_url="$1"
  branch="$2"
  target_dir="$3"
  token="$4"

  mkdir -p "$target_dir"
  git config --global --add safe.directory "$target_dir" 2>/dev/null || true

  if [ ! -d "$target_dir/.git" ]; then
    if [ -n "$(ls -A "$target_dir" 2>/dev/null)" ]; then
      log "错误：$target_dir 非空且不是 git 仓库，无法自动初始化"
      exit 1
    fi
    log "首次同步：clone $repo_url#$branch -> $target_dir"
    run_git_for_repo "$repo_url" "$token" \
      clone --quiet --branch "$branch" $depth_args "$repo_url" "$target_dir"
  else
    run_git_for_repo "$repo_url" "$token" \
      -C "$target_dir" fetch --quiet $depth_args "$repo_url" "$branch"
    git -C "$target_dir" reset --hard --quiet FETCH_HEAD
    git -C "$target_dir" clean -qfdx
  fi
}

sync_and_materialize() {
  sync_git_repo "$ASSETS_REPO_URL" "$ASSETS_BRANCH" "$UPSTREAM_DIR" "${GH_TOKEN:-}"
  upstream_sha="$(git -C "$UPSTREAM_DIR" rev-parse --short HEAD)"
  release_id="$upstream_sha"
  patch_args=""

  if [ -n "$PATCH_REPO_URL" ]; then
    patch_token="${PATCH_GH_TOKEN:-${GH_TOKEN:-}}"
    sync_git_repo "$PATCH_REPO_URL" "$PATCH_BRANCH" "$PATCH_REPO_DIR" "$patch_token"
    patch_sha="$(git -C "$PATCH_REPO_DIR" rev-parse --short HEAD)"
    release_id="${upstream_sha}-${patch_sha}"
    patch_root="${PATCH_REPO_DIR}/${PATCH_SUBDIR}"
    if [ -d "$patch_root" ]; then
      patch_args="--patch-root"
    else
      log "提示：补丁仓库中不存在子目录 ${PATCH_SUBDIR}，本次按 0 补丁物化"
    fi
  fi

  expected_link="releases/${release_id}"
  current_target=""
  if [ -L "${SERVED_DIR}/current" ]; then
    current_target="$(readlink "${SERVED_DIR}/current" 2>/dev/null || true)"
  fi

  if [ "$current_target" = "$expected_link" ] && [ -d "${SERVED_DIR}/${expected_link}" ]; then
    log "版本未变化（${release_id}），跳过重复物化"
    printf '%s' "$release_id" > "$STATE_DIR/version"
    return 0
  fi

  strict_flag=""
  [ "$PATCH_STRICT" = "true" ] && strict_flag="--strict"

  log "开始物化版本 ${release_id}..."
  if [ -n "$patch_args" ]; then
    seerapi-assets materialize \
      --upstream "$UPSTREAM_DIR" \
      --output "$SERVED_DIR" \
      --patch-root "${PATCH_REPO_DIR}/${PATCH_SUBDIR}" \
      --release-id "$release_id" \
      --keep-releases "$KEEP_RELEASES" \
      --report "$STATE_DIR/patch-report.json" \
      $strict_flag
  else
    seerapi-assets materialize \
      --upstream "$UPSTREAM_DIR" \
      --output "$SERVED_DIR" \
      --release-id "$release_id" \
      --keep-releases "$KEEP_RELEASES" \
      --report "$STATE_DIR/patch-report.json" \
      $strict_flag
  fi

  printf '%s' "$release_id" > "$STATE_DIR/version"
  log "同步与物化完成 @ ${release_id}"
}

while true; do
  if sync_and_materialize; then
    date +%s > "$STATE_DIR/last_success"
    rm -f "$STATE_DIR/last_error"
  else
    date +%s > "$STATE_DIR/last_error"
    log "同步或物化失败，保留现有版本继续服务"
    [ "$RUN_ONCE" = "true" ] && exit 1
  fi
  [ "$RUN_ONCE" = "true" ] && break
  sleep "$INTERVAL"
done
