#!/usr/bin/env python3
"""本站采集数据 → matlas data/days/*.json 导入器。

来源（全部在本仓库 data/ 下，采集器写入）：
  data/pred/{date}.json            每日预测快照（本站在站引擎产出）
  data/results_data.json           全量赛果库（key: {date}_{主}_{客}）
  data/odds_data.json              竞彩全玩法赔率存档
  data/fixtures.json               赛程（未来场次、队徽编号）
  data/standings/{qq,fox,uefa}.json 积分榜三源
  data/{injuries,lineups,hkjc,injuries_extra,intel,hongcai,weather,referee,match_times,odds_ticks,sporttery_standings,league_data}.json

映射规则（宁缺勿错，缺的槽位留空，渲染层自动降级）：
  code      <- matchNumStr（周三001）    match_id <- {date}-{三位编号}
  forecasts <- prob_home/draw/away（方向 3 条）+ top_scores（比分前 6）
  odds      <- odds.胜/平/负；让球 <- rq_handicap / rq_best_pick / rq_best_odds
  result    <- results_data.json 按 matchNumStr，再按（主,客）名兜底；
               direction_hit / score_hit 由此计算
  其余（六维雷达 / 动量 / 近况 / 伤停）快照没有，一律不造假留空。

用法：python import_data.py [--dry-run]
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from matlas.config import write_text_safe
from matlas import crest_map
from matlas.t2s import to_simplified

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

PRED_DIR = DATA / "pred"
# 本站全量赛果库（采集器刷新）：key = {date}_{主}_{客}
RESULTS_DATA_JSON = DATA / "results_data.json"
ODDS_JSON = DATA / "odds_data.json"
# 当日实时全玩法赔率（采集器每分钟刷新）：覆盖存档里的同名场次
ODDS_LIVE_JSON = DATA / "odds_full.json"
# 竞彩赛程开赛时间
MATCH_TIMES_JSON = DATA / "match_times.json"
# 赛前环境（采集器产出，缺失自动跳过）
INJURIES_JSON = DATA / "injuries.json"
LINEUPS_JSON = DATA / "lineups.json"
HKJC_JSON = DATA / "hkjc.json"
# 补充源：7M 联赛军情（港式中文）+ lineupstoday 联赛伤停汇总页
INJURIES_EXTRA_JSON = DATA / "injuries_extra.json"
# 盘口时序：同一场多次快照才画得出来
ODDS_TICKS_JSON = DATA / "odds_ticks.json"
# 赛程里带的主客队队徽编号，离线到站内的 assets/logo/teams/<id>.png
CREST_DIR = ROOT / "assets" / "logo" / "teams"
CREST_BASE = "https://www.qiuxiaoce.com/wp-content/logo/teams"
WEATHER_JSON = DATA / "weather.json"
REFEREE_JSON = DATA / "referee.json"
# 网易红彩「数据」tab（采集器产出）：统计/风格/裁判/天气/盘路/交锋/进球时段/赛前分析/伤停
HONGCAI_JSON = DATA / "hongcai.json"
# 赛前情报（采集器产出）：直播吧公开新闻，按竞彩编号索引
INTEL_JSON = DATA / "intel.json"
_results_data_cache: dict | None = None
OUT_DIR = DATA / "days"

# ---- 积分榜四源（本站采集/迁入）----
# qq.json：腾讯体育积分榜（欧冠/英超/意甲/德甲/西甲/法甲），rank/p/w/d/l/pts
STANDINGS_JSON = DATA / "standings" / "qq.json"
# fox.json：fox 体育积分榜（欧罗巴/解放者杯），groups[].teams[] 分组结构
FOX_STANDINGS_JSON = DATA / "standings" / "fox.json"
# uefa.json：欧协联积分榜，同 fox 的分组结构
UEFA_STANDINGS_JSON = DATA / "standings" / "uefa.json"
# sporttery_standings.json：体彩官方积分榜（欧国联等），分组结构 group[:].teams[]
SPORTTERY_STANDINGS_JSON = DATA / "sporttery_standings.json"
# 联赛资料（自采）：球队赛季统计
LEAGUE_DATA_JSON = DATA / "league_data.json"
# scripts/matches_data.json：当日抓取，home_recent 等 gf/ga 近况序列
MATCHES_DATA_JSON = ROOT / "scripts" / "matches_data.json"

# 竞彩短名 → 积分榜行键（腾讯榜全名 / fox·uefa 榜中文名）。宁缺勿错：只收已核实条目，
# 匹配不到就不填积分。fox/uefa 的行键是中文简称（zh 字段），如「尤文」「格拉茨风暴」。
TEAM_ALIAS = {
    "巴黎圣曼": "巴黎圣日耳曼", "巴黎": "巴黎圣日耳曼", "维拉": "阿斯顿维拉",
    "拜仁": "拜仁慕尼黑", "布伦特": "布伦特福德", "纽卡斯尔": "纽卡斯尔联",
    "诺丁汉": "诺丁汉森林", "伊普斯": "伊普斯维奇", "加拉塔萨": "加拉塔萨雷",
    "毕尔巴鄂": "毕尔巴鄂竞技", "比利亚雷": "比利亚雷亚尔", "拉科": "拉科鲁尼亚",
    "门兴": "门兴格拉德巴赫", "桑坦德": "桑坦德竞技", "莱红牛": "RB莱比锡",
    "皇馬": "皇家马德里", "巴萨": "巴塞罗那", "马竞": "马德里竞技",
    # ---- fox 欧罗巴 ----
    "尤文图斯": "尤文", "格风暴": "格拉茨风暴", "波兹南": "波兹南莱赫",
    "萨迪纳摩": "萨格勒布迪纳摩", "贝西克塔": "贝西克塔斯", "安德莱": "安德莱赫特",
    "奥林匹亚": "奥林匹亚科斯", "圣吉联合": "圣吉尔联", "利勒斯特": "利勒斯特罗姆",
    "克里特": "OFI克里特", "阿尔克马": "阿尔克马尔",
    # ---- uefa 欧协联 ----
    "克拉约瓦": "克拉约瓦大学",
    # ---- fox 解放者杯 ----
    "基多体大": "基多大学", "帕梅拉斯": "帕尔梅拉斯", "弗鲁米嫩": "弗鲁米嫩塞",
    "德尔瓦耶独立": "山谷独立", "普拉滕斯": "普拉滕塞", "拉普大学": "大学生",
}

# 赛程源（qiuxiaoce）部分国家队写英文，matlas 场次写中文简称；按场次匹配队徽前先归一。
# 只收译名确定的国家队，俱乐部/青年队不在此列（它们本来中英同名或不在站点展示）。
CREST_EN2CN = {
    "Bahrain": "巴林", "Syria": "叙利亚", "Kuwait": "科威特", "Yemen": "也门",
    "Vietnam": "越南", "India": "印度", "Jordan": "约旦", "Lebanon": "黎巴嫩",
    "Palestine": "巴勒斯坦", "Oman": "阿曼", "Iraq": "伊拉克", "Iran": "伊朗",
    "Qatar": "卡塔尔", "United Arab Emirates": "阿联酋", "Saudi Arabia": "沙特",
    "Uzbekistan": "乌兹别克斯坦", "Kyrgyzstan": "吉尔吉斯斯坦",
    "Kazakhstan": "哈萨克斯坦", "Azerbaijan": "阿塞拜疆",
    "Indonesia": "印尼", "Thailand": "泰国", "Singapore": "新加坡",
    "China PR": "中国", "Korea Republic": "韩国", "Korea DPR": "朝鲜", "Japan": "日本",
    "Australia": "澳大利亚", "New Zealand": "新西兰",
}

# 赛程源与竞彩快照对同一队的写法差异（如泰超 BG 前缀），按队徽匹配前归一。
CREST_NAME_ALIAS = {
    "BG巴吞联": "巴吞联",
}


def _crest_cn(name: str) -> str:
    """赛程源英文/异名队名 → matlas 中文简称；不在表内的原样返回。"""
    name = CREST_EN2CN.get(name, name)
    return CREST_NAME_ALIAS.get(name, name)


# 联赛名归一：与 matlas 既有叫法/队徽映射（logos.LEAGUE_CREST）对齐。
LEAGUE_ALIAS = {
    "日职": "日职联",
    "日乙": "日职乙",
    "韩职": "韩K联",
    "英联赛杯": "英联杯",
    "沙职": "沙特联",
    "美职": "美职联",
}

# 结果文件里未必与预测侧完全同名的球队，不做模糊匹配——精确匹配不到就当没赛果。
_NAME_NORM = str.strip


def _load_standings() -> dict[str, dict[str, dict]]:
    """积分榜聚合 → {联赛: {队名: row}}，三源合并：

    - 腾讯 qq_standings（欧冠/英超/意甲/德甲/西甲），行键=全名；
    - fox（欧罗巴/解放者杯）、uefa（欧协联）分组结构，行键=中文简称 zh
      （zh 为空的行宁缺勿错直接跳过）。
    某个文件缺失/损坏时该来源置空，不影响其余来源。
    """
    out: dict[str, dict[str, dict]] = {}

    def _merge(lg: str, row: dict, key: str) -> None:
        if lg and key and isinstance(row, dict):
            out.setdefault(lg, {})[key] = row

    try:
        d = json.loads(STANDINGS_JSON.read_text(encoding="utf-8"))
        for lg, v in (d.get("leagues") or {}).items():
            for t in v.get("teams") or []:
                _merge(lg, t, t.get("name") or "")
    except (OSError, ValueError):
        pass
    for path in (FOX_STANDINGS_JSON, UEFA_STANDINGS_JSON):
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for lg, v in (d.get("leagues") or {}).items():
            for g in v.get("groups") or []:
                for t in g.get("teams") or []:
                    _merge(lg, t, t.get("zh") or "")
    # 体彩榜：欧国联按 League A/B/C/D + Group 分组，行键直接用中文简称。
    # 每行带 _group，形势分析据此只取两队所在小组，避免跨组混算名次。
    try:
        d = json.loads(SPORTTERY_STANDINGS_JSON.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    for lg, v in (d.get("leagues") or {}).items():
        for g in v.get("groups") or []:
            for t in g.get("teams") or []:
                row = dict(t)
                row["_group"] = g.get("name") or t.get("group") or ""
                _merge(lg, row, t.get("name") or "")
    # 联赛资料表（港译繁体）：补 QQ/体彩未覆盖的联赛（日职/挪超/美职等），
    # 行键用简体 name_zh 与竞彩队名对齐；已存在的源不覆盖。
    try:
        d = json.loads(LEAGUE_DATA_JSON.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    _LG_ALIAS = {"日职": "日职联", "美职": "美职联"}
    for lg, v in (d.get("leagues") or {}).items():
        lg = _LG_ALIAS.get(lg, lg)
        from matlas.t2s import to_simplified

        for t in v.get("teams") or []:
            name = to_simplified(str(t.get("name_zh") or t.get("name") or "").strip())
            if not name or name in (out.get(lg) or {}):
                continue
            row = {k: t.get(k) for k in ("rank", "p", "w", "d", "l", "gf", "ga", "gd", "pts")}
            _merge(lg, row, name)
    return out


_form_index_cache: dict[str, list[dict]] | None = None


def _form_index() -> dict[str, list[dict]]:
    """按队名聚合赛果（日期升序），供近期战绩序列；只看该场之前的比赛。"""
    global _form_index_cache
    if _form_index_cache is not None:
        return _form_index_cache
    idx: dict[str, list[dict]] = {}
    for key, rec in _ensure_results_cache().items():
        if not isinstance(rec, dict):
            continue
        try:
            gf, ga = (int(x) for x in str(rec.get("fullScore", "")).split(":"))
        except ValueError:
            continue
        d, h, a = str(rec.get("date") or key.split("_", 1)[0]), str(rec.get("home", "")), str(rec.get("away", ""))
        if not h or not a:
            continue
        idx.setdefault(h, []).append({"date": d, "gf": gf, "ga": ga, "home": True})
        idx.setdefault(a, []).append({"date": d, "gf": ga, "ga": gf, "home": False})
    for v in idx.values():
        v.sort(key=lambda e: e["date"])
    _form_index_cache = idx
    return idx


def _form_for(home: str, away: str, date: str) -> dict | None:
    """两队在该场之前的战绩序列：近 7 场 / 同主客场近 5 场，元素为 {gf, ga}。"""
    idx = _form_index()
    if not idx:
        return None

    def series(team: str, cap: int, home_only: bool | None = None) -> list[dict]:
        rows = [r for r in idx.get(team, [])
                if r["date"] < date and (home_only is None or r["home"] is home_only)]
        return [{"gf": r["gf"], "ga": r["ga"]} for r in rows[-cap:]]

    out = {
        "home_7": series(home, 7),
        "home_home": series(home, 5, True),
        "away_7": series(away, 7),
        "away_away": series(away, 5, False),
    }
    return out if any(out.values()) else None


def _f(v) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _parse_handicap(v) -> float | None:
    """'-1' / '+0.5' -> float；中文盘口（半一 etc.）解析不了就返回 None。"""
    if not isinstance(v, str):
        return None
    v = v.strip().replace("＋", "+").replace("－", "-")
    return _f(v)


def _score_fmt(s: str) -> str:
    return (s or "").replace(":", "-").strip()


def _load_results(date: str) -> dict:
    """当日赛果：本站全量赛果库 results_data.json（key: {date}_{主}_{客}），按日期前缀取。"""
    global _results_data_cache
    if _results_data_cache is None:
        try:
            _results_data_cache = json.loads(RESULTS_DATA_JSON.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            _results_data_cache = {}
    return {k: v for k, v in _results_data_cache.items() if k.startswith(f"{date}_")}


def _result_index(raw: dict) -> tuple[dict[str, dict], dict[tuple[str, str], dict]]:
    by_code: dict[str, dict] = {}
    by_name: dict[tuple[str, str], dict] = {}
    for rec in raw.values():
        if not isinstance(rec, dict):
            continue
        code = str(rec.get("matchNumStr", "")).strip()
        if code:
            by_code.setdefault(code, rec)
        by_name.setdefault((_NAME_NORM(rec.get("home", "")), _NAME_NORM(rec.get("away", ""))), rec)
    return by_code, by_name


def _ensure_results_cache() -> dict:
    """results_data.json 全量赛果库缓存（H2H 与 history 池共用）。"""
    global _results_data_cache
    if _results_data_cache is None:
        try:
            _results_data_cache = json.loads(RESULTS_DATA_JSON.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            _results_data_cache = {}
    return _results_data_cache


def _h2h_index() -> dict:
    """历史交锋索引：全量赛果库按两队无序对聚合，日期升序。"""
    idx: dict[tuple[str, str], list[dict]] = {}
    for key, rec in _ensure_results_cache().items():
        if not isinstance(rec, dict):
            continue
        try:
            gf, ga = (int(x) for x in str(rec.get("fullScore", "")).split(":"))
        except ValueError:
            continue
        h, a = _NAME_NORM(rec.get("home", "")), _NAME_NORM(rec.get("away", ""))
        if not h or not a:
            continue
        idx.setdefault(tuple(sorted((h, a))), []).append({
            "date": key.split("_", 1)[0],
            "competition": str(rec.get("league", "")),
            "home": str(rec.get("home", "")),
            "away": str(rec.get("away", "")),
            "gf": gf, "ga": ga,
        })
    for v in idx.values():
        v.sort(key=lambda e: e["date"])
    return idx


def _history_pool() -> list[dict]:
    """历史赛果池（喂给六维战力 power.compute 做先例样本，含去水胜率）。"""
    out: list[dict] = []
    for key, rec in _ensure_results_cache().items():
        if not isinstance(rec, dict):
            continue
        try:
            gf, ga = (int(x) for x in str(rec.get("fullScore", "")).split(":"))
        except ValueError:
            continue
        try:
            oh, od, oa = float(rec.get("胜")), float(rec.get("平")), float(rec.get("负"))
        except (TypeError, ValueError):
            oh = od = oa = None
        if oh and od and oa:
            s = 1 / oh + 1 / od + 1 / oa
            ph, pa = (1 / oh) / s, (1 / oa) / s
        else:
            ph = pa = None
        out.append({
            "date": key.split("_", 1)[0],
            "competition": str(rec.get("league", "")),
            "home": str(rec.get("home", "")),
            "away": str(rec.get("away", "")),
            "gf": gf, "ga": ga, "ph": ph, "pa": pa,
        })
    return out


def _direction_hit(top_label: str, win_flag: str) -> bool | None:
    if not top_label or not win_flag:
        return None
    want = {"主胜": "H", "平": "D", "客胜": "A"}.get(top_label.strip())
    return None if want is None else want == win_flag


def _load_env() -> dict:
    """赛前环境：伤停（按队）/ 天气（按编号）/ 裁判（对阵模糊匹配）。

    各 json 均为当日快照，附带日期防错配：天气/伤停仅注入 date==快照日；
    裁判文章提前 1-3 天发布，注入 ref_date 与场次日期差 ≤2 天的场次。
    """
    env: dict = {"inj": {}, "weather": {}, "refs": []}

    def _read(p: Path):
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return None

    d = _read(INJURIES_JSON)
    if d:
        env["inj"] = d.get("teams") or {}
        env["env_date"] = str(d.get("updated", ""))[:10]
    d = _read(LINEUPS_JSON)
    if d:
        env["lineups"] = d.get("matches") or {}
        env["lineups_date"] = str(d.get("date", ""))[:10]
    d = _read(HKJC_JSON)
    if d:
        env["hkjc"] = d.get("matches") or {}
        env["hkjc_date"] = str(d.get("date", ""))[:10]
    d = _read(ODDS_TICKS_JSON)
    if d:
        env["odds_ticks"] = d.get("ticks") or {}
    d = _read(INJURIES_EXTRA_JSON)
    if d:
        env["extra_inj"] = d.get("teams") or {}
        env["extra_moods"] = d.get("moods") or {}
        env["extra_date"] = str(d.get("date", ""))[:10]
    d = _read(WEATHER_JSON)
    if d:
        env["weather"] = d.get("matches") or {}
        env["weather_date"] = str(d.get("date", ""))[:10]
    d = _read(REFEREE_JSON)
    if d:
        env["refs"] = d.get("matches") or []
        env["ref_date"] = str(d.get("updated", ""))[:10]
    d = _read(HONGCAI_JSON)
    if d:
        env["hc"] = d.get("matches") or {}
        env["hc_date"] = str(d.get("date", ""))[:10]
        env["hc_updated"] = str(d.get("updated", ""))
    d = _read(INTEL_JSON)
    if d:
        env["intel"] = d.get("matches") or {}
        env["intel_date"] = str(d.get("updated", ""))[:10]
    return env


def _name_match(a: str | None, b: str | None) -> bool:
    """队名双向包含匹配（竞彩简称 ↔ 文章全/简称）。"""
    return bool(a and b and len(a) >= 2 and len(b) >= 2 and (a in b or b in a))


def _ticks_for(env: dict, date: str, home: str, away: str) -> list:
    """取某场的盘口时序：先精确命中，再按主客队名双向包含兜底。

    时序的 key 用竞彩原始队名（门兴格拉德巴赫），站点用简称（门兴），
    不做兜底会有一半场次对不上。
    """
    ticks = env.get("odds_ticks") or {}
    if not ticks or not date:
        return []
    hit = ticks.get(f"{date}_{home}_{away}")
    if hit:
        return hit
    for k, v in ticks.items():
        if not str(k).startswith(date + "_"):
            continue
        parts = str(k)[len(date) + 1:].split("_")
        if len(parts) != 2:
            continue
        if _name_match(home, parts[0]) and _name_match(away, parts[1]):
            return v
    return []


# 7M 军情正文的字段标记：一次匹配（长的在前），避免「受伤／缺阵：」被二次切碎
# 单个「受伤：」「缺阵：」也切，切完若把队名甩到上一行末尾，再由 _mood_fix 搬回来
_MOOD_MARKS = re.compile(
    r"(受伤／缺阵：|上阵成疑：|成疑：|受伤：|缺阵：|受傷／缺陣：|上陣成疑：|受傷：|缺陣：)")
_MOOD_LABELS = ("停赛：", "上阵成疑：", "成疑：", "受伤／缺阵：", "受伤：", "缺阵："
                , "停賽：", "上陣成疑：", "受傷／缺陣：", "受傷：", "缺陣：")
_MOOD_TEAM_SUSP = re.compile(r"([\u4e00-\u9fa5]{2,7})停赛：")
# 名单段后面常常直接跟回顾正文（「（不详）波鸿上轮…」），在队名前断开
_MOOD_AFTER_LIST = re.compile(
    r"(?<=）)([\u4e00-\u9fa5]{2,7})(?=(?:上轮|上仗|近|开季|球队|他们))")
# 上一行末尾「。队名」被切断（队名应跟着下面的标记行）
_MOOD_TAIL_TEAM = re.compile(r"[。；！？]([\u4e00-\u9fa5]{2,7})$")


def _mood_tail(line: str) -> str:
    """源页面在正文末尾截断，行尾常留未闭合的「（」——截到最后一个完整条目前。"""
    if line.count("（") <= line.count("）"):
        return line
    cut = line.rfind("、")
    if cut > 0:
        return line[:cut]
    cut = line.rfind("（")
    return line[:cut] if cut > 0 else line


def _mood_fix(lines: list[str], teams: tuple[str, ...] = ()) -> list[str]:
    """把被切断在上一行末尾的队名，搬回下面那行标记的开头。

    两种断法：
      1. 「……击败对手。本菲卡」+「受伤：…」—— 上一行以句读接队名结尾；
      2. 「停赛：／本菲卡」+「受伤：…」—— 值先被换成「无」，队名黏在行尾；
         这种没有句读可依，用已知队名精确匹配，避免把「无」误当队名。
    """
    out: list[str] = []
    for ln in lines:
        if out and any(ln.startswith(mk) for mk in _MOOD_LABELS):
            moved = ""
            m = _MOOD_TAIL_TEAM.search(out[-1])
            if m:
                moved = m.group(1)
                out[-1] = out[-1][: m.start() + 1]
            else:
                # 上一行可能只有队名（「弗赖堡」+「受伤：…」），也可能带着
                # 值（「停赛：无」+「本菲卡」）；限定短行，避免把长句尾的队名也搬走
                for _t in teams:
                    if _t and out[-1].endswith(_t) and len(out[-1]) <= 12:
                        moved = _t
                        out[-1] = out[-1][: -len(_t)].rstrip(" 　")
                        break
            if moved:
                ln = moved + ln
        out.append(ln)
    return [x for x in out if x.strip()]


def _mood_clean(raw: str, teams: tuple[str, ...] = ()) -> str:
    """军情正文整理：去「军情」前缀与末尾截断符，按「队名+停赛：」/字段标记分段落。"""
    t = raw.strip()
    for cut in ("……", "…", "..."):
        if t.endswith(cut):
            t = t[: -len(cut)].rstrip()
    for _pre in ("军情", "軍情"):
        if t.startswith(_pre):
            t = t[len(_pre):].strip()
            break
    t = _MOOD_TEAM_SUSP.sub(lambda mm: "\n" + mm.group(1) + "停赛：", t)
    t = re.sub(r"(?<![\u4e00-\u9fa5])(?<!\n)停赛：", "\n停赛：", t)
    t = _MOOD_MARKS.sub(lambda mm: "\n" + mm.group(1), t)
    t = _MOOD_AFTER_LIST.sub(lambda mm: "\n" + mm.group(1), t)
    lines = [_mood_tail(ln.strip(" 　")) for ln in t.split("\n")]
    lines = _mood_fix([ln for ln in lines if ln], teams)
    out = []
    for ln in lines:
        # 名单行里的「／」是源站「无」的写法，直接读会误解成斜杠
        if any(mk in ln[:10] for mk in _MOOD_LABELS):
            ln = ln.replace("：／", "：无")
        out.append(ln)
    # 源站正文本身在预览处截断，末尾没有句读说明没写完，补省略号免得像断字
    if out and not out[-1].endswith(("。", "；", "！", "？", "）", "」", "…")):
        out[-1] += "…"
    return "\n".join(out)


def _simp_deep(v):
    """递归转简体（只动字符串），并修回日本人名里保留的「乾」。"""
    if isinstance(v, str):
        return to_simplified(v).replace("干贵士", "乾贵士")
    if isinstance(v, list):
        return [_simp_deep(x) for x in v]
    if isinstance(v, dict):
        return {k: _simp_deep(x) for k, x in v.items()}
    return v


def _clean_intel(arts: list) -> list:
    """整理赛前情报：按关键影响因素分层排序，只留有正文的条目。"""
    if not arts:
        return []
    # 上游情报稿偶有繁体，先归一再分层，避免「傷」等关键词失配、页面残留繁体字
    arts = [
        dict(a,
             title=to_simplified(str(a.get("title") or "")),
             text=to_simplified(str(a.get("text") or "")),
             source=to_simplified(str(a.get("source") or "直播吧")))
        for a in arts
    ]
    # 影响本场的关键度分层：伤停 > 首发/轮换 > 告别战/换帅 > 战意/走势 > 历史交锋
    TIERS = (
        ("伤", "缺阵", "停赛", "存疑", "伤退", "受伤", "病", "缺席", "无缘"),
        ("首发", "轮换", "出战", "出场", "名单", "征召", "入选", "大名单", "先发"),
        ("告别", "主帅", "执教", "离队", "退出", "就任", "换帅", "教鞭", "上任"),
        ("复仇", "反弹", "战意", "力争", "冲击", "连败", "连胜", "保级", "争冠", "承诺"),
        ("历史", "交锋", "战绩", "往绩", "不败", "纪录", "交手"),
    )
    def tier(a):
        t = str(a.get("title") or "") + str(a.get("text") or "")[:60]
        for i, ks in enumerate(TIERS):
            if any(k in t for k in ks):
                return i
        return len(TIERS)

    def rank(a):
        # 关键层小的在前；同层内强匹配（标题含双方队名）优先
        return (tier(a), 0 if a.get("strong") else 1)

    picked = sorted((a for a in arts if a.get("text")), key=rank)[:6]
    out = []
    for a in picked:
        text = str(a.get("text") or "")
        # 摘要只留 1~2 句（约110字），按完整句截断
        if len(text) > 110:
            head = text[:110]
            last = max(head.rfind("。"), head.rfind("！"), head.rfind("？"))
            text = head[:last + 1] if last >= 55 else head[:max(head.find("，"), 55)] + "…"
        out.append({
            "title": str(a.get("title") or ""),
            "url": str(a.get("url") or ""),
            "source": str(a.get("source") or "直播吧"),
            "text": text,
        })
    return out


def _intel_pick(intel: list, teams=()) -> str:
    """左下角短句：优先具体伤停/首发/换帅事实，不取通用前瞻标题。"""
    if not intel:
        return ""
    team_names = sorted({str(t) for t in teams if t}, key=len, reverse=True)

    # 这些标题只描述文章类型，不含本场可用事实
    generic = re.compile(
        r'(前瞻|全知道|伤停与阵容|首发难题|首发公布|双方首发|首发十一人|'
        r'赛前情报|赛前分析|今日之战|之战|展望|形势|综述|大名单[:：]|预计首发)'
    )
    # 具体事实词：命中才说明这条短句对判断有用
    facts = ('伤情', '伤缺', '缺阵', '停赛', '受伤', '伤愈', '复出', '入选',
             '进入首发', '首发名单', '先发', '伤缠', '绷带', '出任', '上任',
             '签约', '换帅', '离队', '回归', '撕裂', '手术', '零封', '连败',
             '签约', '换帅', '离队', '回归', '撕裂', '手术', '零封', '连败',
             '连胜', '报销', '黄牌', '红牌', '击败', '战平', '未尝胜绩')
    leads = ('30秒看懂', '赛前', '前瞻', '公布', '大名单', '比赛名单', '名单',
             '预计', '对阵', '迎战', '客场', '主场', '周五', '周六', '周日',
             '本轮', '联赛', '今日', '明晚', '今晚', '重启', '联', '尔德', '费尔德',
             '霍温', 'FC', 'fc')
    fact_re = re.compile('|'.join(re.escape(w) for w in sorted(facts, key=len, reverse=True)))
    name_fact_re = re.compile(
        r'((?:[\u4e00-\u9fa5·]{2,8}、)*[\u4e00-\u9fa5·]{2,8}'
        r'(?:因[^，。；]{0,12})?'
        r'(?:进入首发|首发名单|先发|伤缠|绷带|伤愈复出|伤缺|缺阵|停赛|受伤|伤愈|复出|'
        r'入选|出任|上任|签约|换帅|离队|回归|撕裂|手术|零封|连败|连胜|报销|黄牌|红牌))'
    )

    def tidy(s: str) -> str:
        s = re.sub(r'^[\s"“”‘’,，、:：\-—/0-9A-Za-z]+', '', str(s or '').strip())
        changed = True
        while changed:
            changed = False
            for name in team_names:
                if s.startswith(name) and len(s) > len(name) + 3:
                    rest = s[len(name):]
                    # 队名后面直接接事实时保留主语，只剥「公布/迎战/主场」这类铺垫
                    if rest.startswith(('多人', '数人', '球员', '本季', '近', '上轮',
                                        '新帅', '赛季', '目前', '核心', '锋线', '后防')):
                        continue
                    for suf in ('流浪者', '竞技', '联', '队', '市', '人', '尔德', '尔', '斯', 'FC', 'fc'):
                        if rest.startswith(suf):
                            rest = rest[len(suf):]
                            break
                    s = rest
                    changed = True
                    break
            else:
                for name in team_names:
                    i = s.find(name)
                    if 0 < i <= 10:
                        s = s[i:]
                        changed = True
                        break
        for w in leads:
            while s.startswith(w) and len(s) > len(w) + 3:
                s = s[len(w):]
        s = re.sub(r'^约?[\d一二三四五六七八九十两]+(?:周|天|个月)后(?:重启|开赛|进行)?', '', s)
        return re.sub(r'^[\s,，、:：]+', '', s).strip()

    def from_title(title: str) -> str:
        t = str(title or '')
        t = re.sub(r'^[^：:！？!?]{2,14}[！!]', '', t)
        t = re.sub(r'^直播吧\d{1,2}月\d{1,2}日(?:讯|消息)', '', t)
        t = t.strip('　 ')
        if not t:
            return ""
        src_exact = frozenset(('官方', '记者', '独家', '外媒', '媒体', '直播吧',
                               '央视', '新华社', '北青', '马卡', '米体', '阿斯',
                               '全市场', '罗马诺', '今晚报'))
        src_tail = ('媒', '报', '网', '台', '体育', '资讯', '新闻')

        def is_source(s: str) -> bool:
            s = s.strip()
            return bool(s) and len(s) <= 8 and (s in src_exact or s.endswith(src_tail))

        subject, content = "", t
        if '：' in t or ':' in t:
            head, tail = re.split(r'[：:]', t, maxsplit=1)
            head, tail = head.strip('　 '), tail.strip('　 ')
            m = re.match(r'^(.{1,6}?)(?:谈|透露)(.{2,20})$', head)
            if m and is_source(m.group(1)):
                cand = m.group(2)
                if len(cand) <= 12 and '，' not in cand:
                    subject, content = cand, tail
            elif is_source(head):
                content = tail
            elif len(head) <= 12 and '，' not in head and '、' not in head:
                subject, content = head, tail

        core = re.split(r'[。！？!?；;\s]', content)[0].strip('　 ')
        if not core:
            return ""
        out = f"{subject}：{core}" if subject else core
        if len(out) > 30:
            core = re.split(r'[，,]', core)[0].strip('　 ')
            out = f"{subject}：{core}" if subject else core
        if len(out) > 30:
            allow = max(8, 30 - len(subject) - (1 if subject else 0))
            cut = core[:allow]
            for w in ('的', '是', '在', '和', '与', '了', '把', '被', '对',
                      '将', '为', '中', '上', '人', '队', '国'):
                if cut.endswith(w):
                    cut = cut[:-1]
                    break
            out = f"{subject}：{cut}" if subject else cut
        return out.strip()

    def from_text(text: str) -> list:
        t = re.sub(r'^30秒看懂', '', str(text or ''))
        out = []
        for sent in re.split(r'[。！？!?；;\n]', t):
            pending = ""
            for cl in re.split(r'[，,]', sent):
                c = tidy(cl)
                if not c:
                    continue
                m = fact_re.search(c)
                if not m:
                    pending = ""
                    continue
                opts = []
                if len(c) <= 30:
                    opts.append(c)
                else:
                    raw = []
                    for span in (8, 12, 16):
                        st = max(0, m.start() - span)
                        w = tidy(c[st:m.end()])
                        if 4 <= len(w) <= 30:
                            raw.append((st, w))
                    boundary = [o for o in raw
                                if o[0] == 0 or not re.match(r'[\u4e00-\u9fa5]', c[o[0] - 1])]
                    named = [o for o in raw if name_fact_re.search(o[1])]
                    pool = boundary or named or raw
                    if pool:
                        picked = max(pool, key=lambda o: len(o[1])) if boundary \
                            else min(pool, key=lambda o: len(o[1]))
                        opts.append(picked[1])
                tight = name_fact_re.search(c)
                if tight:
                    w = tidy(tight.group(1))
                    if 4 <= len(w) <= 30:
                        opts.append(w)
                if not opts:
                    pending = ""
                    continue
                cand = min(opts, key=len)
                for alt in opts:
                    if alt != cand:
                        out.append(alt)
                if pending and len(pending) + len(cand) + 1 <= 30:
                    merged = pending + '，' + cand
                    out.append(merged)
                    pending = merged
                else:
                    out.append(cand)
                    pending = cand
        return out[:10]

    def score(s: str, idx: int, is_title: bool) -> float:
        if not s or len(s) < 4:
            return -99.0
        if s[0] in '了的场前后中在是和与把被对将为上下名单':
            return -99.0
        v = 0.0
        if generic.search(s):
            v -= 8
        hit = [w for w in facts if w in s]
        if hit:
            v += 4
            if len(set(hit)) >= 2:
                v += 2
        else:
            v -= 6
        if re.search(r'[\u4e00-\u9fa5·]{2,8}因[^，。]{0,12}(?:停赛|缺阵|伤缺|受伤)', s):
            v += 2
        if '、' in s:
            v += 2
        if is_title:
            v += 1.5
        n = len(s)
        if 8 <= n <= 28:
            v += 1
        elif n > 30:
            v -= 2
        elif n < 6:
            v -= 1
        v -= n * 0.03
        v += max(0, 6 - idx) * 0.15
        return v

    candidates = []
    for i, a in enumerate(intel[:6]):
        title = str(a.get('title') or '')
        if not generic.search(title):
            cand = from_title(title)
            if cand and not generic.search(cand):
                candidates.append((cand, i, True))
        for cand in from_text(a.get('text') or ''):
            candidates.append((cand, i, False))
    if not candidates:
        return ""
    best = max(candidates, key=lambda x: score(*x))
    return best[0] if score(*best) >= 3 else ""


def _one_line_pick(confidence: str, extras: dict, top_dir: str) -> str:
    """卡片左下角一句话主推：只用站内已有字段，取一条最强信号，短句不写推演。

    优先级：冷门风险 > 让球价值 > 高置信方向 > 胶着平局 > 低置信谨慎。
    宁缺勿滥——没有任何强信号时返回空串，渲染层自动不画提示条。
    """
    ph = _f(extras.get("prob_home"))
    pd = _f(extras.get("prob_draw"))
    pa = _f(extras.get("prob_away"))
    up = str(extras.get("upset_level") or "")
    upp = _f(extras.get("upset_prob"))
    ev = _f(extras.get("rq_best_ev"))

    probs = [p for p in (ph, pd, pa) if p is not None]
    hi, lo = (max(probs), min(probs)) if probs else (None, None)

    # 让球价值明显（期望值 > 1.05），信号最有区分度，优先
    if ev is not None and ev >= 1.05:
        return "让球盘口存在价值"

    # 高置信 + 明确方向：模型最有把握的判断
    if confidence == "high" and top_dir and hi is not None and hi - lo > 8:
        return f"{top_dir}方向占优，可重点关注"

    # 冷门风险高：按概率分档，比笼统提示更有区分度（不写百分号，避免裸百分比）
    if up == "高" or (upp is not None and upp >= 52):
        if upp is not None and upp >= 62:
            return "冷门风险很高，谨防意外"
        return "冷门风险偏高，谨防意外"

    if hi is not None and hi - lo <= 8:
        return "三方势均力敌，谨慎选择"
    if hi is not None and hi >= 60 and top_dir:
        return f"{top_dir}胜面较大"
    if top_dir and confidence == "medium":
        return f"略看好{top_dir}，把握不大"
    if confidence == "low":
        return "信号偏弱，宜观望"
    return ""


def convert_match(date: str, m: dict, by_code: dict, by_name: dict,
                  standings: dict | None = None,
                  odds_idx: dict | None = None,
                  times_idx: dict | None = None,
                  times_days: set | None = None,
                  env: dict | None = None,
                  h2h_idx: dict | None = None,
                  crest_idx: dict | None = None) -> dict:
    standings = standings or {}
    code = str(m.get("id", "")).strip()
    num = re.search(r"(\d+)$", code)
    match_id = f"{date}-{int(num.group(1)):03d}" if num else ""

    league = LEAGUE_ALIAS.get(m.get("league", ""), m.get("league", ""))
    home = str(m.get("home", "")).strip()
    away = str(m.get("away", "")).strip()

    # ---- 方向预测：胜/平/负三条，按概率降序排 rank ----
    dir_items = [
        ("主胜", _f(m.get("prob_home"))),
        ("平", _f(m.get("prob_draw"))),
        ("客胜", _f(m.get("prob_away"))),
    ]
    forecasts = []
    for i, (lab, p) in enumerate(sorted(
            [(l, p) for l, p in dir_items if p is not None],
            key=lambda x: -x[1]), 1):
        forecasts.append({"kind": "direction", "label": lab, "prob": round(p / 100, 4), "rank": i})
    top_dir = next((f["label"] for f in forecasts if f["rank"] == 1), "")

    # ---- 比分预测：top_scores 前 6 ----
    top_scores = [x for x in (m.get("top_scores") or []) if isinstance(x, dict)]
    top_score_label = ""
    goals_prob: dict[int, float] = {}
    for i, x in enumerate(top_scores[:6], 1):
        lab = _score_fmt(str(x.get("score", "")))
        p = _f(x.get("prob"))
        if not lab or p is None:
            continue
        if i == 1:
            top_score_label = lab
        forecasts.append({"kind": "score", "label": lab, "prob": round(p / 100, 4), "rank": i})
    # ---- 进球数预测：由同一比分分布聚合总进球（真实推导，非造假）----
    for x in top_scores:
        s = str(x.get("score", ""))
        p = _f(x.get("prob"))
        if ":" in s and p is not None:
            try:
                g = int(s.split(":")[0]) + int(s.split(":")[1])
                goals_prob[g] = goals_prob.get(g, 0.0) + p
            except (ValueError, IndexError):
                pass
    for i, (g, p) in enumerate(sorted(goals_prob.items(), key=lambda x: -x[1])[:3], 1):
        forecasts.append({"kind": "goals", "label": f"{g} 球", "prob": round(p / 100, 4), "rank": i})

    # ---- 半全场预测：htft.top 前 3（2026-10-22 起引擎输出）----
    # htft = {"half": {home/draw/away 半场概率}, "cells": {"主/主": 概率...},
    #         "top": [["客/客", 32.6], ...]}；概率为百分数，归一为小数。
    htft = m.get("htft") if isinstance(m.get("htft"), dict) else {}
    top_htft = ""
    for i, item in enumerate(htft.get("top") or [], 1):
        if not isinstance(item, (list, tuple)) or len(item) < 2:
            continue
        lab, p = str(item[0]).strip(), _f(item[1])
        if not lab or p is None:
            continue
        if i == 1:
            top_htft = lab
        forecasts.append({"kind": "htft", "label": lab, "prob": round(p / 100, 4), "rank": i})

    # ---- 赔率 ----
    raw_odds = m.get("odds") or {}
    odds: dict = {}
    for k, src in (("home", "胜"), ("draw", "平"), ("away", "负")):
        v = _f(raw_odds.get(src))
        if v:
            odds[k] = v
    spread = _parse_handicap(m.get("rq_handicap"))
    if spread is not None:
        odds["handicap"] = spread
    pick = str(m.get("rq_best_pick", "")).strip()
    # rq_best_odds 是「我们选边的结论赔率」，与市场盘口赔率不同口径，
    # 不放进 odds（市场表），改由 handicap 槽位/extras 承载，避免误导。

    # ---- 赛果 ----
    rec = by_code.get(code) or by_name.get((home, away))
    result = None
    if rec:
        full = _score_fmt(str(rec.get("fullScore", "")))
        half = _score_fmt(str(rec.get("halfScore", "")))
        win_flag = str(rec.get("winFlag", "")).strip()
        # goals_hit：首选总进球 vs 实际总进球（fullScore "3-2" -> 5 球）
        top_goals = next(
            (f["label"] for f in forecasts if f["kind"] == "goals" and f["rank"] == 1), "")
        goals_hit = None
        if top_goals and "-" in full:
            try:
                gh, ga = (int(x) for x in full.split("-"))
                goals_hit = top_goals == f"{gh + ga} 球"
            except ValueError:
                pass
        # htft_hit：首选半全场（如 "客/客"）vs 实际半全场。
        # 实际由 halfScore/fullScore 推：半场主>客=主 …；全场同规则。
        htft_hit = None
        if top_htft and "-" in full and "-" in half:
            try:
                fh, fa = (int(x) for x in half.split("-"))
                sh, sa = (int(x) for x in full.split("-"))
                def _side(a: int, b: int) -> str:
                    return "主" if a > b else ("客" if a < b else "平")
                htft_hit = top_htft == f"{_side(fh, fa)}/{_side(sh, sa)}"
            except ValueError:
                pass
        if full:
            result = {
                "full_score": full,
                "half_score": half,
                "direction_hit": _direction_hit(top_dir, win_flag),
                "score_hit": (top_score_label == full) if top_score_label else None,
                "goals_hit": goals_hit,
                "htft_hit": htft_hit,
                "settled_at": date,
            }

    # ---- 置信度：stars 1-5 -> high/medium/low ----
    stars = m.get("stars") or 0
    confidence = {5: "high", 4: "high", 3: "medium", 2: "low", 1: "low"}.get(int(stars), "none")

    extras = {}
    # 整榜快照：形势分析要算「赢/平/负后的名次区间」，必须有全联赛而非只有两队
    _tbl = standings.get(league) or {}
    if len(_tbl) >= 8:
        # 分组积分榜（体彩欧国联）：只保留两队所在小组，形势分析不能跨组算名次。
        _grp = ((_tbl.get(home) or {}).get("_group")
                or (_tbl.get(TEAM_ALIAS.get(home, "")) or {}).get("_group"))
        _filtered = {n: r for n, r in _tbl.items()
                     if not _grp or not r.get("_group") or r["_group"] == _grp} \
            if _grp else _tbl
        _rows = [{"rank": r["rank"], "name": name, "pts": r["pts"],
                  "p": r.get("p"), "w": r.get("w"), "d": r.get("d"),
                  "l": r.get("l"), "gf": r.get("gf"), "ga": r.get("ga"),
                  "gd": r.get("gd")}
                 for name, r in _filtered.items()
                 if r.get("rank") and r.get("pts") is not None]
        # 大联赛要 8 队才成榜；分组榜（体彩欧国联小组 4 队）按组放宽。
        _min = 4 if _grp else 8
        if len(_rows) >= _min:
            _rows.sort(key=lambda x: x["rank"])
            extras["table"] = _rows
    # quad_top / prob_* 早就在快照里，此前漏搬 → 单场页「模型视角」的
    # 三方向最可能比分与方向概率永远是空，只剩两行文字。
    for k in ("lam_home", "lam_away", "lam_total", "upset_prob", "upset_level",
              "rq_best_ev", "rq_best_odds",
              "quad_top", "prob_home", "prob_draw", "prob_away"):
        if m.get(k) is not None:
            extras[k] = m[k]
    # 报告明细三件套：让球盘各档概率与 EV、大比分观察、冷门风险明细。
    # 上游 2026-12-13 起写入快照；更早的快照没有这三项，报告页对应表格自动省略。
    for k in ("rq", "big", "upset"):
        if m.get(k):
            extras[k] = m[k]
    if m.get("data_n"):
        extras["data_n"] = m["data_n"]
    if m.get("headline"):
        extras["headline"] = m["headline"]
    if htft:
        if isinstance(htft.get("half"), dict):
            extras["htft_half"] = htft["half"]   # 半场胜平负概率（百分数）
        if isinstance(htft.get("cells"), dict):
            extras["htft_cells"] = htft["cells"]  # 九选项概率（百分数）
    # 赛前战绩序列：近 7 场 / 同主客场近 5 场，由本站赛果库按队名回溯
    _fn = _form_for(home, away, date)
    if _fn:
        extras["form_net"] = _fn
    # 竞彩全玩法赔率快照（胜平负/让球多行/比分/总进球/半全场），赔率页与投注页用
    kickoff = ""
    if odds_idx:
        of = odds_idx.get((date, code)) or odds_idx.get((date, home, away))
        if of:
            extras["odds_full"] = of
            kickoff = str(of.get("kickoff", "") or "")
    # 网易赛程开赛时间（match_times.json）优先，仅套用窗口内日期
    if times_idx and date in (times_days or set()):
        kickoff = str(times_idx.get(code, "") or "") or kickoff
    # 赛前环境：伤停（四源合并）/ 天气（按编号）/ 裁判（对阵模糊匹配），仅当日/近2日
    if env:
        # 伤停四源：lineups（编号，五大联赛+欧战）> injuries（队名，德甲/荷甲）
        #        > hkjc（编号，港马会简报）> injuries_extra（队名，7M 军情 / lineupstoday）
        # 同队同类字段先到先得，逐类补空
        def _inj_norm(rec: dict | None, out_k="out", doubt_k="doubt", susp_k="susp") -> dict | None:
            if not rec:
                return None
            got: dict[str, list] = {}
            for key, src in (("out", out_k), ("doubtful", doubt_k), ("suspended", susp_k)):
                got[key] = [{"name": to_simplified(str(p.get("name", "")).strip()),
                             "reason": to_simplified(str(p.get("reason") or "").strip()),
                             "shirt": str(p.get("shirt") or "").strip(),
                             "position": to_simplified(str(p.get("position") or "").strip())}
                            for p in (rec.get(src) or [])
                            if str(p.get("name", "")).strip()]
            return got if any(got.values()) else None

        lu = env.get("lineups") or {}
        lu_one = lu.get(code) if env.get("lineups_date") == date else None
        inj_all = env.get("inj") or {}
        hk_all = env.get("hkjc") or {}
        hk_one = hk_all.get(code) if env.get("hkjc_date") == date else None
        ex_all = env.get("extra_inj") or {}
        ex_ok = env.get("extra_date") == date
        hc_one = (env.get("hc") or {}).get(code) if env.get("hc_date") == date else None
        hc_ok = bool(hc_one)

        def _deep_simplify(obj):
            """递归把所有字符串过一遍繁→简，出口兜底。

            每个采集端都自称转了简体，但任一处漏掉（换源、opencc 缺失退回字表、
            手写 json）都会在页面上露出繁体。转换是幂等的，已在写出前统一扫一遍。
            """
            if isinstance(obj, str):
                return to_simplified(obj)
            if isinstance(obj, list):
                return [_deep_simplify(x) for x in obj]
            if isinstance(obj, dict):
                return {k: _deep_simplify(v) for k, v in obj.items()}
            return obj

        def _hc_inj(rows) -> dict | None:
            """红彩伤停（第五源）：受伤→缺阵 / 停赛→停赛 / 其余→存疑。

            红彩自带 position（位置）与 shirtNumberStr（球衣号），
            拆成独立字段，供「伤停状态」表按 球员/球衣号/位置/状态 呈现。
            """
            got: dict[str, list] = {"out": [], "doubtful": [], "suspended": []}
            for p in rows or []:
                nm = to_simplified(str(p.get("name") or "").strip())
                if not nm:
                    continue
                key = {"out": "out", "suspended": "suspended",
                       "doubt": "doubtful"}.get(str(p.get("status") or ""))
                if not key:
                    continue
                got[key].append({
                    "name": nm,
                    "reason": to_simplified(str(p.get("state") or "").strip()),
                    "shirt": str(p.get("shirt") or "").strip(),
                    "position": to_simplified(str(p.get("position") or "").strip()),
                })
            return got if any(got.values()) else None

        merged: dict[str, dict] = {}
        for side_key, team_name in (("home", home), ("away", away)):
            # 红彩是第一源：它同时带 球衣号/位置/伤情，且队名与人名统一为大陆译名。
            # 红彩有该队数据时整队以它为准，不再掺其他源 —— 否则同一球员会以
            # 中文名（带号码）与拉丁名（无号码）两行并存。
            hc = _hc_inj(((hc_one or {}).get("injuries") or {}).get(
                side_key if side_key == "home" else "guest"))
            if hc and any(hc.values()):
                cands = [hc]
            else:
                cands = [
                    _inj_norm((lu_one or {}).get(side_key)),
                    _inj_norm(inj_all.get(team_name), "out", "doubtful", "suspended")
                    if env.get("env_date") == date else None,
                    _inj_norm((hk_one or {}).get(side_key)),
                    _inj_norm(ex_all.get(team_name) or ex_all.get(TEAM_ALIAS.get(team_name, "")))
                    if ex_ok else None,
                ]
            acc = {"out": [], "doubtful": [], "suspended": []}
            for c in cands:
                if not c:
                    continue
                for k in acc:
                    if not acc[k] and c.get(k):
                        acc[k] = c[k]
            if any(acc.values()):
                merged[side_key] = acc
        if merged:
            extras["injuries"] = _deep_simplify(merged)
        # 赛前军情（7M 联赛稿，按场次编号）：优先于结构化伤停，单独成块展示
        if env.get("extra_date") == date:
            mo = (env.get("extra_moods") or {}).get(code)
            if mo:
                txt = _mood_clean(to_simplified(str(mo.get("text") or "")), (home, away))
                if txt:
                    extras["mood"] = txt
        tk = _ticks_for(env, date, home, away)
        if tk:
            # 11:10 初盘先落一个点，14:00 / 19:00 追加后自然连成曲线
            extras["odds_ticks"] = tk[-12:]
        if env.get("weather_date") == date:
            w = (env.get("weather") or {}).get(code)
            if w:
                extras["weather"] = {k: w[k] for k in
                                     ("t_min", "t_max", "pop", "rain", "wind", "grade", "city")
                                     if k in w}
        # 红彩天气（比赛地实况）：气温/风速以它为准，另补湿度、天气现象与
        # 「该天气下战绩」。降雨概率只有 Open-Meteo 有，保留原值不作覆盖。
        hcw = (hc_one or {}).get("weather") or {}
        if hcw:
            wx = dict(extras.get("weather") or {})
            if hcw.get("name"):
                wx["wx"] = hcw["name"]
            if hcw.get("temperature") is not None:
                wx["t_min"] = wx["t_max"] = hcw["temperature"]
                wx["t_actual"] = hcw["temperature"]
            if hcw.get("wind") is not None:
                wx["wind"] = hcw["wind"]
            if hcw.get("humidity") is not None:
                wx["humidity"] = hcw["humidity"]
            if hcw.get("by_home"):
                wx["by_home"] = hcw["by_home"]
            if hcw.get("by_away"):
                wx["by_away"] = hcw["by_away"]
            wx["src"] = "红彩"
            if len(wx) > 1:
                extras["weather"] = wx
        try:
            from datetime import date as _dd
            ref_ok = env.get("ref_date") and abs(
                (_dd.fromisoformat(date) - _dd.fromisoformat(env["ref_date"])).days) <= 2
        except Exception:
            ref_ok = False
        if ref_ok:
            for r in env.get("refs") or []:
                if _name_match(r.get("home"), home) and _name_match(r.get("away"), away):
                    nat = str(r.get("nation") or "").rstrip("籍") or None
                    extras["referee"] = {k: r[k] for k in
                                         ("ref", "age", "h", "d", "a",
                                          "yellow", "red", "pen")
                                         if r.get(k) is not None}
                    if nat:
                        extras["referee"]["nation"] = nat
                    break
        # 红彩裁判：按 matchId 直出，比直播吧赛前文章准（后者靠标题模糊匹配，
        # 常有错配），有值即覆盖；无值则保留直播吧原值。
        hcr = (hc_one or {}).get("referee") or {}
        if hcr.get("name"):
            ref = {"ref": hcr["name"], "src": "红彩"}
            car = hcr.get("career") or {}
            if car:
                ref.update({"n": car.get("n"), "h": car.get("w"), "d": car.get("d"),
                            "a": car.get("l"), "yellow": car.get("yellow"),
                            "red": car.get("red"), "pen": car.get("pen")})
            for k in ("by_home", "by_away", "name_en"):
                if hcr.get(k):
                    ref[k] = hcr[k]
            extras["referee"] = ref
        # 红彩数据块：统计对比 / 风格指数 / 盘路走势 / 交锋统计 / 进球时段 /
        # 赛前分析 / 主客分项战绩。整块透传，渲染层缺哪块就不画哪块。
        for key, src in (("hc_stats", "stats"), ("hc_style", "style"),
                         ("hc_dish", "dish"), ("hc_meeting", "meeting"),
                         ("hc_goal_dist", "goal_dist"),
                         ("hc_odds", "odds"), ("hc_meeting_list", "meeting_list"),
                         ("hc_recent", "recent"), ("hc_fixture", "fixture"),
                         ("hc_lineup", "lineup"), ("hc_news", "news"),
                         ("hc_analyse", "analyse"), ("hc_range", "range")):
            v = (hc_one or {}).get(src)
            if v and (not isinstance(v, dict) or any(v.values())):
                extras[key] = v
        # 上游人名/资讯标题里夹繁体（內山翔太 / 曺貴裁）一律转简体，
        # 继承下来的旧快照也走这一层，避免历史数据把繁体带进新页面
        if extras.get("hc_lineup"):
            extras["hc_lineup"] = _simp_deep(extras["hc_lineup"])
        if extras.get("hc_news"):
            extras["hc_news"] = _simp_deep(extras["hc_news"])
        if hc_ok:
            extras["hc_at"] = str(env.get("hc_updated") or "")
    # 赛前情报：仅注入 intel 快照当天（源端每天只留当日一份，历史天靠继承保留）
    intel_raw = (env.get("intel") or {}).get(code) or []
    if intel_raw and str(env.get("intel_date") or "") == date:
        clean = _clean_intel(intel_raw)
        if clean:
            extras["intel"] = clean
            extras["intel_at"] = str(env.get("intel_date") or "")
    def _team_side(name: str) -> dict:
        """队侧槽位：积分榜命中则填 rank/points/played/win/draw/loss。"""
        side = {"name": name, "league": league}
        row = standings.get(league, {}).get(name) \
            or standings.get(league, {}).get(TEAM_ALIAS.get(name, ""))
        if row:
            side.update({
                "rank": row.get("rank"), "points": row.get("pts"),
                "played": row.get("p"), "win": row.get("w"),
                "draw": row.get("d"), "loss": row.get("l"),
            })
        return side

    out = {
        "match_id": match_id,
        "day": date,
        "code": code,
        "competition": league,
        "kickoff": kickoff,
        "home": _team_side(home),
        "away": _team_side(away),
        "forecasts": forecasts,
        "confidence": confidence,
        "is_cold_start": bool(m.get("cold")),
        "extras": extras,
    }
    # 卡片左下角一句话主推：有赛前情报时优先用新闻标题提炼的人话，否则回退模型信号
    out["main_pick"] = _intel_pick(
        extras.get("intel") or [],
        (home, away, TEAM_ALIAS.get(home, ""), TEAM_ALIAS.get(away, "")),
    ) or _one_line_pick(confidence, extras, top_dir)
    crest_h, crest_a = _crest_path(crest_idx or {}, date, home, away)
    # 赛程源没带编号的场次（竞彩未开售、小联赛、杯赛），走自动补图落下的持久映射
    crest_h = crest_h or crest_map.path_for(home)
    crest_a = crest_a or crest_map.path_for(away)
    if crest_h:
        out["home"]["logo"] = crest_h
    if crest_a:
        out["away"]["logo"] = crest_a
    if odds:
        out["odds"] = odds
    if pick and spread is not None:
        out["handicap"] = {"spread": spread, "pick": pick, "prob": None, "hit": None}
    if result:
        out["result"] = result
    # 顶层伤停列表（单场页 _injury_panel 按此渲染；extras 里的结构化副本供其他页用）
    inj_rows = []
    inj_ex = extras.get("injuries") or {}
    for side_key in ("home", "away"):
        side = inj_ex.get(side_key) or {}
        for key, status in (("out", "out"), ("doubtful", "doubt"), ("suspended", "suspended")):
            for p in side.get(key) or []:
                inj_rows.append({"team": side_key, "player": str(p.get("name", "")),
                                 "reason": str(p.get("reason", "")),
                                 "position": str(p.get("position", "")),
                                 "shirt": str(p.get("shirt", "")),
                                 "status": status})
    if inj_rows:
        out["injuries"] = inj_rows
    # 历史交锋：全量赛果库中两队交手记录（任意主客，按当时主客呈现），本场前最近 5 场
    if h2h_idx:
        pair = tuple(sorted((_NAME_NORM(home), _NAME_NORM(away))))
        meets = [e for e in h2h_idx.get(pair, []) if e["date"] < date]
        if meets:
            out["h2h"] = [{"date": e["date"], "competition": e["competition"],
                           "home": e["home"], "away": e["away"],
                           "score": f'{e["gf"]}-{e["ga"]}'} for e in meets[-5:]]
    return out


def _load_match_times() -> tuple[set, dict]:
    """开赛时间索引（match_times.json，编号 -> ko 完整时间）。

    times 仅以编号（周X001）为键、跨周会重复，因此只允许套用在
    payload.date ± 1 天内的场次，防跨周脏数据。
    """
    try:
        d = json.loads(MATCH_TIMES_JSON.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set(), {}
    import datetime as _dt

    base = _dt.date.fromisoformat(str(d.get("date", "")))
    days = {str(base + _dt.timedelta(days=off)) for off in (-1, 0, 1)}
    times = {str(k): str((v or {}).get("ko", ""))
             for k, v in (d.get("times") or {}).items()}
    return days, times


def _load_odds_index() -> dict[tuple, dict]:
    """竞彩全玩法赔率（odds_data.json，本站采集器维护）。

    键：(日期, 周X编号) 主键 + (日期, 主队, 客队) 回退键；值为
    {spf: 胜平负, rq: 让球多行, score: 全部比分, goals: 总进球, htft: 半全场}。
    """
    try:
        d = json.loads(ODDS_JSON.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    idx: dict[tuple, dict] = {}
    for item in (d.get("data") or {}).values():
        dk = str(item.get("date_key", ""))
        date, _, rest = dk.partition("_")
        if len(date) != 10 or not rest:
            continue
        names = rest.split("_")
        entry = {
            "spf": {"胜": item.get("胜"), "平": item.get("平"), "负": item.get("负")},
            "rq": item.get("让球") or [],
            "score": item.get("比分") or {},
            "goals": item.get("总进球") or {},
            "htft": item.get("半全场") or {},
            "kickoff": str(item.get("matchTime", "") or "")[:5],
        }
        num = str(item.get("matchNumStr", "")).strip()
        if num:
            idx[(date, num)] = entry
        if len(names) >= 2:
            idx[(date, names[0], names[1])] = entry
    # 当日实时全玩法赔率：{date}_{编号} → 与存档同结构，后写覆盖前写
    try:
        live = json.loads(ODDS_LIVE_JSON.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        live = {}
    for key, item in (live.get("data") or {}).items():
        date, _, num = str(key).partition("_")
        if len(date) != 10 or not num:
            continue
        idx[(date, num)] = {
            "spf": item.get("spf") or {},
            "rq": item.get("rq") or [],
            "score": item.get("score") or {},
            "goals": item.get("goals") or {},
            "htft": item.get("htft") or {},
            "kickoff": "",
        }
    # 夜场跨营业日：报告快照日期=生成日，竞彩营业日=次日（夜场凌晨开球），
    # 赔率 date_key 用营业日 → 补 ±1 天别名键，报告日与营业日两种口径都能对上。
    # 编号含星期（周一002 只出现在周一），±1 天不会撞到另一周的同号场次。
    def _shift(d: str, days: int) -> str:
        try:
            return (dt.date.fromisoformat(d) + dt.timedelta(days=days)).isoformat()
        except ValueError:
            return d

    for key, entry in list(idx.items()):
        if len(key) == 2:
            date, num = key
            for sd in (_shift(date, 1), _shift(date, -1)):
                idx.setdefault((sd, num), entry)
        else:
            date, home, away = key
            for sd in (_shift(date, 1), _shift(date, -1)):
                idx.setdefault((sd, home, away), entry)
    return idx


# 这几种 extras 都是「赛前那一天一次性采集」的：源端每天只保留当日一份，
# 而 import 每次重跑全部日期 —— 不做继承的话，隔天再导一次，前一天及更早的
# 军情 / 天气 / 伤停 / 裁判会被全部清空（实测 10-25 一次丢 72 处）。
# form_net（近期战绩序列）同样来自当日抓取的网易赛程页，隔天重导即空，一并继承。
_ONESHOT_EXTRAS = ("mood", "weather", "injuries", "referee", "form_net",
                   # 红彩数据块同属「当日抓一次」的采集字段，隔天重导会空，一并继承
                   "hc_stats", "hc_style", "hc_dish", "hc_meeting",
                   "hc_goal_dist", "hc_odds", "hc_meeting_list", "hc_recent",
                   "hc_fixture", "hc_lineup", "hc_news",
                   "hc_analyse", "hc_range", "hc_at",
                   # 赛前情报（直播吧新闻）同为当日一次性采集，隔天重导需继承
                   "intel", "intel_at")


def _inherit_extras(path: Path, matches: list[dict]) -> None:
    """把上次落盘留下的当日采集字段，补进本次没抓到的场次（缺则继承）。"""
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return
    prev: dict[str, dict] = {}
    for m in old.get("matches", []):
        ex = {k: v for k, v in (m.get("extras") or {}).items() if k in _ONESHOT_EXTRAS}
        if ex:
            prev[m.get("match_id") or ""] = ex
    if not prev:
        return
    for mm in matches:
        keep = prev.get(mm.get("match_id") or "")
        if not keep:
            continue
        ex = mm.setdefault("extras", {})
        for k, v in keep.items():
            if ex.get(k):
                continue
            if k == "mood":
                # 旧数据可能是未拆行的整段（繁简规则失效时期的产物），继承时重整
                _h = (mm.get("home") or {}).get("name", "")
                _a = (mm.get("away") or {}).get("name", "")
                v = _mood_clean(to_simplified(v), (_h, _a))
            elif k in ("hc_lineup", "hc_news"):
                # 旧快照是转简体之前的产物（內山翔太 / 曺貴裁），继承时一并归一
                v = _simp_deep(v)
            ex[k] = v



def _carry_over_selling_matches(path: Path, date: str, matches: list[dict]) -> list[dict]:
    """竞彩停售后赛程源会摘掉已开赛场次（13:00 一开赛，001-003 就从 fixtures 消失），
    但实时源 data/live_scores.json 仍保留当日全部竞彩编号与直播比分。
    用上一版落盘快照把这些真实场次回填，交易日从开售到完赛始终是完整的 20 场，
    实时比分才有卡片可挂。只回填实时源在册的编号，不复活任何编造场次。
    """
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
        live = json.loads((DATA / "live_scores.json").read_text(encoding="utf-8")).get("matches") or {}
    except Exception:
        return matches
    if not live:
        return matches
    have = {str(m.get("code") or "").strip() for m in matches}
    add: list[dict] = []
    for m in old.get("matches", []):
        code = str(m.get("code") or "").strip()
        if not code or code in have or f"{date}|{code}" not in live:
            continue
        add.append(m)
        have.add(code)
    if not add:
        return matches

    def _order(m: dict) -> tuple[int, str]:
        c = str(m.get("code") or "")
        return (int(c[-3:]) if c[-3:].isdigit() else 999, str(m.get("kickoff") or ""))

    print(f"[carry] {date} 赛程源停售摘场，按实时源回填 "
          f"{', '.join(str(x.get('code')) for x in add)}")
    return sorted(matches + add, key=_order)


def _download_crest(tid: str) -> bool:
    """单张队徽；只新建不覆盖，避免触发覆盖写拦截。"""
    dest = CREST_DIR / f"{tid}.png"
    if dest.exists():
        return True
    req = urllib.request.Request(
        f"{CREST_BASE}/{tid}.png",
        headers={"User-Agent": "Mozilla/5.0",
                 "Referer": "https://www.qiuxiaoce.com/"},
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            blob = r.read()
        # 上游队徽库混用 PNG / GIF / JPEG（扩展名都叫 .png），按魔数收
        image = (blob[:4] == b"\x89PNG" or blob[:3] == b"GIF"
                 or blob[:2] == b"\xff\xd8")
        if not image or len(blob) < 100:
            return False
        dest.write_bytes(blob)
        return True
    except Exception:
        return False


def sync_team_crests(fx_text: str) -> None:
    """赛程里出现的队徽编号，缺的离线到 assets/logo/teams/。

    定时任务每天跑一次增量；源站不可达或单张失败都只跳过，不阻断导入与发布。
    """
    try:
        payload = json.loads(fx_text)
    except Exception:
        return
    ids = {str(r[k]) for rows in (payload.get("days") or {}).values()
           for r in rows for k in ("hid", "aid") if r.get(k)}
    ids = {i for i in ids if i.isdigit()}
    if not ids:
        return
    CREST_DIR.mkdir(parents=True, exist_ok=True)
    missing = sorted(i for i in ids if not (CREST_DIR / f"{i}.png").exists())
    if not missing:
        print(f"[crest] 队徽素材齐全（{len(ids)} 个编号）")
        return
    # 先探几张：个别编号上游本就 404，不能因为恰好排第一就整轮跳过；
    # 连续几张都失败才判定源站不可达，避免定时任务卡进几百次超时。
    probe = missing[:5]
    ok = sum(1 for t in probe if _download_crest(t))
    fail = len(probe) - ok
    if ok == 0:
        print(f"[crest] 队徽源探测失败，本轮跳过（缺 {len(missing)} 张）")
        return
    rest = missing[len(probe):]
    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = [pool.submit(_download_crest, t) for t in rest]
        for f in as_completed(futs):
            if f.result():
                ok += 1
            else:
                fail += 1
    print(f"[crest] 队徽 {len(ids)} 个编号 / 新下载 {ok} / 失败 {fail}")


def _fixture_crest_index(fx_text: str) -> dict:
    """赛程源里的主客队队徽编号：按场次与单队名两套索引。"""
    pair: dict[tuple[str, str, str], tuple[str, str]] = {}
    names: dict[str, str] = {}
    conflicts: set[str] = set()
    try:
        payload = json.loads(fx_text)
    except (ValueError, TypeError):
        return {"pair": pair, "names": names}
    for day, rows in (payload.get("days") or {}).items():
        for r in rows:
            h = _crest_cn(str(r.get("home") or "").strip())
            a = _crest_cn(str(r.get("away") or "").strip())
            hid = str(r.get("hid") or "").strip()
            aid = str(r.get("aid") or "").strip()
            if h and a:
                pair.setdefault((day, h, a), (hid, aid))
            for nm, tid in ((h, hid), (a, aid)):
                if not nm or not tid.isdigit():
                    continue
                if nm in names and names[nm] != tid:
                    conflicts.add(nm)
                else:
                    names.setdefault(nm, tid)
    for nm in conflicts:
        names.pop(nm, None)
    return {"pair": pair, "names": names}


def _crest_path(crest_idx: dict, date: str, home: str, away: str) -> tuple[str, str]:
    """站内竞彩行的队徽路径：先按场次匹配赛程源，再按单队名兜底。"""
    home, away = _crest_cn(home), _crest_cn(away)
    pair = (crest_idx.get("pair") or {}).get((date, home, away), ("", ""))
    names = crest_idx.get("names") or {}
    ids = (pair[0] or names.get(home, ""), pair[1] or names.get(away, ""))
    out = []
    for tid in ids:
        tid = str(tid or "").strip()
        out.append(f"assets/logo/teams/{tid}.png"
                   if tid.isdigit() and (CREST_DIR / f"{tid}.png").exists() else "")
    return out[0], out[1]


def main() -> None:
    dry = "--dry-run" in sys.argv
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    standings = _load_standings()
    odds_idx = _load_odds_index()
    times_days, times_idx = _load_match_times()
    env = _load_env()
    h2h_idx = _h2h_index()
    history = _history_pool()
    fx_path = DATA / "fixtures.json"
    fx_text = fx_path.read_text(encoding="utf-8") if fx_path.exists() else ""
    crest_idx = _fixture_crest_index(fx_text)
    if fx_text and not dry:
        sync_team_crests(fx_text)
    n_days = n_matches = n_results = 0
    for snap in sorted(PRED_DIR.glob("*.json")):
        if len(snap.stem) != 10:
            continue
        s = json.loads(snap.read_text(encoding="utf-8"))
        date = str(s.get("date", snap.stem))
        by_code, by_name = _result_index(_load_results(date))
        matches = []
        seen: set[str] = set()
        for i, m in enumerate(s.get("matches", [])):
            cm = convert_match(date, m, by_code, by_name,
                               standings=standings,
                               odds_idx=odds_idx,
                               times_idx=times_idx, times_days=times_days,
                               env=env, h2h_idx=h2h_idx,
                               crest_idx=crest_idx)
            if not cm["match_id"] or cm["match_id"] in seen:
                cm["match_id"] = f"{date}-{i + 1:03d}"
            seen.add(cm["match_id"])
            if cm.get("result"):
                n_results += 1
            matches.append(cm)
        if not dry:
            matches = _carry_over_selling_matches(OUT_DIR / f"{date}.json", date, matches)
        day = {
            "date": date,
            "note": "数据源：本站预测快照，赛果赛后回填。",
            "matches": matches,
        }
        n_days += 1
        n_matches += len(matches)
        # 军情只在「采集当天」抓得到（injuries_extra 每天只留一份稿），
        # 而 import 每次重跑全部日期：不继承的话，隔天再导一次历史军情就被清空。
        if not dry:
            _inherit_extras(OUT_DIR / f"{date}.json", matches)
        if not dry:
            write_text_safe(
                OUT_DIR / f"{date}.json",
                json.dumps(day, ensure_ascii=False, indent=1) + "\n",
            )
        print(f"{date}: {len(matches)} 场 / 回填赛果 {sum(1 for x in matches if x.get('result'))}")
    if not dry:
        # 历史赛果池（六维战力先例样本）；放 data/ 根目录，避免被 load_days 当交易日读取
        write_text_safe(
            OUT_DIR.parent / "history.json",
            json.dumps(history, ensure_ascii=False) + "\n",
        )
        # 未来赛程（本站 _fetch_fixtures.py 产）：比赛列表页的「待分析」场次
        if fx_text:
            write_text_safe(OUT_DIR.parent / "fixtures.json", fx_text)
        n_h2h = sum(
            1 for p in OUT_DIR.glob("*.json")
            for mm in json.loads(p.read_text(encoding="utf-8")).get("matches", [])
            if mm.get("h2h")
        )
        print(f"[i] history 池 {len(history)} 条 → data/history.json；含历史交锋场次 {n_h2h}")
    print(f"\n{'[dry-run] ' if dry else ''}共 {n_days} 个交易日 / {n_matches} 场 / 赛果 {n_results} 场")


if __name__ == "__main__":
    main()
