#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""ESPN 全联赛积分榜 → data/standings/espn.json

让每个联赛专题页都有真实、可自动更新的积分榜（像世界杯 12 小组积分那样由
赛果驱动）。现有四源 qq/fox/uefa/体彩只覆盖少数大联赛，本采集器补齐全站
所有有 ESPN 联赛码的联赛（30+）。

数据源（公开、无需鉴权）：
  https://site.web.api.espn.com/apis/v2/sports/soccer/<code>/standings?season=<YEAR>
  返回 children[].standings.entries[]：rank/team/wins/ties/losses/pointsFor/
  pointsAgainst/pointDifferential/points/gamesPlayed

输出与 qq.json 同构，便于 standings_pages._load_boards 直接合并：
  {"updated":"...", "leagues":{"英超":{"teams":[{name,rank,p,w,d,l,gf,ga,gd,pts}]}}}

「后续如何更新」：cloud_collector 3600s 档每小时重采；赛果一变排名即刷新，
build 读 data/standings/espn.json → 联赛专题页/积分榜页自动更新。

用法：
  python scripts/collectors/_fetch_espn_standings.py
"""
from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import json
import pathlib as _pathlib
import re
import time
import urllib.request

ROOT = _pathlib.Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "data" / "standings" / "espn.json"
API = "https://site.web.api.espn.com/apis/v2/sports/soccer/{code}/standings?season={season}"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"

# 本站联赛名 → ESPN 联赛码（与 _fetch_match_details.py 同源语义）
LEAGUE_CODE = {
    "意甲": "ita.1", "英超": "eng.1", "西甲": "esp.1", "德甲": "ger.1",
    "法甲": "fra.1", "荷甲": "ned.1", "葡超": "por.1",
    "英冠": "eng.2", "德乙": "ger.2", "法乙": "fra.2", "荷乙": "ned.2",
    "日职联": "jpn.1", "日职乙": "jpn.2", "澳超": "aus.1", "挪超": "nor.1",
    "瑞超": "swe.1", "韩K联": "kor.1", "美职联": "usa.1", "巴甲": "bra.1",
    "沙特联": "ksa.1", "欧冠": "uefa.champions", "欧罗巴": "uefa.europa",
    "欧协联": "uefa.conference", "欧国联": "uefa.nations",
    "亚冠精英": "afc.champions", "亚冠乙": "afc.champions2",
    "解放者杯": "conmebol.libertadores", "德国杯": "ger.cup",
    "意大利杯": "ita.cup", "荷兰杯": "ned.cup", "巴西杯": "bra.cup",
    "英联杯": "eng.leaguecup",
}
NAME_CN = {
    "Arsenal": "阿森纳", "Aston Villa": "阿斯顿维拉", "Bournemouth": "伯恩茅斯",
    "Brentford": "布伦特福德", "Brighton": "布莱顿", "Chelsea": "切尔西",
    "Crystal Palace": "水晶宫", "Everton": "埃弗顿", "Fulham": "富勒姆",
    "Liverpool": "利物浦", "Man City": "曼城", "Man Utd": "曼联",
    "Newcastle": "纽卡斯尔", "Nott'm Forest": "诺丁汉森林", "Sunderland": "桑德兰",
    "Tottenham": "热刺", "West Ham": "西汉姆联", "Wolves": "狼队",
    "Leeds": "利兹联", "Burnley": "伯恩利",
}


def _get(url: str, timeout: int = 15) -> dict | None:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}),
                                    timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "ignore"))
    except Exception:  # noqa: BLE001
        return None


def _num(v):
    try:
        f = float(v)
        return int(f) if f == int(f) else f
    except (ValueError, TypeError):
        return ""


def _parse(s: dict, season: int) -> dict[str, list[dict]]:
    """ESPN standings → {组名(空为单组): [row,...]}。"""
    groups: dict[str, list[dict]] = {}
    for child in s.get("children") or []:
        gname = str(child.get("name") or "")
        entries = ((child.get("standings") or {}).get("entries") or [])
        # 有些联赛 children 套 children（分组赛），递归一层
        if not entries and child.get("children"):
            for sub in child["children"]:
                sub_name = str(sub.get("name") or gname)
                rows = _parse_entries((sub.get("standings") or {}).get("entries") or [])
                if rows:
                    groups[sub_name] = rows
            continue
        rows = _parse_entries(entries)
        if rows:
            groups[gname if len(groups) or len(entries) else ""] = rows
    return groups


def _parse_entries(entries: list) -> list[dict]:
    rows = []
    for e in entries:
        team = (e.get("team") or {})
        name = team.get("displayName") or team.get("shortDisplayName") or ""
        if not name:
            continue
        name = NAME_CN.get(name, name)
        stats = {x.get("name"): x.get("displayValue") for x in (e.get("status") or {}).get("statistics") or []}
        if not stats:
            stats = {x.get("name"): x.get("displayValue") for x in (e.get("stats") or [])}
        if not stats:
            continue
        rows.append({
            "name": name,
            "rank": _num(stats.get("rank")), "p": _num(stats.get("gamesPlayed")),
            "w": _num(stats.get("wins")), "d": _num(stats.get("ties")),
            "l": _num(stats.get("losses")),
            "gf": _num(stats.get("pointsFor")), "ga": _num(stats.get("pointsAgainst")),
            "gd": stats.get("pointDifferential") or "",
            "pts": _num(stats.get("points")),
        })
    return rows


def main() -> int:
    season = dt.date.today().year
    # ESPN 赛季跨年：8 月及以后用当年，1-7 月用上一年（避免季初取到下赛季空榜）
    if dt.date.today().month < 7:
        season -= 1
    out: dict = {"updated": time.strftime("%Y-%m-%d %H:%M"), "season": season, "leagues": {}}

    def pull(item):
        name, code = item
        return name, _get(API.format(code=code, season=season))

    with cf.ThreadPoolExecutor(max_workers=10) as ex:
        for name, s in ex.map(pull, LEAGUE_CODE.items()):
            if not s:
                continue
            groups = _parse(s, season)
            if not groups:
                continue
            # 与 qq.json 同构：单组直接 teams；多组保留 groups
            if len(groups) == 1:
                gname, rows = next(iter(groups.items()))
                out["leagues"][name] = {"teams": rows}
            else:
                out["leagues"][name] = {"groups": [
                    {"name": g, "teams": rows} for g, rows in groups.items()]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[espn-st] 写入 {OUT.relative_to(ROOT)}：{len(out['leagues'])} 个联赛（赛季 {season}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
