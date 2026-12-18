"""联赛「最佳阵容」数据：按 FotMob 赛程的已完赛轮次，从站内单场明细的球员评分里
选出该轮 4-4-2 最佳 11 人（1 门将 / 4 后卫 / 4 中场 / 2 前锋，全部为真实评分）。

输出结构（写入 data/next/league_xi.json）：
    { 联赛中文名: [ {round, label, players: [{id,name,rating,line,team,teamId}]}, ... ] }
每个联赛最多保留最近 3 个已完赛轮次，不足 11 人或解析不到的轮次跳过。
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

LINE_NEED = (("GK", 1), ("D", 4), ("M", 4), ("F", 2))


def _side_lineup(det: dict, side: str, fallback_id: str) -> tuple[str, str, list[dict]]:
    """取单场某队首发，按阵型与 x 坐标分成 门将/后卫/中场/前锋 三线。"""
    lu = ((det.get("lineup") or {}).get(side)) or {}
    tm = ((det.get("teams") or {}).get(side)) or {}
    tid = str(tm.get("id") or fallback_id or "")
    tname = str(tm.get("name") or "")
    starters = [p for p in (lu.get("starters") or []) if isinstance(p, dict)]
    if len(starters) < 11:
        return tid, tname, []
    def xkey(p):
        x = p.get("x")
        return x if isinstance(x, (int, float)) else 9.0
    srt = sorted(starters, key=xkey)
    nums = [int(n) for n in re.findall(r"\d+", str(lu.get("formation") or ""))]
    if nums and sum(nums) == len(srt) - 1:
        dline = nums[0]
        fline = nums[-1] if len(nums) > 1 else 0
        mline = len(srt) - 1 - dline - fline
    else:
        dline, mline, fline = 4, 4, len(srt) - 1 - 8
    out = []
    for i, p in enumerate(srt):
        if i == 0:
            line = "GK"
        elif i <= dline:
            line = "D"
        elif i <= dline + mline:
            line = "M"
        else:
            line = "F"
        rt = p.get("rating")
        if not isinstance(rt, (int, float)):
            continue
        out.append({
            "id": str(p.get("id") or ""),
            "name": str(p.get("name") or ""),
            "rating": round(float(rt), 1),
            "line": line,
            "team": tname,
            "teamId": tid,
        })
    return tid, tname, out


def build(data_dir: Path) -> dict:
    fx_path = data_dir / "fotmob_fixtures.json"
    lg_path = data_dir / "fotmob_leagues.json"
    ddir = data_dir / "fotmob_details"
    if not fx_path.exists() or not lg_path.exists() or not ddir.is_dir():
        return {}
    try:
        fx_leagues = (json.loads(fx_path.read_text(encoding="utf-8")) or {}).get("leagues") or {}
        leagues = json.loads(lg_path.read_text(encoding="utf-8")) or {}
    except (OSError, ValueError):
        return {}

    # 明细索引：按 (主队id, 客队id) 分组，配对同一场次可能有多种记录时按日期最近取
    idx: dict[tuple[str, str], list[tuple[str, dict]]] = defaultdict(list)
    for p in ddir.glob("*.json"):
        try:
            det = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        t = det.get("teams") or {}
        hi = str((t.get("home") or {}).get("id") or "")
        ai = str((t.get("away") or {}).get("id") or "")
        if hi and ai:
            idx[(hi, ai)].append((str(det.get("match_id") or p.stem), det))

    def pick_detail(home_id: str, away_id: str, utc: str) -> dict | None:
        cands = idx.get((home_id, away_id))
        if not cands:
            return None
        # utc 转北京日期，与 match_id 前 10 位比较
        try:
            from datetime import datetime, timedelta, timezone
            bj = (datetime.fromisoformat(utc.replace("Z", "+00:00"))
                  + timedelta(hours=8)).date().isoformat()
        except ValueError:
            bj = utc[:10]
        for mid, det in cands:
            if mid[:10] == bj:
                return det
        for mid, det in cands:
            try:
                from datetime import date
                d0 = date.fromisoformat(bj)
                d1 = date.fromisoformat(mid[:10])
                if abs((d0 - d1).days) <= 1:
                    return det
            except ValueError:
                continue
        return cands[0][1]

    out: dict[str, list[dict]] = {}
    for name, info in leagues.items():
        rounds_map = (fx_leagues.get(name) or {}).get("matches") or []
        if not rounds_map:
            continue
        by_round: dict[str, list[dict]] = defaultdict(list)
        for m in rounds_map:
            r = str(m.get("round") or "")
            if r:
                by_round[r].append(m)
        finished: list[str] = []
        for r, ms in by_round.items():
            done = [m for m in ms if m.get("finished")]
            if len(done) >= 5 and len(done) >= len(ms) - 1:
                finished.append(r)
        if finished and all(r.isdigit() for r in finished):
            finished.sort(key=lambda r: int(r), reverse=True)
        else:
            finished.sort(key=lambda r: max(str(m.get("utc") or "") for m in by_round[r]), reverse=True)

        rounds_out: list[dict] = []
        for r in finished[:4]:
            pool: list[dict] = []
            for m in by_round[r]:
                if not m.get("finished"):
                    continue
                hm = m.get("home") or {}
                am = m.get("away") or {}
                hi, ai = str(hm.get("id") or ""), str(am.get("id") or "")
                if not hi or not ai:
                    continue
                det = pick_detail(hi, ai, str(m.get("utc") or ""))
                if not det:
                    continue
                for side, tid in (("home", hi), ("away", ai)):
                    _, _, players = _side_lineup(det, side, tid)
                    pool.extend(players)
            if len(pool) < 11:
                continue
            used: set[str] = set()
            chosen: list[dict] = []
            for line, n in LINE_NEED:
                cand = sorted([p for p in pool if p["line"] == line], key=lambda p: -p["rating"])
                got = 0
                for p in cand:
                    if got >= n:
                        break
                    key = p["id"] or (p["name"] + p["team"])
                    if key in used:
                        continue
                    used.add(key)
                    chosen.append(p)
                    got += 1
            if len(chosen) < 11:
                for p in sorted(pool, key=lambda p: -p["rating"]):
                    if len(chosen) >= 11:
                        break
                    key = p["id"] or (p["name"] + p["team"])
                    if key in used:
                        continue
                    used.add(key)
                    chosen.append(p)
            if len(chosen) < 11:
                continue
            rounds_out.append({
                "round": r,
                "label": f"第{r}轮" if r.isdigit() else r,
                "players": chosen,
            })
            if len(rounds_out) >= 3:
                break
        if rounds_out:
            out[name] = rounds_out
    return out
