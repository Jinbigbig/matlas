#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""主流联赛球队详情缓存 → data/fotmob_teams/<teamId>.json。

来源：FotMob /api/data/teams?id=<teamId>。保存最近首发、球队榜单、阵容、球员/球队统计、
转会与历史奖杯；去掉与 overview.table 重复的庞大积分榜，供球队页各标签使用。
"""
from __future__ import annotations
import concurrent.futures as cf
import importlib.util
import json
import pathlib as _pathlib

ROOT = _pathlib.Path(__file__).resolve().parent.parent.parent
LEAGUES = ROOT / "data" / "fotmob_leagues.json"
OUT_DIR = ROOT / "data" / "fotmob_teams"
TARGET = ["英超", "西甲", "意甲", "德甲", "法甲", "欧冠"]

spec = importlib.util.spec_from_file_location("fdc", _pathlib.Path(__file__).with_name("_fetch_fotmob_details.py"))
fdc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fdc)


def fetch_team(tid: str):
    d = fdc.api(f"/api/data/teams?id={tid}", timeout=45)
    if not isinstance(d, dict):
        return tid, False
    ov = d.get("overview") or {}
    ov.pop("table", None)
    slim = {k: d.get(k) for k in ("details", "overview", "stats", "squad", "transfers", "history", "fixtures")}
    if not slim.get("overview"):
        return tid, False
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / f"{tid}.json").write_text(json.dumps(slim, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return tid, True


def main():
    data = json.loads(LEAGUES.read_text(encoding="utf-8"))
    ids = set()
    for lg in TARGET:
        for r in ((data.get(lg) or {}).get("table") or {}).get("tables", {}).get("all") or []:
            tid = str(r.get("id") or "")
            if tid.isdigit():
                ids.add(tid)
    ids = sorted(ids)
    ok = 0
    fail = []
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        for tid, success in ex.map(fetch_team, ids):
            if success:
                ok += 1
            else:
                fail.append(tid)
    print(f"[fm-team] ok={ok}/{len(ids)} fail={fail} total={len(list(OUT_DIR.glob('*.json')))}")


if __name__ == "__main__":
    main()
