#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""低频 Git 维护：把自动发布产生的松散对象定期打包，防止 .git 再次膨胀到几十GB。

计划任务 matlas-git-maintenance 每天 03:30 调用；实际默认每 7 天才运行一次 gc。
占用 data/.auto_publish.lock，与自动发布/CF快照互斥；若正在发布则本次跳过，次日再判断。
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
LOCK = DATA / ".auto_publish.lock"
STATE = DATA / ".git_maintenance_state.json"
LOG = DATA / "git_maintenance.log"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
INTERVAL = int(os.environ.get("MATLAS_GIT_GC_INTERVAL", str(7 * 86400)))
COUNT_THRESHOLD = int(os.environ.get("MATLAS_GIT_GC_LOOSE_COUNT", "100000"))
GIB_THRESHOLD = float(os.environ.get("MATLAS_GIT_GC_LOOSE_GIB", "3"))


def log(msg: str) -> None:
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}\n")
    except OSError:
        pass


def read_state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def acquire() -> bool:
    try:
        fd = os.open(str(LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, f"{os.getpid()} git-maintenance {dt.datetime.now().isoformat()}\n".encode())
        os.close(fd)
        return True
    except OSError:
        return False


def loose_stats() -> tuple[int, float]:
    """读取当前松散对象数量和大小（GiB）；只做本地统计，很快。"""
    p = subprocess.run(["git", "-C", str(ROOT), "count-objects", "-v"], stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, timeout=180, creationflags=NO_WINDOW)
    vals: dict[str, str] = {}
    for line in (p.stdout or b"").decode("utf-8", "replace").splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            vals[k.strip()] = v.strip()
    try:
        return int(vals.get("count") or 0), int(vals.get("size") or 0) / (1024 * 1024)
    except ValueError:
        return 0, 0.0


def main() -> int:
    now = time.time()
    st = read_state()
    last = float(st.get("last_success") or 0)
    loose_count, loose_gib = loose_stats()
    age_due = now >= last + INTERVAL
    count_due = loose_count >= COUNT_THRESHOLD
    size_due = loose_gib >= GIB_THRESHOLD
    due = age_due or count_due or size_due
    if "--status" in sys.argv:
        print(json.dumps({"last_success": last, "next_due": last + INTERVAL, "due": due,
                          "loose_count": loose_count, "loose_gib": loose_gib,
                          "count_threshold": COUNT_THRESHOLD, "gib_threshold": GIB_THRESHOLD,
                          "age_due": age_due, "count_due": count_due, "size_due": size_due, "state": st}, ensure_ascii=False))
        return 0
    if "--force" not in sys.argv and not due:
        return 0
    if not acquire():
        log("skip: auto publication is running")
        return 0
    t0 = time.time()
    try:
        def count() -> str:
            p = subprocess.run(["git", "-C", str(ROOT), "count-objects", "-vH"], stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, timeout=180, creationflags=NO_WINDOW)
            return (p.stdout or b"").decode("utf-8", "replace").strip().replace("\n", " | ")
        before = count()
        log(f"gc start reason=count:{loose_count} sizeGiB:{loose_gib:.2f} age_due={age_due} count_due={count_due} size_due={size_due} before: {before}")
        p = subprocess.run(["git", "-C", str(ROOT), "gc", "--prune=now"], stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=7200, creationflags=NO_WINDOW)
        tail = (p.stdout or b"").decode("utf-8", "replace")[-1200:]
        if p.returncode != 0:
            log(f"gc FAILED exit={p.returncode}: {tail}")
            return 1
        after = count()
        dur = round(time.time() - t0)
        state = {"last_success": time.time(), "duration_s": dur, "before": before, "after": after}
        STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
        log(f"gc OK {dur}s after: {after}")
        return 0
    except Exception as ex:  # noqa: BLE001
        log(f"gc exception: {type(ex).__name__}: {ex}")
        return 1
    finally:
        LOCK.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
