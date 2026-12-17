#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""采集各联赛整季赛程（用于单场页右栏「同轮赛程」真实数据）→ data/fotmob_fixtures.json。

来源：FotMob /api/data/leagues?id=<leagueId> 的 fixtures.allMatches。
联赛 id 取自 data/fotmob_leagues.json（已有同源映射），仅保留渲染所需字段：
轮次、主客队名/id、状态、比分、开赛时间。不臆造。
"""
from __future__ import annotations
import concurrent.futures as cf
import datetime as dt
import importlib.util
import json
import pathlib as _pathlib
import urllib.request

ROOT = _pathlib.Path(__file__).resolve().parent.parent.parent
LEAGUES = ROOT / "data" / "fotmob_leagues.json"
OUT = ROOT / "data" / "fotmob_fixtures.json"
STATE = ROOT / ".tmp" / "fm_state.json"

spec = importlib.util.spec_from_file_location("fdc", _pathlib.Path(__file__).with_name("_fetch_fotmob_details.py"))
fdc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fdc)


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


def fetch_league(item):
    comp, lid = item
    data = api_json(f"/api/data/leagues?id={lid}")
    if not data:
        return comp, None
    all_matches = ((data.get("fixtures") or {}).get("allMatches")) or []
    rows = []
    for m in all_matches:
        st = m.get("status") or {}
        rows.append({
            "round": str(m.get("round") or ""),
            "id": str(m.get("id") or ""),
            "home": {"id": str((m.get("home") or {}).get("id") or ""), "name": (m.get("home") or {}).get("name") or ""},
            "away": {"id": str((m.get("away") or {}).get("id") or ""), "name": (m.get("away") or {}).get("name") or ""},
            "utc": st.get("utcTime") or "",
            "finished": bool(st.get("finished")),
            "started": bool(st.get("started")),
            "score": st.get("scoreStr") or "",
        })
    return comp, {"leagueId": str(lid), "matches": rows}


def main():
    leagues = json.loads(LEAGUES.read_text(encoding="utf-8"))
    items = []
    for comp, v in leagues.items():
        lid = str((v or {}).get("league_id") or "").strip()
        if lid.isdigit():
            items.append((comp, lid))
    out = {}
    ok = 0
    fail = []
    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        for comp, res in ex.map(fetch_league, items):
            if res and res["matches"]:
                out[comp] = res
                ok += 1
            else:
                fail.append(comp)
    payload = {"updated": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "leagues": out}
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[ok] leagues={ok}/{len(items)} matches={sum(len(v['matches']) for v in out.values())} fail={fail}")


if __name__ == "__main__":
    main()
