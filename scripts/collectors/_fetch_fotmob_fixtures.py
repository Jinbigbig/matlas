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
TEAM_DIR = ROOT / "assets" / "logo" / "fmteams"

spec = importlib.util.spec_from_file_location("fdc", _pathlib.Path(__file__).with_name("_fetch_fotmob_details.py"))
fdc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fdc)

spec_zh = importlib.util.spec_from_file_location(
    "team_zh", _pathlib.Path(__file__).with_name("_update_team_zh.py"))
team_zh = importlib.util.module_from_spec(spec_zh)
spec_zh.loader.exec_module(team_zh)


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
    """复用明细采集器的签名与请求封装（x-mas 动态提取，官网更新自动适配）。"""
    return fdc.api(path, timeout=timeout)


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


def _fetch_crest(tid: str) -> bool:
    dst = TEAM_DIR / f"{tid}.png"
    if dst.exists() and dst.stat().st_size > 200:
        return False
    url = f"https://images.fotmob.com/image_resources/logo/teamlogo/{tid}.png"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=12) as r:
            raw = r.read()
        if len(raw) > 200:
            dst.write_bytes(raw)
            return True
    except Exception:  # noqa: BLE001
        pass
    return False


def sync_crests(payload: dict) -> int:
    """赛程里出现的球队队徽补全（只缺才下，幂等）。"""
    ids = set()
    for v in (payload.get("leagues") or {}).values():
        for m in (v or {}).get("matches") or []:
            for s in ("home", "away"):
                tid = str((m.get(s) or {}).get("id") or "")
                if tid.isdigit():
                    ids.add(tid)
    TEAM_DIR.mkdir(parents=True, exist_ok=True)
    done = 0
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for new in ex.map(_fetch_crest, sorted(ids)):
            if new:
                done += 1
    print(f"[crest] fixtures teams={len(ids)} new={done} "
          f"total={len(list(TEAM_DIR.glob('*.png')))}")
    return done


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
    if ok:
        OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        sync_crests(payload)
        # 接入规则：新赛程若出现未映射英文队名，立即用 163 今日页补齐映射（无缺口零网络）。
        try:
            zh = team_zh.update_mapping(payload)
            if zh.get("missing"):
                print(f"[team-zh] missing={zh['missing']} added={zh['added']}")
        except Exception as ex:  # noqa: BLE001
            print(f"[team-zh] 映射更新失败（保留旧映射）：{type(ex).__name__}: {ex}")
    else:
        print("[!] 全部联赛拉取失败，保留旧文件不覆盖")
    print(f"[ok] leagues={ok}/{len(items)} matches={sum(len(v['matches']) for v in out.values())} fail={fail}")


if __name__ == "__main__":
    main()
