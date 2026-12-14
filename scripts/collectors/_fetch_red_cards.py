#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""当场红牌采集（ESPN）→ data/red_cards.json

用户口径：FotMob 在历史比分上方按主/客各显示「当场红牌数」小方块，
不是赛前场均红牌倾向（0.07 那种）。体彩官方接口无红牌字段，网易只有赛前
场均，故改用 ESPN 的赛后事件数据：

  site.api.espn.com/apis/site/v2/sports/soccer/<league>/scoreboard?dates=YYYYMMDD
    competitions[0].details[]  每个进球/牌事件，redCard=true 即红牌，
                               team.id 归属主/客；yellowToRed 由 yellowCard+redCard 标记。

匹配策略（无需中英队名映射）：
  竞彩站点比赛用中文队名，ESPN 用英文，无法直连。改用
    (日期±1, ESPN联赛码) 拉取当天全部比赛 → 用「全场比分」精确匹配
  到本站已结算场次（同联赛同日比分相同的概率极低，且再核对主/客方向）。
  跨日（欧洲凌晨）场次允许 date-1/date/date+1 三天容错。

输出 data/red_cards.json：
  {"<match_id>": {"home": n, "away": n, "espn_id": "...", "score": "3-1"}}

用法：
  python scripts/collectors/_fetch_red_cards.py
  python scripts/collectors/_fetch_red_cards.py --date 2026-12-13
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib as _pathlib
import time
import urllib.request

ROOT = _pathlib.Path(__file__).resolve().parent.parent.parent
DAYS_DIR = ROOT / "data" / "days"
OUT = ROOT / "data" / "red_cards.json"

API = "https://site.api.espn.com/apis/site/v2/sports/soccer/"
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"),
    "Accept": "application/json, text/plain, */*",
}

# 竞彩中文联赛名 → ESPN soccer league code
LEAGUE_CODE = {
    "意甲": "ita.1", "英超": "eng.1", "西甲": "esp.1", "德甲": "ger.1",
    "法甲": "fra.1", "荷甲": "ned.1", "葡超": "por.1",
    "英冠": "eng.2", "德乙": "ger.2", "法乙": "fra.2", "荷乙": "ned.2",
    "日职联": "jpn.1", "澳超": "aus.1", "挪超": "nor.1", "瑞超": "swe.1",
    "韩K联": "kor.1", "美职联": "usa.1", "巴甲": "bra.1", "沙特联": "ksa.1",
    "欧冠": "uefa.champions", "欧罗巴": "uefa.europa", "欧国联": "uefa.nations",
    "亚冠精英": "afc.champions", "解放者杯": "conmebol.libertadores",
    "德国杯": "ger.cup", "意大利杯": "ita.cup", "荷兰杯": "ned.cup",
    "巴西杯": "bra.cup", "英联杯": "eng.leaguecup",
}
# 一组联赛别名（同一 ESPN code）
LEAGUE_ALIAS = {
    "日职乙": "jpn.2", "亚冠乙": "afc.champions2", "欧协联": "uefa.conference",
}


def _get(url: str, timeout: int = 12) -> dict | None:
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "ignore"))
    except Exception:  # noqa: BLE001 - 单场失败不阻塞
        return None


def _scoreboard(code: str, ymd: str) -> list[dict]:
    d = _get(f"{API}{code}/scoreboard?dates={ymd}")
    return (d or {}).get("events") or []


def _event_cards(ev: dict) -> tuple[int, int, str]:
    """返回 (主队红牌, 客队红牌, 'hs-as')。"""
    comp = (ev.get("competitions") or [{}])[0]
    competitors = comp.get("competitors") or []
    id2side = {str(c.get("team", {}).get("id")): c.get("homeAway") for c in competitors}
    hs = "".join(str(c.get("score", "")) for c in competitors if c.get("homeAway") == "home")
    as_ = "".join(str(c.get("score", "")) for c in competitors if c.get("homeAway") == "away")
    red = {"home": 0, "away": 0}
    for det in comp.get("details") or []:
        if not det.get("redCard"):
            continue
        side = id2side.get(str((det.get("team") or {}).get("id")))
        if side in red:
            red[side] += 1
    return red["home"], red["away"], f"{hs}-{as_}"


def _parse_score(s: str) -> tuple[int, int] | None:
    import re
    m = re.search(r"(\d+)\s*[-:]\s*(\d+)", str(s or ""))
    return (int(m.group(1)), int(m.group(2))) if m else None


def collect(only_date: str | None = None) -> dict:
    import concurrent.futures as cf

    # 1. 汇总本站已结算场次：match_id -> (day, league, (hs,as))
    targets: list[dict] = []
    files = sorted(DAYS_DIR.glob("*.json"))
    if only_date:
        files = [p for p in files if p.stem == only_date]
    for p in files:
        try:
            day = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        date = p.stem
        for m in day.get("matches") or []:
            res = m.get("result") or {}
            sc = _parse_score(res.get("full_score"))
            if not sc:
                continue
            code = LEAGUE_CODE.get(m.get("competition", "")) or LEAGUE_ALIAS.get(m.get("competition", ""))
            if not code:
                continue
            targets.append({"match_id": m.get("match_id"), "date": date,
                            "code": code, "score": sc})
    print(f"[red] 待测场次 {len(targets)}（来自 {len(files)} 个日文件）", flush=True)

    # 2. 收集所有需要的 (code, ymd) 组合，并发拉取（±1 天容差）
    need: set[tuple[str, str]] = set()
    for t in targets:
        d = dt.date.fromisoformat(t["date"])
        for off in (0, -1, 1):
            need.add((t["code"], (d + dt.timedelta(days=off)).strftime("%Y%m%d")))
    print(f"[red] 需拉取 {len(need)} 个联赛×日期组合，并发中…", flush=True)

    cache: dict[tuple[str, str], list[dict]] = {}
    def fetch(key: tuple[str, str]):
        return key, _scoreboard(key[0], key[1])
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        for key, evs in ex.map(fetch, sorted(need)):
            cache[key] = evs
    print(f"[red] 拉取完成 {len(cache)} 组", flush=True)

    # 3. 本地匹配
    out: dict[str, dict] = {}
    matched = 0
    ambiguous = 0
    for t in targets:
        d = dt.date.fromisoformat(t["date"])
        candidates: list[dict] = []
        for off in (0, -1, 1):
            ymd = (d + dt.timedelta(days=off)).strftime("%Y%m%d")
            for ev in cache.get((t["code"], ymd)) or []:
                hr, ar, espn_score = _event_cards(ev)
                ps = _parse_score(espn_score)
                if ps and ps == t["score"]:
                    candidates.append({"home": hr, "away": ar,
                                       "espn_id": str(ev.get("id") or ""),
                                       "score": espn_score, "date": ymd})
        if not candidates:
            continue
        # 同日同联赛同比分可能多场：仅当所有候选红牌数一致时安全采用，
        # 否则宁可不显示，也不把别场的红牌误配到本场。
        pairs = {(c["home"], c["away"]) for c in candidates}
        if len(pairs) > 1:
            ambiguous += 1
            continue
        out[t["match_id"]] = candidates[0]
        matched += 1
    print(f"[red] 匹配 {matched}/{len(targets)}（歧义跳过 {ambiguous}）", flush=True)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="只采某个 YYYY-MM-DD")
    args = ap.parse_args()
    data = collect(args.date)
    # 单日模式合并进已有文件
    if args.date and OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            old = {}
        old.update(data)
        data = old
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[red] 写入 {OUT}（{len(data)} 场）")


if __name__ == "__main__":
    main()
