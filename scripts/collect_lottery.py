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
    "fm_teams": ("球队详情缓存", "_fetch_fotmob_teams.py"),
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
    for c in (r"C://Program Files//Git//bin//bash.exe", r"C://Program Files (x86)//Git//bin//bash.exe"):
        if os.path.exists(c):
            return c
    return shutil.which("bash") or "bash"


def version_due() -> bool:
    import json
    import time
    try:
        st = json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        st = {}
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
    steps = [
        ("引擎", [str(PY), "-m", "matlas.engine.run"]),
        ("导入", [str(PY), "import_data.py"]),
        ("发布", [_bash(), "publish.sh"]),
    ]
    for label, cmd in steps:
        t0 = time.time()
        try:
            p = subprocess.run(cmd, cwd=str(ROOT), timeout=1800,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               creationflags=_NO_WINDOW)
        except subprocess.TimeoutExpired:
            print(f"[version] {label}: 超时")
            return False
        out = (p.stdout or b"").decode("utf-8", errors="replace").strip()
        tail = (out.splitlines() or [""])[-1]
        if p.returncode != 0:
            print(f"[version] {label} 失败（exit={p.returncode}）: {out[-200:]}")
            return False
        print(f"[version] {label} 完成（{time.time() - t0:.0f}s）: {tail[:100]}")
    STATE.write_text(json.dumps({"stamp": _stamp(), "results": _results_mtime(),
                                 "at": time.time()}, ensure_ascii=False),
                     encoding="utf-8")
    return True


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
