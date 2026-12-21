"""matlas 本地实时数据服务（方案②）。

零第三方依赖，仅用 Python 标准库。两种运行方式共用同一套数据生成逻辑：

  1) HTTP 服务（方案②）：python live_server.py --port 8787
     前端 fetch http://<隧道域名>/api/live?date=YYYY-MM-DD

  2) 静态导出（方案③后门）：python live_server.py --export
     生成 data/live/<日期>.json + index.json，推到 gh-pages 后前端 fetch 同域 JSON。
     切换②→③时前端只改 LIVE_API_BASE 一个地址，无需重写逻辑。

数据源（全部 matlas 自采，不读 jinbet）：
  - 场次骨架（match_id / code / 简称队名）：matlas data/days/*.json
  - 实时盘口时序：data/odds_ticks.json（宿主任务采集）
  - 赛果比分：data/results_data.json（基线 + 赛程源实时兜底）
  - 开赛状态：data/fixtures.json（宿主任务采集）
  - 全玩法赔率：data/odds_full.json（宿主任务采集）
  - 比分直播：data/live_scores.json（体彩官方，补半场比分/细状态/比赛分钟）
  队名匹配沿用双向包含兜底，避免简称/全称对不上。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DAYS_DIR = DATA / "days"
EXPORT_DIR = DATA / "live"
ODDS_TICKS = DATA / "odds_ticks.json"
RESULTS = DATA / "results_data.json"
FIXTURES = DATA / "fixtures.json"
ODDS_FULL = DATA / "odds_full.json"
LIVE_SCORES = DATA / "live_scores.json"  # 体彩官方比分直播
FOTMOB_FIXTURES = DATA / "fotmob_fixtures.json"  # FotMob 各联赛整季赛程（非竞彩）
FOTMOB_LIVE = DATA / "fotmob_live.json"  # FotMob 当日实时比分（非竞彩，宿主每分钟采集）
FOTMOB_RED = DATA / "fotmob_red_cards.json"  # FotMob 非竞彩官方红牌历史（滚动快照过期后归档仍可用）
FOTMOB_IDS = DATA / "fotmob_team_ids.json"
MATCH_DETAILS = DATA / "match_details.json"  # ESPN 单场赛后详情（含进球时间线）

CACHE: dict[str, tuple[float, object]] = {}

try:
    import pg_store
except ImportError:  # 未随仓库部署时退回纯文件模式
    pg_store = None  # type: ignore[assignment]

_KEY_BY_PATH = {
    str(ODDS_TICKS): "odds_ticks",
    str(RESULTS): "results_data",
    str(FIXTURES): "fixtures",
}


def _key_for(path: Path) -> str | None:
    """数据源路径 → live_data 表 key；days 文件按日期命名。"""
    s = str(path)
    if s in _KEY_BY_PATH:
        return _KEY_BY_PATH[s]
    if path.parent == DAYS_DIR and path.stem.startswith("20"):
        return f"days/{path.stem}"
    return None


def _read(path: Path):
    """读数据源：优先 PostgreSQL（db_sync 已同步），库不可用回退文件。

    文件读取带 mtime 缓存；库读取由 pg_store 内部处理连接失败，
    返回 None 时自动落到文件，保证任何部署形态都能出数据。
    """
    key = _key_for(path)
    if key and pg_store is not None:
        data = pg_store.read(key)
        if data is not None:
            return data
    try:
        mt = path.stat().st_mtime
    except OSError:
        return None
    hit = CACHE.get(str(path))
    if hit and hit[0] == mt:
        return hit[1]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = None
    CACHE[str(path)] = (mt, data)
    return data


def _name_match(a: str | None, b: str | None) -> bool:
    """队名双向包含匹配（竞彩简称 ↔ 原始全/简称），与 import_data 同口径。"""
    return bool(a and b and len(a) >= 2 and len(b) >= 2 and (a in b or b in a))


def _lookup(src: dict, date: str, home: str, away: str):
    """按 日期_主_客 取原始记录：精确命中优先，再按队名双向包含兜底。"""
    if not src:
        return None
    hit = src.get(f"{date}_{home}_{away}")
    if hit is not None:
        return hit
    prefix = date + "_"
    for key, val in src.items():
        if not str(key).startswith(prefix):
            continue
        parts = str(key)[len(prefix):].split("_")
        if len(parts) != 2:
            continue
        if _name_match(home, parts[0]) and _name_match(away, parts[1]):
            return val
    return None


def _fixture_row(fx_days: dict, date: str, code: str, home: str, away: str) -> dict:
    """从赛程源找对应场次行：优先竞彩编号，退回队名双向包含。"""
    rows = fx_days.get(date) or []
    if code:
        for r in rows:
            if r.get("code") == code:
                return r
    for r in rows:
        if _name_match(home, r.get("home")) and _name_match(away, r.get("away")):
            return r
    return {}


def _fixture_status(fx_days: dict, date: str, code: str, home: str, away: str) -> str:
    """从赛程源取开赛状态：优先竞彩编号，退回队名双向包含。"""
    return str(_fixture_row(fx_days, date, code, home, away).get("st") or "")


def _tick_num(v):
    try:
        return float(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


# 状态归一：各源用词不同（体彩「已结束」/ 赛程源「已完赛」），前端只认一个。
_DONE_WORDS = ("已结束", "已完赛", "已完成", "完场")
_SIDE_BY_LABEL = {"主胜": "主", "平": "平", "客胜": "客"}


def _norm_status(raw: str, settled: bool) -> str:
    s = str(raw or "").strip()
    return "已结束" if settled or s in _DONE_WORDS else s


def _goal_events(match_id: str) -> list[dict]:
    """单场进球时间线：FotMob 赛后明细优先（名字/分钟口径与静态页一致），ESPN 兜底。

    只输出已经落盘的真实数据；供单场页在终场后即时切到「全场」并补齐进球者。
    """
    out: list[dict] = []
    try:
        fm = json.loads((DATA / "fotmob_details" / f"{match_id}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        fm = {}
    for e in fm.get("events") or []:
        if e.get("type") != "Goal":
            continue
        own = bool(e.get("own_goal"))
        is_home = bool(e.get("is_home"))
        side = ("home" if not is_home else "away") if own else ("home" if is_home else "away")
        name = str(e.get("short") or e.get("player") or "").strip()
        if not name:
            continue
        raw_minute = str(e.get("timeStr") if e.get("timeStr") not in (None, "") else (e.get("minute") or ""))
        if re.fullmatch(r"\d+\s*\+\s*\d+", raw_minute.strip()):
            raw_minute = re.sub(r"\s*\+\s*", "+", raw_minute.strip())
        if raw_minute and not raw_minute.endswith("'"):
            raw_minute += "'"
        out.append({"side": side, "name": name, "minute": raw_minute, "own": own})
    if out:
        return out
    md = (_read(MATCH_DETAILS) or {}).get(match_id) or {}
    espn_teams = md.get("espn_teams") or {}
    home_en = str(espn_teams.get("home") or "")
    away_en = str(espn_teams.get("away") or "")
    for e in md.get("events") or []:
        kind = str(e.get("type_key") or "").lower()
        if not (e.get("scoring") or kind in ("goal", "own-goal", "penalty-goal")):
            continue
        team = str(e.get("team") or "")
        side = "home" if team and team == home_en else ("away" if team and team == away_en else "")
        name = str(e.get("player") or "").strip()
        if not side or not name:
            continue
        minute = str(e.get("minute") or "").replace("'", "")
        if minute and not minute.endswith("'"):
            minute += "'"
        out.append({"side": side, "name": name, "minute": minute, "own": kind == "own-goal"})
    return out


def _red_card_events(match_id: str) -> list[dict]:
    """当场红牌时间线：直接来自 FotMob matchDetails 的 Card/Red 事件（真实数据，无则空）。"""
    out: list[dict] = []
    try:
        fm = json.loads((DATA / "fotmob_details" / f"{match_id}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        fm = {}
    for e in fm.get("events") or []:
        if e.get("type") != "Card" or "red" not in str(e.get("card") or "").lower():
            continue
        name = str(e.get("short") or e.get("player") or "").strip()
        if not name:
            continue
        raw_minute = str(e.get("timeStr") if e.get("timeStr") not in (None, "") else (e.get("minute") or ""))
        if re.fullmatch(r"\d+\s*\+\s*\d+", raw_minute.strip()):
            raw_minute = re.sub(r"\s*\+\s*", "+", raw_minute.strip())
        if raw_minute and not raw_minute.endswith("'"):
            raw_minute += "'"
        out.append({"side": "home" if e.get("is_home") else "away", "name": name, "minute": raw_minute})
    return out


def _settle(day_m: dict | None, full: str, half: str) -> dict | None:
    """赛果与四维命中。

    快照已结算的字段原样沿用（与静态页同一份口径，避免两处算法分叉）；
    快照还没导入新赛果时，用快照里的首选预测对实时比分现算，
    使赛果一到就点亮，不必等版本任务重建当天页。
    """
    if not full:
        return None
    rec = (day_m or {}).get("result") or {}
    if str(rec.get("full_score") or "") == full:
        return {
            "score": full,
            "half": str(rec.get("half_score") or half or ""),
            "direction_hit": rec.get("direction_hit"),
            "score_hit": rec.get("score_hit"),
            "goals_hit": rec.get("goals_hit"),
            "htft_hit": rec.get("htft_hit"),
        }
    out = {"score": full, "half": half or "", "direction_hit": None,
           "score_hit": None, "goals_hit": None, "htft_hit": None}
    m = re.match(r"(\d+)-(\d+)$", full)
    if not m:
        return out
    gh, ga = int(m.group(1)), int(m.group(2))
    side_full = "主" if gh > ga else ("客" if gh < ga else "平")
    top: dict[str, str] = {}
    for f in (day_m or {}).get("forecasts") or []:
        kind = str(f.get("kind") or "")
        if kind and kind not in top and int(f.get("rank") or 0) == 1:
            top[kind] = str(f.get("label") or "").strip()
    if top.get("direction"):
        out["direction_hit"] = _SIDE_BY_LABEL.get(top["direction"]) == side_full
    if top.get("score"):
        out["score_hit"] = top["score"].replace(" ", "").replace(":", "-") == full
    if top.get("goals"):
        out["goals_hit"] = top["goals"].replace(" ", "") == f"{gh + ga}球"
    hm = re.match(r"(\d+)-(\d+)$", half or "")
    if top.get("htft") and hm:
        fh, fa = int(hm.group(1)), int(hm.group(2))
        side_half = "主" if fh > fa else ("客" if fh < fa else "平")
        parts = [x.strip() for x in top["htft"].split("/")]
        out["htft_hit"] = len(parts) == 2 and parts[0] == side_half and parts[1] == side_full
    return out


def _trend_html(tk: list) -> str:
    """服务端出图：复用 pages._trend_panel 生成赔率走势块（双 SVG）。

    画图规则与静态站完全共用一份代码，前端拿到直接替换 DOM，零重画逻辑。
    """
    if not tk:
        return ""
    try:
        from types import SimpleNamespace
        from matlas.render import pages
        return pages._trend_panel(SimpleNamespace(extras={"odds_ticks": tk}))
    except Exception:
        return ""


_FM_PLACEHOLDER_RE = re.compile(r"^(winner|loser|tbd|tba|1st|2nd|3rd|group)\b", re.I)


def _bj_dt(utc: str) -> dt.datetime | None:
    s = str(utc or "").strip()[:19]
    if len(s) < 19:
        return None
    try:
        return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%S") + dt.timedelta(hours=8)
    except ValueError:
        return None


def _nonjc_items(date: str, day: dict | None, fx_rows: list[dict]) -> list[dict]:
    """销售日（D 12:00 ~ D+1 12:00 北京时间）内的非竞彩场次实时条目。

    骨架取自 FotMob 赛程库，状态/比分/分钟用 fotmob_live.json 覆盖；
    已进入当日竞彩（站内场次 + 带编号赛程）的对阵剔除。
    """
    fx = _read(FOTMOB_FIXTURES) or {}
    live = ((_read(FOTMOB_LIVE) or {}).get("matches")) or {}
    red_history = ((_read(FOTMOB_RED) or {}).get("matches")) or {}
    ids = _read(FOTMOB_IDS) or {}
    try:
        lo = dt.datetime.fromisoformat(f"{date}T12:00:00")
    except ValueError:
        return []
    hi = lo + dt.timedelta(days=1)

    pairs: list[tuple[str, str]] = []
    for m in (day or {}).get("matches") or []:
        pairs.append((str((m.get("home") or {}).get("name") or ""),
                      str((m.get("away") or {}).get("name") or "")))
    for r in fx_rows or []:
        if r.get("code"):
            pairs.append((str(r.get("home") or ""), str(r.get("away") or "")))
    cache: dict[str, str] = {}

    def tid_of(name: str) -> str:
        if name in cache:
            return cache[name]
        tid = str(ids.get(name) or "")
        if not tid:
            for k, v in ids.items():
                if _name_match(k, name):
                    tid = str(v)
                    break
        cache[name] = tid
        return tid

    jc_ids = {(tid_of(h), tid_of(a)) for h, a in pairs if h and a}
    jc_ids = {p for p in jc_ids if p[0] and p[1]}

    out: list[dict] = []
    for info in (fx.get("leagues") or {}).values():
        for m in (info or {}).get("matches") or []:
            local = _bj_dt(m.get("utc") or "")
            if not local or not (lo <= local < hi):
                continue
            hm, am = m.get("home") or {}, m.get("away") or {}
            hname = str(hm.get("name") or "").strip()
            aname = str(am.get("name") or "").strip()
            if not hname or not aname:
                continue
            if _FM_PLACEHOLDER_RE.match(hname) or _FM_PLACEHOLDER_RE.match(aname):
                continue
            hid, aid = str(hm.get("id") or ""), str(am.get("id") or "")
            if (hid, aid) in jc_ids:
                continue
            if any(_name_match(hname, h) and _name_match(aname, a) for h, a in pairs):
                continue
            mid = str(m.get("id") or "")
            lv = live.get(mid) if isinstance(live, dict) else None
            finished = bool(m.get("finished"))
            started = bool(m.get("started"))
            score = str(m.get("score") or "").strip()
            minute = ""
            cancelled = False
            if isinstance(lv, dict):
                finished = bool(lv.get("finished"))
                started = bool(lv.get("started"))
                cancelled = bool(lv.get("cancelled"))
                if lv.get("score") and (finished or started):
                    score = str(lv["score"])
                minute = str(lv.get("minute") or "")
            status = ("已取消" if cancelled else
                      ("已结束" if finished else ("进行中" if started else "未开赛")))
            sc = re.sub(r"\s*-\s*", "-", score) if (finished or started) else ""
            item = {
                "match_id": f"fx-fm-{mid or (hname + '-' + aname)}",
                "code": "",
                "home": hname,
                "away": aname,
                "time": local.strftime("%H:%M"),
                "status": status,
                "score": sc,
                "half": "",
                "odds": {},
                "nonjc": True,
            }
            rc = (lv.get("red_cards") if isinstance(lv, dict) else None) or red_history.get(mid)
            if isinstance(rc, dict):
                item["red_cards"] = {
                    "home": int(rc.get("home") or 0),
                    "away": int(rc.get("away") or 0),
                }
            if status == "进行中" and minute:
                item["minute"] = minute
            out.append(item)
    out.sort(key=lambda x: (x["time"], x["match_id"]))
    return out


def _skeleton(date: str, day: dict | None, fx_rows: list[dict]) -> list[tuple[str, str, str, str]]:
    """统一场次骨架 → [(match_id, code, home, away)]。

    优先 data/days（含 match_id、分析数据）；当日未 import 时用 fixtures 兜底，
    使「今天有赛程但还没 import」时实时接口仍有数据（本地云自采集后常态）。
    """
    out: list[tuple[str, str, str, str]] = []
    if day:
        for m in day.get("matches") or []:
            out.append((
                str(m.get("match_id") or ""),
                str(m.get("code") or ""),
                str((m.get("home") or {}).get("name") or ""),
                str((m.get("away") or {}).get("name") or ""),
            ))
        return out
    for r in fx_rows:
        fid = str(r.get("fid") or r.get("mid") or "")
        mid = f"fx-{fid}" if fid else f"fx-{r.get('home')}-{r.get('away')}"
        out.append((mid, str(r.get("code") or ""),
                    str(r.get("home") or ""), str(r.get("away") or "")))
    return out


def live_for(date: str, *, light: bool = False) -> dict | None:
    """生成某日的实时数据（HTTP 与静态导出共用）。

    light=True 供比赛列表用：只回比分/状态/盘口数字，去掉体积大的 trend_html，
    避免整页 12 天各拉一份完整曲线。
    """
    day = _read(DAYS_DIR / f"{date}.json")
    fx_days = ((_read(FIXTURES) or {}).get("days")) or {}
    fx_rows = fx_days.get(date) or []
    if not day and not fx_rows:
        return None

    skeleton = _skeleton(date, day, fx_rows)
    if not skeleton:
        return None

    # 快照索引：取已结算字段与首选预测（命中口径与静态页共用一份）
    day_by_id = {str(m.get("match_id") or ""): m
                 for m in (day or {}).get("matches") or []}

    ticks_src = ((_read(ODDS_TICKS) or {}).get("ticks")) or {}
    results_src = _read(RESULTS) or {}
    full_src = ((_read(ODDS_FULL) or {}).get("data")) or {}
    # 体彩比分直播：key 为「日期|竞彩编号」，与 match_id 同源
    live_src = ((_read(LIVE_SCORES) or {}).get("matches")) or {}

    matches = []
    for match_id, code, home, away in skeleton:
        tk = _lookup(ticks_src, date, home, away) or []
        res = _lookup(results_src, date, home, away) or {}
        fx_row = _fixture_row(fx_days, date, code, home, away)
        ls = (live_src.get(f"{date}|{code}") if code else None) or {}
        # 全玩法赔率：key 为「日期_竞彩编号」，与 match_id 同源
        of = full_src.get(f"{date}_{code}") or {}

        # 最新盘口（胜平负 + 让球首档），供前端替换表头数字
        odds = {}
        if tk:
            last = tk[-1]
            for src_k, dst_k in (("胜", "home"), ("平", "draw"), ("负", "away")):
                v = _tick_num(last.get(src_k))
                if v is not None:
                    odds[dst_k] = v
            rq = (last.get("让球") or [None])[0] or {}
            hcp = _tick_num(rq.get("handicap"))
            if hcp is not None:
                odds["handicap"] = hcp

        item = {
            "match_id": match_id,
            "code": code,
            "home": home,
            "away": away,
            # 开赛时间（HH:MM）：右上角徽章在未开赛时显示它，对齐 App
            "time": (str((day_by_id.get(match_id) or {}).get("kickoff") or "")[-5:]
                     or str(fx_row.get("time") or "")),
            # 体彩状态更细（进行中 / 已完成），优先采用；缺失回退赛程源
            "status": str(ls.get("status") or fx_row.get("st") or ""),
            # 赛后补录 results_data 优先；其次赛程源；最后体彩直播比分
            "score": (str(res.get("fullScore") or "").replace(":", "-")
                      or str(fx_row.get("score") or "")
                      or str(ls.get("score") or "").replace(":", "-")),
            "half": (str(res.get("halfScore") or "").replace(":", "-")
                     or str(ls.get("half") or "").replace(":", "-")),
            "odds": odds,
        }
        # 赛果与四维命中：赛果一到即可点亮，静态页由版本任务随后追平
        settled = _settle(day_by_id.get(match_id), item["score"], item["half"])
        if settled:
            item["result"] = settled
        # 终态判定只信两个信号：源状态是终态词，或赛果库已确认同一比分。
        # 不能拿 _settle 是否命中当终态——进行中比赛一有比分它就非空，
        # 曾导致 003 这种直播中的场次被标成「已结束」。
        rec_full = str(((day_by_id.get(match_id) or {}).get("result") or {})
                       .get("full_score") or "").replace(":", "-")
        item["status"] = _norm_status(item["status"],
                                      bool(rec_full) and rec_full == item["score"])
        # 分钟数只在体彩判定「进行中」时才有意义：直播接口的 matchMinute
        # 会滞后于竞彩状态（已结束时仍回旧分钟），挂到已结束场次会自相矛盾。
        if ls.get("minute") and ls.get("status") == "进行中":
            item["minute"] = str(ls["minute"])
        if of:
            item["odds_full"] = of
        if not light:
            item["odds_ticks"] = tk
            item["trend_html"] = _trend_html(tk)
            goals = _goal_events(match_id)
            if goals:
                item["goals"] = goals
            reds = _red_card_events(match_id)
            if reds:
                item["red_events"] = reds
                item["red_cards"] = {
                    "home": sum(1 for r in reds if r["side"] == "home"),
                    "away": sum(1 for r in reds if r["side"] == "away"),
                }
        matches.append(item)

    # 非竞彩场次（销售日窗口内 FotMob 赛程）：与竞彩同列实时数据，供首页赛程卡实时更新。
    matches.extend(_nonjc_items(date, day, fx_rows))

    return {
        "date": date,
        "updated": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "matches": matches,
    }


def available_dates() -> list[str]:
    if not DAYS_DIR.exists():
        return []
    return sorted(p.stem for p in DAYS_DIR.glob("20??-??-??.json"))


def export_all() -> list[str]:
    """方案③后门：把实时数据导出成静态 JSON。"""
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    dates = available_dates()
    written = []
    for date in dates:
        obj = live_for(date)
        if not obj:
            continue
        (EXPORT_DIR / f"{date}.json").write_text(
            json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
        )
        written.append(date)
    idx = {"updated": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "dates": written}
    (EXPORT_DIR / "index.json").write_text(
        json.dumps(idx, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    return written


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, obj, *, cache: str = "no-store"):
        body = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        qs = parse_qs(u.query)
        if u.path == "/api/health":
            return self._send(200, {
                "ok": True,
                "now": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "dates": len(available_dates()),
                "postgres": bool(pg_store and pg_store.available()),
            })
        if u.path == "/api/live":
            date = (qs.get("date") or [""])[0]
            if not date:
                dates = available_dates()
                date = dates[-1] if dates else ""
            light = (qs.get("light") or [""])[0] in ("1", "true", "yes")
            obj = live_for(date, light=light)
            return self._send(200, obj) if obj else self._send(404, {"error": f"no data for {date}"})
        if u.path.startswith("/api/live/"):
            mid = u.path.rsplit("/", 1)[-1]
            date = mid[:10] if len(mid) >= 10 else ""
            obj = live_for(date)
            if obj:
                hit = next((m for m in obj["matches"] if m["match_id"] == mid), None)
                if hit:
                    return self._send(200, {"date": date, "match": hit})
            return self._send(404, {"error": f"no match {mid}"})
        if u.path == "/api/dates":
            return self._send(200, {"dates": available_dates()})
        return self._send(404, {"error": "not found"})

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("[live] %s - %s\n" % (self.address_string(), fmt % args))


def main() -> int:
    ap = argparse.ArgumentParser(description="matlas 本地实时数据服务")
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--bind", default="127.0.0.1")
    ap.add_argument("--export", action="store_true", help="导出静态 JSON 到 data/live（方案③后门）")
    args = ap.parse_args()

    if args.export:
        dates = export_all()
        print(f"[live] exported {len(dates)} days -> {EXPORT_DIR}")
        return 0

    srv = ThreadingHTTPServer((args.bind, args.port), Handler)
    print(f"[live] serving http://{args.bind}:{args.port}  ({len(available_dates())} days)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n[live] stopped")
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
