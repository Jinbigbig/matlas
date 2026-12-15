#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""FotMob 联赛专题页数据采集 → data/fotmob_leagues.json

目标站（FotMob）联赛专题页有 6 个板块：概览 / 积分榜 / 赛程 / 数据 / 转会 / 赛季。
本站此前只有积分榜 + 命中率，缺「射手榜 / 评分榜 / 助攻榜 / 球队榜 / 转会 / 赛季切换」。
这些板块的数据全部来自 FotMob 官方公开接口 /api/data/leagues?id=<leagueId>
（与网页版本身同源，和单场详情共用 x-mas 签名）。

一个接口即返回全部 6 板块所需数据：
  details          → 联赛名/国家/赛季/主题色
  table[0].data    → 积分榜（all/home/away/form/xg 五维）+ 色例 legend + 近况 + 下轮对手
  overview.topPlayers → 评分榜/射手榜/助攻榜（Top 3）
  overview.leagueOverviewMatches → 近期赛果（本页展示用）
  stats.players/teams → 47/31 项统计榜（Top 3 + 全量链接）
  fixtures.allMatches → 赛程（含轮次）
  transfers.data   → 转会榜
  seasons          → 赛季列表

中文联赛名 → leagueId 映射用官方 /api/data/allLeagues 的英文名/国家校正后内嵌，
赛后随 cloud_collector 3600s 档自动更新（新赛季/新赛季 id 由 latestSeason 自动带出）。

字段全部来自真实数据，缺失不臆造（渲染层显示「—」或回退 ESPN 数据）。

用法：
    python scripts/collectors/_fetch_fotmob_leagues.py
    python scripts/collectors/_fetch_fotmob_leagues.py --only 英超,西甲
    python scripts/collectors/_fetch_fotmob_leagues.py --force
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import json
import pathlib as _pathlib
import sys
import urllib.request

ROOT = _pathlib.Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "data" / "fotmob_leagues.json"
TEAM_DIR = ROOT / "assets" / "logo" / "fmteams"


def collect_team_ids(data: dict) -> set[str]:
    """从已采数据抽取所有 FotMob team id，用于离线队徽。"""
    ids: set[str] = set()
    for v in data.values():
        for key in ("all", "home", "away", "form", "xg"):
            for r in (v.get("table") or {}).get("tables", {}).get(key, []):
                if r.get("id"):
                    ids.add(str(r["id"]))
        for grp in ("rating", "goals", "assists"):
            for p in (v.get("top") or {}).get(grp, []):
                if p.get("team_id"):
                    ids.add(str(p["team_id"]))
    return ids


def fetch_crest(tid: str) -> bool:
    """下载单个 FotMob 队徽（幂等）。"""
    dst = TEAM_DIR / f"{tid}.png"
    if dst.exists() and dst.stat().st_size > 200:
        return False
    url = f"https://images.fotmob.com/image_resources/logo/teamlogo/{tid}.png"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": FD.UA})
        with urllib.request.urlopen(req, timeout=12) as r:
            raw = r.read()
        if len(raw) > 200:
            dst.write_bytes(raw)
            return True
    except Exception:  # noqa: BLE001
        pass
    return False


def sync_crests(data: dict) -> int:
    TEAM_DIR.mkdir(parents=True, exist_ok=True)
    ids = collect_team_ids(data)
    done = 0
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for new in ex.map(fetch_crest, sorted(ids)):
            if new:
                done += 1
    print(f"[✓] 队徽：共 {len(ids)} 个 id，新增 {done}，目录现有 "
          f"{len(list(TEAM_DIR.glob('*.png')))} 张")
    return done

# 复用单场采集器的签名 + api()（同一套 x-mas，动态提取，官网更新自动适配）
sys.path.insert(0, str(_pathlib.Path(__file__).resolve().parent))
import _fetch_fotmob_details as FD  # noqa: E402

# 本站竞彩联赛名 → FotMob leagueId（由 allLeagues 英文名/国家逐一核对，2026-12-15）
LG_ID: dict[str, int] = {
    "英超": 47, "英冠": 48, "英联杯": 133, "英锦标赛": 142,
    "西甲": 87, "意甲": 55, "德甲": 54, "法甲": 53,
    "荷甲": 57, "葡超": 61, "挪超": 59, "瑞超": 67,
    "日职联": 223, "日职乙": 8974, "日联赛杯": 224,
    "澳超": 113, "美职联": 130, "沙特联": 536, "韩K联": 9080,
    "巴甲": 268, "巴西杯": 9067, "解放者杯": 45,
    "德乙": 146, "法乙": 110, "荷乙": 111,
    "德国杯": 209, "意大利杯": 141, "荷兰杯": 235,
    "欧冠": 42, "欧罗巴": 73, "欧协联": 10216, "欧国联": 9806,
    "国际赛": 77, "杯赛": 10703, "世界杯": 77,
    "亚冠精英": 525, "亚冠乙": 9469, "亚运男足": 9833, "亚运女足": 10269,
}


def _slim_table(data: dict) -> dict:
    """积分榜：五维表 + 色例 + 近况 + 下轮对手，去掉冗余。"""
    tab = data.get("table") or {}
    if not isinstance(tab, dict):
        return {}
    tables = {}
    for key in ("all", "home", "away", "form", "xg"):
        rows = tab.get(key) or []
        rows_slim = []
        for r in rows:
            rows_slim.append({
                "id": r.get("id"), "name": r.get("name"),
                "short": r.get("shortName"),
                "played": r.get("played"), "wins": r.get("wins"),
                "draws": r.get("draws"), "losses": r.get("losses"),
                "gf": r.get("scoresStr"), "gd": r.get("goalConDiff"),
                "pts": r.get("pts"), "pos": r.get("idx"),
            })
        tables[key] = rows_slim
    return {
        "tables": tables,
        "legend": data.get("legend") or [],
        "header": {"static": (tab.get("tableHeader") or {}).get("staticTableHeaders", []),
                   "dynamic": (tab.get("tableHeader") or {}).get("dynamicTableHeaders", [])},
        "form": data.get("teamForm") or {},
        "next": data.get("nextOpponent") or {},
    }


def _slim_top(p: dict) -> list[dict]:
    out = []
    for x in p.get("players") or []:
        out.append({
            "id": x.get("id"), "name": x.get("name"),
            "team": x.get("teamName"), "team_id": x.get("teamId"),
            "value": x.get("value"),
            "colors": x.get("teamColors") or {},
        })
    return out


def _slim_stat_list(items: list[dict]) -> list[dict]:
    out = []
    for it in items or []:
        part = it.get("participant") or {}
        top = []
        for t in (it.get("topThree") or []):
            top.append({"name": t.get("name"), "value": t.get("value"),
                        "rank": t.get("rank"), "team": t.get("teamName")})
        out.append({
            "header": it.get("header"),
            "stat": (part.get("stat") or {}).get("name"),
            "leader": part.get("name"), "leader_value": part.get("value"),
            "format": (part.get("stat") or {}).get("format"),
            "fractions": (part.get("stat") or {}).get("fractions"),
            "top3": top,
        })
    return out


def _slim_match(m: dict) -> dict:
    home = m.get("home") or {}
    away = m.get("away") or {}
    st = m.get("status") or {}
    return {
        "id": m.get("id"),
        "home": {"id": home.get("id"), "name": home.get("name"), "score": home.get("score")},
        "away": {"id": away.get("id"), "name": away.get("name"), "score": away.get("score")},
        "finished": bool(st.get("finished")), "started": bool(st.get("started")),
        "time": st.get("utcTime"), "score": st.get("scoreStr"),
    }


def extract(league_id: int, raw: dict) -> dict:
    """从接口原始返回中抽取渲染所需字段（精简，全部真实）。"""
    det = raw.get("details") or {}
    ov = raw.get("overview") or {}
    stats = raw.get("stats") or {}
    fx = raw.get("fixtures") or {}
    transfers = raw.get("transfers") or {}
    tp = ov.get("topPlayers") or {}

    table_data = {}
    tl = raw.get("table") or []
    if tl and isinstance(tl[0], dict):
        table_data = _slim_table(tl[0].get("data") or {})

    # 近期赛果：overview 的 leagueOverviewMatches，取最近 12 场
    recent = [_slim_match(m) for m in (ov.get("leagueOverviewMatches") or [])[:12]]

    seasons = raw.get("seasons") or []
    seasons_slim = []
    for s in seasons[:40]:
        if not isinstance(s, dict):
            continue
        winner = s.get("winner") or {}
        seasons_slim.append({
            "name": s.get("seasonName"),
            "champion": winner.get("name") if isinstance(winner, dict) else None,
        })

    return {
        "league_id": str(league_id),
        "name": det.get("name"), "short": det.get("shortName"),
        "country": det.get("country"),
        "season": det.get("selectedSeason"), "latest_season": det.get("latestSeason"),
        "color": det.get("leagueColor"),
        "fetched_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(timespec="seconds"),
        "table": table_data,
        "top": {
            "rating": _slim_top(tp.get("byRating") or {}),
            "goals": _slim_top(tp.get("byGoals") or {}),
            "assists": _slim_top(tp.get("byAssists") or {}),
        },
        "stats": {
            "players": _slim_stat_list(stats.get("players") or []),
            "teams": _slim_stat_list(stats.get("teams") or []),
        },
        "recent": recent,
        "transfers": (transfers.get("data") or [])[:20],
        "seasons": seasons_slim,
    }


def fetch_one(name: str, league_id: int, force: bool, existing: dict) -> tuple[str, dict | None, str]:
    """采集单个联赛；24h 内已有且非 force 则跳过。"""
    old = existing.get(name) or {}
    if not force and old.get("fetched_at"):
        try:
            t = dt.datetime.fromisoformat(old["fetched_at"])
            if (dt.datetime.now(dt.timezone(dt.timedelta(hours=8))) - t).total_seconds() < 86400:
                return name, None, "skip"
        except (ValueError, TypeError):
            pass
    raw = FD.api(f"/api/data/leagues?id={league_id}", timeout=45)
    if not raw or not isinstance(raw, dict) or not raw.get("details"):
        return name, None, "fail"
    return name, extract(league_id, raw), "ok"


def main() -> int:
    ap = argparse.ArgumentParser(description="采集 FotMob 联赛专题页数据")
    ap.add_argument("--only", type=str, default="", help="只采指定联赛，逗号分隔")
    ap.add_argument("--force", action="store_true", help="忽略 24h 缓存强制重采")
    ns = ap.parse_args()

    existing: dict = {}
    if OUT.exists():
        try:
            existing = json.loads(OUT.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            existing = {}

    items = dict(LG_ID)
    if ns.only:
        wanted = [x.strip() for x in ns.only.split(",") if x.strip()]
        items = {k: v for k, v in items.items() if k in wanted}

    print(f"[i] 待采联赛 {len(items)} 个")
    results: dict[str, dict] = dict(existing)
    ok = fail = skip = 0
    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(fetch_one, n, lid, ns.force, existing): n
                for n, lid in items.items()}
        for fut in cf.as_completed(futs):
            name, data, status = fut.result()
            if status == "ok" and data:
                results[name] = data
                ok += 1
            elif status == "fail":
                fail += 1
                print(f"[!] 采集失败：{name}({items.get(name)})")
            else:
                skip += 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    # 体积提示（CF Pages 单文件 25MiB 限制）
    size = OUT.stat().st_size / 1024 / 1024
    print(f"[✓] 新增/更新 {ok}，跳过 {skip}，失败 {fail}；共 {len(results)} 个联赛，"
          f"文件 {size:.2f} MiB")
    # 离线队徽（随数据更新，幂等；SW cache-first 不重复加载）
    try:
        sync_crests(results)
    except Exception as e:  # noqa: BLE001 - 队徽失败不影响数据
        print(f"[!] 队徽同步跳过：{e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
