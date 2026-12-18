#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""补充采集 FotMob 单场详情里旧采集器未保留的展示型字段 → data/fotmob_rich.json。

来源仍是官网同源接口（matchDetails + heatmap）：
  - 球员热图（/api/data/heatmap/match/<id>/heatmaps，按 optaId 映射到球员 id）
  - 球员位置（positionId / usualPlayingPositionId）、教练 id/头像
  - 裁判 id/头像、天气温度
仅提取渲染所需字段，不臆造。请求需带官网校验 Cookie（turnstile_verified）与 x-mas 签名；
Cookie 从 .tmp/fm_state.json 读取（浏览器访问过后保存）。
"""
from __future__ import annotations
import concurrent.futures as cf
import datetime as dt
import importlib.util
import json
import pathlib as _pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request
import zlib

ROOT = _pathlib.Path(__file__).resolve().parent.parent.parent
DETAILS = ROOT / "data" / "fotmob_details.json"
OUT = ROOT / "data" / "fotmob_rich.json"
STATE = ROOT / ".tmp" / "fm_state.json"

spec = importlib.util.spec_from_file_location("fdc", _pathlib.Path(__file__).with_name("_fetch_fotmob_details.py"))
fdc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fdc)

IMG = "https://images.fotmob.com/image_resources/playerimages/{}.png"


def _cookie() -> str:
    try:
        st = json.loads(STATE.read_text(encoding="utf-8"))
        for c in st.get("cookies", []):
            if c.get("name") == "turnstile_verified":
                return c.get("value", "")
    except Exception:
        pass
    return ""


COOKIE = _cookie()


def api_json(path: str, timeout: int = 40):
    url = "https://www.fotmob.com" + path
    h = {
        "User-Agent": fdc.UA,
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.fotmob.com/",
    }
    if COOKIE:
        h["Cookie"] = f"turnstile_verified={COOKIE}"
    h.update(fdc._signed_headers(url))
    try:
        raw = urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout).read()
        return json.loads(raw.decode("utf-8", "ignore"))
    except Exception:
        return None


def fetch_one(item, prev_match=None):
    code, fm_id = item
    md = api_json(f"/api/data/matchDetails?matchId={fm_id}")
    if not md:
        return code, None, "matchDetails failed"
    c = md.get("content") or {}
    out: dict = {"fmId": str(fm_id)}
    w = c.get("weather") or {}
    if w.get("temperature") is not None:
        out["weather"] = w.get("temperature")

    info = (c.get("matchFacts") or {}).get("infoBox") or {}
    ref = info.get("Referee") or {}
    if ref.get("id"):
        out["referee"] = {"id": str(ref["id"]), "img": IMG.format(ref["id"])}

    # lineup: coach + positions
    lu = c.get("lineup") or {}
    lu_out = {}
    for side_key, side_out in (("homeTeam", "home"), ("awayTeam", "away")):
        t = lu.get(side_key) or {}
        coach = t.get("coach") or {}
        cevents = [e.get("type") for e in ((coach.get("performance") or {}).get("events") or [])]
        side_obj = {
            "coach": {
                "id": str(coach.get("id") or ""),
                "name": coach.get("name") or "",
                "img": IMG.format(coach["id"]) if coach.get("id") else "",
                "yellow": "yellowCard" in cevents,
                "red": "redCard" in cevents,
            },
            "players": {},
            "unavailable": [],
        }
        for grp in ("starters", "subs"):
            for p in (t.get(grp) or []):
                pid = str(p.get("id") or "")
                if pid:
                    side_obj["players"][pid] = {
                        "posId": p.get("positionId"),
                        "usual": p.get("usualPlayingPositionId"),
                    }
        for u in (t.get("unavailable") or []):
            un = u.get("unavailability") or {}
            side_obj["unavailable"].append({
                "id": str(u.get("id") or ""),
                "name": u.get("name") or "",
                "img": IMG.format(u["id"]) if u.get("id") else "",
                "type": un.get("type") or "",
                "expectedReturn": un.get("expectedReturn") or "",
                "expectedReturnDate": un.get("expectedReturnDate") or "",
                "injuryId": un.get("injuryId"),
            })
        lu_out[side_out] = side_obj
    out["lineup"] = lu_out

    # 射门明细（弹层射门地图/球门示意需要 shotType、situation、eventType、xGOT、onGoalShot 等）
    sm_shots = (c.get("shotmap") or {}).get("shots") or []
    out["shotmap"] = [
        {
            "id": s.get("id"),
            "playerId": str(s.get("playerId") or ""),
            "teamId": str(s.get("teamId") or ""),
            "eventType": s.get("eventType") or "",
            "x": s.get("x"),
            "y": s.get("y"),
            "min": s.get("min"),
            "minAdded": s.get("minAdded"),
            "expectedGoals": s.get("expectedGoals"),
            "expectedGoalsOnTarget": s.get("expectedGoalsOnTarget"),
            "shotType": s.get("shotType") or "",
            "situation": s.get("situation") or "",
            "isOwnGoal": bool(s.get("isOwnGoal")),
            "isOnTarget": bool(s.get("isOnTarget")),
            "isBlocked": bool(s.get("isBlocked")),
            "onGoalShot": s.get("onGoalShot"),
            "goalCrossedY": s.get("goalCrossedY"),
            "goalCrossedZ": s.get("goalCrossedZ"),
            "teamColor": s.get("teamColor") or "",
        }
        for s in sm_shots
    ]

    # 完整球员统计（含 hideInPopupCard 标记与 0 值行，弹层用目标站完整字段）
    ps_stats = {}
    for pid, pv in (c.get("playerStats") or {}).items():
        groups = []
        for g in (pv.get("stats") or []):
            rows = {}
            for label, item in (g.get("stats") or {}).items():
                st = item.get("stat") or {}
                v = st.get("value")
                rows[label] = {
                    "v": 0 if v is None else v,
                    "total": st.get("total"),
                    "hide": bool(item.get("hideInPopupCard")),
                }
            if rows:
                groups.append({"title": g.get("title") or "", "rows": rows})
        ps_stats[str(pid)] = {"name": pv.get("name") or "", "groups": groups}
    out["playerStats"] = ps_stats

    # heatmaps: optaId -> circles, remap to fotmob player id
    # 已采集过的场次直接复用，避免重复请求与偶发失败
    if prev_match and prev_match.get("heatmaps"):
        out["heatmaps"] = prev_match["heatmaps"]
        return code, out, ""
    hm_path = (f"/api/data/heatmap/match/{fm_id}/heatmaps?heatmapUrl="
               + urllib.parse.quote(f"https://pub.fotmob.com/prod/db/api/heatmap/match/{fm_id}", safe="")
               + "&theme=light")
    hm = api_json(hm_path)
    if not hm:
        if prev_match and prev_match.get("heatmaps"):
            out["heatmaps"] = prev_match["heatmaps"]
        return code, out, "heatmap failed"
    players_hm = hm.get("players") or {}
    ps = c.get("playerStats") or {}
    by_player = {}
    for pid, p in ps.items():
        opta = str(p.get("optaId") or "")
        if opta and f"p{opta}" in players_hm:
            by_player[str(pid)] = players_hm[f"p{opta}"]
    # 兜底：lineup 中有 heatmap 但 stats 无 opta 的（一般不发生）
    out["heatmaps"] = by_player
    if hm.get("template"):
        out["_template"] = hm["template"]
    return code, out, ""


def main():
    sys.path.insert(0, str(ROOT))
    from matlas import fmstore
    details = fmstore.load_all()
    items = []
    for code, d in details.items():
        if d.get("match_id"):
            items.append((code, str(d["match_id"])))
    prev = {}
    if OUT.exists():
        try:
            prev = json.loads(OUT.read_text(encoding="utf-8"))
        except Exception:
            prev = {}
    prev_matches = prev.get("matches") or {}
    template = prev.get("heatmapTemplate") or ""
    matches = {}
    errors = []
    done = 0
    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(fetch_one, it, prev_matches.get(it[0])) for it in items]
        for fut in cf.as_completed(futs):
            code, out, err = fut.result()
            if out:
                tpl = out.pop("_template", "")
                if tpl and not template:
                    template = tpl
                matches[code] = out
                done += 1
            elif code in prev_matches:
                matches[code] = prev_matches[code]
            if err:
                errors.append(f"{code}: {err}")
            if done % 20 == 0 and done:
                print(f"[i] {done}/{len(items)}")
    payload = {
        "updated": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "heatmapTemplate": template,
        "matches": matches,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[ok] {len(matches)} matches, template={len(template)}, errors={len(errors)}")
    for e in errors[:10]:
        print("  !", e)


if __name__ == "__main__":
    main()
