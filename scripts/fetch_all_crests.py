#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""球小策队徽库全量镜像 → assets/logo/teams/

一次性任务：按编号区间扫描源站 wp-content/logo/teams/<id>.png，
存在的全部离线到本地。此后 import_jinbet.sync_team_crests() 的
按需增量只会在极少数新编号出现时触发（本地没有才抓）。

  · 只新建不覆盖，可随时中断重跑（续扫）。
  · HEAD 探测存在再 GET，省流量；按魔数校验 PNG/GIF/JPEG。
  · 并发 8，单请求超时 10s，个别失败只记录不阻断。

用法：
  python scripts/fetch_all_crests.py                # 默认扫 1..30000
  python scripts/fetch_all_crests.py --max 40000
  python scripts/fetch_all_crests.py --workers 4
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import pathlib
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
CREST_DIR = ROOT / "assets" / "logo" / "teams"
BASE = "https://www.qiuxiaoce.com/wp-content/logo/teams"
HEADERS = {"User-Agent": "Mozilla/5.0",
           "Referer": "https://www.qiuxiaoce.com/"}
_op = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def probe(tid: int) -> bytes | None:
    """HEAD 探测 → 200 才 GET。返回图片字节或 None。"""
    url = f"{BASE}/{tid}.png"
    try:
        req = urllib.request.Request(url, headers=HEADERS, method="HEAD")
        with _op.open(req, timeout=10) as r:
            if r.status != 200 or not int(r.headers.get("Content-Length") or 0):
                return None
        with _op.open(urllib.request.Request(url, headers=HEADERS), timeout=10) as r:
            blob = r.read()
    except urllib.error.HTTPError:
        return None
    except Exception:  # noqa: BLE001 - 网络抖动按缺失处理，续扫再试
        return None
    image = (blob[:4] == b"\x89PNG" or blob[:3] == b"GIF" or blob[:2] == b"\xff\xd8")
    return blob if image and len(blob) >= 100 else None


def main() -> None:
    ap = argparse.ArgumentParser(description="队徽库全量镜像")
    ap.add_argument("--max", type=int, default=30000, help="扫描编号上限（含）")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    CREST_DIR.mkdir(parents=True, exist_ok=True)
    todo = [i for i in range(1, args.max + 1)
            if not (CREST_DIR / f"{i}.png").exists()]
    before = len(list(CREST_DIR.glob("*.png")))
    print(f"[crest] 本地已有 {before} 张，扫描 1..{args.max} 待检 {len(todo)} 个编号")

    got = bad = miss = 0
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(probe, i): i for i in todo}
        for n, fut in enumerate(cf.as_completed(futs), 1):
            tid = futs[fut]
            blob = fut.result()
            if blob is None:
                miss += 1
            else:
                (CREST_DIR / f"{tid}.png").write_bytes(blob)
                got += 1
            if n % 1000 == 0:
                rate = n / (time.time() - t0)
                eta = (len(todo) - n) / rate / 60
                print(f"  … {n}/{len(todo)} 新增 {got} 空 {miss} "
                      f"({rate:.0f}/s, ETA {eta:.0f} 分钟)")
    after = len(list(CREST_DIR.glob("*.png")))
    print(f"[crest] 完成：新增 {got} 张，本地共 {after} 张 "
          f"（用时 {(time.time() - t0) / 60:.1f} 分钟）")


if __name__ == "__main__":
    sys.exit(main())
