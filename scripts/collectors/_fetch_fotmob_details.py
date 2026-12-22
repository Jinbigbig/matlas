#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""FotMob 官方公开接口采集（与 App/站点同源）→ data/fotmob_details.json

此前「实况 / 阵容 / 技术统计」只能用 ESPN，FotMob 专有的 xG / 对方禁区触球 /
球员评分 / 年龄 / 国籍 / 真实比赛势头 / 逐脚射门坐标 一直是「—」。本采集器补上这一块。

接口来源：FotMob 网页版自身调用的两个公开接口（抓包同源，App 亦同源）：

  GET https://www.fotmob.com/api/data/search/suggest?term=<队名>&hits=30&lang=en
      → 返回该队近期比赛（含 matchId / 日期 / 双方队名 / 比分）

  GET https://www.fotmob.com/api/data/matchDetails?matchId=<id>
      → content.stats / momentum / lineup / playerStats / shotmap / matchFacts.events

签名：FotMob 前端对 /api/data/* 请求加 `x-mas` 头。密钥/构建号写在官方
pages/_app-<hash>.js 里，本脚本每次运行动态提取（FotMob 部署更新后自动适配，
无需手改硬编码）：

  body = {"url": <完整URL>, "code": <Date.now()+60000>,
          "foo": <production:hash>, "buildTime": <buildTime>}
  signature = MD5( JSON.stringify(body, 紧凑) + SECRET ).upper()
  x-mas = base64( JSON.stringify({"body": body, "signature": signature}) )
  另加请求头 fotmob-client: web

匹配策略（不臆造）：
  用 data/match_details.json 里 ESPN 的英文队名 (espn_teams) + 本站日期 +
  全场比分，在 search suggest 里定位唯一 matchId；匹配不上就不写，宁缺勿错。

输出 data/fotmob_details.json（按本站 match_id 索引，字段全部来自真实数据）：
{
  "<match_id>": {
    "match_id": 5803343, "fetched_at": "...",
    "teams": {"home": {"id":9874,"name":"Sochaux","color":"#004088"}, ...},
    "top_stats": {"xg":["0.59","0.50"], "box_touches":[9,17], ...},
    "all_stats": [[{"title", "key", "stats":[...], "format"}], ...],  # 分节
    "momentum": [{"minute":0,"value":0}, ...],
    "lineup": {"home": {"rating":7,"formation":"5-3-2","coach":{...},
                        "starters":[{id,name,age,country,shirt,rating,x,y,market_value}],
                        "subs":[...]}, "away": {...}},
    "events": [{"minute":31,"type":"Card","card":"Yellow","player":"...",
                "is_home":true,"home_score":0,"away_score":0,"swap":[...]}],
    "shots": [{"x":85.8,"y":24.7,"min":3,"xg":0.042,"on_target":false,
               "is_goal":false,"player":"...","team_color":"#..."}],
    "player_stats": {"<fotmob_player_id>": {"name":..., "rating":..., "groups":[...]}}
  }
}

用法：
    python scripts/collectors/_fetch_fotmob_details.py                # 近 30 天
    python scripts/collectors/_fetch_fotmob_details.py --days 90
    python scripts/collectors/_fetch_fotmob_details.py --date 2026-12-14
    python scripts/collectors/_fetch_fotmob_details.py --match 5803343 --id 2026-12-14-003
"""
from __future__ import annotations

import argparse
import os
import base64
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import pathlib as _pathlib
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = _pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
from matlas import fmstore  # noqa: E402
OUT = fmstore.DETAIL_DIR
ROUNDS = ROOT / "data" / "fotmob_rounds.json"
DETAILS = ROOT / "data" / "match_details.json"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

# ---- 签名参数（运行时从官方 JS 动态提取，失效自动刷新）----
_SIGN: dict[str, str] = {}
_SIGN_LOCK = threading.Lock()

# 备用值：官网结构变动、动态提取失败时兜底（2026-12-18 抓取）
_FALLBACK = {
    "foo": "production:b525caf7f8c805a0be0099db827350ad875c60e9",
    "buildTime": "1797597267951",
    "secret": "0e3815f07e994ece3712d55bc9c2ba127e492b2006f53fb9b7beb4e1de3fa9a3",
}
# Turnstile 校验后的会话 Cookie + 浏览器 UA（接口 403 TURNSTILE_REQUIRED 时由 Edge 会话脚本刷新）
SESSION = ROOT / "data" / ".fotmob_session.json"
SESSION_HELPER = ROOT / "prototype" / "next-match" / "visual" / "fotmob_session.mjs"
_SESSION: dict = {}
_SESSION_LOCK = threading.Lock()
_REFRESH_AT = [0.0]
EDGE_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
           "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36 Edg/141.0.0.0")


def _load_session(force: bool = False) -> dict:
    with _SESSION_LOCK:
        if _SESSION and not force:
            return _SESSION
        if SESSION.exists():
            try:
                d = json.loads(SESSION.read_text(encoding="utf-8"))
                if isinstance(d, dict) and d.get("cookie"):
                    _SESSION.clear()
                    _SESSION.update(d)
            except (ValueError, OSError):
                pass
        return _SESSION


def _write_session(cookie: str, ua: str = "") -> None:
    with _SESSION_LOCK:
        _SESSION.clear()
        _SESSION.update({"cookie": cookie, "ua": ua or EDGE_UA,
                         "fetched_at": dt.datetime.now().isoformat(timespec="seconds")})
        try:
            SESSION.write_text(json.dumps(_SESSION, ensure_ascii=False),
                               encoding="utf-8")
        except OSError:
            pass


def _refresh_session() -> bool:
    """调 Edge 会话脚本过 Turnstile 并导出 Cookie（30 秒内不重复触发）。"""
    now = time.time()
    if now - _REFRESH_AT[0] < 30:
        return False
    _REFRESH_AT[0] = now
    if not SESSION_HELPER.exists():
        return False
    try:
        p = subprocess.run(["node", str(SESSION_HELPER)], cwd=str(ROOT),
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=150)
        out = (p.stdout or b"").decode("utf-8", "replace")
        if p.returncode == 0:
            _load_session(force=True)
            return bool(_SESSION.get("cookie"))
        print(f"[!] FotMob 会话刷新失败: {out.strip()[-200:]}")
    except Exception as e:  # noqa: BLE001
        print(f"[!] FotMob 会话刷新异常: {type(e).__name__}: {e}")
    return False


def _http(url: str, headers: dict[str, str] | None = None, timeout: int = 25) -> str:
    sess = _load_session()
    h = {"User-Agent": sess.get("ua") or EDGE_UA,
         "Accept": "application/json, text/plain, */*",
         "Accept-Language": "en-US,en;q=0.9",
         "Referer": "https://www.fotmob.com/"}
    if sess.get("cookie"):
        h["Cookie"] = sess["cookie"]
    if headers:
        h.update(headers)
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def _load_sign() -> None:
    """从 FotMob 官网首页 + _app JS 动态提取签名所需常量。"""
    with _SIGN_LOCK:
        if _SIGN:
            return
        sign = dict(_FALLBACK)
        try:
            home = _http("https://www.fotmob.com", timeout=25)
            apps = re.findall(r'<script[^>]+src="([^"]*pages/_app-[^"]+\.js)"', home)
            if apps:
                js = _http(apps[0], timeout=25)
                m_foo = re.search(r'foo:"(production:[0-9a-f]+)"', js)
                m_build = re.search(r'buildTime:"(\d+)"', js)
                # 2026-12-18 晚官网 _app 重新打包：模板从 `${JSON.stringify(n)}<secret>` 改成
                # `${JSON.stringify(n)}<secret>`（中间多出插值右花括号），旧正则匹配不到会退回过期 secret → 401 bad-signature。
                m_secret = re.search(r'JSON\.stringify\([A-Za-z_$][\w$]*\)\}?([0-9a-f]{64})', js)
                if m_foo:
                    sign["foo"] = m_foo.group(1)
                if m_build:
                    sign["buildTime"] = m_build.group(1)
                if m_secret:
                    sign["secret"] = m_secret.group(1)
        except Exception:  # noqa: BLE001 - 兜底常量继续
            pass
        _SIGN.update(sign)
        print(f"[i] FotMob 签名：foo={_SIGN['foo'][:24]}… buildTime={_SIGN['buildTime']}")


def _signed_headers(url: str) -> dict[str, str]:
    _load_sign()
    body = {
        "url": url,
        "code": int(time.time() * 1000) + 60000,
        "foo": _SIGN["foo"],
        "buildTime": _SIGN["buildTime"],
    }
    raw = json.dumps(body, separators=(",", ":")) + _SIGN["secret"]
    signature = hashlib.md5(raw.encode("utf-8")).hexdigest().upper()
    xmas = base64.b64encode(
        json.dumps({"body": body, "signature": signature},
                   separators=(",", ":")).encode("utf-8")).decode("ascii")
    return {"x-mas": xmas, "fotmob-client": "web"}


def api(path: str, timeout: int = 25) -> dict | list | None:
    url = "https://www.fotmob.com" + path
    for attempt in (0, 1):
        try:
            raw = _http(url, _signed_headers(url), timeout=timeout)
            return json.loads(raw)
        except urllib.error.HTTPError as e:
            body = b""
            try:
                body = e.read()[:200]
            except Exception:  # noqa: BLE001
                pass
            if e.code == 403 and b"TURNSTILE" in body and attempt == 0:
                if _refresh_session():
                    continue
            return None
        except Exception:  # noqa: BLE001
            return None
    return None


def _norm(s: str) -> str:
    """队名归一：去空格/连字符/变音，便于中英来源之间比对。"""
    s = str(s or "").lower()
    s = (s.replace("fc", "").replace("club", "").replace(" cf", "")
         .replace("-", "").replace(" ", "").replace(".", ""))
    for a, b in (("à", "a"), ("á", "a"), ("â", "a"), ("ä", "a"),
                 ("é", "e"), ("è", "e"), ("ë", "e"), ("í", "i"),
                 ("ò", "o"), ("ó", "o"), ("ö", "o"), ("ù", "u"),
                 ("ü", "u"), ("ñ", "n"), ("ç", "c"), ("ý", "y")):
        s = s.replace(a, b)
    return s


def find_match_id(day: str, home_en: str, away_en: str,
                  score: str, cache: dict[str, list]) -> str | None:
    """用 ESPN 英文队名 + 日期 + 比分定位 FotMob matchId。"""
    cands: list[dict] = []
    for term in (home_en, away_en):
        key = _norm(term)
        if key in cache:
            cands.extend(cache[key])
            continue
        res = api(f"/api/data/search/suggest?term={urllib.parse.quote(term)}"
                  f"&hits=30&lang=en")
        hits = []
        for grp in (res or []) if isinstance(res, list) else []:
            for x in (grp.get("suggestions") or []):
                if x.get("type") == "match":
                    hits.append(x)
        cache[key] = hits
        cands.extend(hits)
        time.sleep(0.12)

    hn, an, nscore = _norm(home_en), _norm(away_en), _norm(score)
    seen: set[str] = set()
    for c in cands:
        mid = str(c.get("id") or "")
        if not mid or mid in seen:
            continue
        seen.add(mid)
        md = str(c.get("matchDate") or "")
        if not md.startswith(day):
            continue
        h = _norm(c.get("homeTeamName"))
        a = _norm(c.get("awayTeamName"))
        # 双方队名至少各有一端对上（ESPN / FotMob 英文写法略有差异）
        home_ok = hn in h or h in hn or an in h or h in an
        away_ok = an in a or a in an or hn in a or a in hn
        if not (home_ok and away_ok):
            continue
        sc = _norm(c.get("status", {}).get("scoreStr") or "")
        if nscore and nscore not in sc and sc not in nscore:
            continue
        return mid
    return None


def _stat_value(stat: dict) -> str:
    st = stat.get("stat") or {}
    v = st.get("value")
    if v is None:
        return ""
    if st.get("type") == "double":
        return f"{float(v):.2f}"
    return str(v)


def _extract(d: dict, our_id: str) -> dict | None:
    c = d.get("content") or {}
    header = d.get("header") or {}
    # 队名/队色：优先 lineup 里的 teamData，其次 shotmap
    colors: dict[str, str] = {}
    for sh in ((c.get("shotmap") or {}).get("shots") or []):
        tid = str(sh.get("teamId") or "")
        if tid and sh.get("teamColor"):
            colors[tid] = sh["teamColor"]
    teams: dict[str, dict] = {}
    comps = (header.get("competitions") or [{}])[0]
    for side in ("home", "away"):
        lu = (c.get("lineup") or {}).get(side + "Team") or {}
        tid = str(lu.get("id") or "")
        teams[side] = {"id": tid, "name": lu.get("name") or "",
                       "color": colors.get(tid, ""),
                       "rating": lu.get("rating"),
                       "formation": lu.get("formation")}

    # Top stats → 扁平字典（key 是 FotMob 官方字段 key）
    top: dict[str, list] = {}
    periods = ((c.get("stats") or {}).get("Periods") or {})
    for grp in (periods.get("All") or {}).get("stats") or []:
        for st in (grp.get("stats") or []):
            k = str(st.get("key") or "")
            if not k or not st.get("stats"):
                continue
            top[k] = [_stat_value(x) if isinstance(x, dict) else x
                      for x in (st.get("stats") or [])]
    all_stats = []
    for grp in (periods.get("All") or {}).get("stats") or []:
        rows = []
        for st in (grp.get("stats") or []):
            rows.append({"title": st.get("title") or "", "key": st.get("key") or "",
                         "stats": [_stat_value(x) if isinstance(x, dict) else x
                                   for x in (st.get("stats") or [])],
                         "format": st.get("format") or ""})
        if rows:
            all_stats.append({"title": grp.get("title") or "", "rows": rows})

    # 阵容（评分 / 年龄 / 国籍 / 市场价值 / 站位 / 换人）
    lineup: dict[str, dict] = {}
    for side in ("home", "away"):
        lu = (c.get("lineup") or {}).get(side + "Team") or {}

        def player(p: dict) -> dict:
            perf = p.get("performance") or {}
            hl = p.get("horizontalLayout") or {}
            subs = [e for e in (perf.get("substitutionEvents") or [])
                    if e.get("type") == "subIn"]
            return {
                "id": str(p.get("id") or ""), "name": p.get("name") or "",
                "age": p.get("age"), "country": p.get("countryName") or "",
                "shirt": str(p.get("shirtNumber") or ""),
                "rating": perf.get("rating"), "season_rating": perf.get("seasonRating"),
                "market_value": p.get("marketValue"),
                "x": hl.get("x"), "y": hl.get("y"),
                "sub_in": subs[0].get("time") if subs else None,
            }

        coach = lu.get("coach") or {}
        coach_id = str(coach.get("id") or "")
        lineup[side] = {
            "rating": lu.get("rating"), "formation": lu.get("formation"),
            "coach": {"id": coach_id,
                      "name": coach.get("name") or "", "age": coach.get("age"),
                      "img": f"https://images.fotmob.com/image_resources/playerimages/{coach_id}.png" if coach_id else "",
                      "country": coach.get("countryName") or ""},
            "starters": [player(p) for p in (lu.get("starters") or [])],
            "subs": [player(p) for p in (lu.get("subs") or [])],
        }

    # 事件（换人带 swap 双人；牌带 card；进球带比分）
    events = []
    for e in ((c.get("matchFacts") or {}).get("events") or {}).get("events") or []:
        typ = e.get("type") or ""
        if typ not in ("Card", "Goal", "Substitution", "Half", "FullTime"):
            continue
        # 助攻/进球后比分/乌龙球/短名：目标站事件面板的真实字段
        assist = e.get("assistStr") or ""
        if not assist and e.get("assist"):
            a = e["assist"]
            assist = a.get("nameStr") or (a.get("player") or {}).get("name") or ""
        new_score = e.get("newScore") or []
        # 保留目标站原始 camelCase 字段（代码级 1:1），同时给渲染层 snake_case 别名
        clean_assist = assist.replace("assist by ", "").strip()
        ev_out = {
            # —— 目标站原始字段（FotMob matchFacts.events.events 同名同值）——
            "timeStr": e.get("timeStr"), "time": e.get("time"), "type": typ,
            "player": (e.get("player") or {}).get("name") or e.get("nameStr") or "",
            "nameStr": e.get("nameStr") or "", "firstName": e.get("firstName") or "",
            "lastName": e.get("lastName") or "", "fullName": e.get("fullName") or "",
            "playerId": e.get("playerId"), "isHome": bool(e.get("isHome")),
            "homeScore": e.get("homeScore"), "awayScore": e.get("awayScore"),
            "newScore": new_score, "ownGoal": e.get("ownGoal"),
            "assistStr": assist, "assistPlayerId": e.get("assistPlayerId"),
            "goalDescription": e.get("goalDescription"), "suffix": e.get("suffix"),
            "card": e.get("card") or "",
            "cardReason": e.get("cardReason") or {},
            "swapRaw": e.get("swap") or [],
            # —— 本站渲染别名（snake_case，兼容现有消费端）——
            "minute": e.get("timeStr") or e.get("time"),
            "short": e.get("lastName") or e.get("firstName") or "",
            "is_home": bool(e.get("isHome")),
            "home_score": e.get("homeScore"), "away_score": e.get("awayScore"),
            "new_home": new_score[0] if len(new_score) > 0 else None,
            "new_away": new_score[1] if len(new_score) > 1 else None,
            "assist": clean_assist,
            "own_goal": bool(e.get("ownGoal")),
            "card_reason": ((e.get("cardReason") or {}).get("defaultText") or ""),
            "swap": [{"name": s.get("name") or "", "id": str(s.get("id") or "")}
                     for s in (e.get("swap") or [])],
        }
        events.append(ev_out)

    # 射门地图（真实坐标 + 每脚 xG）
    shots = []
    for s in ((c.get("shotmap") or {}).get("shots") or []):
        shots.append({
            "x": s.get("x"), "y": s.get("y"),
            "min": s.get("min"), "player": s.get("playerName") or "",
            "xg": round(float(s.get("expectedGoals") or 0), 3),
            "on_target": bool(s.get("isOnTarget")),
            "is_goal": s.get("eventType") in ("Goal", "OwnGoal"),
            "is_own_goal": bool(s.get("isOwnGoal")),
            "team_color": s.get("teamColor") or "",
            "team_id": str(s.get("teamId") or ""),
            "situation": s.get("situation") or "",
        })

    # 逐球员统计（精简为 key→value，供弹窗）
    pstats: dict[str, dict] = {}
    for pid, pv in (c.get("playerStats") or {}).items():
        groups = []
        for g in (pv.get("stats") or []):
            rows = {}
            for title, item in (g.get("stats") or {}).items():
                st = item.get("stat") or {}
                v = st.get("value")
                if v is not None:
                    rows[title] = {"v": v, "total": st.get("total")}
            if rows:
                groups.append({"title": g.get("title") or "", "rows": rows})
        pstats[str(pid)] = {"name": pv.get("name") or "", "groups": groups,
                            "shirt": str(pv.get("shirtNumber") or ""),
                            "shotmap": pv.get("shotmap") or []}

    # infoBox → 场馆（容量/草皮）/ 裁判（头像/国籍/执法统计）/ 观众人数
    ib = (c.get("matchFacts") or {}).get("infoBox") or {}
    stadium = ib.get("Stadium") or {}
    ref = ib.get("Referee") or {}
    venue = {
        "name": stadium.get("name") or "", "city": stadium.get("city") or "",
        "country": stadium.get("country") or "", "capacity": stadium.get("capacity"),
        "surface": stadium.get("surface") or "",
        "attendance": ib.get("Attendance"),
    }
    referee = {
        "id": str(ref.get("id") or ""),
        "name": ref.get("text") or "", "country": ref.get("country") or "",
        "country_code": ref.get("countryCode") or "",
        # infoBox.imgUrl 实际是国家队/足协队徽（teamlogo/<country>.png），裁判本人头像是 playerimages/<id>.png
        "img": (f"https://images.fotmob.com/image_resources/playerimages/{ref.get('id')}.png"
                if ref.get("id") else (ref.get("imgUrl") or "")),
        "stats": [{"type": s.get("type"), "value": s.get("value"),
                   "valueType": s.get("valueType"), "average": s.get("average")}
                  for s in (ref.get("stats") or [])],
    }
    # insights → 赛事解读文本（右栏「解析」卡片）
    insights = []
    for ins in ((c.get("matchFacts") or {}).get("insights") or []):
        txt = str(ins.get("text") or "").strip()
        if txt:
            insights.append({"text": txt, "color": ins.get("color") or "",
                             "priority": ins.get("priority") or 0,
                             "tpl": ins.get("localizedTextId") or "",
                             "values": [s.get("value") if isinstance(s, dict) else s
                                        for s in (ins.get("statValues") or [])]})
    insights.sort(key=lambda x: -x["priority"])

    if not (top or lineup.get("home", {}).get("starters") or shots):
        return None
    general = d.get("general") or {}
    return {
        "match_id": str(general.get("matchId") or ""),
        "league_id": str(general.get("leagueId") or ""),
        "league_name": str(general.get("leagueName") or ""),
        "round": str(general.get("matchRound") or general.get("leagueRoundName") or ""),
        "fetched_at": dt.datetime.now().isoformat(timespec="seconds"),
        "teams": teams, "top_stats": top, "all_stats": all_stats,
        "momentum": [{"minute": p.get("minute"), "value": p.get("value")}
                     for p in ((c.get("momentum") or {}).get("main") or {}).get("data") or []],
        "lineup": lineup, "events": events, "shots": shots,
        "player_stats": pstats,
        "venue": venue, "referee": referee, "insights": insights,
    }


def load_existing() -> dict:
    """按场次读取已采明细（data/fotmob_details/<match_id>.json）。"""
    data = fmstore.load_all()
    # 兼容旧单文件：还在时并入内存（写回时自动落到分文件）
    legacy = ROOT / "data" / "fotmob_details.json"
    if legacy.exists():
        try:
            old = json.loads(legacy.read_text(encoding="utf-8")) or {}
        except (ValueError, OSError):
            old = {}
        for k, v in old.items():
            if k not in data:
                data[k] = v
    return data


def load_rounds() -> dict:
    """读取联赛赛程缓存 {leagueId: {fetched_at, matches:[...]}}。"""
    if ROUNDS.exists():
        try:
            return json.loads(ROUNDS.read_text(encoding="utf-8")) or {}
        except (ValueError, OSError):
            return {}
    return {}


def fetch_league_fixtures(league_ids: set[str], rounds: dict) -> dict:
    """按 leagueId 拉取联赛全季赛程（含轮次/比分），缓存到 ROUNDS。

    目标站右栏「同轮比分」来自这里：matchDetails 本身不含同轮其他场次，
    必须用 /api/data/leagues?id=<leagueId> 的 fixtures.allMatches 补。
    """
    changed = False
    for lid in sorted(league_ids):
        if not lid or not lid.isdigit():
            continue
        cached = rounds.get(lid) or {}
        fresh = cached.get("fetched_at") or ""
        try:
            age_h = (dt.datetime.now() - dt.datetime.fromisoformat(fresh)).total_seconds() / 3600
        except (ValueError, TypeError):
            age_h = 999
        if cached.get("matches") and age_h < 24:
            continue
        d = api(f"/api/data/leagues?id={lid}", timeout=40)
        if not d:
            continue
        matches = ((d.get("fixtures") or {}).get("allMatches") or [])
        slim = []
        for m in matches:
            h, a = m.get("home") or {}, m.get("away") or {}
            st = m.get("status") or {}
            if not (h.get("name") and a.get("name")):
                continue
            slim.append({
                "id": str(m.get("id") or ""),
                "round": str(m.get("round") or ""),
                "home": h.get("shortName") or h.get("name"),
                "away": a.get("shortName") or a.get("name"),
                "home_name": h.get("name"), "away_name": a.get("name"),
                "home_id": str(h.get("id") or ""), "away_id": str(a.get("id") or ""),
                "score": st.get("scoreStr") or "",
                "finished": bool(st.get("finished")),
            })
        rounds[lid] = {"fetched_at": dt.datetime.now().isoformat(timespec="seconds"),
                       "league_name": str((d.get("details") or {}).get("name") or ""),
                       "matches": slim}
        changed = True
        print(f"[i] 联赛 {lid} 赛程：{len(slim)} 场")
    if changed:
        ROUNDS.write_text(json.dumps(rounds, ensure_ascii=False,
                                     separators=(",", ":")), encoding="utf-8")
    return rounds


FIXTURES = ROOT / "data" / "fotmob_fixtures.json"
TEAM_IDS = ROOT / "data" / "fotmob_team_ids.json"


def _fixture_index() -> dict[tuple[str, str], list[tuple[str, str]]]:
    """(主队 FotMob id, 客队 FotMob id) → [(utc 日期, FotMob matchId)]。"""
    if not FIXTURES.exists():
        return {}
    try:
        d = json.loads(FIXTURES.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {}
    idx: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for lg in (d.get("leagues") or {}).values():
        for m in lg.get("matches") or []:
            h = str((m.get("home") or {}).get("id") or "")
            a = str((m.get("away") or {}).get("id") or "")
            utc = str(m.get("utc") or "")[:10]
            if h and a and m.get("id") and utc:
                idx.setdefault((h, a), []).append((utc, str(m["id"])))
    return idx


def _team_id_index() -> dict[str, str]:
    if not TEAM_IDS.exists():
        return {}
    try:
        d = json.loads(TEAM_IDS.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {}
    return {str(k): str(v) for k, v in (d or {}).items() if v}


def _fixture_fid(day: str, home: str, away: str, idx: dict, tids: dict) -> str:
    hi, ai = tids.get(home), tids.get(away)
    if not (hi and ai):
        return ""
    try:
        d0 = dt.date.fromisoformat(day)
    except ValueError:
        return ""
    best, best_d = "", 99
    for utc, fid in idx.get((hi, ai)) or []:
        try:
            delta = abs((dt.date.fromisoformat(utc) - d0).days)
        except ValueError:
            continue
        if delta < best_d and delta <= 1:
            best, best_d = fid, delta
    return best


def _daily_fid(day: str, home: str, away: str, tids: dict, cache: dict) -> str:
    """整季赛程白名单未覆盖的杯赛/遗漏场次：回退 FotMob 当日全部赛事接口按 teamId 查找。"""
    hi, ai = tids.get(home), tids.get(away)
    if not (hi and ai):
        return ""
    if day not in cache:
        entries: dict[tuple[str, str], list[tuple[str, str]]] = {}
        try:
            d0 = dt.date.fromisoformat(day)
            for dd in (d0, d0 + dt.timedelta(days=1)):
                raw = api(f"/api/data/matches?date={dd.strftime('%Y%m%d')}&timezone=Asia%2FShanghai", timeout=35) or {}
                for lg in raw.get("leagues") or []:
                    for m in lg.get("matches") or []:
                        h = str((m.get("home") or {}).get("id") or "")
                        a = str((m.get("away") or {}).get("id") or "")
                        utc = str((m.get("status") or {}).get("utcTime") or "")[:10]
                        if h and a and m.get("id") and utc:
                            entries.setdefault((h, a), []).append((utc, str(m["id"])))
        except (ValueError, TypeError):
            pass
        cache[day] = entries
    best, best_d = "", 99
    for utc, fid in (cache.get(day) or {}).get((hi, ai)) or []:
        try:
            delta = abs((dt.date.fromisoformat(utc) - dt.date.fromisoformat(day)).days)
        except ValueError:
            continue
        if delta < best_d and delta <= 1:
            best, best_d = fid, delta
    return best


def main() -> int:
    ap = argparse.ArgumentParser(description="FotMob 官方接口采集体测数据")
    ap.add_argument("--date", help="只采某个日期 YYYY-MM-DD")
    ap.add_argument("--days", type=int, default=14, help="近 N 天（默认 14）")
    ap.add_argument("--match", help="直接指定 FotMob matchId")
    ap.add_argument("--id", help="配合 --match，指定本站 match_id")
    ap.add_argument("--force", action="store_true", help="强制重采已存在的场次")
    ap.add_argument("--workers", type=int, default=3, help="并发数（过高会被 CloudFront 限流）")
    ap.add_argument("--from-raw", help="从 Edge 会话批量抓取的原始 JSON 目录导入")
    ap.add_argument("--list", help="配合 --from-raw：待导入清单（mid/fid 对应）")
    ns = ap.parse_args()

    if ns.from_raw and ns.list:
        raw_dir = ROOT / ns.from_raw if not os.path.isabs(ns.from_raw) else _pathlib.Path(ns.from_raw)
        pend = json.loads(_pathlib.Path(ns.list).read_text(encoding="utf-8"))
        n = f = 0
        for it in pend:
            rp = raw_dir / f"{it.get('fid')}.json"
            if not rp.exists():
                f += 1
                continue
            try:
                raw = json.loads(rp.read_text(encoding="utf-8"))
            except (ValueError, OSError):
                f += 1
                continue
            obj = _extract(raw, str(it.get("mid") or ""))
            if obj:
                fmstore.save(str(it["mid"]), obj)
                n += 1
            else:
                f += 1
        print(f"[✓] 从原始 JSON 导入 {n} 场，跳过/失败 {f} 场，目录共 {len(fmstore.ids())} 场")
        return 0

    existing = load_existing()
    if ns.match and ns.id:
        d = api(f"/api/data/matchDetails?matchId={ns.match}", timeout=40)
        if not d:
            print("[!] FotMob matchDetails 拉取失败")
            return 1
        obj = _extract(d, ns.id)
        if not obj:
            print("[!] 数据解析为空")
            return 1
        existing[ns.id] = obj
        fmstore.save(ns.id, obj)
        if obj.get("league_id"):
            fetch_league_fixtures({obj["league_id"]}, load_rounds())
        print(f"[✓] 已写入 {ns.id} ← FotMob {ns.match}")
        return 0

    espn = {}
    if DETAILS.exists():
        try:
            espn = json.loads(DETAILS.read_text(encoding="utf-8")) or {}
        except (ValueError, OSError):
            espn = {}
    fx_idx = _fixture_index()
    tids = _team_id_index()
    daily_cache: dict[str, dict] = {}
    # 实时快照可能先于 days.result 标记完赛；用它补全“终场后重抓”，避免赛前空评分被永久跳过。
    try:
        _live = json.loads((ROOT / "data" / "fotmob_live.json").read_text(encoding="utf-8"))
        _live_matches = _live.get("matches") or {}
    except (ValueError, OSError):
        _live_matches = {}
    # 本站日期索引 + 队名（赛程库匹配用）
    date_of: dict[str, str] = {}
    names: dict[str, tuple[str, str]] = {}
    kickoffs: dict[str, str] = {}
    finished_of: set[str] = set()
    for p in (ROOT / "data" / "days").glob("*.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        day = str(d.get("date") or "")
        if not day:
            continue
        for m in (d.get("matches") or []):
            mid = str(m.get("match_id") or "")
            if not mid:
                continue
            date_of[mid] = day
            kickoffs[mid] = str(m.get("kickoff") or "")
            if str((m.get("result") or {}).get("full_score") or ""):
                finished_of.add(mid)
            elif (_live_matches.get(str((existing.get(mid) or {}).get("match_id") or "")) or {}).get("finished"):
                finished_of.add(mid)
            names[mid] = (str((m.get("home") or {}).get("name") or ""),
                          str((m.get("away") or {}).get("name") or ""))

    cutoff = ns.date or (dt.date.today() - dt.timedelta(days=ns.days)).isoformat()
    today = dt.date.today().isoformat()
    targets = []
    stale_refresh = 0
    for mid, day in date_of.items():
        if not ns.force and mid in existing:
            # 赛前抓过的明细（events/all_stats/momentum 为空）在终场后要主动重抓一次；
            # 以开球时间+2h 作为“正常比赛已结束”的估计；只要实时快照已 finished，
            # 这个时刻后抓到的明细即为赛后版，不再因为原3h边界内反复重抓。
            stale = False
            fin = espn.get(mid) or {}
            if mid in finished_of or (fin and (fin.get("score") or fin.get("events"))):
                kt = None
                try:
                    kt = dt.datetime.fromisoformat(kickoffs.get(mid, "").replace(" ", "T")[:16])
                except ValueError:
                    try:
                        kt = dt.datetime.fromisoformat(day + "T12:00")
                    except ValueError:
                        kt = None
                ft = str((existing.get(mid) or {}).get("fetched_at") or "")
                try:
                    fdt = dt.datetime.fromisoformat(ft[:19])
                except ValueError:
                    fdt = None
                if kt is not None and (fdt is None or fdt < kt + dt.timedelta(hours=2)):
                    stale = True
            if not stale:
                continue
            stale_refresh += 1
        if ns.date:
            if day != ns.date:
                continue
        elif day < cutoff or day > today:
            continue
        hname, aname = names.get(mid, ("", ""))
        fid = _fixture_fid(day, hname, aname, fx_idx, tids)
        if not fid:
            fid = _daily_fid(day, hname, aname, tids, daily_cache)
        det = espn.get(mid) or {}
        teams = det.get("espn_teams") or {}
        h, a = str(teams.get("home") or ""), str(teams.get("away") or "")
        score = str(det.get("score") or "")
        if fid or (h and a and score):
            targets.append((mid, day, fid, h, a, score))

    targets.sort(key=lambda x: x[1], reverse=True)
    print(f"[i] 待采 {len(targets)} 场（{cutoff} 起，赛程 ID 命中 {sum(1 for t in targets if t[2])}；"
          f"已结束刷新 {stale_refresh}）")

    search_cache: dict[str, list] = {}
    done = 0
    failed = 0
    league_ids: set[str] = set()
    lock = threading.Lock()

    def work(t: tuple) -> None:
        nonlocal done, failed
        mid, day, fid, h, a, score = t
        if not fid:
            if not (h and a and score):
                with lock:
                    failed += 1
                return
            fid = find_match_id(day, h, a, score, search_cache)
        if not fid:
            with lock:
                failed += 1
            return
        raw = api(f"/api/data/matchDetails?matchId={fid}", timeout=40)
        if raw is None:
            # 限流退避后重试一次
            time.sleep(3)
            raw = api(f"/api/data/matchDetails?matchId={fid}", timeout=40)
        obj = _extract(raw, mid) if raw else None
        time.sleep(0.25)
        with lock:
            if obj:
                existing[mid] = obj
                if obj.get("league_id"):
                    league_ids.add(obj["league_id"])
                done += 1
            else:
                failed += 1
            if obj:
                fmstore.save(mid, obj)
            if (done + failed) % 20 == 0:
                print(f"[i] 进度 {done + failed}/{len(targets)}（成功 {done} 失败 {failed}）", flush=True)

    with cf.ThreadPoolExecutor(max_workers=max(1, ns.workers)) as ex:
        list(ex.map(work, targets))

    # 补同轮比分：本批采到的联赛 + 现有数据里所有联赛（覆盖已缓存场次）
    league_ids |= {str(x.get("league_id") or "") for x in existing.values()
                   if isinstance(x, dict) and x.get("league_id")}
    if league_ids:
        fetch_league_fixtures(league_ids, load_rounds())
    print(f"[✓] 完成：{done} 场新增/更新，{failed} 场未匹配，"
          f"目录共 {len(fmstore.ids())} 场 → {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
