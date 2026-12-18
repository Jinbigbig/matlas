"""本地云采集器：常驻循环，按比赛时钟调度 matlas 自己的采集与出报。

定位：这台机器是「本地云」——采集、计算、服务都在本机闭环，不读 jinbet。
节奏不写死：matlas/clock.py 按当日赛程算档位（warm/hot/live/post/idle/sleep），
循环间隔跟着档位变；慢任务在活跃窗口内按 TTL 跑，出报只在数据版本变化时跑。
体彩源（盘口/赛程/全玩法赔率）因容器内 HTTP 567 走宿主侧 collect_lottery.py 任务。
每个脚本独立进程 + 超时 + 异常隔离，单个失败不影响其它；单点运行锁防多开。

用法：
  python cloud_collector.py            # 常驻循环
  python cloud_collector.py --once     # 每类跑一次即退出（自检/手工补采）
  python cloud_collector.py --only odds_ticks   # 只跑某一类一次
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COLLECTORS = ROOT / "scripts" / "collectors"
PY = Path(sys.executable)
LOCK = ROOT / "data" / ".cloud_collector.lock"
LOG = ROOT / "data" / "cloud_collector.log"
SYNC_AFTER_RUN = os.environ.get("MATLAS_SYNC_AFTER_RUN", "1") not in ("0", "false", "no")
# 容器内 PID 命名空间隔离：主进程恒为 1，文件锁会误判"已在运行"。
# Compose 已保证单实例，容器模式跳过文件锁；宿主直跑仍保留。
SKIP_LOCK = os.environ.get("MATLAS_SKIP_LOCK", "0") not in ("0", "false", "no")
SQUADS_MARK = ROOT / "data" / ".squads_day"
_sync_pending = False

# 频率分层（秒）：脚本按数据变化速度分组，避免高频抓冷数据。
# 体彩源（盘口时序/赛程赛果/全玩法赔率）容器出口被 HTTP 567 拒，走宿主侧
# collect_lottery.py 任务；这里只调度公开网页源与对阵上下文生成。
# 每个循环都要跑：当日对阵上下文（其它脚本据此取编号）
TICK_TASKS: list[tuple[str, str]] = [("对阵上下文", "_context")]

# 活跃窗口内按 TTL 跑：网页源（体彩接口在容器内被拒，由宿主任务承担）
TASKS: dict[int, list[tuple[str, str]]] = {
    600: [
        ("赛果落库", "ingest_finished_results.py"),
    ],
    1800: [
        ("天气", "_fetch_weather.py"),
        ("赛前情报", "_fetch_intel.py"),
        ("首发阵容", "_fetch_lineups.py"),
        ("比赛时间", "_fetch_match_times.py"),
    ],
    3600: [
        ("伤停", "_fetch_injuries.py"),
        ("伤停补充", "_fetch_injuries_extra.py"),
        ("港马会", "_fetch_hkjc.py"),
        ("红彩", "_fetch_hongcai.py"),
        ("裁判", "_fetch_referee.py"),
        ("体彩积分榜", "_fetch_sporttery_standings.py"),
        ("联赛资料", "_fetch_league_data.py"),
        ("世界杯赛果", "_fetch_worldcup.py"),  # ESPN fifa.world：赛后重算积分榜/淘汰赛树
        ("单场赛后详情", "_fetch_match_details.py"),  # ESPN summary：阵容/技术统计/实况事件
        ("FotMob赛后数据", "_fetch_fotmob_details.py"),  # FotMob 官方：xG/势头/评分/站位/裁判/解析/射门坐标
        ("FotMob球员头像", "_fetch_fotmob_players.py"),  # 真人头像：按新采到的球员 id 增量下载（幂等）
        ("FotMob联赛专题", "_fetch_fotmob_leagues.py"),  # 联赛页 6 板块：积分榜五维/射手评分助攻榜/统计/转会/赛季（含离线队徽）
        ("FotMob联赛赛程", "_fetch_fotmob_fixtures.py"),  # 各联赛整季赛程与赛果（联赛页近5场/下一场、比赛列表非竞彩赛果）
        ("ESPN全联赛积分", "_fetch_espn_standings.py"),  # 赛果驱动的积分榜，覆盖中小联赛
    ],
}

# 单脚本超时（秒）：留足慢脚本余量，卡死则杀掉继续。
TIMEOUT = 180


def _mark_sync() -> None:
    """标记本轮有采集写入，稍后统一入库，避免每个脚本各连一次库。"""
    global _sync_pending
    if SYNC_AFTER_RUN:
        _sync_pending = True


def _flush_sync() -> None:
    """把变化的 JSON 增量写进 PostgreSQL；失败不影响采集循环。"""
    global _sync_pending
    if not _sync_pending:
        return
    _sync_pending = False
    try:
        import db_sync
        result = db_sync.sync_once()
        if result.get("written"):
            log(f"入库 {result['written']} 项（ PostgreSQL ）")
    except Exception as e:  # noqa: BLE001
        log(f"入库跳过：{type(e).__name__}: {e}")


def log(msg: str) -> None:
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{stamp}] {msg}"
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        print(line.encode("gbk", errors="replace").decode("gbk"), flush=True)
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass



def child_env() -> dict:
    """子进程环境：显式把仓库根加入 PYTHONPATH，避免容器内 -m matlas.* 找不到包
    （2026-12-17 实测容器里 python -m matlas.engine.run / fetch_squads 均
    ModuleNotFoundError: No module named 'matlas'，导致当日预测/报告一直为空）。"""
    env = os.environ.copy()
    pp = env.get("PYTHONPATH")
    root = str(ROOT)
    env["PYTHONPATH"] = root + (os.pathsep + pp if pp else "")
    return env

def run_task(label: str, script: str) -> None:
    # 大部分脚本在 scripts/collectors/；少数（赛果落库）在仓库根目录。
    name = "make_today_context.py" if script == "_context" else script
    path = COLLECTORS / name
    if not path.exists() and (ROOT / name).exists():
        path = ROOT / name
    if not path.exists():
        log(f"跳过 {label}：脚本不存在 {path}")
        return
    t0 = time.time()
    env = child_env()
    try:
        p = subprocess.run(
            [str(PY), str(path)], cwd=str(ROOT), timeout=TIMEOUT,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
        )
        secs = time.time() - t0
        out = (p.stdout or b"").decode("utf-8", errors="replace").strip()
        if p.returncode == 0:
            tail = out.splitlines()[-1:] or [""]
            log(f"完成 {label}（{secs:.0f}s）：{tail[0][:120]}")
            _mark_sync()
        else:
            log(f"失败 {label}（{secs:.0f}s，exit={p.returncode}）：{out[-200:]}")
    except subprocess.TimeoutExpired:
        log(f"超时 {label}（>{TIMEOUT}s），已终止")
    except Exception as e:  # noqa: BLE001
        log(f"异常 {label}：{type(e).__name__}: {e}")


def acquire_lock() -> bool:
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    if LOCK.exists():
        try:
            pid = int(LOCK.read_text(encoding="utf-8").strip())
            import os
            if os.name == "nt":
                out = subprocess.run(
                    ["tasklist", "/FI", f"PID eq {pid}"],
                    capture_output=True, text=True, timeout=5,
                ).stdout
                if str(pid) in out:
                    return False
            elif Path(f"/proc/{pid}").exists():
                return False
        except (ValueError, OSError, subprocess.SubprocessError):
            pass
    LOCK.write_text(str(__import__("os").getpid()), encoding="utf-8")
    return True


def release_lock() -> None:
    try:
        LOCK.unlink(missing_ok=True)
    except OSError:
        pass


def once(only: str | None = None) -> None:
    if only:
        for group in TASKS.values():
            for label, script in group:
                if only in script or only == label:
                    run_task(label, script)
        return
    for label, script in TICK_TASKS:
        run_task(label, script)
    for interval in sorted(TASKS):
        for label, script in TASKS[interval]:
            run_task(label, script)
    _flush_sync()


def _bash() -> str:
    """Windows 上 python 里的 "bash" 可能是 WSL，优先用 Git 自带 bash。"""
    import shutil
    for c in (r"C://Program Files//Git//bin//bash.exe", r"C://Program Files (x86)//Git//bin//bash.exe"):
        if os.path.exists(c):
            return c
    return shutil.which("bash") or "bash"


def run_version() -> None:
    """数据版本任务：引擎 → 导入 → 评分注入 → 构建发布。只在有数据变化时被调用。"""
    env = child_env()
    steps = [
        ("引擎", [str(PY), "-m", "matlas.engine.run"]),
        ("导入", [str(PY), "import_data.py"]),
        # 评分注入必须在导入之后：导入会重写 day JSON，先注入会被抹掉
        ("评分注入", [str(PY), "-m", "matlas.enrich_squads"]),
    ]
    # 发布需要 git：容器镜像没装，产物由宿主的 collect_lottery 统一构建发布。
    if (os.environ.get("MATLAS_PUBLISH", "1") not in ("0", "false", "no")
            and shutil.which("git")):
        steps.append(("发布", [_bash(), "publish.sh"]))
    for label, cmd in steps:
        t0 = time.time()
        try:
            p = subprocess.run(cmd, cwd=str(ROOT), timeout=900, env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        except subprocess.TimeoutExpired:
            log(f"版本任务超时 {label}")
            return
        out = (p.stdout or b"").decode("utf-8", errors="replace").strip()
        tail = (out.splitlines()[-1:] or [""])[0]
        if p.returncode != 0:
            log(f"版本任务失败 {label}（exit={p.returncode}）：{out[-200:]}")
            return
        log(f"版本任务 {label} 完成（{time.time() - t0:.0f}s）：{tail[:100]}")
        if label == "引擎":
            _mark_sync()


def _version_stamp() -> str:
    """数据指纹：当日赔率与赛程的 mtime，变了才重算。"""
    parts = []
    for name in ("odds_full.json", "fixtures.json", "results_data.json"):
        p = ROOT / "data" / name
        try:
            parts.append(f"{name}:{int(p.stat().st_mtime)}")
        except OSError:
            parts.append(f"{name}:0")
    return "|".join(parts)


def _results_stamp() -> str:
    """赛果库指纹：窗口外只认它，避免夜间赛果长期停在静态页外。"""
    try:
        return str(int((ROOT / "data" / "results_data.json").stat().st_mtime))
    except OSError:
        return "0"


def maybe_fetch_squads() -> None:
    """球员评分库每日一抓：源站每天约 03:35 重算，抓过一次当天不再抓。"""
    today = dt.date.today().isoformat()
    try:
        if SQUADS_MARK.read_text(encoding="utf-8").strip() == today:
            return
    except OSError:
        pass
    t0 = time.time()
    env = child_env()
    try:
        p = subprocess.run(
            [str(PY), "-m", "matlas.fetch_squads"], cwd=str(ROOT), timeout=3600,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
        )
        out = (p.stdout or b"").decode("utf-8", errors="replace").strip()
        if p.returncode == 0:
            log(f"完成 球员评分（{time.time() - t0:.0f}s）：{(out.splitlines() or [''])[-1][:100]}")
            try:
                SQUADS_MARK.write_text(today, encoding="utf-8")
            except OSError:
                pass
            _mark_sync()
        else:
            # 部分联赛失败也会返回非 0：不写标记，下一轮重试
            log(f"部分失败 球员评分（{time.time() - t0:.0f}s）：{out[-160:]}")
    except subprocess.TimeoutExpired:
        log("超时 球员评分（>3600s），已终止")
    except Exception as e:  # noqa: BLE001
        log(f"异常 球员评分：{type(e).__name__}: {e}")


def loop() -> None:
    if not SKIP_LOCK and not acquire_lock():
        log("已有采集器在运行，退出")
        return
    log(f"本地云采集器启动：collectors={COLLECTORS}，python={PY}")
    from matlas.clock import phase as clock_phase

    next_slow = {interval: 0.0 for interval in TASKS}
    last_version = 0.0
    stamp = _version_stamp()
    last_results = _results_stamp()
    try:
        while True:
            info = clock_phase()
            now = time.time()
            for label, script in TICK_TASKS:
                run_task(label, script)

            # 慢任务：只在有比赛的活跃窗口跑，各自按 TTL
            if info["active"]:
                maybe_fetch_squads()
                for interval in sorted(TASKS):
                    if now >= next_slow[interval]:
                        for label, script in TASKS[interval]:
                            run_task(label, script)
                        next_slow[interval] = time.time() + interval

            # 版本任务：赔率/赛程/赛果变了才重算，冷却 30 分钟。
            # 窗口外（当天已无未开球比赛）只在赛果变动时补一次，
            # 让当天最后一批赛果也能入静态，不必等下一个比赛日。
            fresh = _version_stamp()
            res_fresh = _results_stamp()
            due_active = info["active"] and fresh != stamp
            due_results = res_fresh != last_results
            if (due_active or due_results) and now - last_version >= 1800:
                log(f"数据版本变化（{info['phase']}"
                    f"{'·赛果' if due_results and not due_active else ''}）→ 重算并出报")
                run_version()
                last_version = time.time()
                stamp = _version_stamp()
                last_results = _results_stamp()

            _flush_sync()
            time.sleep(max(60, int(info["interval"])))
    except KeyboardInterrupt:
        log("采集器收到中断，退出")
    finally:
        release_lock()


def main() -> None:
    ap = argparse.ArgumentParser(description="本地云采集器")
    ap.add_argument("--once", action="store_true", help="每类跑一次即退出")
    ap.add_argument("--only", help="只跑指定脚本/标签一次，如 odds_ticks")
    args = ap.parse_args()
    if args.once or args.only:
        once(args.only)
    else:
        loop()


if __name__ == "__main__":
    main()
