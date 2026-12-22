#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""从 FotMob 官方数据生成中文队名 → FotMob teamId 映射。

素材来源都是仓库内已经落盘的真实数据，不联网、不臆造：

1. ``data/fotmob_leagues.json``：FotMob /api/data/leagues 的积分榜，
   含官方 teamId + 英文队名；
2. ``data/fotmob_details.json`` + ``data/days/*.json``：按站内 match_id
   对齐后，中文队名可直接拿到 FotMob teamId；
3. ``.tmp/fotmob/.tmp_en_names.json``、``.tmp_fm_team_ids.json``：此前从
   FotMob 官方搜索接口逐队核对过的中文→英文 / 中文→ID 研究稿，只用能被
   官方数据集 ID 校验通过的条目；
4. 中文/英文积分榜按同联赛进失球+积分对齐，以及站内容易混淆的别名表。

输出 ``data/fotmob_team_ids.json``。调用方优先用本表的官方图片；查不到时
继续沿用旧映射，绝不把猜测值写成官方 ID。
"""
from __future__ import annotations

import collections
import json
import sys
import pathlib
import re
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
DATA = ROOT / "data"


def load(rel: str, fallback):
    try:
        return json.loads((ROOT / rel).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return fallback


def norm(value: str) -> str:
    text = unicodedata.normalize("NFKD", str(value or "").lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]", "", text)


# 中文积分榜名 → FotMob 官方英文名。仅收录能从官方积分榜逐字定位的条目，
# 用来补齐早期研究稿没覆盖、但中文译名没有歧义的常见球队。
MANUAL_EN = {
    "巴塞罗那": "Barcelona", "皇家马德里": "Real Madrid",
    "马德里竞技": "Atlético Madrid", "皇家贝蒂斯": "Real Betis",
    "毕尔巴鄂竞技": "Athletic Club", "瓦伦西亚": "Valencia",
    "拜仁慕尼黑": "Bayern München", "弗赖堡": "Freiburg",
    "RB莱比锡": "RB Leipzig", "云达不莱梅": "Werder Bremen",
    "埃弗斯堡": "Elversberg", "美因茨": "Mainz 05",
    "帕德博恩": "Paderborn", "布莱顿": "Brighton & Hove Albion",
    "布伦特福德": "Brentford", "阿斯顿维拉": "Aston Villa",
    "托特纳姆热刺": "Tottenham Hotspur", "纽卡斯尔联": "Newcastle United",
    "伊普斯维奇": "Ipswich Town", "诺丁汉森林": "Nottingham Forest",
    "巴黎圣曼": "Paris Saint-Germain", "巴黎圣日耳曼": "Paris Saint-Germain",
    "里尔": "Lille", "马赛": "Marseille", "里昂": "Lyon",
    "摩纳哥": "Monaco", "雷恩": "Rennes", "尼斯": "Nice",
    "斯特拉斯堡": "Strasbourg", "勒阿弗尔": "Le Havre",
    "朗斯": "Lens", "图卢兹": "Toulouse", "布雷斯特": "Brest",
    "洛里昂": "Lorient", "昂热": "Angers", "欧塞尔": "Auxerre",
    "特鲁瓦": "Troyes", "巴黎FC": "Paris FC",
    "埃因霍温": "PSV Eindhoven", "阿贾克斯": "Ajax",
    "费耶诺德": "Feyenoord", "特温特": "FC Twente",
    "阿尔克马尔": "AZ Alkmaar", "乌德勒支": "FC Utrecht",
    "奈梅亨": "NEC Nijmegen", "海伦芬": "SC Heerenveen",
    "格罗宁根": "FC Groningen", "前进之鹰": "Go Ahead Eagles",
    "福图纳": "Fortuna Sittard", "鹿斯巴达": "Sparta Rotterdam",
    "兹沃勒": "PEC Zwolle", "坎布尔": "Cambuur", "奥斯": "TOP Oss",
    "布里斯班": "Brisbane Roar FC", "惠灵顿": "Wellington Phoenix",
    "麦克阿瑟": "Macarthur FC", "悉尼FC": "Sydney FC",
    "西悉尼": "Western Sydney Wanderers FC", "墨尔本城": "Melbourne City FC",
    "奥克兰FC": "Auckland FC", "墨胜利": "Melbourne Victory",
    "珀斯": "Perth Glory", "中央海岸": "Central Coast Mariners",
    "纽喷气机": "Newcastle Jets", "阿德莱德": "Adelaide United",
    "利雅新月": "Al Hilal", "利雅胜利": "Al Nassr FC",
    "吉达联合": "Al Ittihad", "吉达国民": "Al Ahli",
    "利雅体育": "Al Riyadh", "卡德西亚": "Al Qadsiah",
    "弗拉门戈": "Flamengo", "帕尔梅拉斯": "Palmeiras",
    "克鲁塞罗": "Cruzeiro", "弗鲁米嫩塞": "Fluminense",
    "博塔弗戈": "Botafogo", "科林蒂安": "Corinthians",
    "圣保罗": "São Paulo", "桑托斯": "Santos",
    "格雷米奥": "Grêmio", "国际": "Internacional",
    "巴伊亚": "Bahia", "维多利亚": "Vitória",
    "布拉加": "Braga", "吉马良斯": "Vitória de Guimarães",
    "葡国民": "Nacional", "里斯本": "Sporting CP",
    "波尔图": "FC Porto", "本菲卡": "Benfica",
    # 葡超语境：里莫=Rio Ave（不是巴甲 Remo）、布拉迪斯=Braga（同名歧义按本赛事主流定性）
    "里莫": "Rio Ave",
    "博洛尼亚": "Bologna", "那不勒斯": "Napoli",
    "国际米兰": "Inter", "AC米兰": "Milan",
    "尤文图斯": "Juventus", "罗马": "Roma", "拉齐奥": "Lazio",
    "多特蒙德": "Borussia Dortmund", "勒沃库森": "Bayer Leverkusen",
    "法兰克福": "Eintracht Frankfurt", "汉堡": "Hamburger SV",
    "科隆": "1. FC Köln", "柏林联合": "Union Berlin",
    "沙尔克04": "Schalke 04", "门兴格拉德巴赫": "Borussia Mönchengladbach",
    "斯图加特": "VfB Stuttgart", "奥格斯堡": "Augsburg",
    "霍芬海姆": "Hoffenheim", "波鸿": "Bochum",
    "达姆施塔特": "Darmstadt", "凯泽斯劳滕": "Kaiserslautern",
    "基尔": "Holstein Kiel", "不莱梅": "Werder Bremen",
    "云达不莱梅": "Werder Bremen", "莱红牛": "RB Leipzig",
    "圣埃蒂安": "Saint-Étienne", "南锡": "Nancy", "兰斯": "Reims",
    "蒙彼利埃": "Montpellier", "敦刻尔克": "Dunkerque",
    "梅斯": "Metz", "圣旺红星": "Red Star", "第戎": "Dijon",
    "波城FC": "Pau", "阿纳西": "Annecy FC", "布洛涅": "Boulogne",
    "南特": "Nantes", "甘冈": "Guingamp", "罗德兹": "Rodez",
    "索肖": "Sochaux", "拉瓦勒": "Laval", "克莱蒙": "Clermont Foot",
    "格勒诺布": "Grenoble",
    # 国家队（洲际赛/世界杯预选/亚运）
    "中国": "China", "中国女": "China (W)", "中国亚": "China U23",
    "中国港亚": "Hong Kong U23", "中国港女": "Hong Kong (W)",
    "乌兹别克斯坦": "Uzbekistan", "乌拉圭": "Uruguay", "加拿大": "Canada",
    "厄瓜多尔": "Ecuador", "哥伦比亚": "Colombia", "塔吉克": "Tajikistan",
    "委内瑞拉": "Venezuela", "巴拉圭": "Paraguay", "巴林": "Bahrain",
    "巴西": "Brazil", "新加坡": "Singapore", "新西兰": "New Zealand",
    "日本": "Japan", "智利": "Chile", "澳大利亚": "Australia",
    "秘鲁": "Peru", "美国": "USA", "阿根廷": "Argentina", "韩国": "South Korea",
    "马尔代夫": "Maldives", "马来西亚": "Malaysia",
    "丹麦": "Denmark", "亚美尼亚": "Armenia", "保加利亚": "Bulgaria",
    "克罗地亚": "Croatia", "冰岛": "Iceland", "匈牙利": "Hungary",
    "北爱尔兰": "Northern Ireland", "卢森堡": "Luxembourg", "土耳其": "Turkiye",
    "塞尔维亚": "Serbia", "塞浦路斯": "Cyprus", "奥地利": "Austria",
    "威尔士": "Wales", "希腊": "Greece", "拉脱维亚": "Latvia", "挪威": "Norway",
    "捷克": "Czechia", "摩尔多瓦": "Moldova", "格鲁吉亚": "Georgia",
    "法国": "France", "法罗群岛": "Faroe Islands", "波兰": "Poland",
    "波黑": "Bosnia and Herzegovina", "爱尔兰": "Ireland", "爱沙尼亚": "Estonia",
    "瑞典": "Sweden", "科索沃": "Kosovo", "罗马尼亚": "Romania",
    "葡萄牙": "Portugal", "阿尔巴尼": "Albania", "黑山": "Montenegro",
    "乌兹别女": "Uzbekistan (W)", "日本女": "Japan (W)", "朝鲜女": "North Korea (W)",
    "菲律宾女": "Philippines (W)", "越南女": "Vietnam (W)", "韩国女": "South Korea (W)",
    "乌兹别亚": "Uzbekistan U23", "伊朗23": "Iran U23", "卡塔尔23": "Qatar U23",
    "吉尔吉23": "Kyrgyzstan U23", "日本23": "Japan U23", "日本亚": "Japan U23",
    "朝鲜亚": "North Korea U23", "泰国亚": "Thailand U23", "越南亚": "Vietnam U23",
    "阿联酋亚": "UAE U23", "韩国23": "South Korea U23", "韩国亚": "South Korea U23",
    # 俱乐部补齐
    "千叶市原": "JEF United Chiba", "水户蜀葵": "Mito Hollyhock",
    "光州FC": "Gwangju FC", "安养FC": "FC Anyang", "富川FC": "Bucheon FC 1995",
    "济州SK": "Jeju SK", "蔚山现代": "Ulsan HD FC", "金泉尚武": "Gimcheon Sangmu",
    "布拉干RB": "RB Bragantino", "沙佩科恩斯": "Chapecoense",
    "LASK林茨": "LASK", "斯拉维亚": "Slavia Prague",
    "基多体大": "LDU de Quito", "德尔瓦耶独立": "Independiente del Valle",
    "拉普大学": "Estudiantes", "普拉滕斯": "Club Atlético Platense",
    "哥伦布": "Columbus Crew", "圣何塞": "San Jose Earthquakes",
    "圣路易城": "St. Louis City", "夏洛特FC": "Charlotte FC",
    "多伦多": "Toronto FC", "新英格兰": "New England Revolution",
    "波特兰": "Portland Timbers", "洛城银河": "LA Galaxy",
    "洛杉矶FC": "Los Angeles FC", "盐湖城": "Real Salt Lake",
    "科罗拉多": "Colorado Rapids", "纳什维尔": "Nashville SC",
    "纽约城": "New York City FC", "纽约红牛": "Red Bull New York",
    "芝加哥": "Chicago Fire FC", "西雅图": "Seattle Sounders FC",
    "费城": "Philadelphia Union", "迈国际": "Inter Miami CF",
    "布里兰": "Buriram United", "棉农": "Pakhtakor Tashkent",
    "艾因": "Al-Ain", "迪拜连接": "Shabab Al-Ahli Dubai FC",
    "上海申花": "Shanghai Shenhua", "巴吞联": "BG Pathum United",
    "淡宾尼士": "Tampines Rovers FC",
    "伯顿": "Burton Albion", "克劳利": "Crawley Town", "奥德汉姆": "Oldham Athletic",
    "巴恩斯利": "Barnsley", "布罗姆利": "Bromley", "布莱克浦": "Blackpool",
    "格里姆": "Grimsby Town", "米尔顿": "Milton Keynes Dons",
    "诺茨郡": "Notts County", "谢周三": "Sheffield Wednesday",
    "阿克宁顿": "Accrington Stanley",
    "托卢卡": "Toluca", "马姆洛迪": "Mamelodi Sundowns FC",
    "斯海杜克": "Hajduk Split",
}

# 同名/旧研究稿误命中时的显式修正；每个 ID 都能在官方积分榜/详情中找到。
OVERRIDE = {
    "维多利亚": "7733",       # 巴甲 Vitória，不是吉马良斯
    "斯达": "6414",           # 站内中文名对应 Telstar（match-detail 实证）
    "布拉迪斯": "10264",      # 葡超语境=Braga(10264)；欧冠同名 Slovan Bratislava(6019) 属另一赛事
    "里莫": "7841",           # 葡超 Rio Ave(7841)；研究稿误认巴甲 Remo(1626)
    "塞维利亚": "8302",       # 官方 Sevilla，不是同进失球的 Real Betis
    "皇家贝蒂斯": "8603",
    "吉马良斯": "7844",
    "布拉加": "10264",
}

# 与 matlas/render/pages.py::_FM_LEAGUE_ID 同源。只覆盖官方图片确实落盘的
# 赛事；没落盘的（如亚运女足 10269）保留本站旧图，不写空 ID。
FM_LEAGUE_ID = {
    "英超": 47, "英冠": 48, "英联杯": 133, "英锦标赛": 142, "足总杯": 132,
    "西甲": 87, "西乙": 140, "国王杯": 138,
    "意甲": 55, "意乙": 86, "意大利杯": 141, "意超杯": 222,
    "德甲": 54, "德乙": 146, "德国杯": 209,
    "法甲": 53, "法乙": 110, "法国杯": 134,
    "荷甲": 57, "荷乙": 111, "荷兰杯": 235, "葡超": 61,
    "巴甲": 268, "巴西杯": 9067, "解放者杯": 45,
    "日职联": 223, "日职乙": 8974, "日联赛杯": 224,
    "澳超": 113, "挪超": 59, "瑞超": 67, "美职联": 130,
    "沙特联": 536, "韩K联": 9080,
    "欧冠": 42, "欧罗巴": 73, "欧协联": 10216, "欧国联": 9806,
    "世界杯": 77, "国际赛": 77, "杯赛": 10703,
    "亚冠精英": 525, "亚冠乙": 9469, "亚运男足": 9833,
}


def cjk(value: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", str(value or "")))


def main() -> int:
    leagues = load("data/fotmob_leagues.json", {})
    sys.path.insert(0, str(ROOT))
    from matlas import fmstore
    details = fmstore.load_all()
    standings = load("data/next/standings.json", {})
    crest_full = load("data/next/crest_full.json", {})
    board = load("data/next/board.json", {})
    en_names = load(".tmp/fotmob/.tmp_en_names.json", {})
    tmp_ids = load(".tmp/fotmob/.tmp_fm_team_ids.json", {})

    # FotMob 官方 ID 全集：英文队名 → ID、ID → 英文名。
    name_ids: dict[str, set[str]] = collections.defaultdict(set)
    id_names: dict[str, set[str]] = collections.defaultdict(set)

    def add_pair(name, fid, _src: str) -> None:
        ident = str(fid or "").strip()
        key = norm(name)
        if not ident.isdigit() or not key:
            return
        name_ids[key].add(ident)
        id_names[ident].add(str(name))

    for league in leagues.values():
        tables = (league.get("table") or {}).get("tables", {})
        for key in ("all", "home", "away", "form", "xg"):
            for row in tables.get(key, []):
                add_pair(row.get("name"), row.get("id"), "table")
        for group in (league.get("top") or {}).values():
            for player in group or []:
                add_pair(player.get("team"), player.get("team_id"), "top")
    for match in details.values():
        for side in ("home", "away"):
            team = (match.get("teams") or {}).get(side) or {}
            add_pair(team.get("name"), team.get("id"), "details")
    fixtures_all = (load("data/fotmob_fixtures.json", {}) or {}).get("leagues", {}) or {}
    for lg in fixtures_all.values():
        for fx in lg.get("matches", []) or []:
            for side in ("home", "away"):
                team = fx.get(side) or {}
                add_pair(team.get("name"), team.get("id"), "fixtures")
    official_ids = set(id_names)

    # 站内出现过、需要映射的所有中文名（含既有映射表的键，避免重建丢失）。
    names: set[str] = set(crest_full) | set(board) | set(load("data/fotmob_team_ids.json", {}) or {})
    day_matches: dict[str, dict] = {}
    for path in (DATA / "days").glob("*.json"):
        try:
            day = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for match in day.get("matches", []):
            day_matches[match.get("match_id")] = match
            for side in ("home", "away"):
                name = (match.get(side) or {}).get("name")
                if name:
                    names.add(name)
    for value in standings.values():
        for rows in value.values():
            for row in rows:
                if row.get("name"):
                    names.add(row["name"])

    votes: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)

    def vote(name, fid, score: int, source: str) -> None:
        ident = str(fid or "")
        if name and ident.isdigit():
            votes[name][ident] += score

    # 0) 已有映射作为低权重种子，避免重建时丢失此前已确认的条目。
    for _nm, _fid in (load("data/fotmob_team_ids.json", {}) or {}).items():
        vote(_nm, _fid, 2, "existing")

    # 1) 中文→英文研究稿，英文名必须能在官方数据中唯一命中。
    for zh, en in en_names.items():
        ids = name_ids.get(norm(en), set())
        if len(ids) == 1:
            vote(zh, next(iter(ids)), 6, "en-name")

    # 2) 手动校正的中文→英文名，同样只认官方 ID。
    for zh, en in MANUAL_EN.items():
        ids = name_ids.get(norm(en), set())
        if len(ids) == 1:
            vote(zh, next(iter(ids)), 8, "manual-en")

    # 3) 研究稿里的 FotMob ID，只有当 ID 确实出现在官方数据中才采信。
    for zh, fid in tmp_ids.items():
        if str(fid or "") in official_ids:
            vote(zh, fid, 3, "search-id")

    # 4) 中文/英文积分榜按联赛、进失球和积分对齐；同分时再要求名次一致。
    # 联赛名两份数据源不完全一致（日乙↔日职乙、韩职↔韩K联等），需别名映射；
    # 站内积分榜可能分多个小组，逐组对齐，不只看 Regular Season。
    league_alias = {
        "日乙": "日职乙", "日职": "日职联", "韩职": "韩K联",
        "美职": "美职联", "沙职": "沙特联", "俱世界杯": "世界杯",
    }
    for league, value in standings.items():
        official_name = league_alias.get(league, league)
        fm_rows = (leagues.get(official_name, {}).get("table") or {}).get("tables", {}).get("all", []) or []
        if not fm_rows:
            continue
        all_cn = []
        for grp_rows in value.values():
            if isinstance(grp_rows, list):
                all_cn.extend(grp_rows)
        for cn in all_cn:
            GF = (cn.get("gf"), cn.get("ga"), cn.get("pts"))
            if any(v is None for v in GF):
                continue
            exact = []
            score = []
            for fm in fm_rows:
                parts = str(fm.get("gf") or "").split("-")
                if len(parts) != 2 or not all(p.isdigit() for p in parts):
                    continue
                if (int(parts[0]), int(parts[1]), fm.get("pts")) == GF:
                    exact.append(fm)
                if (int(parts[0]), int(parts[1])) == GF[:2]:
                    score.append(fm)
            if len(exact) == 1 and exact[0].get("id"):
                vote(cn["name"], exact[0]["id"], 7, "table-exact")
            elif len(score) == 1 and score[0].get("id"):
                vote(cn["name"], score[0]["id"], 5, "table-score")

    # 5) 直接由同一场比赛中英两侧对齐 strongest。
    for match_id, match in day_matches.items():
        detail = details.get(match_id) or {}
        for side in ("home", "away"):
            name = (match.get(side) or {}).get("name")
            fid = ((detail.get("teams") or {}).get(side) or {}).get("id")
            if name and str(fid or "").isdigit():
                vote(name, fid, 10, "match-detail")

    # 5b) 同联赛同场配对：站内中文名已知一队 → 由 FotMob 赛程库同场次推出另一队。
    #     覆盖只出现在赛程、不进积分榜/明细的队（如欧协联斯海杜克、亚冠/亚运队伍）。
    import datetime as _dt
    fixed_names: dict[str, dict[str, list[str]]] = {}
    for _lg_name, _lg in fixtures_all.items():
        _bd: dict[str, list[tuple[str, str]]] = collections.defaultdict(list)
        for _m in _lg.get("matches", []) or []:
            _utc = str(_m.get("utc") or "")[:10]
            _h, _a = str((_m.get("home") or {}).get("id") or ""), str((_m.get("away") or {}).get("id") or "")
            if _utc and _h and _a:
                _bd[_utc].append((_h, _a))
        fixed_names[_lg_name] = _bd
    _pair_cache: dict[str, str | None] = {}
    for _r in range(4):
        _best: dict[str, str] = {}
        _best_votes: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
        for _mid, _match in day_matches.items():
            _comp = str(_match.get("competition") or "")
            _bd = fixed_names.get(_comp)
            if not _bd:
                continue
            _hn = (_match.get("home") or {}).get("name")
            _an = (_match.get("away") or {}).get("name")
            _hi = votes[_hn].most_common(1)[0][0] if votes[_hn] else None
            _ai = votes[_an].most_common(1)[0][0] if votes[_an] else None
            if _hi and _ai:
                continue
            if not (_hi or _ai):
                continue
            _day = str(_match.get("day") or (_match.get("kickoff") or "")[:10])
            try:
                _d0 = _dt.date.fromisoformat(_day)
            except ValueError:
                continue
            for _fx_h, _fx_a in (_bd.get(_d0.isoformat(), []) + _bd.get((_d0 + _dt.timedelta(days=1)).isoformat(), [])):
                if _hi and _fx_h == _hi and not _ai:
                    _best_votes[_an][_fx_a] += 9
                    _ai = _fx_a
                elif _ai and _fx_a == _ai and not _hi:
                    _best_votes[_hn][_fx_h] += 9
                    _hi = _fx_h
                if _hi and _ai:
                    break
        _changed = False
        for _nm, _ctr in _best_votes.items():
            if len(_ctr) == 1:
                vote(_nm, next(iter(_ctr)), 9, "fixture-pair")
                _changed = True
        if not _changed:
            break

    # 6) 旧 crest 编号相同的译名视作同一队，只在唯一候选时传播。
    old_groups: dict[str, set[str]] = collections.defaultdict(set)
    for name in names:
        old = str(crest_full.get(name) or "").split(".")[0]
        if old:
            old_groups[old].add(name)
    for group in old_groups.values():
        candidates = set()
        for name in group:
            if votes[name]:
                candidates.add(votes[name].most_common(1)[0][0])
        if len(candidates) == 1:
            for name in group:
                vote(name, next(iter(candidates)), 1, "old-alias")

    result = {}
    for name in sorted(names):
        if name in OVERRIDE:
            result[name] = OVERRIDE[name]
            continue
        if votes[name]:
            result[name] = votes[name].most_common(1)[0][0]

    out = DATA / "fotmob_team_ids.json"
    out.write_text(
        json.dumps(result, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    # 联赛徽章：官方 league_id 优先；图片未落盘时保留本站旧图，绝不写死空图。
    league_dir = ROOT / "assets" / "logo" / "competitions" / "leagues"
    old_league = load("data/league_crest_map.json", {})
    league_result = dict(old_league) if isinstance(old_league, dict) else {}
    for name, item in leagues.items():
        fid = str(item.get("league_id") or item.get("id") or item.get("leagueId") or "")
        if fid.isdigit() and (league_dir / f"{fid}.png").exists():
            league_result[name] = f"leagues/{fid}"
    for name, fid in FM_LEAGUE_ID.items():
        if (league_dir / f"{fid}.png").exists():
            league_result[name] = f"leagues/{fid}"
    league_out = DATA / "league_crest_map.json"
    league_out.write_text(
        json.dumps(league_result, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"[✓] {out.relative_to(ROOT)}：{len(result)} 个中文队名映射到 FotMob 官方 ID")
    print(f"[✓] {league_out.relative_to(ROOT)}：{len(league_result)} 个联赛徽章映射")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
