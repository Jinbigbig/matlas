"""Matlas 实时数据 → Cloudflare KV 推送器（方案 A 本地侧）。

把 live_server.live_for() 生成的数据推到 CF KV，供边缘 Worker 读取。
数据逻辑与本地 API 完全共用（同一份 live_for），只是出口从 HTTP 换成 KV。

用法：
    python cf_push.py --once         推一次（定时任务 / 手工）
    python cf_push.py --loop         常驻循环，每 PUSH_INTERVAL 秒推一次
    python cf_push.py --date 2026-11-21 --once   只推指定日期

凭证取自 .env：CF_ACCOUNT_ID / CF_API_TOKEN / CF_KV_NAMESPACE_ID。
走 CF REST API（Writes KV），单次请求约 1-3 秒，与隧道回源无关。
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import live_server  # noqa: E402

CF_API = "https://api.cloudflare.com/client/v4"

# CF 免费版 KV 每日写入上限 1000 次，留出较多余量给账户内其它操作。
DAILY_BUDGET = 800
# 注意：KV 的 full/light 不再按固定时间无条件回刷。免费额度下「3天×2份 + index」
# 每10分钟重写一次就是 7×144=1008 写/天，必然撞1000上限；赔率/时间的常规刷新由
# push_gh_snapshot 每360秒写 GH 静态快照负责，KV 只在比分/状态等核心指纹变化时写。
# 参与「是否推送」判定的字段：只有比分与状态变化才触发写入。
CORE_FIELDS = ("match_id", "status", "score", "half", "goals")
# 赔率类字段不进核心指纹：它们每分钟都在动，若参与判定会瞬间耗尽配额。
SKIP_FIELDS = {"updated", "odds", "odds_ticks", "trend_html", "odds_full"}

STATE_FILE = ROOT / "data" / ".cf_push_state.json"
GIT_PUBLISH_LOCK = ROOT / "data" / ".git_publish.lock"
PUB = ROOT / ".publish"

# 静态快照唯一落点：GH 站那份（.publish → gh-pages）。CF 站靠 KV，
# KV 不可达时前端跨域读 GH 静态兜底，两站不再各存一份（2026-11-22 架构红线）。
SNAP_DIR = PUB / "data" / "live"


class Quota(Exception):
    """当日写入预算或 CF 配额用尽，本轮必须停下。"""


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _load_dotenv() -> None:
    """读项目 .env 的 KEY=VALUE（不覆盖已有环境变量）。"""
    p = ROOT / ".env"
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def _kv_write(key: str, obj) -> bool:
    """PUT 一个 JSON 值到 CF KV。返回是否成功；配额用尽抛 Quota。"""
    account = _env("CF_ACCOUNT_ID")
    token = _env("CF_API_TOKEN")
    ns = _env("CF_KV_NAMESPACE_ID")
    if not (account and token and ns):
        print("[push] 缺少 CF_ACCOUNT_ID / CF_API_TOKEN / CF_KV_NAMESPACE_ID", file=sys.stderr)
        return False
    body = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    url = f"{CF_API}/accounts/{account}/storage/kv/namespaces/{ns}/values/{urllib.parse.quote(key, safe='/')}"
    req = urllib.request.Request(
        url,
        data=body,
        method="PUT",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return 200 <= resp.status < 300
    except urllib.error.HTTPError as ex:
        if ex.code == 429:
            raise Quota("CF KV 写入额度已用尽（429）") from ex
        print(f"[push] KV 写入失败 {key}: HTTP {ex.code}", file=sys.stderr)
        return False
    except Exception as ex:  # noqa: BLE001
        print(f"[push] KV 写入失败 {key}: {ex}", file=sys.stderr)
        return False


def _utc_today() -> str:
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def _load_state() -> dict:
    """读推送状态；跨 UTC 日自动清零计数。"""
    try:
        st = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        st = {}
    if not isinstance(st, dict) or st.get("budget_date") != _utc_today():
        st = {"budget_date": _utc_today(), "writes": 0, "fp": {}, "ts": {}, "index_ts": 0}
    st.setdefault("fp", {})
    st.setdefault("ts", {})
    st.setdefault("writes", 0)
    st.setdefault("index_ts", 0)
    return st


def _save_state(st: dict) -> None:
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(
            json.dumps(st, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass


def _fingerprint(obj, *, core: bool = True) -> str:
    """内容指纹。core=True 只算比分/状态，赔率变动不参与判定。"""
    if not isinstance(obj, dict):
        return ""
    if core:
        slim = {
            "date": obj.get("date"),
            "m": [{k: m.get(k) for k in CORE_FIELDS} for m in (obj.get("matches") or [])],
        }
    else:
        slim = {k: v for k, v in obj.items() if k not in SKIP_FIELDS}
    raw = json.dumps(slim, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def push_date(date: str, st: dict) -> bool:
    """推送某日数据：只在核心指纹（比分/状态/半场/进球）变化时写 KV，不再定时重写。"""
    full = live_server.live_for(date, light=False)
    if not full:
        print(f"[push] {date} 无数据，跳过")
        return False
    light = live_server.live_for(date, light=True)
    now = int(time.time())
    ok = True
    wrote = 0
    for suffix, obj in (("live", full), ("light", light)):
        if not obj:
            continue
        key = f"{suffix}/{date}.json"
        fp = _fingerprint(obj)
        if st["fp"].get(key) == fp:
            continue
        if st["writes"] >= DAILY_BUDGET:
            raise Quota(f"已达每日写入预算 {DAILY_BUDGET}")
        if _kv_write(key, obj):
            st["fp"][key] = fp
            st["ts"][key] = now
            st["writes"] += 1
            wrote += 1
            _save_state(st)
        else:
            ok = False
    if wrote:
        print(f"[push] {date}: 完整 {len(full.get('matches', []))} 场 / 写入 {wrote} 项"
              f" / 今日累计 {st['writes']} → {'OK' if ok else 'FAIL'}")
    return ok


def push_index(st: dict, *, force: bool = False) -> bool:
    """日期列表变了才推 index.json；日期不变不写，避免白耗免费 KV 写入额度。"""
    dates = live_server.available_dates()
    idx = {"updated": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "dates": dates}
    fp = hashlib.md5(json.dumps(dates, ensure_ascii=False).encode("utf-8")).hexdigest()
    now = int(time.time())
    if not force and st["fp"].get("index.json") == fp:
        return True
    if st["writes"] >= DAILY_BUDGET:
        raise Quota(f"已达每日写入预算 {DAILY_BUDGET}")
    if _kv_write("index.json", idx):
        st["fp"]["index.json"] = fp
        st["index_ts"] = now
        st["writes"] += 1
        _save_state(st)
        print(f"[push] index（{len(dates)} 天）→ OK / 今日累计 {st['writes']}")
        return True
    print("[push] index → FAIL")
    return False


# 非终态：出现任一项说明当日赛事尚未全部结束，不固化。
_NON_FINAL = {"进行中", "未开赛", "待开赛", "未开始", "待开赛", ""}
_FINAL_DONE = {"已结束", "完场", "已完场", "待开奖"}


def _day_settled(obj: dict) -> bool:
    """当日是否全部终态：无进行中/未开赛，且至少一场已结束。"""
    ms = (obj or {}).get("matches") or []
    if not ms:
        return False
    done = 0
    for m in ms:
        s = str(m.get("status") or "")
        if s in _FINAL_DONE:
            done += 1  # 终态以 status 为准；彩源终场后 minute 仍保留 99 等值，不能据此判未结束
        elif s in _NON_FINAL or m.get("minute"):
            return False
    return done > 0


def _safe_write(path: Path, obj) -> None:
    """覆盖写产物；被安全删除钩子拦时删掉重写一次（同 matlas.config.write_text_safe）。"""
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    try:
        path.write_text(raw, encoding="utf-8")
        return
    except PermissionError:
        pass
    try:
        path.unlink()
    except Exception:  # noqa: BLE001
        pass
    path.write_text(raw, encoding="utf-8")


# 计划任务经 pythonw 运行（无控制台），子进程若不显式隐藏会各自弹出黑窗
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _git_pub(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(PUB)] + args, cwd=str(ROOT),
                          capture_output=True, text=True,
                          creationflags=_NO_WINDOW)


def window_dates(days: int) -> list[str]:
    """推送窗口：昨天起 days 天（默认 3 = 昨天/今天/明天）。

    跨夜结束的场次归属昨天，必须回写昨天那份快照；只推今天起会把
    凌晨才结束的场次永远留在开赛时的进行中状态。
    """
    base = dt.date.today() - dt.timedelta(days=1)
    return [(base + dt.timedelta(days=i)).isoformat() for i in range(days)]


def _push_gh_snapshot_body(days: int = 3, *, publish: bool = True) -> bool:
    """把实时快照写到唯一落点 GH（.publish/data/live → gh-pages），不写 CF 静态。

    无条件写入（手动 update_live 用）；是否触发由调用方判断。
    publish=False 时只写文件、不提交推送（dry-run）。
    """
    if not (PUB / ".git").exists():
        print("[snapshot] 未找到 .publish 工作树，跳过", file=sys.stderr)
        return False
    SNAP_DIR.mkdir(parents=True, exist_ok=True)
    wrote = []
    for d in window_dates(days):
        full = live_server.live_for(d, light=False)
        lght = live_server.live_for(d, light=True)
        if not full:
            continue
        _safe_write(SNAP_DIR / f"{d}.json", full)
        wrote.append(d)
        if lght:
            _safe_write(SNAP_DIR / f"light-{d}.json", lght)
    idx = {"updated": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
           "dates": live_server.available_dates()}
    _safe_write(SNAP_DIR / "index.json", idx)
    if not publish:
        print(f"[snapshot] dry-run：已写 {','.join(wrote)}，未提交推送")
        return True
    _git_pub(["add", "-A", "data/live"])
    if _git_pub(["diff", "--cached", "--quiet"]).returncode == 0:
        print("[snapshot] 快照无变化，跳过提交")
        return True
    name = _git_pub(["config", "user.name"]).stdout.strip()
    email = _git_pub(["config", "user.email"]).stdout.strip()
    msg = f"site: 实时快照 {','.join(wrote)}"
    c = _git_pub(["-c", f"user.name={name}", "-c", f"user.email={email}",
                  "commit", "-q", "-m", msg, "--only", "--", "data/live"])
    if c.returncode:
        print(f"[snapshot] 提交失败：{c.stderr.strip()[:200]}", file=sys.stderr)
        return False
    p = _git_pub(["push", "origin", "gh-pages"])
    if p.returncode:
        print(f"[snapshot] 推送失败：{p.stderr.strip()[:200]}", file=sys.stderr)
        return False
    print(f"[snapshot] 已发布 {','.join(wrote)} → gh-pages")
    return True


def push_gh_snapshot(days: int = 3, *, publish: bool = True) -> bool:
    """实时快照提交与全站发布只在改写 .publish 的短窗口互斥；长时间构建/CF上传不再挡住实时数据。"""
    if not publish:
        return _push_gh_snapshot_body(days=days, publish=False)
    fd = None
    try:
        fd = os.open(str(GIT_PUBLISH_LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, f"{os.getpid()} cf-snapshot\n".encode())
        os.close(fd)
        fd = None
    except FileExistsError:
        try:
            if time.time() - GIT_PUBLISH_LOCK.stat().st_mtime > 1800:
                GIT_PUBLISH_LOCK.unlink(missing_ok=True)
            else:
                print("[snapshot] 全站发布正在提交 Git 的短窗口，本轮快照暂缓")
                return False
        except OSError:
            return False
    except OSError:
        return False
    try:
        return _push_gh_snapshot_body(days=days, publish=True)
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        GIT_PUBLISH_LOCK.unlink(missing_ok=True)


def freeze_snapshot(st: dict) -> bool:
    """当日赛事全部终态后固化一次静态快照（每天最多一次，幂等）。"""
    today = dt.date.today().isoformat()
    if st.get("frozen") == today:
        return False
    light = live_server.live_for(today, light=True)
    if not _day_settled(light):
        return False
    ok = push_gh_snapshot(days=3)
    if ok:
        st["frozen"] = today
        _save_state(st)
    return ok


def push_all(*, only_date: str | None = None, days: int = 3) -> bool:
    """推昨天、今天、明天三天的实时数据。

    昨天必须纳入窗口：跨夜结束的场次归属昨天，凌晨补录的终态要回流到
    KV/快照，否则前端读到的还是开赛时的进行中状态。
    免费版 KV 只有 1000 写/天，更早日期与更远未来由构建产物提供，
    不重复占配额；指纹去重后每日写入仍远低于预算。
    """
    if only_date:
        targets = [only_date]
    else:
        targets = window_dates(days)
    st = _load_state()
    try:
        results = [push_date(d, st) for d in targets]
        results.append(push_index(st))
    except Quota as ex:
        print(f"[push] 停止本轮：{ex}", file=sys.stderr)
        _save_state(st)
        return False
    ok = all(results)
    # 比赛日 GH 快照节流刷新：GH 站没有 /api/live，前端只读同域静态快照，
    # 若只在当日全部终态后固化（freeze_snapshot），比赛进行中 GH 站比分
    # 永远停在开赛前。按 GH Pages 每小时构建上限约 10 次做 360s 节流；
    # 内容无变化时 push_gh_snapshot 内部会跳过提交，不占构建额度。
    if ok and not only_date:
        try:
            if time.time() - float(st.get("last_gh_snapshot") or 0) >= 360 \
                    and push_gh_snapshot(days=days):
                st["last_gh_snapshot"] = time.time()
        except Exception as ex:  # noqa: BLE001
            print(f"[gh-snapshot] 本轮异常：{ex}", file=sys.stderr)
    # 当日赛事全部终态后固化一次唯一静态快照（GH 那份）。失败只告警，不影响 KV 推送结果。
    if ok and not only_date:
        try:
            freeze_snapshot(st)
        except Exception as ex:  # noqa: BLE001
            print(f"[freeze] 本轮异常：{ex}", file=sys.stderr)
    _save_state(st)
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description="Matlas 实时数据推送到 Cloudflare KV")
    ap.add_argument("--once", action="store_true", help="推一次后退出")
    ap.add_argument("--loop", action="store_true", help="常驻循环推送")
    ap.add_argument("--date", help="只推指定日期 YYYY-MM-DD")
    ap.add_argument("--interval", type=int, default=int(_env("PUSH_INTERVAL", "60")), help="循环间隔秒（默认 60）")
    ap.add_argument("--days", type=int, default=3, help="推送昨天起 N 天（默认 3：昨天/今天/明天）")
    args = ap.parse_args()

    _load_dotenv()

    if args.loop:
        print(f"[push] 常驻模式，每 {args.interval}s 推送一次")
        while True:
            try:
                push_all(only_date=args.date, days=args.days)
            except Exception as ex:  # noqa: BLE001
                print(f"[push] 本轮异常: {ex}", file=sys.stderr)
            time.sleep(args.interval)
        return 0

    ok = push_all(only_date=args.date, days=args.days)
    print(f"[push] {'完成' if ok else '存在失败项'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
