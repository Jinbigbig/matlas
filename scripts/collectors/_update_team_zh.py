#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""非竞彩英文队名 → 网易彩票中文名：缺映射才联网补齐 data/fotmob_team_zh.json。

规则（用户要求「接入时如果没有映射则更新映射」）：
- 只检查当前销售日附近（北京时间昨天12:00 ~ 明天12:00）FotMob 赛程里的英文队名；
- 已有映射（不区分大小写）或纯中文名不处理，全部命中时零网络请求；
- 有缺口才抓 https://sports.163.com/caipiao/match/football/today，
  按开赛时间戳 + 现有 data/fotmob_team_ids.json 的中文名→FotMob id 锚定对阵；
- 同一时间同联赛多场时，只有唯一最高 id 命中才落库，避免把队名配错；
- 只新增缺失的英文键，不覆盖人工/既有映射；保留来源与最近一次自动新增记录。

既可单独运行：python scripts/collectors/_update_team_zh.py
也会由 _fetch_fotmob_fixtures.py / _fetch_fotmob_live.py 在写盘后调用。
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
MAP_FILE = DATA / "fotmob_team_zh.json"
FIXTURES_FILE = DATA / "fotmob_fixtures.json"
TEAM_IDS_FILE = DATA / "fotmob_team_ids.json"
SOURCE = "https://sports.163.com/caipiao/match/football/today"
CN = dt.timezone(dt.timedelta(hours=8))
# 仅用于「两队都缺 id 锚点、同一时间同联赛只有唯一一场」时的兜底；宁缺勿错。
LEAGUE_163 = {
    "英超": "英超", "英冠": "英冠", "英甲": "英甲", "英乙": "英乙",
    "西甲": "西甲", "西乙": "西乙", "意甲": "意甲", "意乙": "意乙",
    "德甲": "德甲", "德乙": "德乙", "法甲": "法甲", "法乙": "法乙",
    "荷甲": "荷甲", "荷乙": "荷乙", "葡超": "葡超", "巴甲": "巴甲",
    "美职联": "美职", "沙特联": "沙职", "日职联": "日职", "日职乙": "日乙",
    "澳超": "澳超", "挪超": "挪超", "瑞超": "瑞超", "韩K联": "韩K联",
    "欧冠": "欧冠", "欧罗巴": "欧罗巴", "欧协联": "欧协联",
    "解放者杯": "解放者杯", "巴西杯": "巴西杯", "德国杯": "德国杯",
    "意大利杯": "意大利杯", "法国杯": "法国杯", "英联杯": "英联杯", "荷兰杯": "荷兰杯",
}

# 163 每场数据在 Next Flight 串里：guestTeam 在前、homeTeam 在后，之后是 matchTime(毫秒)。
_PAIR_RE = re.compile(
    r'"guestTeam":\[0,\{.*?"teamName":\[0,"([^"]+)"\]\}.*?'
    r'"homeTeam":\[0,\{.*?"teamName":\[0,"([^"]+)"\]\}.*?'
    r'"matchTime":\[0,(\d+)\]',
    re.S,
)
_LEAGUE_RE = re.compile(r'"leagueName":\[0,"([^"]+)"\]')
_LATIN_RE = re.compile(r"[A-Za-z]")


def _load(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _fetch_page(timeout: int = 50) -> str:
    req = urllib.request.Request(SOURCE, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")


def parse_163(raw: str) -> list[dict[str, Any]]:
    """解析 163 今日页的队名/开赛时间戳；字段缺失的记录直接忽略。"""
    text = html.unescape(raw)
    out: list[dict[str, Any]] = []
    for m in _PAIR_RE.finditer(text):
        seg = m.group(0)
        lgs = _LEAGUE_RE.findall(seg)
        ts = int(m.group(3)) // 1000
        out.append({
            "away": m.group(1).strip(),
            "home": m.group(2).strip(),
            "ts": ts,
            "league": lgs[-1] if lgs else "",
        })
    return out


def _iso_ts(utc: str) -> int | None:
    try:
        s = str(utc or "").strip().replace("Z", "+00:00")
        d = dt.datetime.fromisoformat(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return int(d.timestamp())
    except ValueError:
        return None


def _needs(name: str, known_lower: set[str]) -> bool:
    return bool(name and _LATIN_RE.search(name) and name.lower() not in known_lower)


def update_mapping(payload: dict | None = None, *, now: dt.datetime | None = None,
                   dry_run: bool = False, timeout: int = 50) -> dict[str, Any]:
    """补齐当前窗口里没有中文映射的英文队名；返回 {missing, added, names}。"""
    doc = _load(MAP_FILE, {"names": {}}) or {"names": {}}
    names: dict[str, str] = dict(doc.get("names") or {})
    known = {k.lower() for k in names}
    fx = payload if payload is not None else (_load(FIXTURES_FILE, {}) or {})
    tz_now = (now or dt.datetime.now(CN)).astimezone(CN)
    today = tz_now.date()
    lo = dt.datetime.combine(today - dt.timedelta(days=1), dt.time(12, 0), CN)
    hi = dt.datetime.combine(today + dt.timedelta(days=1), dt.time(12, 0), CN)

    # 1) 先本地查缺口；无缺口直接返回，不抓 163。
    targets: list[tuple[str, dict, str, str]] = []
    for lg, info in (fx.get("leagues") or {}).items():
        for m in (info or {}).get("matches") or []:
            ts = _iso_ts(str(m.get("utc") or ""))
            if ts is None:
                continue
            local = dt.datetime.fromtimestamp(ts, CN)
            if not (lo <= local < hi):
                continue
            hm, aw = m.get("home") or {}, m.get("away") or {}
            hn, an = str(hm.get("name") or "").strip(), str(aw.get("name") or "").strip()
            if _needs(hn, known) or _needs(an, known):
                targets.append((lg, m, hn, an))
    missing = sorted({n for _, _, h, a in targets for n in (h, a) if _needs(n, known)})
    if not missing:
        return {"missing": 0, "added": 0, "names": []}

    # 2) 只在这时才联网解析 163 今日页。
    records = parse_163(_fetch_page(timeout=timeout))
    by_ts: dict[int, list[dict]] = {}
    for r in records:
        by_ts.setdefault(r["ts"], []).append(r)
    zh2id = {str(k): str(v) for k, v in (_load(TEAM_IDS_FILE, {}) or {}).items()}
    added: dict[str, str] = {}
    for lg, m, hn, an in targets:
        ts = _iso_ts(str(m.get("utc") or ""))
        hm, aw = m.get("home") or {}, m.get("away") or {}
        hid, aid = str(hm.get("id") or ""), str(aw.get("id") or "")
        scored: list[tuple[int, dict]] = []
        for r in by_ts.get(ts or -1, []):
            hh = bool(hid) and zh2id.get(r["home"]) == hid
            aa = bool(aid) and zh2id.get(r["away"]) == aid
            score = int(hh) + int(aa)
            if score:
                scored.append((score, r))
        if not scored:
            # 两队中文别名都不在 fotmob_ids 时：同一时间 + 163同联赛只有唯一一场才映射。
            zlg = LEAGUE_163.get(lg, "")
            same_lg = [r for r in by_ts.get(ts or -1, []) if zlg and r["league"] == zlg]
            if len(same_lg) != 1:
                continue
            rec = same_lg[0]
            if _needs(hn, known):
                added[hn] = rec["home"]
            if _needs(an, known):
                added[an] = rec["away"]
            continue
        top = max(s for s, _ in scored)
        best = [r for s, r in scored if s == top]
        if len(best) != 1:
            continue  # 同一时间有歧义，宁缺勿错
        rec = best[0]
        if _needs(hn, known) and (not zh2id.get(rec["home"]) or zh2id.get(rec["home"]) == hid):
            added[hn] = rec["home"]
        if _needs(an, known) and (not zh2id.get(rec["away"]) or zh2id.get(rec["away"]) == aid):
            added[an] = rec["away"]
    if added and not dry_run:
        names.update(added)
        doc["names"] = dict(sorted(names.items()))
        doc.setdefault("source", SOURCE)
        doc["fetched"] = today.isoformat()
        doc["auto_update"] = {
            "at": tz_now.strftime("%Y-%m-%d %H:%M:%S"),
            "source": SOURCE,
            "rule": "接入时检测当前销售日窗口缺失英文队名，按163开赛时间+FotMob球队id锚定补齐",
            "added": len(added),
            "last_added": dict(sorted(added.items())),
        }
        MAP_FILE.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"missing": len(missing), "added": len(added), "names": added,
            "records": len(records)}


def main() -> int:
    try:
        res = update_mapping()
    except Exception as ex:  # noqa: BLE001
        print(f"[team-zh] 更新失败（保留旧映射）：{type(ex).__name__}: {ex}", file=sys.stderr)
        return 1
    print(f"[team-zh] missing={res['missing']} added={res['added']} records={res.get('records', 0)}")
    if res.get("names"):
        print(json.dumps(res["names"], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
