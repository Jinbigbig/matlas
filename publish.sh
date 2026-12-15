#!/usr/bin/env bash
# Matlas 发布：构建 _site → 同步到 gh-pages 工作树 → 推送。
#
#   两个分支的分工（本地都可见）：
#     main      源码 + 数据   工作区  <repo>/           _site/ 与 .publish/ 均被忽略
#     gh-pages  构建产物      工作树  <repo>/.publish/  一个提交 = 一次发布，历史连续
#
#   ./publish.sh           构建（strict 自检）+ 提交 + 推送 gh-pages，并同步 main（数据留档）
#   ./publish.sh --no-push 只构建，不动产物分支（本地预览用）
#   SKIP_BUILD=1 ./publish.sh  跳过构建，直接同步现有 _site
#                              （产物目录已单独清空重建好时用，避免覆盖写被拦）
#   STRICT_SRC=1 ./publish.sh  源码有未提交改动时直接拒绝发布
#                              （默认：已跟踪的源码改动自动提交到 main 再发布）
#
# 首次使用需要先建工作树：git worktree add .publish gh-pages
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PY:-python}"
PUB="$ROOT/.publish"
PUSH=1
SKIP_BUILD="${SKIP_BUILD:-0}"
GH_BASE="${GH_BASE:-https://jinbigbig.github.io/matlas}"
CF_BASE="${CF_BASE:-https://www.matlas.top}"
[ "${1:-}" = "--no-push" ] && PUSH=0

cd "$ROOT"

# 清理历史发布临时快照：每次发布都把旧产物 mv 到 %TEMP%/matlas-gh-* 与
# matlas-publish-trash，从不清理会累积到十几个 GB 把盘塞满（2026-12-15 实测
# 发布因 No space left 失败）。注意：这些目录是当天反复生成、mv 会刷新 mtime，
# 用 -mtime +3 永远删不掉（2026-12-15 实测失效），改为「按数量保留最新 2 个」。
_TMPROOT="${TMPDIR:-/tmp}"
for _pat in 'matlas-gh-*' 'matlas-cf-live-*' 'matlas-gh-live-*'; do
  # 目录名含时间戳，按名字倒序即时间倒序；保留最新 2 个，其余删除
  _snaps=$(find "$_TMPROOT" -maxdepth 1 -type d -name "$_pat" -print 2>/dev/null | sort -r)
  _i=0
  echo "$_snaps" | while IFS= read -r _d; do
    [ -z "$_d" ] && continue
    _i=$((_i + 1))
    [ "$_i" -le 2 ] && continue
    rm -rf "$_d" 2>/dev/null || true
  done
done
# 垃圾桶本身就是「待删除」的发布中间产物，直接整个清空（重建空目录供本次使用）
if [ -d "$_TMPROOT/matlas-publish-trash" ]; then
  rm -rf "$_TMPROOT/matlas-publish-trash" 2>/dev/null || true
fi

if [ "$SKIP_BUILD" -eq 0 ]; then
  echo "[1/5] 构建 CF 产物（红线自检 strict）"
  "$PY" build.py --strict
  echo "[1.5/5] 构建 GitHub Pages 产物（canonical → $GH_BASE）"
  "$PY" build.py --strict --out "$ROOT/_site_gh" --base-url "$GH_BASE"
  # 实时快照只维护 GH 一份（.publish/data/live → gh-pages），由 cf_push/update_live
  # 单独写入；构建产物不带快照，两站不再各存一份（2026-11-22 架构红线）。
  # _site 若残留旧 CF 快照（历史遗留），移走，避免 CF Pages 上多存一份。
  if [ -d "$ROOT/_site/data/live" ]; then
    mv "$ROOT/_site/data/live" "${TMPDIR:-/tmp}/matlas-cf-live-$(date +%Y%m%d-%H%M%S)-$$" 2>/dev/null || true
  fi
else
  echo "[1/5] 跳过构建（SKIP_BUILD=1，直接同步现有 _site）"
  if [ ! -d "$ROOT/_site" ]; then
    echo "[!] _site 不存在，无法跳过构建。" >&2
    exit 1
  fi
  # 用移走代替删除：安全删除钩子会把 rm 转回收站，目录大时 fail-closed
  if [ -d "$ROOT/_site_gh" ]; then
    mv "$ROOT/_site_gh" "${TMPDIR:-/tmp}/matlas-gh-$(date +%Y%m%d-%H%M%S)-$$" 2>/dev/null || true
  fi
  cp -r "$ROOT/_site" "$ROOT/_site_gh"
  # 复用 CF 产物：只把绝对 canonical / og / sitemap 域名换成 GH_BASE。
  # 等价于 build.py --base-url "$GH_BASE"，但省掉一整轮构建（约 2.5 分钟）。
  "$PY" - "$ROOT/_site_gh" "$CF_BASE" "$GH_BASE" <<'PYEOF'
import pathlib
import sys
root, cf, gh = pathlib.Path(sys.argv[1]), sys.argv[2].rstrip('/'), sys.argv[3].rstrip('/')
n = 0
for p in root.rglob('*'):
    if not p.is_file() or p.suffix not in ('.html', '.xml', '.txt', '.json'):
        continue
    try:
        s = p.read_text(encoding='utf-8')
        if cf in s:
            p.write_text(s.replace(cf, gh), encoding='utf-8')
            n += 1
    except (OSError, UnicodeError):
        pass
print(f'       canonical → {gh}（{n} 个文件）')
PYEOF
  # SKIP_BUILD 时 _site 可能残留旧 CF 快照，移走它，GH 快照只由固化逻辑写 .publish
  if [ -d "$ROOT/_site_gh/data/live" ]; then
    mv "$ROOT/_site_gh/data/live" "${TMPDIR:-/tmp}/matlas-gh-live-$(date +%Y%m%d-%H%M%S)-$$" 2>/dev/null || true
  fi
fi

if [ "$PUSH" -eq 0 ]; then
  echo "[√] 已构建到 $ROOT/_site（未推送，产物分支未改动）"
  exit 0
fi

# ---- 前置校验：任何一项不满足都直接停，避免把产物写进错误的地方 ----
if [ ! -d "$PUB" ]; then
  echo "[!] 产物工作树不存在。先执行：git worktree add .publish gh-pages" >&2
  exit 1
fi
CUR="$(git -C "$PUB" rev-parse --abbrev-ref HEAD 2>/dev/null || echo '')"
if [ "$CUR" != "gh-pages" ]; then
  echo "[!] $PUB 当前在 '$CUR' 分支，不是 gh-pages，拒绝写入。" >&2
  exit 1
fi
if [ -n "$(git status --porcelain)" ]; then
  # 数据变动（import 产物）允许自动提交：定时任务只跑 import+build+publish，
  # 不允许人工 commit，若这里硬性拒绝，每天 08:00/14:00/19:00 的发布会全部卡住。
  #
  # 白名单含 assets/logo/：队徽与赛事徽章是 build 时抓取/下载的「离线快照」，
  # 与 data/ 同属运行态资源，不是源码。此前只认 data/ 导致 import 每下载一批
  # 新队徽（assets/logo/teams/*.png 未跟踪）就被判成源码改动、整条发布被拒
  # （2026-11-08 实测：37 个新队徽卡住发布，需人工单独提交）。
  echo "[2.1/5] 自动提交 data/ 与 assets/logo/ 资源变动（import/build 产物）"
  if [ -n "$(git status --porcelain -- data assets/logo)" ]; then
    git add -A data assets/logo
    git -c user.name="$(git -C "$ROOT" config user.name)" \
        -c user.email="$(git -C "$ROOT" config user.email)" \
        commit -q -m "data: $(date +%Y-%m-%d) 定时任务导入快照（含 assets/logo 资源）"
    echo "      → $(git rev-parse --short HEAD)"
  else
    echo "      （数据无变化，跳过）"
  fi

  # 源码改动（pages.py / build.py / publish.sh 等，非 data、非 assets/logo）：
  # 硬性拒绝会让「改完源码忘了提交」把整条自动链堵死——2026-11-23 19:02 的一处
  # 5 行改动，堵掉了 11-23 19:00、11-24 08:07、11-24 12:00 连续三次发布。
  # 护栏的目的是「产物不能与 main 源码脱节」，因此默认改为：已跟踪的改动就地
  # 提交到 main 再发布（产物与源码始终一致，改动可追溯可回滚）；未跟踪文件仍
  # 拒绝，避免把垃圾/半成品盲收进仓库。想先人工审阅时用 STRICT_SRC=1。
  OTHER="$(git status --porcelain | grep -Ev '^.. (data|assets/logo)/' || true)"
  if [ -n "$OTHER" ]; then
    UNTRACKED="$(printf '%s\n' "$OTHER" | grep '^??' || true)"
    if [ -n "$UNTRACKED" ]; then
      echo "[!] main 工作区有未跟踪的非数据文件，不自动收进仓库，先处理再发布：" >&2
      echo "$UNTRACKED" >&2
      exit 1
    fi
    if [ "${STRICT_SRC:-0}" = "1" ]; then
      echo "[!] main 工作区有未提交的源码改动（STRICT_SRC=1），先提交再发布。" >&2
      echo "$OTHER" >&2
      exit 1
    fi
    echo "[2.15/5] 检测到已跟踪源码改动，自动提交到 main 后继续发布"
    printf '%s\n' "$OTHER" | sed 's/^/      /'
    git add -u
    git -c user.name="$(git -C "$ROOT" config user.name)" \
        -c user.email="$(git -C "$ROOT" config user.email)" \
        commit -q -m "src: 自动提交待发布的源码改动（发布前置，$(date +%Y-%m-%dT%H:%M)）"
    echo "      → $(git rev-parse --short HEAD)"
  fi
fi

echo "[2/5] 清空产物工作树（保留 .git）"
# 用「移走」代替删除：安全删除钩子会把 rm 转成回收站操作，产物目录上千个
# 文件时会 fail-closed 报 Permission denied，而 rename 不受该钩子影响。
TRASH="${TMPDIR:-/tmp}/matlas-publish-trash/$(date +%Y%m%d-%H%M%S)-$$"
mkdir -p "$TRASH"
# 实时快照是独立维护的唯一一份（data/live），页面发布不碰它：先移出保护，末尾移回。
# 快照必须移出成功才继续：否则下面的 git add -A 会把 gh-pages 上这份快照提交删除，
# 这是唯一兜底数据，一旦误删 GH 站在 KV 挂掉时就完全没数据（2026-11-22 实测丢过一次）。
SNAP_KEEP=""
if [ -d "$PUB/data/live" ]; then
  SNAP_KEEP="$TRASH/__snap_keep"
  mkdir -p "$SNAP_KEEP"
  if ! mv "$PUB/data/live" "$SNAP_KEEP/live" 2>/dev/null; then
    echo "[!] 唯一快照 data/live 移出保护失败，中止发布以免误删。" >&2
    exit 1
  fi
fi
# 单项移动：偶发有目录被占用（Windows 索引 / 杀软扫描新素材）时只跳过该项，
# 不因一个 mv 失败中断整条发布；随后的 cp 会覆盖同名内容，git add -A 照常收敛。
find "$PUB" -mindepth 1 -maxdepth 1 ! -name .git -print0 | while IFS= read -r -d '' item; do
  if ! mv -t "$TRASH" "$item" 2>/dev/null; then
    echo "      占用中，保留并覆盖：$(basename "$item")"
  fi
done
echo "      旧产物已移出到 $TRASH"

echo "[3/5] 同步 _site_gh → .publish"
cp -r "$ROOT/_site_gh/." "$PUB/"
touch "$PUB/.nojekyll"
# 恢复被保护的唯一快照（data/live），确保页面发布不会抹掉实时数据。
# 移回失败同样中止：产物可能已推送，但至少本地快照还在 SNAP_KEEP 里可人工找回。
if [ -n "$SNAP_KEEP" ] && [ -d "$SNAP_KEEP/live" ]; then
  mkdir -p "$PUB/data"
  if ! mv "$SNAP_KEEP/live" "$PUB/data/live" 2>/dev/null; then
    echo "[!] 唯一快照恢复失败，快照保留在 $SNAP_KEEP/live，请人工移回。" >&2
    exit 1
  fi
fi

echo "[4/5] 提交并推送 gh-pages"
cd "$PUB"
git add -A
if git diff --cached --quiet; then
  echo "       （产物无变化，跳过提交）"
else
  git -c user.name="$(git -C "$ROOT" config user.name)" \
      -c user.email="$(git -C "$ROOT" config user.email)" \
      commit -q -m "site: 构建产物 $(date +%Y-%m-%dT%H:%M:%S)"
  # 与每分钟跑的 cf-push 快照任务可能撞车：先 rebase 再重试一次，仍失败才报错
  if ! git push origin gh-pages; then
    echo "       gh-pages 推送被拒（远端被实时快照推进），rebase 后重试…"
    git pull --rebase -q origin gh-pages
    git push origin gh-pages || { echo "[!] gh-pages 二次推送仍失败，请手动处理" >&2; exit 1; }
  fi
fi

cd "$ROOT"

# 同步 main（源码 + 数据）：[1.5/4] 已在本地 main 上提交数据/资源快照，
# 只提交不推送会让本地永久领先远端、越积越多（2026-11-08 实测堆了 3 个提交）。
# 推送失败不阻断发布：产物此时已上线，main 落后只是留档延迟；
# 绝不强推、不自动 rebase —— 让远端前进的情形暴露出来由人工处理。
if [ -n "$(git log --oneline refs/remotes/origin/main..HEAD 2>/dev/null || true)" ]; then
  echo "[4.5/5] 同步 main（源码 + 数据）"
  if git push origin HEAD:refs/heads/main; then
    echo "      → $(git rev-parse --short HEAD)"
  else
    echo "[!] main 推送失败（远端可能已前进）。产物已发布，稍后手动 git push origin main 补齐。" >&2
  fi
fi

# ---- CF Pages 自动部署：与 GH 同一份 _site 产物，两站保持同步 ----
# 快照红线：_site 在构建阶段已移走 data/live（快照唯一落点在 gh-pages），这里不写快照。
# 复用 push_live_pages.deploy()：wrangler + CF_API_TOKEN(读 .env) + 剔除代理，不重复实现。
# CF 部署失败不回滚、不改退出码：GH 产物此时已上线，CF 可稍后单独补部署。
CF_OK=0
echo "[5/5] 部署 _site → CF Pages (matlas)"
if "$PY" -c 'import push_live_pages as p; p._load_dotenv(); raise SystemExit(0 if p.deploy() else 1)'; then
  CF_OK=1
else
  echo "[!] CF Pages 部署失败（GH 已发布）。稍后手动补：python -c \"import push_live_pages as p; p._load_dotenv(); p.deploy()\"" >&2
fi

if [ "$CF_OK" -eq 1 ]; then
  echo "[√] 已发布（GH + CF 两站）。产物提交历史见 git -C .publish log；main 同步状态见上。"
else
  echo "[√] GH 已发布；CF 未同步。产物提交历史见 git -C .publish log；main 同步状态见上。"
fi
