#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""已结算单场的赛中/赛后详情（ESPN）→ data/match_details.json

FotMob 单场页的「实况 / 阵容 / 技术统计」是赛后才有的真实数据。本站赛前不臆造，
赛后由本采集器从 ESPN summary 补齐，按本站 match_id 索引：

  site.api.espn.com/apis/site/v2/sports/soccer/<league>/summary?event=<espnId>
    rosters[]            → 首发/替补 + 阵型（formation）+ 位置
    boxscore.teams[].statistics[] → 技术统计（控球/射门/射正/角球/犯规/牌…）
    keyEvents[]          → 逐分钟实况事件（进球/牌/换人/开球/半场…）

匹配策略与 _fetch_red_cards.py 一致（无需中英队名映射）：
  (日期±1, ESPN联赛码) 拉 scoreboard → 用全场比分精确匹配本站已结算场次；
  同联赛同日同比分的多个候选若数据不一致则跳过，宁缺勿错。

「后续如何更新 / 赛后完全更新」：cloud_collector 每天档调度本脚本，只处理
近 LOOKBACK_DAYS 天内已结算场次并合并进既有文件；赛果一变，重跑即刷新，
build 读取本文件渲染单场页对应 tab。历史久远场次首次采集后保留，不重复拉。

输出 data/match_details.json：
{
  "<match_id>": {
    "espn_id": "...", "score": "2-1", "fetched_at": "...",
    "formation": {"home": "4-3-3", "away": "4-2-3-1"},
    "lineup": {"home": [{"name","pos","starter","shirt"}], "away": [...]},
    "stats": [{"label","home","away"}],   # 对齐技术统计表
    "events": [{"min","period","type","text","team"}]  # 实况时间线
  }
}

用法：
    python scripts/collectors/_fetch_match_details.py            # 近 30 天
    python scripts/collectors/_fetch_match_details.py --days 90   # 近 90 天
    python scripts/collectors/_fetch_match_details.py --date 2026-12-12
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import json
import pathlib as _pathlib
import re
import urllib.request

ROOT = _pathlib.Path(__file__).resolve().parent.parent.parent
DAYS_DIR = ROOT / "data" / "days"
OUT = ROOT / "data" / "match_details.json"
API = "https://site.api.espn.com/apis/site/v2/sports/soccer/"
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"),
    "Accept": "application/json, text/plain, */*",
}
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
LEAGUE_ALIAS = {"日职乙": "jpn.2", "亚冠乙": "afc.champions2", "欧协联": "uefa.conference"}


def _get(url: str, timeout: int = 14) -> dict | None:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "ignore"))
    except Exception:  # noqa: BLE001
        return None


def _parse_score(s: str) -> tuple[int, int] | None:
    m = re.search(r"(\d+)\s*[-:]\s*(\d+)", str(s or ""))
    return (int(m.group(1)), int(m.group(2))) if m else None


def _scoreboard_score(ev: dict) -> tuple[tuple[int, int] | None, str]:
    comp = (ev.get("competitions") or [{}])[0]
    cs = comp.get("competitors") or []
    hs = "".join(str(c.get("score", "")) for c in cs if c.get("homeAway") == "home")
    as_ = "".join(str(c.get("score", "")) for c in cs if c.get("homeAway") == "away")
    return _parse_score(f"{hs}-{as_}"), f"{hs}-{as_}"


# 技术统计字段中英对照（ESPN name → 本站展示标签）
STAT_LABELS = [
    # 进攻：对齐 FotMob「重点数据」的射门相关维度
    ("totalShots", "射门", ""), ("shotsOnTarget", "射正", ""),
    ("shotPct", "射正率", "%"), ("blockedShots", "射门被封堵", ""),
    ("penaltyKickGoals", "点球进球", ""), ("penaltyKickShots", "点球", ""),
    ("wonCorners", "角球", ""), ("offsides", "越位", ""),
    # 控球与传球
    ("possessionPct", "控球率", "%"),
    ("totalPasses", "传球", ""), ("accuratePasses", "成功传球", ""),
    ("passPct", "传球成功率", "%"),
    ("accurateCrosses", "成功传中", ""), ("totalCrosses", "传中", ""),
    ("crossPct", "传中成功率", "%"),
    ("accurateLongBalls", "成功长传", ""), ("totalLongBalls", "长传", ""),
    ("longballPct", "长传成功率", "%"),
    # 防守
    ("effectiveTackles", "成功抢断", ""), ("totalTackles", "抢断", ""),
    ("tacklePct", "抢断成功率", "%"), ("interceptions", "拦截", ""),
    ("totalClearance", "解围", ""),
    ("foulsCommitted", "犯规", ""), ("yellowCards", "黄牌", ""),
    ("redCards", "红牌", ""), ("saves", "扑救", ""),
]


def _team_stats(team_block: dict) -> dict[str, str]:
    out = {}
    for x in team_block.get("statistics") or []:
        out[x.get("name")] = str(x.get("displayValue") or x.get("value") or "")
    # ESPN 的 xxPct（shotPct/passPct/crossPct/longballPct/tacklePct）是 0-1 小数，
    # 不是百分数；possessionPct 才是 0-100。统一转成 0-100 的百分数字符串，
    # 否则页面会显示「射正率 0.2%」这种错值（2026-12-14 实测）。
    for name in ("shotPct", "passPct", "crossPct", "longballPct", "tacklePct"):
        v = out.get(name, "")
        try:
            fv = float(v)
        except (ValueError, TypeError):
            continue
        if 0 <= fv <= 1:
            out[name] = f"{fv * 100:.1f}"
    # 更可靠：用分子/分母直接重算命中率，避免 ESPN 口径不明。
    for num, den, target in (
        ("shotsOnTarget", "totalShots", "shotPct"),
        ("accuratePasses", "totalPasses", "passPct"),
        ("accurateCrosses", "totalCrosses", "crossPct"),
        ("accurateLongBalls", "totalLongBalls", "longballPct"),
        ("effectiveTackles", "totalTackles", "tacklePct"),
    ):
        try:
            n, d = float(out.get(num) or 0), float(out.get(den) or 0)
            if d > 0:
                out[target] = f"{n / d * 100:.1f}"
        except (ValueError, TypeError):
            pass
    return out


def _parse_summary(s: dict, score: str) -> dict | None:
    """从 ESPN summary 提取阵容/技术统计/事件。数据不足返回 None。"""
    rosters = s.get("rosters") or []
    box = (s.get("boxscore") or {}).get("teams") or []
    events = s.get("keyEvents") or []
    if not box and not rosters and not events:
        return None

    # ESPN 英文队名（header.competitions[0].competitors）：渲染层据此把事件文案
    # 中的英文队名替换成中文。ESPN 事件 text 是英文原句且自带 "Goal at 6'" 冗余，
    # 不缓存英文队名就只能误删球员名或保留英文队名——这里一步到位存下来。
    names: dict[str, str] = {}
    comp = ((s.get("header") or {}).get("competitions") or [{}])[0]
    for c in comp.get("competitors") or []:
        side = c.get("homeAway")
        nm = (c.get("team") or {}).get("displayName") or ""
        if side in ("home", "away") and nm:
            names[side] = nm

    # 技术统计：按 homeAway 对齐
    stat_map = {b.get("homeAway"): _team_stats(b) for b in box}
    stats = []
    pct_denoms = {"shotPct": "totalShots", "passPct": "totalPasses",
                  "crossPct": "totalCrosses", "longballPct": "totalLongBalls",
                  "tacklePct": "totalTackles"}
    for name, label, unit in STAT_LABELS:
        h = stat_map.get("home", {}).get(name, "")
        a = stat_map.get("away", {}).get(name, "")
        if name in pct_denoms:
            # 命中率分母为 0 时不输出（否则显示 0.0% 误导）
            den_h = stat_map.get("home", {}).get(pct_denoms[name], "")
            den_a = stat_map.get("away", {}).get(pct_denoms[name], "")
            try:
                if float(den_h or 0) <= 0 and float(den_a or 0) <= 0:
                    continue
            except (ValueError, TypeError):
                pass
        if h or a:
            stats.append({"label": label, "home": h, "away": a, "unit": unit})

    # 阵容：保留 FotMob 球场图所需全部字段——站位槽位(formationPlace)、
    # 球衣号(jersey)、头像(headshot，小联赛常缺)与球衣图(jerseyImg 兜底)、
    # 换人状态(subbedIn/subbedOut)。评分为 FotMob 专有、ESPN 不提供，不臆造。
    formation = {}
    lineup: dict[str, list[dict]] = {"home": [], "away": []}
    for r in rosters:
        side = r.get("homeAway")
        if side not in ("home", "away"):
            continue
        formation[side] = r.get("formation") or ""
        for a in r.get("roster") or []:
            athlete = a.get("athlete") or {}
            jersey_imgs = athlete.get("jerseyImages") or []
            lineup[side].append({
                "name": athlete.get("displayName") or "",
                "short": athlete.get("shortName") or "",
                "pos": (a.get("position") or {}).get("abbreviation") or "",
                "starter": bool(a.get("starter")),
                "shirt": str(a.get("jersey") or a.get("shirtNumber") or ""),
                "place": a.get("formationPlace") or "",
                "headshot": (athlete.get("headshot") or {}).get("href") or "",
                "jerseyImg": (jersey_imgs[0].get("href") if jersey_imgs else "") or "",
                "subIn": bool(a.get("subbedIn")),
                "subOut": bool(a.get("subbedOut")),
            })

    # 实况事件时间线
    timeline = []
    for e in events:
        typ = (e.get("type") or {}).get("text") or ""
        clk = (e.get("clock") or {}).get("displayValue") or ""
        per = (e.get("period") or {}).get("number") or ""
        team = (e.get("team") or {}).get("displayName") or ""
        minute = clk
        if per and per not in ("1", "2"):
            minute = f"{clk}" if clk else f"ET{per}"
        timeline.append({"type": typ, "minute": minute, "text": e.get("text") or "", "team": team})

    return {
        "score": score,
        "fetched_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "espn_teams": names,
        "formation": formation,
        "lineup": lineup,
        "stats": stats,
        "events": timeline,
    }


def collect(days: int = 30, only_date: str | None = None) -> dict:
    # 1. 本站已结算场次（近 N 天），已有 match_details 的跳过（除非单日重采）
    today = dt.date.today()
    targets = []
    for p in sorted(DAYS_DIR.glob("*.json")):
        date = p.stem
        if only_date and date != only_date:
            continue
        try:
            d = dt.date.fromisoformat(date)
        except ValueError:
            continue
        if not only_date and (today - d).days > days:
            continue
        try:
            day = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        for m in day.get("matches") or []:
            code = LEAGUE_CODE.get(m.get("competition", "")) or LEAGUE_ALIAS.get(m.get("competition", ""))
            if not code:
                continue
            res = m.get("result") or {}
            sc = _parse_score(res.get("full_score"))
            if not sc:
                continue
            targets.append({"match_id": m.get("match_id"), "date": date, "code": code, "score": sc})
    print(f"[detail] 近端已结算场次 {len(targets)}", flush=True)

    # 2. 拉 scoreboard（±1 天）建立 比分→espnId 候选
    need = set()
    for t in targets:
        d = dt.date.fromisoformat(t["date"])
        for off in (0, -1, 1):
            need.add((t["code"], (d + dt.timedelta(days=off)).strftime("%Y%m%d")))
    cache: dict[tuple[str, str], list[dict]] = {}
    def fetch(key):
        d = _get(f"{API}{key[0]}/scoreboard?dates={key[1]}")
        return key, (d or {}).get("events") or []
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        for key, evs in ex.map(fetch, sorted(need)):
            cache[key] = evs
    print(f"[detail] scoreboard 拉取 {len(cache)} 组", flush=True)

    # 3. 匹配 espnId（比分精确，歧义跳过）
    pairs: dict[str, dict] = {}
    for t in targets:
        d = dt.date.fromisoformat(t["date"])
        cand = []
        for off in (0, -1, 1):
            ymd = (d + dt.timedelta(days=off)).strftime("%Y%m%d")
            for ev in cache.get((t["code"], ymd)) or []:
                ps, score = _scoreboard_score(ev)
                if ps == t["score"]:
                    cand.append((str(ev.get("id") or ""), score))
        ids = {c[0] for c in cand}
        if len(ids) == 1:
            pairs[t["match_id"]] = {"espn_id": cand[0][0], "score": cand[0][1], "code": t["code"]}
    print(f"[detail] 匹配到 ESPN ID {len(pairs)}/{len(targets)}", flush=True)

    # 4. 并发拉 summary 并解析（summary 路径的联赛段须与 scoreboard 一致）
    out: dict[str, dict] = {}
    def pull(item):
        mid, info = item
        s = _get(f"{API}{info['code']}/summary?event={info['espn_id']}")
        return mid, info, s
    with cf.ThreadPoolExecutor(max_workers=10) as ex:
        for mid, info, s in ex.map(pull, pairs.items()):
            if not s:
                continue
            parsed = _parse_summary(s, info["score"])
            if parsed:
                parsed["espn_id"] = info["espn_id"]
                out[mid] = parsed
    print(f"[detail] 写出 {len(out)} 场详情", flush=True)
    return out


def backfill_names() -> dict:
    """给已有详情补 espn_teams：用缓存的 espn_id 直拉 summary，不重新匹配、
    不覆盖阵容/统计/事件，只补英文队名字段（2026-12-14 新增字段后的历史回填）。"""
    if not OUT.exists():
        return {}
    old = json.loads(OUT.read_text(encoding="utf-8"))
    # match_id → 联赛码：从 data/days 反推（summary 路径需要联赛段）
    code_of: dict[str, str] = {}
    for p in DAYS_DIR.glob("*.json"):
        try:
            day = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        for m in day.get("matches") or []:
            code = LEAGUE_CODE.get(m.get("competition", "")) or LEAGUE_ALIAS.get(m.get("competition", ""))
            if code and m.get("match_id"):
                code_of[m["match_id"]] = code
    need = {mid: (code_of[mid], str(det.get("espn_id") or ""))
            for mid, det in old.items()
            if not det.get("espn_teams") and code_of.get(mid) and det.get("espn_id")}
    print(f"[detail] 待补英文队名 {len(need)}/{len(old)} 场", flush=True)

    def pull(item):
        mid, (code, eid) = item
        s = _get(f"{API}{code}/summary?event={eid}")
        if not s:
            return mid, {}
        comp = ((s.get("header") or {}).get("competitions") or [{}])[0]
        names = {}
        for c in comp.get("competitors") or []:
            side = c.get("homeAway")
            nm = (c.get("team") or {}).get("displayName") or ""
            if side in ("home", "away") and nm:
                names[side] = nm
        return mid, names

    filled = 0
    with cf.ThreadPoolExecutor(max_workers=10) as ex:
        for mid, names in ex.map(pull, need.items()):
            if names:
                old[mid]["espn_teams"] = names
                filled += 1
    OUT.write_text(json.dumps(old, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[detail] 回填 {filled} 场英文队名 → {OUT.relative_to(ROOT)}")
    return old


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--date", help="只采某个 YYYY-MM-DD")
    ap.add_argument("--backfill-names", action="store_true",
                    help="只给已有详情补 espn_teams（不重采阵容/统计）")
    args = ap.parse_args()
    if args.backfill_names:
        backfill_names()
        return
    data = collect(args.days, args.date)
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            old = {}
        old.update(data)
        data = old
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[detail] 写入 {OUT.relative_to(ROOT)}（{len(data)} 场）")


if __name__ == "__main__":
    main()
