#!/bin/sh
# 资源 git 仓库定时同步脚本（assets-updater 容器入口）。
#
# 运行模型：
#   - 启动后立即同步一次，之后每 PULL_INTERVAL 秒同步一次；
#   - 首次运行：clone（浅克隆）ASSETS_REPO_URL 到 REPO_DIR；
#   - 后续运行：fetch + reset --hard FETCH_HEAD + clean，保证与远端完全一致；
#   - 单次同步失败只记录状态、保留旧资源继续服务，脚本不退出
#     （旧数据可用总好过"更新失败导致 404 风暴"）。
#
# 前提：REPO_DIR 是与 assets-server 共享的挂载卷，本容器是唯一写入方，
#       server 侧只读挂载同一目录，因此不需要文件锁。
set -eu

REPO_DIR="${REPO_DIR:-/data/assets}"
STATE_DIR="${STATE_DIR:-/state}"
BRANCH="${ASSETS_GIT_REF:-main}"
INTERVAL="${PULL_INTERVAL:-600}"
GIT_DEPTH="${GIT_DEPTH:-1}"

# 禁止 git 交互式索要凭据：私有仓库没配 token 时应快速失败而不是挂起
export GIT_TERMINAL_PROMPT=0
export HOME="${HOME:-/tmp}"

mkdir -p "$REPO_DIR" "$STATE_DIR"
# 宿主 bind mount 的文件属主与容器内 git 用户不一致会触发 dubious ownership 检查
git config --global --add safe.directory "$REPO_DIR" 2>/dev/null || true
# 健康检查阈值：允许连续失败两次
echo $(( INTERVAL * 3 + 60 )) > "$STATE_DIR/max_age"

log() {
  printf '[%s] %s\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$*"
}

# 认证：GH_TOKEN 存在时通过 git 的 http.extraHeader 注入 Basic 认证（git >= 2.31）。
# URL 本身保持干净，token 不会进入 .git/config、FETCH_HEAD 或任何 git 错误输出。
# SSH URL 或公开仓库（未设 token）不需要处理。
prepare_git_env() {
  if [ -n "${GH_TOKEN:-}" ]; then
    case "$ASSETS_REPO_URL" in
      https://*)
        basic="$(printf 'x-access-token:%s' "$GH_TOKEN" | base64 | tr -d '\n')"
        export GIT_CONFIG_COUNT=1
        export GIT_CONFIG_KEY_0="http.${ASSETS_REPO_URL}.extraHeader"
        export GIT_CONFIG_VALUE_0="Basic $basic"
        ;;
    esac
  fi
}

depth_args=""
[ "$GIT_DEPTH" != "0" ] && depth_args="--depth $GIT_DEPTH"

sync_once() {
  if [ ! -d "$REPO_DIR/.git" ]; then
    if [ -n "$(ls -A "$REPO_DIR" 2>/dev/null)" ]; then
      # 挂载了含无关文件的目录属于配置错误，重试也不会成功：
      # 直接退出（而非进入循环空转），让容器状态明确暴露问题
      log "错误：$REPO_DIR 非空且不是 git 仓库，无法自动初始化，请检查 ASSETS_HOST_DIR 挂载"
      exit 1
    fi
    log "首次同步：clone $ASSETS_REPO_URL#$BRANCH"
    git clone --quiet --branch "$BRANCH" $depth_args "$ASSETS_REPO_URL" "$REPO_DIR"
  else
    git -C "$REPO_DIR" fetch --quiet $depth_args "$ASSETS_REPO_URL" "$BRANCH"
    git -C "$REPO_DIR" reset --hard --quiet FETCH_HEAD
    git -C "$REPO_DIR" clean -qfdx
  fi
}

prepare_git_env

while true; do
  if sync_once; then
    date +%s > "$STATE_DIR/last_success"
    rm -f "$STATE_DIR/last_error"
    head="$(git -C "$REPO_DIR" rev-parse --short HEAD)"
    printf '%s' "$head" > "$STATE_DIR/version"
    log "同步完成 @ $head"
  else
    date +%s > "$STATE_DIR/last_error"
    log "同步失败，保留现有资源继续服务"
  fi
  sleep "$INTERVAL"
done
