#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""FotMob 当日实时比分（非竞彩场次）→ data/fotmob_live.json。

来源：FotMob /api/data/matches?date=YYYYMMDD&timezone=Asia/Shanghai
（按北京时间自然日返回该日全部联赛的实时状态、比分与比赛分钟）。

由宿主侧 collect_lottery.py 每分钟调度，为非竞彩赛程卡提供实时状态；
live_server.live_for() 读本文件补入实时数据，静态构建也按此覆盖赛程库状态。
"""
from __future__ import annotations
import concurrent.futures as cf
import datetime as dt
import importlib.util
import json
import pathlib as _pathlib
import re
import sys
import urllib.request

ROOT = _pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
from matlas.config import write_text_safe  # noqa: E402

LEAGUES = ROOT / "data" / "fotmob_leagues.json"
OUT = ROOT / "data" / "fotmob_live.json"
OUT_RED = ROOT / "data" / "fotmob_red_cards.json"
TEAM_DIR = ROOT / "assets" / "logo" / "fmteams"

spec = importlib.util.spec_from_file_location(
    "fdc", _pathlib.Path(__file__).with_name("_fetch_fotmob_details.py"))
fdc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fdc)

spec_zh = importlib.util.spec_from_file_location(
    "team_zh", _pathlib.Path(__file__).with_name("_update_team_zh.py"))
team_zh = importlib.util.module_from_spec(spec_zh)
spec_zh.loader.exec_module(team_zh)


def _minute(st: dict) -> str:
    lt = st.get("liveTime") or {}
    m = re.search(r"\d+", str(lt.get("short") or ""))
    if m:
        return m.group(0) + "'"
    m = re.match(r"(\d+)", str(lt.get("long") or ""))
    return (m.group(1) + "'") if m else ""


def _status_word(st: dict) -> str:
    if st.get("finished"):
        return "已取消" if st.get("cancelled") else "已结束"
    if st.get("started") or st.get("ongoing"):
        return "进行中"
    if st.get("cancelled"):
        return "已延期"
    return "未开赛"


def _score(m: dict, st: dict) -> str:
    sc = str(st.get("scoreStr") or "").strip()
    if sc:
        return re.sub(r"\s*-\s*", "-", sc)
    if not (st.get("started") or st.get("finished")):
        return ""
    h = (m.get("home") or {}).get("score")
    a = (m.get("away") or {}).get("score")
    if isinstance(h, (int, float)) and isinstance(a, (int, float)):
        return f"{int(h)}-{int(a)}"
    return ""


def _fetch_day(day: dt.date, known: set[str]) -> dict[str, dict]:
    d = fdc.api(f"/api/data/matches?date={day.strftime('%Y%m%d')}"
                "&timezone=Asia%2FShanghai", timeout=25)
    out: dict[str, dict] = {}
    for lg in (d or {}).get("leagues") or []:
        if (str(lg.get("primaryId") or "") not in known
                and str(lg.get("id") or "") not in known):
            continue
        for m in lg.get("matches") or []:
            st = m.get("status") or {}
            mid = str(m.get("id") or "")
            utc = str(st.get("utcTime") or "")
            if not mid or not utc:
                continue
            out[mid] = {
                "utc": utc,
                "status": _status_word(st),
                "finished": bool(st.get("finished")),
                "started": bool(st.get("started") or st.get("ongoing")),
                "ongoing": bool(st.get("ongoing")),
                "cancelled": bool(st.get("cancelled")),
                "score": _score(m, st),
                "minute": _minute(st) if (st.get("started") or st.get("ongoing"))
                and not st.get("finished") else "",
                "home": str((m.get("home") or {}).get("name") or ""),
                "away": str((m.get("away") or {}).get("name") or ""),
                "home_id": str((m.get("home") or {}).get("id") or ""),
                "away_id": str((m.get("away") or {}).get("id") or ""),
                # FotMob 当日接口直接给出真实红牌张数（无红牌时字段缺省）。
                "red_cards": {
                    "home": int(st.get("numberOfHomeRedCards") or 0),
                    "away": int(st.get("numberOfAwayRedCards") or 0),
                },
            }
    return out


def _crest(tid: str) -> bool:
    if not tid.isdigit():
        return False
    dst = TEAM_DIR / f"{tid}.png"
    if dst.exists() and dst.stat().st_size > 200:
        return False
    url = f"https://images.fotmob.com/image_resources/logo/teamlogo/{tid}.png"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            raw = r.read()
        if len(raw) > 200:
            dst.write_bytes(raw)
            return True
    except Exception:  # noqa: BLE001
        pass
    return False


def sync_crests(matches: dict[str, dict]) -> int:
    """当日赛程球队缺队徽时即时补齐（assets/logo/fmteams/<teamId>.png）。"""
    ids = set()
    for v in matches.values():
        for k in ("home_id", "away_id"):
            tid = str(v.get(k) or "")
            if tid.isdigit():
                ids.add(tid)
    if not ids:
        return 0
    TEAM_DIR.mkdir(parents=True, exist_ok=True)
    done = 0
    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        for new in ex.map(_crest, sorted(ids)):
            if new:
                done += 1
    return done


def update_red_history(out: dict[str, dict]) -> int:
    """把当日接口的官方红牌数并入长期映射；滚动快照过期后历史归档仍能显示。"""
    try:
        old = json.loads(OUT_RED.read_text(encoding="utf-8")).get("matches") or {}
    except (OSError, ValueError, AttributeError):
        old = {}
    red: dict[str, dict] = {}
    for mid, v in old.items():
        try:
            h, a = int((v or {}).get("home") or 0), int((v or {}).get("away") or 0)
        except (TypeError, ValueError, AttributeError):
            continue
        if str(mid).isdigit() and (h > 0 or a > 0):
            red[str(mid)] = {"home": h, "away": a}
    for mid, v in out.items():
        rc = v.get("red_cards") if isinstance(v, dict) else None
        if not isinstance(rc, dict) or not str(mid).isdigit():
            continue
        try:
            h, a = int(rc.get("home") or 0), int(rc.get("away") or 0)
        except (TypeError, ValueError):
            continue
        if h > 0 or a > 0:
            red[str(mid)] = {"home": h, "away": a}
        elif str(mid) in red:
            del red[str(mid)]
    write_text_safe(OUT_RED, json.dumps(
        {"updated": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "matches": red},
        ensure_ascii=False, separators=(",", ":")))
    return len(red)


def main() -> int:
    try:
        leagues = json.loads(LEAGUES.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        leagues = {}
    known = {str((v or {}).get("league_id") or "").strip()
             for v in leagues.values()} - {""}
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()
    days = [today - dt.timedelta(days=1), today, today + dt.timedelta(days=1)]
    out: dict[str, dict] = {}
    ok = 0
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        for res in ex.map(lambda d: _fetch_day(d, known), days):
            if res:
                ok += 1
            out.update(res)
    if not ok:
        print("[fm-live] 全部日期拉取失败，保留旧文件")
        return 1
    payload = {"updated": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
               "matches": out}
    write_text_safe(OUT, json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    red_total = update_red_history(out)
    # 接入规则：当日赛程出现未映射英文队名时自动补齐（无缺口直接返回、不发网络请求）。
    try:
        zh = team_zh.update_mapping()
        if zh.get("missing"):
            print(f"[team-zh] missing={zh['missing']} added={zh['added']}")
    except Exception as ex:  # noqa: BLE001
        print(f"[team-zh] 映射更新失败（保留旧映射）：{type(ex).__name__}: {ex}")
    live_n = sum(1 for v in out.values() if v.get("status") == "进行中")
    new_c = sync_crests(out)
    print(f"[fm-live] days={ok}/{len(days)} matches={len(out)} live={live_n} red_history={red_total}"
          + (f" crest+{new_c}" if new_c else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
