"""宿主侧采集与出报入口：盘口时序 + 赛程赛果 + 比分直播，写 matlas/data/。

容器内访问体彩接口 webapi.sporttery.cn 一律 HTTP 567（出口 IP 被拒），
故这几个脚本由宿主计划任务调度（走 127.0.0.1:65053 代理）。
全玩法赔率仍由 scripts/fetch_odds_full.py 单独任务采集。

采完顺带判一次「数据版本」：赔率/赛程/赛果变了且距上次出报超过冷却时间，
就跑引擎 → 导入 → 构建发布（冷却默认 1 小时，MATLAS_VERSION_COOLDOWN 可改）。

用法：python scripts/collect_lottery.py [--only ticks|fixtures|live]
      python scripts/collect_lottery.py --version     # 只判版本并出报
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLLECTORS = ROOT / "scripts" / "collectors"
PY = Path(sys.executable)
# 计划任务经 pythonw 运行（无控制台），子进程若不显式隐藏会各自弹出黑窗
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
TASKS = {
    "ticks": ("盘口时序", "_fetch_odds_ticks.py"),
    "fixtures": ("赛程赛果", "_fetch_fixtures.py"),
    "live": ("比分直播", "_fetch_live_scores.py"),
    "fm_live": ("非竞彩比分", "_fetch_fotmob_live.py"),
}


def run(key: str) -> bool:
    label, name = TASKS[key]
    path = COLLECTORS / name
    if not path.exists():
        print(f"[lottery] 脚本缺失 {path}")
        return False
    try:
        p = subprocess.run(
            [str(PY), str(path)], cwd=str(ROOT), timeout=180,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            creationflags=_NO_WINDOW,
        )
        out = (p.stdout or b"").decode("utf-8", errors="replace").strip()
        tail = out.splitlines()[-1:] or [""]
        print(f"[lottery] {label}: exit={p.returncode} {tail[0][:120]}")
        return p.returncode == 0
    except subprocess.TimeoutExpired:
        print(f"[lottery] {label}: 超时")
        return False
    except Exception as e:  # noqa: BLE001
        print(f"[lottery] {label}: 异常 {type(e).__name__}: {e}")
        return False


STATE = ROOT / "data" / ".version_state.json"
COOLDOWN = int(os.environ.get("MATLAS_VERSION_COOLDOWN", "1800"))


def _stamp() -> str:
    parts = []
    for name in ("odds_full.json", "fixtures.json", "results_data.json", "odds_ticks.json"):
        f = ROOT / "data" / name
        try:
            parts.append(f"{name}:{int(f.stat().st_mtime)}")
        except OSError:
            parts.append(f"{name}:0")
    return "|".join(parts)


def _results_mtime() -> str:
    try:
        return str(int((ROOT / "data" / "results_data.json").stat().st_mtime))
    except OSError:
        return "0"


def _bash() -> str:
    """Windows 上 python 里的 "bash" 可能是 WSL，优先用 Git 自带 bash。"""
    import shutil
    candidates = [r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files (x86)\Git\bin\bash.exe"]
    # Git 不一定装在 C:\Program Files；本机实际在 D:\Git。从 git 命令反推安装根目录，
    # 否则会落到 C:\Windows\System32\bash.exe(WSL)，publish.sh 永远报 /bin/bash 不存在。
    git = shutil.which("git")
    if git:
        root = os.path.dirname(os.path.dirname(git))
        candidates = [os.path.join(root, "bin", "bash.exe"), os.path.join(root, "usr", "bin", "bash.exe")] + candidates
    for c in candidates:
        if os.path.exists(c):
            return c
    which = shutil.which("bash") or ""
    if which and "system32\\bash.exe" not in which.lower() and "windowsapps\\bash.exe" not in which.lower():
        return which
    return ""


def version_due() -> bool:
    import json
    import time
    try:
        st = json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        st = {}
    # 全站自动发布独立于分钟采集任务运行；期间不重复跑引擎/导入，也绝不阻塞实时比分采集。
    if (ROOT / "data" / ".auto_publish.lock").exists():
        return False
    if _stamp() == st.get("stamp"):
        return False
    if time.time() - float(st.get("at") or 0) < COOLDOWN:
        return False
    # 窗口外（当天已无未开球比赛）只放行赛果变动，避免当天最后几场
    # 赛果拖到下一个比赛日才入静态。
    try:
        sys.path.insert(0, str(ROOT))
        from matlas.clock import phase
        if not phase()["active"] and _results_mtime() == st.get("results"):
            return False
    except Exception:  # noqa: BLE001
        pass
    return True


def run_version() -> bool:
    import json
    import time
    import datetime as dt
    log_path = ROOT / "data" / "collect_lottery.log"
    def vlog(msg: str) -> None:
        try:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}\n")
        except OSError:
            pass
    env = os.environ.copy()
    env["PY"] = str(PY)
    env["PATH"] = str(PY.parent) + os.pathsep + env.get("PATH", "")
    # pythonw/计划任务没有控制台，默认 cp936 无法打印引擎校准日志里的 ✅/emoji，会 UnicodeEncodeError 退出。
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    # 发布可能持续二十多分钟；记录「开始构建前」的版本指纹。期间如果又有终场/赔率变化，
    # 结束后不能把新指纹当作已发布，否则那些变化会被静默吞掉。
    run_stamp = _stamp()
    run_results = _results_mtime()
    steps = [
        ("引擎", [str(PY), "-m", "matlas.engine.run"]),
        ("导入", [str(PY), "import_data.py"]),
        ("评分注入", [str(PY), "-m", "matlas.enrich_squads"]),
    ]
    for label, cmd in steps:
        t0 = time.time()
        try:
            p = subprocess.run(cmd, cwd=str(ROOT), timeout=4200,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               creationflags=_NO_WINDOW, env=env)
        except subprocess.TimeoutExpired:
            vlog(f"[version] {label}: 超时")
            print(f"[version] {label}: 超时")
            return False
        out = (p.stdout or b"").decode("utf-8", errors="replace").strip()
        tail = (out.splitlines() or [""])[-1]
        if p.returncode != 0:
            vlog(f"[version] {label} 失败（exit={p.returncode}）: {out[-500:]}")
            print(f"[version] {label} 失败（exit={p.returncode}）: {out[-200:]}")
            return False
        vlog(f"[version] {label} 完成（{time.time() - t0:.0f}s）: {tail[:160]}")
        print(f"[version] {label} 完成（{time.time() - t0:.0f}s）: {tail[:100]}")
    # 全量构建+Next+GH+CF约一小时，不能在本每分钟任务进程里同步等待；否则实时比分/赛程的分钟采集会被饿死。
    # 触发无触发器的独立计划任务 matlas-auto-publish（pythonw隐藏）。成功后由 auto_publish 自己写回开始指纹。
    try:
        trig = subprocess.run(["schtasks.exe", "/Run", "/TN", "matlas-auto-publish"],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30,
                              creationflags=_NO_WINDOW)
        if trig.returncode != 0:
            out = (trig.stdout or b"").decode("utf-8", "replace").strip()
            vlog(f"[version] 触发独立自动发布失败 exit={trig.returncode}: {out[-200:]}")
            return False
        vlog(f"[version] 已触发独立全站自动发布任务（开始指纹 {run_stamp}）")
        return True
    except Exception as ex:  # noqa: BLE001
        vlog(f"[version] 触发独立自动发布异常: {type(ex).__name__}: {ex}")
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description="matlas 宿主体彩源采集")
    ap.add_argument("--only", choices=list(TASKS) + ["all"], default="all")
    ap.add_argument("--version", action="store_true", help="只判数据版本并出报")
    args = ap.parse_args()
    if args.version:
        return 0 if (version_due() and run_version()) else 1
    keys = list(TASKS) if args.only == "all" else [args.only]
    ok = 0
    for k in keys:
        if run(k):
            ok += 1
    # 赛程更新后重建当日对阵上下文，供容器侧网页源脚本读取
    if "fixtures" in keys:
        run_ctx = subprocess.run(
            [str(PY), str(COLLECTORS / "make_today_context.py")],
            cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            creationflags=_NO_WINDOW,
        )
        print("[lottery] 上下文: " + (run_ctx.stdout or b"").decode("utf-8", errors="replace").strip()[-120:])
    if args.only == "all" and version_due():
        run_version()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
