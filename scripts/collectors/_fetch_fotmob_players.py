#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""下载 FotMob 球员真人头像 → assets/logo/players/<fotmob_player_id>.png

目标站阵容页每名球员有真人头像，本站此前用号码占位。头像来源与 FotMob 同源：
  https://images.fotmob.com/image_resources/playerimages/<id>.png
id 来自 data/fotmob_details.json 的 lineup.<side>.starters/subs[].id。

幂等：已存在的头像跳过；并发下载；失败不臆造（留号码占位由渲染层兜底）。
cloud_collector 定时随赛后数据更新调用。

用法：
    python scripts/collectors/_fetch_fotmob_players.py
    python scripts/collectors/_fetch_fotmob_players.py --limit 500
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import sys
import pathlib as _pathlib
import urllib.request

ROOT = _pathlib.Path(__file__).resolve().parent.parent.parent
DETAILS = ROOT / "data" / "fotmob_details.json"
OUT = ROOT / "assets" / "logo" / "players"
LEAGUES = ROOT / "data" / "fotmob_leagues.json"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


def collect_ids() -> list[str]:
    sys.path.insert(0, str(ROOT))
    from matlas import fmstore
    data = fmstore.load_all()
    if not data:
        return []
    ids: set[str] = set()
    for m in data.values():
        lu = m.get("lineup") or {}
        for side in ("home", "away"):
            node = lu.get(side) or {}
            for p in (node.get("starters") or []) + (node.get("subs") or []):
                fid = str(p.get("id") or "")
                if fid.isdigit():
                    ids.add(fid)
    # 联赛专题页的射手榜/评分榜/助攻榜里的球员（不一定出现在已采比赛阵容中）
    if LEAGUES.exists():
        try:
            lg = json.loads(LEAGUES.read_text(encoding="utf-8"))
            for v in lg.values():
                for grp in ("rating", "goals", "assists"):
                    for p in (v.get("top") or {}).get(grp, []):
                        fid = str(p.get("id") or "")
                        if fid.isdigit():
                            ids.add(fid)
        except (ValueError, OSError):
            pass
    return sorted(ids)


def fetch_one(fid: str) -> bool:
    dst = OUT / f"{fid}.png"
    if dst.exists() and dst.stat().st_size > 200:
        return False
    url = f"https://images.fotmob.com/image_resources/playerimages/{fid}.png"
    try:
        r = urllib.request.urlopen(
            urllib.request.Request(url, headers={"User-Agent": UA}), timeout=10)
        data = r.read()
        if len(data) > 200:
            dst.write_bytes(data)
            return True
    except Exception:  # noqa: BLE001
        pass
    return False


def main() -> int:
    ap = argparse.ArgumentParser(description="下载 FotMob 球员真人头像")
    ap.add_argument("--limit", type=int, default=0, help="最多处理 N 个（0=全部）")
    ns = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    ids = collect_ids()
    if ns.limit:
        ids = ids[:ns.limit]
    print(f"[i] 球员 id 共 {len(ids)} 个")
    done = 0
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for new in ex.map(fetch_one, ids):
            if new:
                done += 1
    print(f"[✓] 新增头像 {done} 张，目录共 {len(list(OUT.glob('*.png')))} 张")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
