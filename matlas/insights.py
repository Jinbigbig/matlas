"""洞察数据层：战绩公示 / 赔率异动 / 数据健康。

全部从 data/days/*.json 现算，无额外数据源、无状态、幂等。
每个函数返回纯 dict/list，渲染层只负责展示。
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .models import Day, Match

_DIR_ODDS = {"主胜": "胜", "平": "平", "客胜": "负"}
_DIR_KEY = {"主胜": "H", "平": "D", "客胜": "A"}


def _spf(m) -> dict | None:
    of = (m.extras or {}).get("odds_full") or {}
    spf = of.get("spf") or {}
    return spf if spf.get("胜") else None


def _finished(m: "Match") -> bool:
    return bool(m.result and m.result.full_score)


def _rate(hit: int, n: int) -> float:
    return round(hit / n * 100, 1) if n else 0.0


def _op(m: "Match") -> str:
    return f"{m.home.name} vs {m.away.name}"


def track_record(days: list[Day]) -> dict:
    """战绩公示：方向/比分/进球命中率 + 固定注额回报，按信心档与联赛拆分。"""
    total = dir_hit = score_hit = goals_hit = 0
    roi_n = 0
    bets_hit = 0
    profit = 0.0
    s_roi_n = 0
    s_profit = 0.0
    conf: dict[str, list[int]] = {}
    league: dict[str, list] = {}
    day_map: dict[str, list] = {}
    recent: list[dict] = []

    for d in sorted(days, key=lambda x: x.date):
        for m in d.matches:
            r = m.result
            if not r or not r.full_score:
                continue
            total += 1
            actual = (r.full_score.split("-")[0], r.full_score.split("-")[-1])
            try:
                hg, ag = int(actual[0]), int(actual[1])
                actual_dir = "H" if hg > ag else ("A" if ag > hg else "D")
            except ValueError:
                actual_dir = ""

            pick = next((f for f in (m.forecasts or []) if f.kind == "direction" and f.rank == 1), None)
            pick_label = pick.label if pick else ""
            hit = bool(pick and _DIR_KEY.get(pick_label) == actual_dir)
            if hit:
                dir_hit += 1
            if r.score_hit:
                score_hit += 1
            if r.goals_hit:
                goals_hit += 1

            odds = _spf(m)
            payout = 0.0
            if pick and odds and _DIR_KEY.get(pick_label):
                field = {"H": "胜", "D": "平", "A": "负"}[_DIR_KEY[pick_label]]
                try:
                    price = float(odds[field])
                    roi_n += 1
                    if hit:
                        payout = (price - 1.0) * 2.0  # 单倍 2 元
                        bets_hit += 1
                    profit += payout - 2.0  # 未中损失本金 2 元
                except (ValueError, KeyError, TypeError):
                    pass

            # 比分注：单倍 2 元，命中按比分赔率返还（36 种比分 + 胜/平/负其他）
            spick = next((f for f in (m.forecasts or []) if f.kind == "score" and f.rank == 1), None)
            s_odds = ((m.extras or {}).get("odds_full") or {}).get("score") or {}
            if spick and s_odds:
                s_key = str(r.full_score).replace(" ", "").replace("-", ":")
                price_s = s_odds.get(s_key)
                if not price_s:
                    try:
                        hg_s, ag_s = (int(x) for x in str(r.full_score).replace(" ", "").split("-")[:2])
                        other = "胜其他" if hg_s > ag_s else ("平其他" if hg_s == ag_s else "负其他")
                        price_s = s_odds.get(other)
                    except ValueError:
                        price_s = None
                if price_s:
                    try:
                        s_roi_n += 1
                        if r.score_hit:
                            s_profit += (float(price_s) - 1.0) * 2.0
                        else:
                            s_profit -= 2.0
                    except (ValueError, TypeError):
                        pass

            cl = conf.setdefault(m.confidence or "none", [0, 0])
            cl[0] += 1
            cl[1] += int(hit)
            lg = league.setdefault(m.competition or "其他", [0, 0, 0, 0.0])
            lg[0] += 1
            lg[1] += int(hit)
            if pick and odds and _DIR_KEY.get(pick_label):
                field = {"H": "胜", "D": "平", "A": "负"}[_DIR_KEY[pick_label]]
                try:
                    price = float(odds[field])
                    lg[2] += 1
                    lg[3] += (price - 1.0) if hit else -1.0
                except (ValueError, KeyError, TypeError):
                    pass
            dm = day_map.setdefault(d.date, [0, 0])
            dm[0] += 1
            dm[1] += int(hit)

            recent.append({
                "date": d.date, "league": m.competition or "其他", "pair": _op(m),
                "pick": pick_label, "pick_prob": round((pick.prob or 0) * 100, 1) if pick else 0.0,
                "score": r.full_score, "hit": hit,
            })

    conf_rows = [
        {"conf": k, "n": v[0], "hit": v[1], "rate": _rate(v[1], v[0])}
        for k, v in conf.items()
    ]
    conf_order = {"high": 0, "medium": 1, "low": 2, "none": 3}
    conf_rows.sort(key=lambda x: conf_order.get(x["conf"], 9))

    league_rows = [
        {"league": k, "n": v[0], "hit": v[1], "rate": _rate(v[1], v[0]),
         "roi_n": v[2], "roi": round(v[3] / v[2] * 100, 1) if v[2] else None}
        for k, v in league.items()
    ]
    league_rows.sort(key=lambda x: (-x["rate"], -x["n"]))

    day_rows = [
        {"date": k, "n": v[0], "hit": v[1], "rate": _rate(v[1], v[0])}
        for k, v in sorted(day_map.items())
    ]

    return {
        "total": total, "dir_hit": dir_hit, "dir_rate": _rate(dir_hit, total),
        "score_hit": score_hit, "score_rate": _rate(score_hit, total),
        "goals_hit": goals_hit, "goals_rate": _rate(goals_hit, total),
        "roi_n": roi_n, "roi": round(profit / (roi_n * 2) * 100, 1) if roi_n else None,
        "profit": round(profit, 1), "bets_hit": bets_hit,
        "score_roi_n": s_roi_n,
        "score_roi": round(s_profit / (s_roi_n * 2) * 100, 1) if s_roi_n else None,
        "score_profit": round(s_profit, 1),
        "confs": conf_rows, "leagues": league_rows, "daily": day_rows,
        "recent": recent[-200:][::-1],
    }


def _implied(m: "Match") -> tuple[float, float, float] | None:
    spf = _spf(m)
    if not spf:
        return None
    try:
        raw = [1 / float(spf[k]) for k in ("胜", "平", "负")]
    except (ValueError, ZeroDivisionError, KeyError, TypeError):
        return None
    s = sum(raw) or 1
    return tuple(round(x / s * 100, 1) for x in raw)  # type: ignore[return-value]


def odds_alerts(days: list[Day], data_dir: Path | None = None) -> dict:
    """赔率异动 / 模型分歧：初盘→临场变化排行 + 模型概率与市场隐含概率差。"""
    data_dir = data_dir or Path(__file__).resolve().parent.parent / "data"
    tp = data_dir / "odds_ticks.json"
    ticks: dict = {}
    updated = None
    if tp.exists():
        try:
            obj = json.loads(tp.read_text(encoding="utf-8"))
            ticks = obj.get("ticks") or {}
            updated = obj.get("updated")
        except (ValueError, OSError):
            pass

    moves: list[dict] = []
    diverges: list[dict] = []
    for d in days:
        for m in d.matches:
            ex = m.extras or {}
            model = (ex.get("prob_home"), ex.get("prob_draw"), ex.get("prob_away"))
            if any(x is None for x in model):
                continue
            key = f"{d.date}_{m.home.name}_{m.away.name}"

            market = _implied(m)
            if market:
                md = [float(x) for x in model]
                diff = round(sum(abs(md[i] - market[i]) for i in range(3)) / 3, 1)
                edge_i = max(range(3), key=lambda i: md[i] - market[i])
                diverges.append({
                    "date": d.date, "league": m.competition or "其他", "pair": _op(m),
                    "model": [round(x, 1) for x in md], "market": list(market),
                    "edge_dir": ["主胜", "平", "客胜"][edge_i],
                    "edge": round(md[edge_i] - market[edge_i], 1),
                    "diff": diff, "finished": bool((m.result and m.result.full_score)),
                })

            arr = ticks.get(key) or []
            if len(arr) >= 2:
                try:
                    change = [round(float(arr[-1][k]) - float(arr[0][k]), 2) for k in ("胜", "平", "负")]
                except (KeyError, ValueError, TypeError, IndexError):
                    change = None
                if change:
                    moves.append({
                        "date": d.date, "league": m.competition or "其他", "pair": _op(m),
                        "first": [arr[0].get(k) for k in ("胜", "平", "负")],
                        "last": [arr[-1].get(k) for k in ("胜", "平", "负")],
                        "change": change, "absmax": max(abs(x) for x in change),
                        "n": len(arr), "finished": bool((m.result and m.result.full_score)),
                    })

    moves.sort(key=lambda x: -x["absmax"])
    diverges.sort(key=lambda x: -x["diff"])
    return {
        "moves": moves[:60], "diverges": diverges[:60],
        "move_total": len(moves), "diverge_total": len(diverges),
        "ticks_updated": updated,
    }


def data_health(data_dir: Path, days: list[Day]) -> dict:
    """数据健康：源文件新鲜度、规模、交易日与完赛回填覆盖。"""
    sources = [
        ("days", "每日交易日", "days"),
        ("results_data.json", "赛果库", "json"),
        ("odds_data.json", "竞彩赔率库", "json"),
        ("odds_full.json", "全玩法赔率", "json"),
        ("odds_ticks.json", "赔率时序", "json"),
        ("live_scores.json", "实时比分", "json"),
        ("fixtures.json", "未来赛程", "json"),
        ("history.json", "历史战力池", "json"),
        ("injuries.json", "伤停", "json"),
        ("weather.json", "天气", "json"),
        ("referee.json", "裁判", "json"),
        ("sporttery_standings.json", "积分榜", "json"),
    ]
    rows = []
    for fn, label, kind in sources:
        p = data_dir / fn
        if not p.exists():
            rows.append({"label": label, "file": fn, "detail": "—", "mtime": "", "status": "缺失"})
            continue
        st = p.stat()
        mtime = datetime.fromtimestamp(st.st_mtime).strftime("%m-%d %H:%M")
        if kind == "days":
            detail = f"{sum(1 for x in p.glob('*.json'))} 个交易日"
        else:
            try:
                obj = json.loads(p.read_text(encoding="utf-8"))
                detail = f"{len(obj) if isinstance(obj, (dict, list)) else 0} 条"
            except (ValueError, OSError):
                detail = "解析失败"
        age_h = (datetime.now().timestamp() - st.st_mtime) / 3600
        status = "正常" if age_h < 48 else ("偏旧" if age_h < 168 else "陈旧")
        rows.append({"label": label, "file": fn, "detail": detail, "mtime": mtime, "status": status})

    total = sum(len(d.matches) for d in days)
    done = sum(1 for d in days for m in d.matches if _finished(m))
    rows.append({"label": "交易日覆盖", "file": "days/*", "detail": f"{len(days)} 天 / {total} 场 / 完赛 {done}",
                 "mtime": "", "status": "正常" if len(days) > 30 else "偏旧"})
    return {"rows": rows, "days": len(days), "total": total, "done": done}
