#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""2026 世界杯专题数据（ESPN）→ data/worldcup.json

复刻 FotMob 世界杯页的「淘汰赛树 / 小组积分榜 / 赛程 / 冠军」四块，
全部用 ESPN 公开接口的真实赛果，不编造：

  site.api.espn.com/apis/site/v2/sports/soccer/fifa.world/scoreboard?dates=YYYYMM
    - 小组赛：competitions[0].group.name = "Group A".."Group L"，72 场
    - 淘汰赛：无 group，按日期落在 6/28 之后，依场次数分轮（32强16场→16强8→8强4→半决赛2→季军1→决赛1）
    - 比分：competitors[].score，胜负/点球在 notes.headline（如 "Spain advance 4-3 on penalties"）

「后续如何更新 / 赛后能否完全更新」的答案：
  本脚本按月重拉 fifa.world scoreboard（覆盖 6/7 月全部场次），赛后再次运行即
  重新生成积分榜与淘汰赛树——已由 cloud_collector 每小时调度。赛果一变，
  build 读取本文件重渲染专题页，无需手工改 HTML。FIFA 赛程一旦更新（比如下届扩军、
  后续赛事），只要赛程落入抓取月份窗口即可自动纳入。

输出 data/worldcup.json：
{
  "fetched_at": "...", "source": "ESPN site.api.espn.com fifa.world",
  "season": 2026, "champion": "Spain", "runner_up": "Argentina",
  "groups": {"A": {"teams":[{name,w,d,l,gf,ga,pts,rank}], "matches":[...]}},
  "knockout": {"R32":[...], "R16":[...], "QF":[...], "SF":[...], "TP": [...], "F": [...]},
  "matches": [...]  // 全部 104 场精简
}

用法：
    python scripts/collectors/_fetch_worldcup.py
"""
from __future__ import annotations

import json
import pathlib as _pathlib
import time
import urllib.request
from datetime import datetime

ROOT = _pathlib.Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "data" / "worldcup.json"

API = "https://site.api.espn.com/apis/site/v2/sports/soccer/fifa.world/scoreboard?dates={}"
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"),
    "Accept": "application/json, text/plain, */*",
}
# 按月份分批拉，避免日期区间查询超时；2026 世界杯 6/11–7/19。
MONTHS = ["202606", "202607"]
# 中文队名（与本站 league_data/队名口径对齐）；ESPN 用英文，未收录则保留英文。
NAME_CN = {
    "Spain": "西班牙", "Argentina": "阿根廷", "France": "法国", "England": "英格兰",
    "Brazil": "巴西", "Netherlands": "荷兰", "Germany": "德国", "Portugal": "葡萄牙",
    "Belgium": "比利时", "Croatia": "克罗地亚", "Morocco": "摩洛哥", "Japan": "日本",
    "Mexico": "墨西哥", "USA": "美国", "Canada": "加拿大", "Switzerland": "瑞士",
    "Norway": "挪威", "Egypt": "埃及", "Colombia": "哥伦比亚", "Spain": "西班牙",
    "Paraguay": "巴拉圭", "Cote d'Ivoire": "科特迪瓦", "Ghana": "加纳", "Ecuador": "厄瓜多尔",
    "Senegal": "塞内加尔", "Australia": "澳大利亚", "Austria": "奥地利", "Bosnia-Herzegovina": "波黑",
    "Denmark": "丹麦", "Iran": "伊朗", "South Korea": "韩国", "Saudi Arabia": "沙特",
    "Sweden": "瑞典", "Serbia": "塞尔维亚", "Tunisia": "突尼斯", "Qatar": "卡塔尔",
    "Netherlands": "荷兰", "Chile": "智利", "Peru": "秘鲁", "Uruguay": "乌拉圭",
    "Cape Verde": "佛得角", "DR Congo": "刚果民主共和国", "Algeria": "阿尔及利亚",
    "Curacao": "库拉索", "Jamaica": "牙买加", "New Zealand": "新西兰", "Chinese Taipei": "中国台北",
    "Iraq": "伊拉克", "Bolivia": "玻利维亚", "Honduras": "洪都拉斯", "El Salvador": "萨尔瓦多",
    "Costa Rica": "哥斯达黎加", "Panama": "巴拿马", "Guatemala": "危地马拉",
    "South Africa": "南非", "Nigeria": "尼日利亚", "Cameroon": "喀麦隆",
    "Congo DR": "刚果民主共和国", "Czechia": "捷克", "Haiti": "海地",
    "Jordan": "约旦", "Scotland": "苏格兰", "United States": "美国",
    "Uzbekistan": "乌兹别克斯坦", "Ivory Coast": "科特迪瓦",
}
# ESPN 英文缩写 → ISO 国码（国旗 png），用于淘汰赛树与积分榜旗帜
FLAG = {
    "GER": "de", "PAR": "py", "FRA": "fr", "SWE": "se", "RSA": "za", "CAN": "ca",
    "NED": "nl", "MAR": "ma", "POR": "pt", "CRO": "hr", "ESP": "es", "AUT": "at",
    "USA": "us", "BEL": "be", "BRA": "br", "JPN": "jp", "NOR": "no", "CIV": "ci",
    "GHA": "gh", "COL": "co", "ECU": "ec", "MEX": "mx", "COD": "cd", "SEN": "sn",
    "BIH": "ba", "ALG": "dz", "SUI": "ch", "EGY": "eg", "AUS": "au", "ARG": "ar",
    "CPV": "cv", "ENG": "gb-eng", "SCO": "gb-sct", "IRN": "ir", "KOR": "kr",
    "KSA": "sa", "SRB": "rs", "TUN": "tn", "QAT": "qa", "CHI": "cl", "PER": "pe",
    "URU": "uy", "CUW": "cw", "JAM": "jm", "NZL": "nz", "TPE": "tw", "IRQ": "iq",
    "BOL": "bo", "HON": "hn", "SLV": "sv", "CRC": "cr", "PAN": "pa", "GUA": "gt",
    "NGA": "ng", "CMR": "cm", "DEN": "dk", "CZE": "cz", "GRE": "gr", "HUN": "hu",
}


def _get(url: str, timeout: int = 25) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _abbr(team: dict) -> str:
    return team.get("abbreviation") or (team.get("shortDisplayName") or "")[:3].upper()


def _parse_event(e: dict) -> dict:
    """把一个 ESPN event 解析成统一场次结构。"""
    c = e["competitions"][0]
    comps = {t["homeAway"]: t for t in c.get("competitors", [])}
    home, away = comps.get("home", {}), comps.get("away", {})
    st = c.get("status", {}).get("type", {})
    status = st.get("name", "")
    # 历史赛果状态名是 STATUS_FULL_TIME / STATUS_FINAL_PEN，且有 completed 标志。
    final = bool(st.get("completed")) or ("FINAL" in status.upper()) or ("FULL_TIME" in status.upper())
    hs = (home.get("score") or "").strip()
    as_ = (away.get("score") or "").strip()
    note = ""
    for n in c.get("notes") or []:
        h = n.get("headline") or ""
        if h:
            note = h
    group = (c.get("group") or {}).get("name", "")
    return {
        "id": e["id"],
        "date": e.get("date", "")[:10],
        "time": e.get("date", "")[11:16],
        "home": home.get("team", {}).get("displayName", ""),
        "away": away.get("team", {}).get("displayName", ""),
        "home_abbr": _abbr(home.get("team", {})),
        "away_abbr": _abbr(away.get("team", {})),
        "hs": hs if final else "",
        "as": as_ if final else "",
        "final": final,
        "note": note,          # 例如 "Spain advance 4-3 on penalties" 或加时
        "group": group,        # "Group A" ...；淘汰赛为空
        "venue": (c.get("venue") or {}).get("fullName", ""),
    }


def _standings(matches: list[dict]) -> dict[str, list[dict]]:
    """从已结束的小组赛现算积分榜：场次/胜平负/进失球/净胜/积分。"""
    tab: dict[str, dict[str, dict]] = {}
    for m in matches:
        g = m["group"]
        if not g or not m["final"] or not m["hs"] or not m["as"]:
            continue
        tab.setdefault(g, {})
        h, a = m["home"], m["away"]
        for name in (h, a):
            tab[g].setdefault(name, {"team": name, "abbr": m["home_abbr"] if name == h else m["away_abbr"],
                                     "p": 0, "w": 0, "d": 0, "l": 0, "gf": 0, "ga": 0, "pts": 0})
        hg, ag = int(m["hs"]), int(m["as"])
        rh, ra = tab[g][h], tab[g][a]
        rh["p"] += 1; ra["p"] += 1
        rh["gf"] += hg; rh["ga"] += ag; ra["gf"] += ag; ra["ga"] += hg
        if hg > ag:
            rh["w"] += 1; rh["pts"] += 3; ra["l"] += 1
        elif hg < ag:
            ra["w"] += 1; ra["pts"] += 3; rh["l"] += 1
        else:
            rh["d"] += 1; ra["d"] += 1; rh["pts"] += 1; ra["pts"] += 1
    out = {}
    for g, teams in tab.items():
        rows = sorted(teams.values(), key=lambda x: (-x["pts"], -(x["gf"] - x["ga"]), -x["gf"], x["team"]))
        for i, r in enumerate(rows, 1):
            r["rank"] = i
            r["gd"] = r["gf"] - r["ga"]
            r["name_cn"] = NAME_CN.get(r["team"], r["team"])
            r["flag"] = FLAG.get(r["abbr"], "")
        out[g] = rows
    return out


def _group_letter(g: str) -> str:
    """Group A -> A"""
    return g.split()[-1] if g else ""


def _knockout(matches: list[dict]) -> dict:
    """按日期分轮：淘汰赛从 6/28 起，依次 32强(16)/16强(8)/8强(4)/半决赛(2)/季军(1)/决赛(1)。
    用『已结束淘汰赛场次的日历顺序』切分——每轮结束后场次数减半。"""
    ko = [m for m in matches if not m["group"] and m["final"]]
    ko.sort(key=lambda m: (m["date"], m["time"]))
    # 按轮次日期边界聚合：同一天场次归一轮；季军赛与决赛分开标记。
    by_date: dict[str, list[dict]] = {}
    for m in ko:
        by_date.setdefault(m["date"], []).append(m)
    dates = sorted(by_date)
    # 依据场次数判定轮次名；32 强 16 场常跨多日，按累计切。
    rounds = [("R32", 16), ("R16", 8), ("QF", 4), ("SF", 2)]
    tree: dict[str, list] = {k: [] for k in ["R32", "R16", "QF", "SF", "TP", "F"]}
    idx = 0
    for label, need in rounds:
        taken = 0
        while idx < len(ko) and taken < need:
            tree[label].append(ko[idx]); idx += 1; taken += 1
    # 剩余：日期在最后两场的是季军赛与决赛；决赛日期最晚。
    for m in ko[idx:]:
        if m["note"].lower().find("third") >= 0 or m["note"].lower().find("3rd") >= 0:
            tree["TP"].append(m)
        else:
            # 未标注时按日期：最晚一场=决赛，其余季军
            tree["F"].append(m)
    # 兜底：决赛应恰为最后一场；把多余的非决赛移到季军
    if len(tree["F"]) > 1:
        tree["F"].sort(key=lambda m: (m["date"], m["time"]))
        extra = tree["F"][:-1]
        tree["TP"].extend(extra)
        tree["F"] = tree["F"][-1:]
    return tree


def collect() -> dict:
    events: dict[str, dict] = {}
    for ym in MONTHS:
        try:
            data = _get(API.format(ym))
        except Exception as ex:  # noqa: BLE001
            print(f"[!] {ym} 拉取失败：{ex}")
            continue
        got = data.get("events", [])
        for e in got:
            events[e["id"]] = e
        print(f"[i] {ym}: {len(got)} 场")
        time.sleep(0.5)
    if not events:
        raise RuntimeError("ESPN 未返回任何世界杯场次")

    matches = [_parse_event(e) for e in events.values()]
    matches.sort(key=lambda m: (m["date"], m["time"]))
    groups = _standings(matches)
    knockout = _knockout(matches)

    final = knockout["F"][0] if knockout["F"] else None
    champion = runner = ""
    if final:
        # 比分高者为冠军；点球信息在 note 里，胜者即 note 提到的球队。
        if final["hs"] and final["as"]:
            if int(final["hs"]) > int(final["as"]):
                champion, runner = final["home"], final["away"]
            else:
                champion, runner = final["away"], final["home"]
        note = final["note"]
        for t in (final["home"], final["away"]):
            if t.lower() in note.lower():
                champion = t
                runner = final["away"] if t == final["home"] else final["home"]
                break

    result = {
        "fetched_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "source": "ESPN site.api.espn.com · fifa.world scoreboard",
        "season": 2026,
        "champion": NAME_CN.get(champion, champion),
        "champion_en": champion,
        "runner_up": NAME_CN.get(runner, runner),
        "groups": groups,
        "knockout": knockout,
        "matches": matches,
    }
    for m in matches:
        m["home_cn"] = NAME_CN.get(m["home"], m["home"])
        m["away_cn"] = NAME_CN.get(m["away"], m["away"])
        m["home_flag"] = FLAG.get(m["home_abbr"], "")
        m["away_flag"] = FLAG.get(m["away_abbr"], "")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[✓] 写入 {OUT.relative_to(ROOT)}：{len(matches)} 场 / {len(groups)} 小组 / "
          f"冠军 {champion or '未定'}")
    return result


if __name__ == "__main__":
    collect()
