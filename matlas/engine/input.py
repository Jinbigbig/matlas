"""引擎输入装配：本站赛程 / 赔率 / 赛果 → data/engine/matches_data.json。

引擎只认一种输入结构（今日对阵 + 全玩法赔率 + 近期战绩 + 交锋），
这里把它从站内数据源拼出来，不读任何外部项目的文件：

  data/fixtures.json      当日对阵（编号、主客、赛事、开球时间）
  data/odds_full.json     当日实时全玩法赔率（采集器每分钟刷新）
  data/odds_data.json     全玩法赔率存档（历史与当日兜底）
  data/results_data.json  全量赛果（近期战绩 / 交锋 / 排名参考）
  data/standings/*.json   积分榜（仅作展示字段 home_rank / away_rank）

用法：python -m matlas.engine.input [日期]
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = DATA / "engine" / "matches_data.json"

RECENT_N = 8       # 近期战绩序列长度（引擎内部再按 RECENT_N=25 加权，这里给足 8 场）
H2H_N = 8          # 交锋取最近 8 次


def _load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _fixtures(date: str) -> list[dict]:
    day = (_load(DATA / "fixtures.json").get("days") or {}).get(date) or []
    return [m for m in day if str(m.get("code") or "").strip()]


def _odds(date: str) -> dict[tuple, dict]:
    """(日期, 编号) → {胜,平,负,让球,比分,总进球,半全场}；实时覆盖存档。"""
    idx: dict[tuple, dict] = {}

    for item in (_load(DATA / "odds_data.json").get("data") or {}).values():
        dk = str(item.get("date_key") or "")
        d, _, _rest = dk.partition("_")
        num = str(item.get("matchNumStr") or "").strip()
        if len(d) != 10 or not num:
            continue
        idx[(d, num)] = {
            "胜": item.get("胜"), "平": item.get("平"), "负": item.get("负"),
            "让球": item.get("让球") or [], "比分": item.get("比分") or {},
            "总进球": item.get("总进球") or {}, "半全场": item.get("半全场") or {},
        }

    for key, item in (_load(DATA / "odds_full.json").get("data") or {}).items():
        d, _, num = str(key).partition("_")
        if len(d) != 10 or not num:
            continue
        spf = item.get("spf") or {}
        idx[(d, num)] = {
            "胜": spf.get("胜"), "平": spf.get("平"), "负": spf.get("负"),
            "让球": item.get("rq") or [], "比分": item.get("score") or {},
            "总进球": item.get("goals") or {}, "半全场": item.get("htft") or {},
        }
    return idx


def _results_index() -> tuple[dict[str, list[dict]], dict[tuple, list[dict]]]:
    """按队聚合的赛果（日期升序）与两队无序对索引。"""
    team: dict[str, list[dict]] = {}
    pair: dict[tuple, list[dict]] = {}
    for key, rec in _load(DATA / "results_data.json").items():
        if not isinstance(rec, dict):
            continue
        try:
            gf, ga = (int(x) for x in str(rec.get("fullScore") or "").split(":"))
        except ValueError:
            continue
        d = str(rec.get("date") or str(key).split("_", 1)[0])
        h, a = str(rec.get("home") or ""), str(rec.get("away") or "")
        if not h or not a:
            continue
        team.setdefault(h, []).append({"date": d, "gf": gf, "ga": ga, "home": True})
        team.setdefault(a, []).append({"date": d, "gf": ga, "ga": gf, "home": False})
        pair.setdefault(tuple(sorted((h, a))), []).append({
            "date": d, "home": h, "away": a, "gf": gf, "ga": ga,
        })
    for v in team.values():
        v.sort(key=lambda e: e["date"])
    for v in pair.values():
        v.sort(key=lambda e: e["date"])
    return team, pair


def _series(rows: list[dict], date: str, cap: int = RECENT_N, home_only: bool | None = None) -> list[dict]:
    picked = [r for r in rows if r["date"] < date and (home_only is None or r["home"] is home_only)]
    return [{"gf": r["gf"], "ga": r["ga"]} for r in picked[-cap:]]


def _h2h(pair_idx: dict, home: str, away: str, date: str) -> list[dict]:
    rows = [r for r in pair_idx.get(tuple(sorted((home, away))), []) if r["date"] < date]
    out = []
    for r in rows[-H2H_N:]:
        # 统一到本场主客视角：主队进球 / 客队进球
        if r["home"] == home:
            out.append({"date": r["date"], "home_goals": r["gf"], "away_goals": r["ga"]})
        else:
            out.append({"date": r["date"], "home_goals": r["ga"], "away_goals": r["gf"]})
    return out


def _ranks() -> dict[tuple[str, str], int]:
    """(联赛, 队名) → 名次；四源合并，取不到就不填。"""
    out: dict[tuple[str, str], int] = {}
    qq = _load(DATA / "standings" / "qq.json").get("leagues") or {}
    for lg, v in qq.items():
        for t in v.get("teams") or []:
            if t.get("rank") and t.get("name"):
                out[(lg, str(t["name"]))] = int(t["rank"])
    for name in ("fox", "uefa"):
        for lg, v in (_load(DATA / "standings" / f"{name}.json").get("leagues") or {}).items():
            for g in v.get("groups") or []:
                for t in g.get("teams") or []:
                    if t.get("rank") and t.get("zh"):
                        out[(lg, str(t["zh"]))] = int(t["rank"])
    for lg, v in (_load(DATA / "sporttery_standings.json").get("leagues") or {}).items():
        for g in v.get("groups") or []:
            for t in g.get("teams") or []:
                if t.get("rank") and t.get("name"):
                    out[(lg, str(t["name"]))] = int(t["rank"])
    return out


def build(date: str) -> dict:
    fixtures = _fixtures(date)
    odds = _odds(date)
    team_idx, pair_idx = _results_index()
    ranks = _ranks()

    matches = []
    for f in fixtures:
        num = str(f.get("code")).strip()
        home, away = str(f.get("home") or ""), str(f.get("away") or "")
        league = str(f.get("league") or "")
        o = odds.get((date, num)) or {}
        h2h = _h2h(pair_idx, home, away, date)
        matches.append({
            "matchNumStr": num,
            "home": home,
            "away": away,
            "league": league,
            "matchId": str(f.get("mid") or ""),
            "matchNo": int("".join(ch for ch in num if ch.isdigit()) or 0),
            "odds": {
                "胜": o.get("胜"), "平": o.get("平"), "负": o.get("负"),
                "让球": o.get("让球") or [], "比分": o.get("比分") or {},
                "总进球": o.get("总进球") or {}, "半全场": o.get("半全场") or {},
                "matchId": str(f.get("mid") or ""), "matchNumStr": num,
                "matchNo": int("".join(ch for ch in num if ch.isdigit()) or 0),
                "home": home, "away": away, "league": league,
            },
            "home_recent": _series(team_idx.get(home, []), date),
            "away_recent": _series(team_idx.get(away, []), date),
            "home_recent_home": _series(team_idx.get(home, []), date, 5, True),
            "away_recent_away": _series(team_idx.get(away, []), date, 5, False),
            "h2h": h2h,
            "home_rank": ranks.get((league, home)),
            "away_rank": ranks.get((league, away)),
        })

    payload = {"today": date, "match_count": len(matches), "matches": matches}
    return payload


def write(date: str) -> Path:
    payload = build(date)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    no_odds = sum(1 for m in payload["matches"] if not m["odds"].get("胜"))
    print(f"[engine] {date} {payload['match_count']} 场 → {OUT.relative_to(ROOT)}（无赔率 {no_odds} 场）")
    return OUT


if __name__ == "__main__":
    import sys

    write(sys.argv[1] if len(sys.argv) > 1 else __import__("datetime").date.today().isoformat())
