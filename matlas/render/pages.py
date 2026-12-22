"""页面渲染：今日列表、单场落地页、按日归档、归档索引。"""

from __future__ import annotations

import datetime as dt
import json
import math
import re
from dataclasses import replace
from pathlib import Path
from typing import Any

from ..config import Config
from ..models import Match, Day, Metrics, Momentum, Odds, sort_matches
from .. import logos
from . import components as C
from . import layout as L


# 联赛展示名：内部标识/文件名/数据源保持原名，仅显示层做同义改写。
_LG_LABEL = {"国际赛": "世界杯", "杯赛": "国际足联洲际杯"}

# 本站中文联赛 → FotMob leagueId（用于顶部赛事徽标，取 images.fotmob.com 官方联赛标）
_FM_LEAGUE_ID = {
    "英超": 47, "英冠": 48, "英联杯": 133, "英锦标赛": 142, "足总杯": 132,
    "西甲": 87, "西乙": 140, "国王杯": 138,
    "意甲": 55, "意乙": 86, "意大利杯": 141,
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


def _lg_label(name: str) -> str:
    return _LG_LABEL.get(name, name)


# 本站联赛（中文标识）→ 国家/地区（FotMob 风格英文名）。用于「所有联赛」按国家分组。
_LEAGUE_COUNTRY = {
    "英超": "England", "英冠": "England", "英联杯": "England", "英锦标赛": "England",
    "西甲": "Spain", "西乙": "Spain", "德甲": "Germany", "德乙": "Germany",
    "德国杯": "Germany", "意甲": "Italy", "意乙": "Italy", "意大利杯": "Italy",
    "法甲": "France", "法乙": "France", "荷兰杯": "Netherlands", "荷甲": "Netherlands",
    "荷乙": "Netherlands", "葡超": "Portugal", "挪超": "Norway", "瑞超": "Sweden",
    "芬超": "Finland", "美职联": "United States", "巴甲": "Brazil", "巴西杯": "Brazil",
    "沙特联": "Saudi Arabia", "澳超": "Australia", "韩K联": "South Korea",
    "日职联": "Japan", "日职乙": "Japan", "日联赛杯": "Japan",
    "亚冠乙": "International", "亚冠精英": "International", "亚运男足": "International",
    "亚运女足": "International", "世界杯": "International", "国际赛": "International",
    "欧冠": "International", "欧罗巴": "International", "欧协联": "International",
    "欧国联": "International", "解放者杯": "International", "杯赛": "International",
}

# 国家清单：英文名 + 国旗 emoji + 中文名，按英文名排序（对齐 FotMob All leagues）。
# 有本站数据的国家排前（带真实联赛），其余国家只展示（展开显示「暂无收录赛事」）。
_COUNTRIES = [
    ("International", "🌐", "国际"), ("Argentina", "🇦🇷", "阿根廷"),
    ("Australia", "🇦🇺", "澳大利亚"), ("Austria", "🇦🇹", "奥地利"),
    ("Belgium", "🇧🇪", "比利时"), ("Brazil", "🇧🇷", "巴西"),
    ("Bulgaria", "🇧🇬", "保加利亚"), ("Canada", "🇨🇦", "加拿大"),
    ("Chile", "🇨🇱", "智利"), ("China", "🇨🇳", "中国"),
    ("Colombia", "🇨🇴", "哥伦比亚"), ("Croatia", "🇭🇷", "克罗地亚"),
    ("Czech Republic", "🇨🇿", "捷克"), ("Denmark", "🇩🇰", "丹麦"),
    ("England", "🏴", "英格兰"), ("Finland", "🇫🇮", "芬兰"),
    ("France", "🇫🇷", "法国"), ("Germany", "🇩🇪", "德国"),
    ("Greece", "🇬🇷", "希腊"), ("Hungary", "🇭🇺", "匈牙利"),
    ("Iceland", "🇮🇸", "冰岛"), ("India", "🇮🇳", "印度"),
    ("Indonesia", "🇮🇩", "印尼"), ("Ireland", "🇮🇪", "爱尔兰"),
    ("Israel", "🇮🇱", "以色列"), ("Italy", "🇮🇹", "意大利"),
    ("Japan", "🇯🇵", "日本"), ("Mexico", "🇲🇽", "墨西哥"),
    ("Netherlands", "🇳🇱", "荷兰"), ("New Zealand", "🇳🇿", "新西兰"),
    ("Nigeria", "🇳🇬", "尼日利亚"), ("Norway", "🇳🇴", "挪威"),
    ("Peru", "🇵🇪", "秘鲁"), ("Poland", "🇵🇱", "波兰"),
    ("Portugal", "🇵🇹", "葡萄牙"), ("Romania", "🇷🇴", "罗马尼亚"),
    ("Saudi Arabia", "🇸🇦", "沙特"), ("Scotland", "🏴", "苏格兰"),
    ("Serbia", "🇷🇸", "塞尔维亚"), ("Singapore", "🇸🇬", "新加坡"),
    ("Slovakia", "🇸🇰", "斯洛伐克"), ("Slovenia", "🇸🇮", "斯洛文尼亚"),
    ("South Africa", "🇿🇦", "南非"), ("South Korea", "🇰🇷", "韩国"),
    ("Spain", "🇪🇸", "西班牙"), ("Sweden", "🇸🇪", "瑞典"),
    ("Switzerland", "🇨🇭", "瑞士"), ("Thailand", "🇹🇭", "泰国"),
    ("Turkey", "🇹🇷", "土耳其"), ("Ukraine", "🇺🇦", "乌克兰"),
    ("United States", "🇺🇸", "美国"), ("Uruguay", "🇺🇾", "乌拉圭"),
    ("Vietnam", "🇻🇳", "越南"),
]

# 国家 → flagcdn 图片代码；用本地 PNG 替代 emoji，避免字体/系统差异导致「没有国旗」。
_FLAG_CODES = {
    "International": "un", "Argentina": "ar", "Australia": "au", "Austria": "at",
    "Belgium": "be", "Brazil": "br", "Bulgaria": "bg", "Canada": "ca", "Chile": "cl",
    "China": "cn", "Colombia": "co", "Croatia": "hr", "Czech Republic": "cz",
    "Denmark": "dk", "England": "gb-eng", "Finland": "fi", "France": "fr",
    "Germany": "de", "Greece": "gr", "Hungary": "hu", "Iceland": "is", "India": "in",
    "Indonesia": "id", "Ireland": "ie", "Israel": "il", "Italy": "it", "Japan": "jp",
    "Mexico": "mx", "Netherlands": "nl", "New Zealand": "nz", "Nigeria": "ng",
    "Norway": "no", "Peru": "pe", "Poland": "pl", "Portugal": "pt", "Romania": "ro",
    "Saudi Arabia": "sa", "Scotland": "gb-sct", "Serbia": "rs", "Singapore": "sg",
    "Slovakia": "sk", "Slovenia": "si", "South Africa": "za", "South Korea": "kr",
    "Spain": "es", "Sweden": "se", "Switzerland": "ch", "Thailand": "th",
    "Turkey": "tr", "Ukraine": "ua", "United States": "us", "Uruguay": "uy",
    "Vietnam": "vn",
}


def _flag_img(country: str, pre: str = "") -> str:
    code = _FLAG_CODES.get(country)
    if not code:
        return ""
    return f'<img src="{pre}assets/logo/flags/{code}.png" alt="" loading="lazy">'


# ---------------------------------------------------------------- 单场落地页


def _picks(m: Match) -> str:
    """四宫格：方向 / 比分 / 进球 / 半全。缺哪维就不画哪格。

    半全场：无预测结论但已结算的历史场次，展示「实际赛果」而非占位——
    半全场结果由半场/全场比分推导，是赛果数据，不需要等预测存档。
    """
    titles = {"direction": "方向", "score": "比分", "goals": "进球", "htft": "半全场"}
    cells = []
    for kind, title in titles.items():
        items = m.forecasts_of(kind)
        if not items:
            if kind == "htft":
                act = _actual_htft(m)
                if act:
                    cells.append(
                        f'<div class="pick"><div class="lab">{title}</div>'
                        f'<div class="val">{act}</div>'
                        '<div class="mini">实际赛果</div></div>'
                    )
                else:
                    cells.append(
                        '<div class="pick pick-ph"><div class="lab">半全场</div>'
                        '<div class="mini">待接入</div></div>'
                    )
            continue
        top = items[0]
        extra = ""
        if len(items) > 1:
            extra = f'<span class="mini">次选 {C.esc(items[1].label)} {C.pct(items[1].prob)}</span>'
        cells.append(
            f'<div class="pick"><div class="lab">{title}</div>'
            f'<div class="val">{C.esc(top.label)}</div>'
            f'<div>{C.prob_tag(top.prob)}</div>'
            f'<div style="margin-top:6px">{extra}</div></div>'
        )
    return f'<div class="picks4">{"".join(cells)}</div>' if cells else ""


def _tick_hcp(p: dict) -> str | None:
    """快照里的主让球档位（让球数组首项）。"""
    rq = p.get("让球") or []
    if rq:
        v = rq[0].get("handicap")
        if v not in (None, ""):
            return str(v)
    return None


def _tick_num(v) -> float | None:
    try:
        return float(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _odds_trend(m: Match) -> str:
    """赔率走势曲线：11:10 初盘 / 14:00 / 19:00 各时点，胜平负三线 + 让球。

    图上不带时点数值表 —— 那些数字由「指数分析」的表承载，同一批数不画两遍。
    """
    tk = (m.extras or {}).get("odds_ticks") or []
    if not tk:
        return ""
    pts = []
    for p in tk:
        pts.append({
            "label": str(p.get("t", ""))[-5:],
            "home": _tick_num(p.get("胜")),
            "draw": _tick_num(p.get("平")),
            "away": _tick_num(p.get("负")),
            "hcp": _tick_num(_tick_hcp(p)),
        })
    # 桌面铺满面板、移动端用 620 宽的紧凑版：同一份 SVG 只换 viewBox 会让小屏字号过小，故按屏宽切换
    wide = C.odds_lines_svg(pts, w=1000)
    compact = C.odds_lines_svg(pts, w=620)
    if not compact:
        return ""
    chart = (f'<div class="chart-wide">{wide}</div>'
             f'<div class="chart-narrow">{compact}</div>')
    has_hcp = any(p["hcp"] is not None for p in pts)
    return C.odds_lines_legend(has_hcp) + chart


def _trend_panel(m: Match) -> str:
    """赔率变化（详情视图）：走势曲线一张，可被实时接口整块替换。"""
    inner = _odds_trend(m)
    if not inner:
        return ""
    return (f'<section class="panel" data-live="trend">'
            f'<h3>赔率变化</h3>{inner}</section>')


# 各联赛的分区线（名次 = 分界），形势分析用它给出「关键线还差几分」
_SITUATION_ZONES = {
    "英超": ((4, "欧冠线"), (17, "保级线")),
    "西甲": ((4, "欧冠线"), (17, "保级线")),
    "意甲": ((4, "欧冠线"), (17, "保级线")),
    "德甲": ((4, "欧冠线"), (15, "保级线")),
    "法甲": ((4, "欧冠线"), (15, "保级线")),
    "欧冠": ((8, "直接晋级线"), (24, "附加赛线")),
}


def _table_row(table: list[dict], name: str) -> dict | None:
    """在整榜里找该队（站点简称 ↔ 榜上全称双向包含）。"""
    for t in table:
        n = str(t.get("name") or "")
        if n and (n == name or name in n or n in name):
            return t
    return None


def _rank_range(table: list[dict], name: str, pts: int) -> tuple[int, int]:
    """新积分下的名次区间（最好~最差）。

    最好：其余队本轮不再得分，只按当前积分排；
    最差：当前积分落后 3 分以内的队本轮全赢，凭净胜球压过本队。
    """
    others = [t for t in table if t.get("name") != name]
    best = sum(1 for t in others if t["pts"] > pts) + 1
    worst = sum(1 for t in others if t["pts"] >= pts - 3) + 1
    return best, max(best, worst)


def _situation_panel(m: Match) -> str:
    """形势分析：三种结果各自把两队推到什么名次，一张满宽表说清。"""
    table = (m.extras or {}).get("table") or []
    if len(table) < 4:
        return ""
    h_row = _table_row(table, m.home.name)
    a_row = _table_row(table, m.away.name)
    if not h_row or not a_row:
        return ""

    def _head_cell(team, row: dict, side: str) -> str:
        cls = ' class="away"' if side == "away" else ""
        return (f'<th{cls}><span class="sth">'
                f'{C.crest_img(team, cls="crest", pre="../")}'
                f'<b>{C.esc(team.name)}</b>'
                f'<i>第 {row["rank"]} · {row["pts"]} 分</i></span></th>')

    def _cell(row: dict, add: int) -> str:
        pts = row["pts"] + add
        best, worst = _rank_range(table, row["name"], pts)
        tail = f'<i>最差 {worst}</i>' if best != worst else ""
        return f'<td><span class="sv"><b>{pts}</b> 分 · 第 {best} 名</span>{tail}</td>'

    rows = "".join(
        f'<tr><td class="rk {cls}">{lab}</td>{_cell(h_row, add)}{_cell(a_row, add)}</tr>'
        for lab, add, cls in (("赢", 3, "w"), ("平", 1, "d"), ("负", 0, "l"))
    )

    foot = []
    segs = []
    for pos, meaning in (_SITUATION_ZONES.get(m.competition) or ()):
        line = next((t for t in table if t["rank"] == pos), None)
        if line:
            segs.append(f'第 {pos} 名 {line["pts"]} 分（{meaning}）')
    if segs:
        foot.append(("关键线", " · ".join(segs)))
    near = [t for t in table
            if abs(t["rank"] - h_row["rank"]) <= 2
            and t.get("name") not in (h_row.get("name"), a_row.get("name"))]
    if near:
        foot.append(("名次相邻", "、".join(
            f'{t["name"]} 第 {t["rank"]} 名 {t["pts"]} 分' for t in near[:4])))
    tail_rows = "".join(
        f'<tr><th>{C.esc(k)}</th><td colspan="2">{C.esc(v)}</td></tr>' for k, v in foot
    )
    body = (
        '<div class="tw"><table class="sit-t">'
        f'<thead><tr><th class="rk">结果</th>{_head_cell(m.home, h_row, "home")}'
        f'{_head_cell(m.away, a_row, "away")}</tr></thead>'
        f'<tbody>{rows}</tbody>'
        + (f'<tfoot>{tail_rows}</tfoot>' if tail_rows else "")
        + "</table></div>"
    )
    return C.panel("形势分析", body)


def _standings_panel(m: Match) -> str:
    labels, hv, av = [], [], []
    for team, store in ((m.home, hv), (m.away, av)):
        store.append(f"第 {team.rank}" if team.rank else "")
        store.append(str(team.points) if team.points is not None else "")
        store.append(str(team.played) if team.played is not None else "")
        if team.win is not None:
            store.append(f"{team.win}-{team.draw}-{team.loss}")
        else:
            store.append("")
        store.append(f"{team.gf}-{team.ga}" if team.gf is not None and team.ga is not None else "")
    for k in range(5):
        if hv[k] and av[k]:
            labels.append(["名次", "积分", "场次", "战绩", "进/失"][k])
    # 简化：按固定指标名过滤空行
    order = ["名次", "积分", "场次", "战绩", "进/失"]
    rows = [[n, hv[i], av[i]] for i, n in enumerate(order) if hv[i] or av[i]]
    if not rows:
        return ""
    return C.panel(f"积分排名 · {m.competition}", C.table(["项目", m.home.name, m.away.name], rows, cls="duo"))


def _hc_seq(seq: str) -> str:
    """大号胜平负方块序列（近期战绩 / 历史交锋卡片内）。"""
    zh = {"W": ("胜", "w"), "D": ("平", "d"), "L": ("负", "l")}
    items = "".join(f'<span class="{zh[c][1]}">{zh[c][0]}</span>'
                    for c in str(seq or "") if c in zh)
    return f'<div class="hc-seq">{items}</div>' if items else ""


_FORM_TABS = (("近6场", "all6"), ("近12场", "all12"),
              ("同主客", "home6"), ("同赛事", "lg6"))
_MEET_TABS = _FORM_TABS


def _pair_rows(hb: dict, ab: dict, keys: tuple[tuple[str, str, str], ...]) -> str:
    """两队一组对比条：keys = (标签, 字段名, 单位)。"""
    rows = []
    for label, key, unit in keys:
        if hb.get(key) is None and ab.get(key) is None:
            continue
        rows.append(_hc_row(label, hb.get(key), ab.get(key), unit=unit))
    return _hc_block(rows)


_PAIR_KEYS = (("进球", "gf", ""), ("失球", "ga", ""),
              ("胜率", "win_rate", "%"), ("赢盘率", "plate_rate", "%"),
              ("大球率", "big_rate", "%"))


def _form_pair(m: Match, key: str) -> str:
    """一个样本口径下的两队近况：方块卡片 + 五项对比条。"""
    dish = (m.extras or {}).get("hc_dish") or {}
    hb = (dish.get("home") or {}).get(key) or {}
    ab = (dish.get("away") or {}).get(key) or {}
    if not hb and not ab:
        return ""
    cards = ""
    for team, b in ((m.home, hb), (m.away, ab)):
        if not b:
            continue
        cards += (
            '<div class="fc">'
            f'<h4>{C.esc(team.name)} 近{b.get("n")}场</h4>'
            f'{_hc_seq(str(b.get("seq") or ""))}'
            f'<p class="fc-sum"><span>{b.get("w")}胜{b.get("d")}平{b.get("l")}负</span>'
            f'<span>胜率 {_hc_fmt(b.get("win_rate"), "%")}</span></p>'
            '</div>'
        )
    return (f'<div class="hc-form2">{cards}</div>' if cards else "") \
        + _pair_rows(hb, ab, _PAIR_KEYS)


def _form_panel(m: Match) -> str:
    """近期战绩：红彩四档样本（近6/近12/同主客/同赛事）对比条 + 逐场明细折叠。

    明细来自站点已回填赛果（赛前视角可回溯），与红彩汇总互为印证。
    """
    tabs = [(lab, _form_pair(m, key)) for lab, key in _FORM_TABS]
    has_hc = any(html for _, html in tabs)
    body = _hc_teams(m) + _hc_tabs(f"fm-{m.match_id}", tabs) if has_hc else ""

    detail = ""
    for title, rows_src in ((f"{m.home.name} 近期", m.recent_home),
                            (f"{m.away.name} 近期", m.recent_away)):
        if not rows_src:
            continue
        dots = C.form_dots([r.outcome for r in rows_src])
        zh = {"W": "胜", "D": "平", "L": "负"}
        rows = [
            [r.date, r.competition, ("主" if r.venue == "home" else "客") + " " + r.opponent,
             r.score, r.half_ft or "—", zh.get(r.outcome, r.outcome)]
            for r in rows_src
        ]
        detail += (f"<h3>{C.esc(title)}</h3>{dots}"
                   + C.table(["日期", "赛事", "对手", "比分", "半全场", "结果"], rows,
                             cls="history-table"))
    if m.recent_home or m.recent_away:
        body += (f'<details class="fold"><summary>逐场明细</summary>{detail}</details>'
                 if has_hc else detail)

    if body:
        return C.panel("近期战绩", body)
    return C.panel(
        "近期战绩",
        '<p class="panel-empty">暂无数据。</p>',
    )


def _meet_pair(m: Match, key: str) -> str:
    """一个交锋样本口径：胜平负大数字 + 方块序列 + 五项对比条。"""
    mt = (m.extras or {}).get("hc_meeting") or {}
    hb = (mt.get("home") or {}).get(key) or {}
    ab = (mt.get("away") or {}).get(key) or {}
    if not hb and not ab:
        return ""
    w, d, l = hb.get("w"), hb.get("d"), hb.get("l")
    wdl = ""
    if None not in (w, d, l):
        wdl = (
            '<div class="hc-wdl">'
            f'<div class="w"><b>{w}</b><span>{C.esc(m.home.name)}胜</span></div>'
            f'<div class="d"><b>{d}</b><span>平局</span></div>'
            f'<div class="l"><b>{l}</b><span>{C.esc(m.away.name)}胜</span></div>'
            '</div>'
        )
    seq = _hc_seq(str(hb.get("seq") or ""))
    return wdl + (f'<div class="hc-times">{seq}</div>' if seq else "") \
        + _pair_rows(hb, ab, _PAIR_KEYS)


def _h2h_panel(m: Match) -> str:
    """历史交锋：红彩统计（大数字 + 方块 + 对比条），逐场明细折叠在底部。"""
    tabs = [(lab, _meet_pair(m, key)) for lab, key in _MEET_TABS]
    has_hc = any(html for _, html in tabs)
    body = _hc_teams(m) + _hc_tabs(f"mt-{m.match_id}", tabs) if has_hc else ""
    if m.h2h:
        rows = [[h.date, h.competition, f"{h.home} {h.score} {h.away}"] for h in m.h2h]
        detail = C.table(["日期", "赛事", "对阵与比分"], rows, cls="history-table")
        body += (f'<details class="fold"><summary>逐场交锋</summary>{detail}</details>'
                 if has_hc else detail)
    if body:
        return C.panel("历史交锋", body)
    return C.panel(
        "历史交锋",
        '<p class="panel-empty">两队在本站赛果库暂无交手记录。</p>',
    )


_INJ_STATUS = {"out": ("缺阵", "tag-red"), "doubt": ("存疑", "tag-yellow"),
               "suspended": ("停赛", "tag-red")}


def _injury_panel(m: Match) -> str:
    """伤停状态：按球队分组，球员 / 球衣号 / 位置 / 状态。

    球衣号与位置只有红彩源带（shirt / position），整场都没有时该列不出，
    不做占位；状态列优先写伤情原文，缺了才退回缺阵/存疑/停赛。
    """
    if not m.injuries:
        return C.panel("伤停状态", '<p class="panel-empty">本场暂无伤停记录</p>')
    has_shirt = any(i.shirt for i in m.injuries)
    has_pos = any(i.position for i in m.injuries)
    heads = ["球员"] + (["球衣号"] if has_shirt else []) \
        + (["位置"] if has_pos else []) + ["状态"]
    blocks = []
    for side, team in (("home", m.home), ("away", m.away)):
        rows = []
        for inj in m.injuries:
            if inj.team != side:
                continue
            lab, cls = _INJ_STATUS.get(inj.status, (inj.status or "—", ""))
            txt = inj.reason or lab
            row = [inj.player]
            if has_shirt:
                row.append(inj.shirt or "—")
            if has_pos:
                row.append(inj.position or "—")
            row.append(f'<span class="tag {cls}">{C.esc(txt)}</span>' if cls else C.esc(txt))
            rows.append(row)
        if not rows:
            continue
        pic = C.crest_img(team, cls="crest", pre="../")
        blocks.append(
            f'<div class="rv-col mt-team"><div class="mt-team-h">{pic}'
            f'<span>{C.esc(team.name)}</span></div>{C.table(heads, rows)}</div>')
    if not blocks:
        return C.panel("伤停状态", '<p class="panel-empty">本场暂无伤停记录</p>')
    # 移动端上下排（与原样一致）；网页端两队并排两列
    return C.panel("伤停状态", f'<div class="rv-two">{"".join(blocks)}</div>')


_SQ_POS = {"GK": "门将", "DF": "后卫", "MF": "中场", "FW": "前锋"}
_SQ_FAT = {"High": ("高", "tag-red"), "Medium": ("中", "tag-yellow"), "Low": ("低", "tag-green")}
_SQ_MIN_N = 8   # 源站每队至少 8 人才出块（澳超每队仅 1-5 人，整体省略，避免以偏概全）


def _sq_num(v, nd: int = 1) -> str:
    """评分展示：0-100 的量纲，无值出 —。不走 pct 类（那不是概率）。"""
    return f"{v:.{nd}f}" if isinstance(v, (int, float)) else "—"


def _sq_chg(v) -> str:
    """较上一计算周期的影响力变化：只出箭头与数值，无对比时 —。"""
    if not isinstance(v, (int, float)) or abs(v) < 0.05:
        return '<span class="sq-chg flat">—</span>'
    cls = "up" if v > 0 else "down"
    ico = "↑" if v > 0 else "↓"
    return f'<span class="sq-chg {cls}">{ico}{abs(v):.1f}</span>'


def _sq_rows(team: str, ts) -> list[list[str]]:
    rows = []
    for p in ts.top:
        pos = _SQ_POS.get((p.pos or "").upper(), p.pos or "—")
        fat_txt, fat_cls = _SQ_FAT.get(p.fatigue, ("—", ""))
        fat = f'<span class="tag {fat_cls}">{fat_txt}</span>' if fat_cls else "—"
        name = C.esc(p.name)
        if p.watch:
            lab = {"out": "缺阵", "doubt": "存疑", "suspended": "停赛"}.get(p.watch, p.watch)
            name += f' <span class="tag tag-red">{C.esc(lab)}</span>'
        if p.estimated:
            name += ' <span class="sq-est">估</span>'
        # 表格组件只对以 < 开头的单元格放行 HTML；球员名列必须以标签开头，
        # 否则名字后的状态/估算角标会被整格转义成字面文本。
        rows.append([
            C.esc(team), f'<span class="sq-who">{name}</span>', pos,
            f'<b>{_sq_num(p.gim)}</b> {_sq_chg(p.d_gim)}', _sq_num(p.oti), _sq_num(p.dii),
            _sq_num(p.form, 1), fat,
        ])
    return rows


def _squad_panel(m: Match) -> str:
    """球员情报：两队核心球员评分与体能状态。

    外部评分源，**只做参照，不参与本站概率计算**（RULES §3.4）。缺数据整块不出；
    单侧样本不足只省略该侧，不拿不完整名单冒充全队。
    """
    sq = m.squad
    if not sq:
        return ""
    home = sq.home if (sq.home and sq.home.n >= _SQ_MIN_N and sq.home.top) else None
    away = sq.away if (sq.away and sq.away.n >= _SQ_MIN_N and sq.away.top) else None
    if not home and not away:
        return ""

    parts: list[str] = []
    if home and away:
        def _cell(ts, key, nd=1):
            return _sq_num(getattr(ts, key), nd)

        sum_rows = [
            [C.esc(m.home.name), f"{home.n} 人", _cell(home, "core_avg"),
             _cell(home, "form_avg", 2), f"{home.high_fatigue} 人"],
            [C.esc(m.away.name), f"{away.n} 人", _cell(away, "core_avg"),
             _cell(away, "form_avg", 2), f"{away.high_fatigue} 人"],
        ]
        parts.append(
            '<div class="sq-sum">'
            + C.table(["球队", "库内球员", "核心影响力", "平均状态", "高强度负荷"],
                      sum_rows, cls="duo")
            + "</div>"
        )

    rows = []
    if home:
        rows += _sq_rows(m.home.name, home)
    if away:
        rows += _sq_rows(m.away.name, away)
    parts.append(C.table(
        ["球队", "球员", "位置", "影响力", "进攻威胁", "防守参与", "状态", "疲劳"],
        rows, cls="duo sq-table",
    ))
    return C.panel("核心球员评分", "".join(parts))


_MOOD_TAG = ("停赛：", "上阵成疑：", "成疑：", "受伤／缺阵：", "受伤：", "缺阵：")
_MOOD_CUT = ("上一页", "下一页", "热点推荐", "本站声明", "Copyright", "新 闻 球 队 球 员")

def _mood_panel(m: Match) -> str:
    """赛前军情（extras.mood，7M 联赛稿，按场次编号匹配）。"""
    txt = str((m.extras or {}).get("mood") or "").strip()
    if not txt:
        return ""
    # 7M 抓取会把网页导航与页脚带进军情正文，按首个垃圾标记截断
    cut = [p for t in _MOOD_CUT if (p := txt.find(t)) > 40]
    if cut:
        txt = txt[:min(cut)].rstrip()
    parts = []
    for ln in txt.split("\n"):
        ln = ln.strip()
        if not ln:
            continue
        cls = ' class="mk"' if any(t in ln[:10] for t in _MOOD_TAG) else ""
        parts.append(f"<p{cls}>{C.esc(ln)}</p>")
    return C.panel("赛前军情", '<div class="mood-text">' + "".join(parts) + "</div>")


# 队名精确别名（展示前兜底校验，防串场）：别名带限定词，裸"埃因霍温"不能命中
# 本场埃因FC（FC埃因霍温/荷乙），否则 PSV 的转会新闻会误入本场。
# 与采集器 _fetch_intel.py::ALIAS 保持同源语义；这里只做只读过滤。
_INTEL_ALIAS = {
    "埃因FC": ["埃因FC", "FC埃因霍温", "埃因霍温FC", "FC埃因"],
    "埃因霍温": ["PSV埃因霍温", "PSV", "埃因霍温队"],
    "国际米兰": ["国米", "国际米兰"], "AC米兰": ["AC米兰", "米兰"],
    "曼城": ["曼城", "曼彻斯特城"], "曼联": ["曼联", "曼彻斯特联"],
}


def _intel_relevant(title: str, m: Match) -> bool:
    """情报标题需含本场任一队的精确别名；无别名表时退回队名字面。"""
    toks: list[str] = []
    for name in (m.home.name, m.away.name):
        toks.extend(_INTEL_ALIAS.get(name, [name]))
    return any(t and t in title for t in toks)


def _news_intel_panel(m: Match) -> str:
    """新闻动态：红彩本场资讯流（标题 / 发布时间 / 评论数 / 缩略图）打头，
    再接站内已有的直播吧情报稿（标题+来源+摘要）作补充。"""
    red = (m.extras or {}).get("hc_news") or []
    arts = (m.extras or {}).get("intel") or []
    if not red and not arts:
        return ""
    items = []
    for n in red:
        title = str(n.get("title") or "")
        when = str(n.get("time") or "")
        cmt = n.get("comments")
        meta = " · ".join(x for x in (when, f"{cmt}评论" if isinstance(cmt, int) else "") if x)
        thumb = str(n.get("img") or "")
        pic = (f'<span class="nd-thumb"><img src="{C.esc(thumb)}?imageView&thumbnail=160y110'
               f'&quality=85" alt="" loading="lazy"></span>') if thumb else ""
        # 站内详情页：标题与缩略图都可点，正文口径见 news_pages.py
        url = f"../news/{m.match_id}-{n.get('id')}.html" if n.get("id") else ""
        head = (f'<a href="{C.esc(url)}">{C.esc(title)}</a>' if url else C.esc(title))
        if url:
            pic = f'<a href="{C.esc(url)}" aria-label="查看该条资讯">{pic}</a>'
        items.append(
            '<div class="nd-item">'
            f'<div class="nd-main"><p class="nd-title">{head}</p>'
            f'<p class="nd-meta">{C.esc(meta)}</p></div>{pic}</div>'
        )
    def near_dup(a: str, b: str, n: int = 8) -> bool:
        """标题撞车判定：任取连续 8 字相同即算同一件事（红彩稿与直播吧稿常互抄）。"""
        if not a or not b:
            return False
        if a == b:
            return True
        grams = {b[i:i + n] for i in range(max(0, len(b) - n + 1))}
        return any(a[i:i + n] in grams for i in range(max(0, len(a) - n + 1)))

    def _core(s: str) -> str:
        """摘要正文去掉固定套话：开头「30秒看懂」、结尾「看球直达…」。"""
        s = re.sub(r"[\s，。：:、·；;！!?？\-—「」『』（）()\"'“”]", "", str(s or ""))
        s = re.sub(r"^30秒看懂", "", s)
        return s.split("看球直达")[0]

    def _grams(s: str, n: int = 6) -> set:
        """内容级去重用的 n-gram 集（基于去套话后的正文）。"""
        s = _core(s)
        return {s[i:i + n] for i in range(max(0, len(s) - n + 1))}

    # 懂球帝摘要稿常与红彩资讯流讲同一件事，标题措辞却完全不同（8 字都撞不上）。
    # 跨源比对取宽：红彩标题+正文开头与情报稿标题+摘要任取连续 6 字相同即视为重复；
    # 摘要稿之间取严（8 字）且去模板，避免同一件事换个说法反复出现。
    red_grams: set = set()
    for n_ in red:
        red_grams |= _grams(n_.get("title"))
        red_grams |= _grams((n_.get("content") or "")[:400])

    red_titles = [str(n.get("title") or "") for n in red]
    seen_titles = list(red_titles)
    seen_grams: set = set()
    kept = 0
    for a in arts:
        if kept >= 4:
            break
        title = str(a.get("title") or "")
        # 兜底防串场：历史快照可能是采集器修复前落盘的（含 PSV/同城异队旧闻、
        # 别队旧闻），展示前按标题严格校验与本场的相关性，宁缺勿串。
        # 只认标题：正文常因提到对手/背景球队而"沾边"，会把赫拉克勒斯胜福伦丹
        # 这类旧闻救回来，对用户没有本场情报价值。
        if title and not _intel_relevant(title, m):
            continue
        if any(near_dup(title, t) for t in seen_titles):
            continue
        if (_grams(title) | _grams(a.get("text"))) & red_grams:
            continue
        ag8 = _grams(title, 8) | _grams(a.get("text"), 8)
        if ag8 & seen_grams:
            continue
        kept += 1
        seen_titles.append(title)
        seen_grams |= ag8
        url = str(a.get("url") or "")
        src = str(a.get("source") or "直播吧")
        text = str(a.get("text") or "")
        # 第三方情报正文里的裸百分比（如「涨 30%」）按红线口径转全角，
        # 概率数字仍走站内 pct 标签，这里只处理外部文本，不改语义。
        text = re.sub(r"(\d+(?:\.\d+)?)%", r"\1％", text)
        link = (f'<a href="{C.esc(url)}" target="_blank" rel="noopener">{C.esc(title)}</a>'
                if url else C.esc(title))
        items.append(
            '<div class="ni-item">'
            f'<div class="ni-title">{link}<span class="ni-src">{C.esc(src)}</span></div>'
            f'<div class="ni-text">{C.esc(text)}</div>'
            '</div>'
        )
    return C.panel("新闻动态", '<div class="news-intel">' + "".join(items) + "</div>")


def _pct_or(v) -> str:
    """百分比单元格：无值出 —，有值走 pct 类（红线口径）。"""
    return f'<span class="pct">{v}%</span>' if isinstance(v, (int, float)) else "—"


def _pct_flat(v) -> str:
    """正文夹句用的百分比：同走 pct 类，但不带胶囊内边距。"""
    return f'<span class="pct flat">{v}%</span>' if isinstance(v, (int, float)) else "—"


_WX_ICON = (("雷", "⛈"), ("雨", "🌧"), ("雪", "🌨"), ("雾", "🌫"),
            ("阴", "☁️"), ("云", "⛅"), ("晴", "☀️"))


def _wx_icon(name: str, w: dict | None = None) -> str:
    """有实况天气名就按名字取图标；只有预报时按降雨与风力反推，别再一律阴天。"""
    s = str(name or "")
    for k, ico in _WX_ICON:
        if k in s:
            return ico
    if w:
        pop, rain, wind = w.get("pop"), w.get("rain"), w.get("wind")
        if isinstance(pop, (int, float)) and pop >= 80:
            return "🌧"
        if isinstance(rain, (int, float)) and rain >= 3:
            return "🌧"
        if isinstance(wind, (int, float)) and wind >= 25:
            return "💨"
        if isinstance(pop, (int, float)) and pop >= 45:
            return "⛅"
        t = w.get("t_max")
        if isinstance(t, (int, float)) and t >= 26:
            return "☀️"
    return "⛅"


_WX_LV = {"ok": 0, "warn": 1, "watch": 1, "bad": 2}
_WX_TAGS = (("适宜", "ok"), ("需留意", "warn"), ("恶劣", "bad"))


def _wx_level(w: dict) -> int:
    """综合评级：上游 grade 只看降雨，低温高温与大风要一并算进去。"""
    lv = _WX_LV.get(str(w.get("grade") or ""), 0)
    t = w.get("t_actual")
    if t is None:
        t = w.get("t_max") if w.get("t_max") is not None else w.get("t_min")
    if isinstance(t, (int, float)):
        if t <= -3 or t >= 35:
            lv = max(lv, 2)
        elif t <= 6 or t >= 30:
            lv = max(lv, 1)
    pop, wind = w.get("pop"), w.get("wind")
    if isinstance(pop, (int, float)) and pop >= 85:
        lv = max(lv, 1)
    if isinstance(wind, (int, float)) and wind >= 28:
        lv = max(lv, 1)
    return lv


def _wx_say(w: dict) -> str:
    """一句话读天气：冷热、降雨、风力，只给判断不给数字堆叠。"""
    segs: list[str] = []
    t = w.get("t_actual")
    if t is None:
        lo, hi = w.get("t_min"), w.get("t_max")
        t = hi if hi is not None else lo
    if isinstance(t, (int, float)):
        if t <= 0:
            segs.append("严寒，体感与球速都受影响")
        elif t <= 8:
            segs.append("偏冷，热身与肌肉状态要留意")
        elif t >= 32:
            segs.append("高温，节奏与体能消耗偏大")
        elif t >= 27:
            segs.append("闷热，下半场体能下滑风险")
    pop = w.get("pop")
    if isinstance(pop, (int, float)):
        if pop >= 80:
            segs.append("大概率有雨，场地湿滑、球速变快")
        elif pop >= 50:
            segs.append("有降雨可能，注意地面配合")
    wind = w.get("wind")
    if isinstance(wind, (int, float)) and wind >= 20:
        segs.append("风力偏大，长传和高空球受影响")
    return "，".join(segs)


def _wx_fit(w: dict, home: str, away: str) -> str:
    """两队在该类天气下的适应度，只在双方样本都有时给结论。"""
    hb, ab = w.get("by_home") or {}, w.get("by_away") or {}
    hr, ar = hb.get("win_rate"), ab.get("win_rate")
    if not isinstance(hr, (int, float)) or not isinstance(ar, (int, float)):
        return ""
    if abs(hr - ar) < 20:
        return "两队在同类天气下表现接近"
    better, hi, lo = (home, hr, ar) if hr > ar else (away, ar, hr)
    return (f'{C.esc(better)}更适应这类天气'
            f'（{hi:g}％ 对 {lo:g}％）')


def _weather_panel(m: Match) -> str:
    """比赛地天气卡片。气温/风速/湿度用红彩实况，降雨概率仍是 Open-Meteo 预报。"""
    w = (m.extras or {}).get("weather")
    if not w:
        return ""
    name = str(w.get("wx") or "").strip()
    t_act = w.get("t_actual")
    if t_act is not None:
        temp = f'{t_act}<small>℃</small>'
    elif w.get("t_min") is not None:
        temp = f'{w.get("t_min")}~{w.get("t_max")}<small>℃</small>'
    else:
        temp = "—"
    metas = []
    if w.get("humidity") is not None:
        metas.append(f'<span>湿度 <span class="pct flat">{w["humidity"]}%</span></span>')
    if w.get("wind") is not None:
        metas.append(f'<span>风速 {w["wind"]}km/h</span>')
    if w.get("pop") is not None:
        metas.append(f'<span>降雨概率 <span class="pct flat">{w["pop"]}%</span></span>')
    title = " · ".join(x for x in (name, str(w.get("city") or "")) if x)

    # 评估标签挂在首行右端，判断句与两队适应度另起一行两端对齐，避免右侧大片空档
    grade, gcls = _WX_TAGS[_wx_level(w)]
    say = _wx_say(w)

    fit = _wx_fit(w, m.home.name, m.away.name)
    teams = ""
    for team, key in ((m.home.name, "by_home"), (m.away.name, "by_away")):
        b = w.get(key) or {}
        if not b or b.get("win_rate") is None:
            continue
        teams += (
            f'<span><b>{C.esc(team)}</b> 近 {b.get("n")} 场 '
            f'{b.get("w")}胜{b.get("d")}平{b.get("l")}负 · 胜率 '
            f'<span class="pct flat">{b.get("win_rate")}%</span></span>'
        )

    row = (
        '<div class="wx-row">'
        f'<div class="wx-icon">{_wx_icon(name, w)}</div>'
        '<div class="wx-data">'
        '<div class="wx-top">'
        f'<span class="wx-temp">{temp}</span>'
        f'<span class="wx-meta">{"".join(metas)}</span>'
        '</div>'
        f'<div class="wx-name">{C.esc(title)}</div>'
        '</div>'
        f'<span class="wx-tag {gcls}">{grade}</span>'
        '</div>'
    )
    verdict = ""
    if say or fit:
        verdict = (
            '<div class="wx-verdict">'
            + (f'<span class="wx-say">{C.esc(say)}</span>' if say else "")
            + (f'<span class="wx-fit">{C.esc(fit)}</span>' if fit else "")
            + '</div>'
        )
    body = (
        '<div class="wx-card">'
        + row + verdict
        + (f'<div class="wx-teams">{teams}</div>' if teams else "")
        + "</div>"
    )
    return C.panel("比赛天气", body)


def _ref_num(v) -> str:
    if v is None:
        return "—"
    return f"{v:g}" if isinstance(v, (int, float)) else C.esc(str(v))


def _referee_panel(m: Match) -> str:
    """主裁判执法：红彩给场均口径（含执法两队分项），直播吧给生涯累计。"""
    r = (m.extras or {}).get("referee")
    if not r:
        return ""
    name = C.esc(str(r.get("ref") or ""))
    en = str(r.get("name_en") or "").strip()
    card = f'<div class="ref-card"><b>{name}</b>'
    if en:
        card += f'<span>{C.esc(en)}</span>'
    card += "</div>"

    if r.get("src") == "红彩" and r.get("n") is not None:
        rows = [[f'近 {r.get("n")} 场',
                 f'主队 {r.get("h")}胜{r.get("d")}平{r.get("a")}负',
                 _ref_num(r.get("yellow")), _ref_num(r.get("red")), _ref_num(r.get("pen"))]]
        for team, key in ((m.home.name, "by_home"), (m.away.name, "by_away")):
            b = r.get(key) or {}
            if not b:
                continue
            rows.append([f'{C.esc(team)} 近 {b.get("n")} 场',
                         f'{b.get("w")}胜{b.get("d")}平{b.get("l")}负',
                         _ref_num(b.get("yellow")), _ref_num(b.get("red")),
                         _ref_num(b.get("pen"))])
        return C.panel("裁判执法", card + C.table(
            ["", "战绩", "黄牌", "红牌", "点球"], rows, cls="ref-t"))

    # 回退：直播吧赛前文章（累计口径）
    who = name
    if r.get("nation") or r.get("age"):
        who += "（" + C.esc(str(r.get("nation") or ""))
        if r.get("age"):
            who += f'，{r["age"]}岁'
        who += "）"
    rows = [["主裁判", who]]
    if r.get("h") is not None:
        n = r.get("n") or 20
        rows.append([f"近{n}场执法", f'主队 {r["h"]}胜{r["d"]}平{r["a"]}负'])
        rows.append(["出示", f'黄牌 {r.get("yellow", "—")} · 红牌 {r.get("red", "—")} · '
                             f'点球 {r.get("pen", "—")}'])
    for team, key in ((m.home.name, "by_home"), (m.away.name, "by_away")):
        b = r.get(key) or {}
        if not b:
            continue
        rows.append([f"执法{C.esc(team)}",
                     f'{b.get("n")} 场 {b.get("w")}胜{b.get("d")}平{b.get("l")}负'])
    return C.panel("裁判执法", C.table(["项目", "内容"], rows))


def _charts_panel(m: Match) -> str:
    """进球威胁度走势。六维战力已并入「核心数据对比」面板，这里只留走势曲线。"""
    if not (m.momentum and len(m.momentum.labels) >= 2):
        return ""
    mo = m.momentum
    args = (mo.labels, mo.home, mo.away, m.home.name, m.away.name)
    wide = C.momentum_svg(*args, w=1000, h=230,
                          home_info=mo.home_info, away_info=mo.away_info)
    narrow = C.momentum_svg(*args, w=560, h=200,
                            home_info=mo.home_info, away_info=mo.away_info)
    return C.panel(
        "进球威胁度走势",
        '<div class="insight-viz">'
        f'<div class="chart-wide">{wide}</div><div class="chart-narrow">{narrow}</div>'
        '<div class="iv-tip" hidden></div></div>',
    )



_HC_STATS_A = (
    ("possession", "控球率", "%"),
    ("attack_eff", "进球效率", ""),
    ("shots", "射门次数", ""),
    ("defense_eff", "防守效率", ""),
    ("shots_against", "被射门次数", ""),
)
_HC_STATS_B = (
    ("corners", "角球", ""),
    ("freekicks", "任意球", ""),
    ("fouls", "犯规", ""),
    ("red", "红牌", ""),
    ("yellow", "黄牌", ""),
)

# 六维风格：键 → 轴名，顺序即雷达顺时针方向（顶部进球 → 左上身价）
_HC_STYLE_AXES = (
    ("attack", "进球"),
    ("possession", "控球"),
    ("discipline", "纪律"),
    ("defense", "防守"),
    ("duel", "对抗"),
    ("value", "身价"),
)


def _hc_num(v) -> float | None:
    """对比条的量值：数值直取；「55/2」这类复合文本取斜杠前的部分定条长。"""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).split("/")[0])
    except (TypeError, ValueError):
        return None


def _hc_fmt(v, unit: str = "", nd: int = 0) -> str:
    """对比条两侧的数值展示。百分比走 pct 类（红线口径），无值出 —。"""
    if v in (None, ""):
        return "—"
    if isinstance(v, str):
        return C.esc(v)
    if unit == "%":
        return f'<span class="pct flat">{v:g}%</span>'
    txt = f"{v:.{nd}f}" if nd else f"{v:g}"
    return txt


def _hc_row(label: str, hv, av, *, unit: str = "", nd: int = 0) -> str:
    """一行数据对比：主队值 + 主队条 + 指标名 + 客队条 + 客队值。

    条长按双方相对占比分配，两条各自从中轴向两侧生长；一方为 0 时对侧占满。
    """
    h, a = _hc_num(hv), _hc_num(av)
    # 净胜球可能为负：条长按绝对值分配，符号仍由数值本身表达
    ha, aa = abs(h or 0), abs(a or 0)
    tot = ha + aa
    hw = round(ha / tot * 100) if tot > 0 else 0
    aw = round(aa / tot * 100) if tot > 0 else 0
    if tot > 0 and hw == 0:
        hw = 1
    if tot > 0 and aw == 0:
        aw = 1
    return (
        '<div class="hc-row">'
        f'<b class="hv">{_hc_fmt(hv, unit, nd)}</b>'
        f'<div class="hc-track h"><i style="width:{hw}%"></i></div>'
        f'<span class="hl">{C.esc(label)}</span>'
        f'<div class="hc-track a"><i style="width:{aw}%"></i></div>'
        f'<b class="av">{_hc_fmt(av, unit, nd)}</b>'
        '</div>'
    )


def _hc_teams(m: Match) -> str:
    """对比面板顶部的两队（队徽 + 队名），左主右客。"""
    def _one(team, side: str) -> str:
        cls = "tm a" if side == "away" else "tm"
        return (f'<span class="{cls}">{C.crest_img(team, cls="crest", pre="../")}'
                f'<span class="n">{C.esc(team.name)}</span></span>')

    return f'<div class="hc-teams">{_one(m.home, "home")}{_one(m.away, "away")}</div>'


def _hc_tabs(uid: str, tabs: list[tuple[str, str]], top: bool = False,
             lead: str = "", extra: str = "",
             live_labels: set[str] | None = None) -> str:
    """纯 CSS 标签页（radio + label）。只有一个面板时直接平铺，不做壳。

    top=True 是单场页的一级入口（数据 / 情报），样式为整行下划线 tab；
    二级（对比 / 详情）用默认的胶囊样式。两层都是 radio，name 不同即可嵌套。
    lead 给一行标题（如「广岛三箭（30场）」），与胶囊同一行、靠左占位。
    live_labels：按标签名标记的「赛中标签」集合——未开赛隐藏，开赛后前端放开。
    用名称而非序号，避免空面板被过滤后序号错位误伤常驻标签。
    """
    tabs = [(lab, html) for lab, html in tabs if html]
    if not tabs:
        return ""
    if len(tabs) == 1:
        return lead + tabs[0][1]
    head, body = "", ""
    for i, (label, html) in enumerate(tabs, 1):
        tid = f"{uid}-{i}"
        checked = " checked" if i == 1 else ""
        # 赛中标签：只隐藏 label，pane 由 radio:checked 自然控制（默认选中第 1 个）
        in_live = bool(live_labels and label in live_labels)
        live_cls = " fm-live-tab" if in_live else ""
        head += (f'<input type="radio" name="{uid}" id="{tid}"{checked}>'
                 f'<label for="{tid}" class="fm-live-lbl{live_cls}">{C.esc(label)}</label>')
        body += f'<div class="hc-pane p{i}{live_cls}">{html}</div>'
    cls = "hc-tabs tabs-top" if top else ("hc-tabs rv-tabs" if lead else "hc-tabs")
    if extra:
        cls += f" {extra}"
    return f'<div class="{cls}">{head}{lead}{body}</div>'


def _hc_block(rows: list[str]) -> str:
    return f'<div class="hc-cmp">{"".join(rows)}</div>' if rows else ""


def _style_radar(m: Match) -> str:
    """六维攻防风格雷达 + 综合总分对比（红彩 styleCompare 口径）。"""
    st = (m.extras or {}).get("hc_style") or {}
    hs, as_ = st.get("home") or {}, st.get("away") or {}
    if not hs or not as_:
        return ""
    axes = [zh for _, zh in _HC_STYLE_AXES]
    hv = [float(hs.get(k) or 0) for k, _ in _HC_STYLE_AXES]
    av = [float(as_.get(k) or 0) for k, _ in _HC_STYLE_AXES]
    if not any(hv) and not any(av):
        return ""
    radar = C.radar_svg(hv, av, axes, m.home.name, m.away.name, size=520)
    total = ""
    if hs.get("overall") is not None and as_.get("overall") is not None:
        total = _hc_block([_hc_row("综合总分", hs["overall"], as_["overall"], nd=2)])
    return (
        '<h3 class="blk-h">攻防风格对比</h3>'
        f'<div class="radar-wrap">{radar}</div>{total}'
    )


def _compare_panel(m: Match) -> str:
    """核心数据对比：红彩 10 项赛季场均 + 六维攻防风格雷达与综合总分。"""
    ex = m.extras or {}
    st = ex.get("hc_stats") or {}
    hs, as_ = st.get("home") or {}, st.get("away") or {}
    rows_a, rows_b = [], []
    if hs or as_:
        for key, label, unit in _HC_STATS_A:
            if key in hs or key in as_:
                rows_a.append(_hc_row(label, hs.get(key), as_.get(key), unit=unit))
        for key, label, unit in _HC_STATS_B:
            if key in hs or key in as_:
                rows_b.append(_hc_row(label, hs.get(key), as_.get(key), unit=unit))
    # 红彩没覆盖的场次退回模型侧的自有指标，避免整块空白
    if not rows_a:
        lam_h, lam_a = ex.get("lam_home"), ex.get("lam_away")
        if lam_h is not None and lam_a is not None:
            rows_a.append(_hc_row("期望进球", lam_h, lam_a, nd=2))
    radar = _style_radar(m)
    body = ""
    if rows_a or rows_b:
        body = (_hc_teams(m)
                + _hc_block(rows_a)
                + (_hc_block(rows_b) if rows_b else ""))
    if not body and not radar:
        return C.panel(
            "核心数据对比",
            '<p class="panel-empty">暂无数据。</p>',
        )
    return C.panel("核心数据对比", body + radar)


_RANGE_ROWS = (
    (("pts", "rank"), "积分/排名"),
    (("w",), "胜"),
    (("d",), "平"),
    (("l",), "负"),
    (("gf",), "进球"),
    (("ga",), "失球"),
    (("gd",), "净胜球"),
)


def _range_block(hb: dict, ab: dict) -> str:
    """一组积分口径的对比条（赛季总 / 同主客共用）。"""
    rows = []
    for keys, label in _RANGE_ROWS:
        hv, av = [], []
        for src, store in ((hb, hv), (ab, av)):
            if len(keys) == 2:
                store.append(f'{src.get(keys[0])}/{src.get(keys[1])}'
                             if src.get(keys[0]) is not None else "")
            else:
                store.append(src.get(keys[0]))
        if hv[0] in (None, "") and av[0] in (None, ""):
            continue
        rows.append(_hc_row(label, hv[0], av[0]))
    return _hc_block(rows)


def _rank_panel(m: Match) -> str:
    """积分排名：赛季总 / 同主客两套口径，对比条呈现。

    完整榜入口不在这里——联赛榜统一从「联赛横比」页进入。
    """
    rg = (m.extras or {}).get("hc_range") or {}
    ht, at = rg.get("home_total") or {}, rg.get("away_total") or {}
    tabs = [
        ("总", _range_block(ht, at)),
        ("同主客", _range_block(rg.get("home") or {}, rg.get("away") or {})),
    ]
    head = _hc_teams(m)
    body = _hc_tabs(f"rk-{m.match_id}", tabs)
    if not body:
        return ""
    return C.panel("积分排名", head + body)


def _rank_brief_panel(m: Match) -> str:
    """积分排名整表（详情视图）：两队各出总 / 主 / 客三行，与红彩 App 同表。"""
    rg = (m.extras or {}).get("hc_range") or {}
    keys = ("_total", "_home", "_guest")

    def s(v) -> str:
        return "—" if v is None else str(v)

    blocks = []
    for team, side in ((m.home, "home"), (m.away, "away")):
        rows = []
        for lab, suffix in zip(("总", "主", "客"), keys):
            d = rg.get(side + suffix) or {}
            if not d:
                continue
            rows.append([
                lab, s(d.get("rank")), s(d.get("pts")), s(d.get("n")),
                f'{s(d.get("w"))}/{s(d.get("d"))}/{s(d.get("l"))}',
                f'{s(d.get("gf"))}/{s(d.get("ga"))}',
            ])
        if rows:
            blocks.append(
                f'<h4 class="rv-h4">{C.esc(team.name)}</h4>'
                + C.table(["全场", "排名", "积分", "场次", "胜/平/负", "进/失"],
                          rows, cls="rv-rank"))
    if not blocks:
        return ""
    return C.panel("积分排名", "".join(blocks))


# 红彩口径：赢盘 / 胜场标红，输盘 / 负场标绿，走盘 / 平局标蓝
_PAN_TONE = {0: ("赢", "rv-w"), 1: ("输", "rv-l"), 2: ("走", "rv-d")}
_RES_TONE = {"w": "rv-w", "d": "rv-d", "l": "rv-l"}


def _rv_num(v) -> str:
    """让球盘数值：0.25 / -0.5 / 0 这类，去掉多余的尾零。"""
    return f"{v:g}" if isinstance(v, (int, float)) else "—"


def _rv_date(d: str) -> str:
    """'25-06-14' → '2025.06.14'。"""
    p = str(d or "").split("-")
    return f"20{p[0]}.{p[1]}.{p[2]}" if len(p) == 3 and all(p) else "—"


def _rv_side(r: dict, team_id, team_name: str) -> str:
    """分析对象在本场是主队还是客队：ID 优先，缺 ID 时退回队名。"""
    if isinstance(team_id, (int, float)) and r.get("hid") == team_id:
        return "home"
    if isinstance(team_id, (int, float)) and r.get("gid") == team_id:
        return "guest"
    if r.get("h") == team_name:
        return "home"
    if r.get("g") == team_name:
        return "guest"
    return ""


def _rv_team_id(rows: list[dict], name: str):
    for r in rows:
        if r.get("h") == name:
            return r.get("hid")
        if r.get("g") == name:
            return r.get("gid")
    return None


def _rv_team(name: str, mine: bool, tone: str) -> str:
    """队名单元格：分析对象按赛果上色，对手恒灰。"""
    cls = _RES_TONE.get(tone, "") if mine else "rv-o"
    return f'<span class="{cls}">{C.esc(name)}</span>' if cls else str(name or "")


def _rv_rows(rows: list[dict], team_id, team_name: str) -> list[list[str]]:
    """逐场明细 → 赛事日期 / 主队 / 比分（含半场）/ 客队 / 盘路。"""
    out = []
    for r in rows:
        hs, gs = r.get("hs"), r.get("gs")
        side = _rv_side(r, team_id, team_name)
        tone = ""
        if isinstance(hs, (int, float)) and isinstance(gs, (int, float)):
            if hs == gs:
                tone = "d"
            elif side == "home":
                tone = "w" if hs > gs else "l"
            elif side == "guest":
                tone = "w" if gs > hs else "l"
        date = (f'<span class="rv-dc"><b>{_rv_date(r.get("d"))}</b>'
                f'<i>{C.esc(r.get("lg") or "")}</i></span>')
        score = (f'<b>{hs if hs is not None else "—"}:'
                 f'{gs if gs is not None else "—"}</b>')
        half = str(r.get("half") or "").replace("-", ":")
        if half:
            score += f'<i>半{half}</i>'
        pan = "—"
        st = r.get("st")
        if isinstance(st, int) and st in _PAN_TONE:
            txt, cls = _PAN_TONE[st]
            pan = f'<span class="{cls}">{_rv_num(r.get("hc"))}{txt}</span>'
        out.append([
            date,
            _rv_team(r.get("h") or "", side == "home", tone),
            f'<span class="rv-sc">{score}</span>',
            _rv_team(r.get("g") or "", side == "guest", tone),
            pan,
        ])
    return out


_RV_HEAD = ["赛事日期", "主队", "比分", "客队", "盘路"]


def _rv_counts(c: dict | None) -> str:
    """交锋 / 战绩的汇总行：胜平负 · 进失球 · 赢盘率 · 胜率 · 大球率。"""
    if not c:
        return ""
    parts = [f'{c.get("w", 0)}胜{c.get("d", 0)}平{c.get("l", 0)}负']
    if c.get("gf") is not None or c.get("ga") is not None:
        parts.append(f'进{c.get("gf", "—")}球失{c.get("ga", "—")}球')
    for label, key in (("赢盘率", "plate"), ("胜率", "win"), ("大球率", "big")):
        if isinstance(c.get(key), (int, float)):
            # 红彩只把赢盘率 / 胜率标红，大球率留灰
            cls = "pct flat red" if key != "big" else "pct flat"
            parts.append(f'{label}<span class="{cls}">{c[key]}%</span>')
    return '<p class="rv-sum">' + "".join(f"<span>{p}</span>" for p in parts) + "</p>"


def _meeting_list_panel(m: Match) -> str:
    """交锋战绩（详情视图）：全部 / 主场两套口径，各带汇总与逐场表。"""
    ml = (m.extras or {}).get("hc_meeting_list") or {}
    if not ml:
        return ""

    def block(key: str, tag: str) -> str:
        b = ml.get(key) or {}
        rows = b.get("rows") or []
        if not rows:
            return ""
        c = b.get("c") or {}
        n = c.get("n") if isinstance(c.get("n"), int) else len(rows)
        head = (f'<p class="rv-vs"><span class="rv-tag">{C.esc(tag)}</span>'
                f'{C.esc(m.home.name)} VS {C.esc(m.away.name)}（{n}场）</p>')
        tid = _rv_team_id(rows, m.home.name)
        return head + _rv_counts(c) + C.table(
            _RV_HEAD, _rv_rows(rows, tid, m.home.name), cls="rv-t")

    # 移动端仍是「全部 / 主场」胶囊；网页端由 CSS 拆成左右两列同时显示
    body = _hc_tabs(f"mtt-{m.match_id}",
                    [("全部", block("all", "全部")), ("主场", block("home", "主场"))],
                    extra="rv-split")
    return C.panel("交锋战绩", body) if body else ""


def _fx_date(v) -> str:
    """红彩未来赛事的日期是 26-12-19 这种两位年，展示成 2026.12.19。"""
    s = str(v or "").strip()
    parts = s.split("-")
    if len(parts) == 3:
        y = f"20{parts[0]}" if len(parts[0]) == 2 else parts[0]
        return f"{y}.{parts[1]}.{parts[2]}"
    return s or "—"


def _lineup_panel(m: Match) -> str:
    """球员情报：首发阵容（阵型 + 首发 + 替补），红彩 lineup 接口。"""
    lu = (m.extras or {}).get("hc_lineup") or {}
    if not lu:
        return ""
    label = "首发阵容" if lu.get("confirmed") else "预测阵容"
    blocks = []
    for side, team in (("home", m.home), ("away", m.away)):
        b = lu.get(side) or {}
        if not b:
            continue
        start = b.get("start") or []
        bench = b.get("bench") or []
        form = f' <span class="lu-form">{C.esc(b.get("formation") or "")}</span>' \
            if b.get("formation") else ""
        rows = []
        for i, p in enumerate(start, 1):
            rows.append([str(i), C.esc(p.get("no") or ""), C.esc(p.get("name") or "")])
        body = (f'<h4 class="rv-h4">{C.esc(team.name)}{form}</h4>'
                + C.table(["序", "号", "首发"], rows, cls="rv-t lu-t") if rows else "")
        if bench:
            body += ('<p class="lu-sub-h">替补</p>'
                     + '<p class="lu-bench">'
                     + " · ".join(f'{C.esc(p.get("no") or "")} {C.esc(p.get("name") or "")}'
                                  for p in bench)
                     + "</p>")
        blocks.append(body)
    if not blocks:
        return ""
    return C.panel(label, "".join(blocks))


def _streak_panel(m: Match) -> str:
    """球队连赢盘 / 连输盘明细：吃红彩逐场盘路结果，按连续长度分档计数。

    口径说明：红彩 App 同一块用的是「近 3 年」全史窗口，接口只回近 30 场，
    所以这里如实标成「近 30 场」，不给跨窗口的假「历史最高」。
    """
    rc = (m.extras or {}).get("hc_recent") or {}
    if not rc:
        return ""

    def runs_of(sts: list[int]) -> list[tuple[str, int]]:
        """盘路序列（旧→新）→ [(w/l, 连续长度)]。走盘不参与连胜/连负，且截断。"""
        out: list[tuple[str, int]] = []
        cur, n = "", 0
        for st in sts:
            if st == 2:
                if cur:
                    out.append((cur, n))
                cur, n = "", 0
                continue
            t = "w" if st == 0 else "l"
            if t == cur:
                n += 1
            else:
                if cur:
                    out.append((cur, n))
                cur, n = t, 1
        if cur:
            out.append((cur, n))
        return out

    blocks = []
    for side, team in (("home", m.home), ("guest", m.away)):
        rows = ((rc.get(side) or {}).get("all") or {}).get("rows") or []
        sts = [r.get("st") for r in rows]
        sts = [x for x in sts if isinstance(x, int) and x in (0, 1, 2)]
        if len(sts) < 5:
            continue
        rs = runs_of(sts[::-1])
        if not rs:
            continue
        win = {n: sum(1 for t, x in rs if t == "w" and x == n) for n in {x for t, x in rs}}
        los = {n: sum(1 for t, x in rs if t == "l" and x == n) for n in {x for t, x in rs}}
        top = max(max(win.values() or [0]), max(los.values() or [0])) or 1
        cur_t, cur_n = rs[-1]
        max_w = max([x for t, x in rs if t == "w"] or [0])
        max_l = max([x for t, x in rs if t == "l"] or [0])

        def bar(v: int, tone: str) -> str:
            px = int(round(v / top * 40))
            return (f'<span class="rv-bar"><i class="{tone}" style="width:{px}px"></i></span>'
                    f'<b class="rv-cnt">{v}</b>') if v else '<span class="rv-cnt">—</span>'

        trs = []
        for n in range(1, max(max(win), max(los), 1) + 1):
            if not win.get(n) and not los.get(n):
                continue
            trs.append([f"连{n}", bar(win.get(n, 0), "w"), bar(los.get(n, 0), "l")])
        cur_lab = f'当前连{"赢" if cur_t == "w" else "输"}'
        blocks.append(
            f'<div class="rv-col"><h4 class="rv-h4">{C.esc(team.name)}（{len(sts)}场）</h4>'
            f'<p class="rv-sum">{cur_lab}<span class="pct">{cur_n}</span>场'
            f' · 窗口内最长连赢<span class="pct">{max_w}</span>'
            f' · 最长连输<span class="pct">{max_l}</span></p>'
            + C.table(["连续档", "连赢次数", "连输次数"], trs, cls="rv-t rv-streak")
            + "</div>")
    return (C.panel("球队连赢盘/输盘明细", f'<div class="rv-two">{"".join(blocks)}</div>')
            if blocks else "")


def _fixture_panel(m: Match) -> str:
    """未来赛事（详情视图）：两队各自接下来的比赛，日期 / 主客 / 间隔。"""
    fx = (m.extras or {}).get("hc_fixture") or {}
    if not fx:
        return ""
    heads = ["赛事日期", "主队", "", "客队", "间隔"]
    blocks = []
    for side, team in (("home", m.home), ("guest", m.away)):
        got = fx.get(side) or {}
        rows = got.get("rows") or []
        if not rows:
            continue
        trs = []
        for r in rows:
            hv, av = str(r.get("home") or ""), str(r.get("away") or "")
            gap = r.get("interval")
            trs.append([
                f'<span class="rv-dc"><b>{_fx_date(r.get("date"))}</b>'
                f'<i>{C.esc(r.get("league") or "")}</i></span>',
                _rv_team(hv, hv == team.name, "w"),
                '<span class="rv-vsx">vs</span>',
                _rv_team(av, av == team.name, "w"),
                f"{gap}天" if isinstance(gap, int) else "—",
            ])
        blocks.append(
            f'<div class="rv-col"><h4 class="rv-h4">{C.esc(got.get("team") or team.name)}'
            f'（{len(rows)}场）</h4>' + C.table(heads, trs, cls="rv-t") + "</div>")
    return (C.panel("未来赛事", f'<div class="rv-two">{"".join(blocks)}</div>')
            if blocks else "")


def _recent_list_panel(m: Match) -> str:
    """近期战绩（详情视图）：两队各出最近 30 场汇总与逐场表，分全部 / 主场。"""
    rc = (m.extras or {}).get("hc_recent") or {}
    if not rc:
        return ""
    blocks = []
    for side, team in (("home", m.home), ("guest", m.away)):
        got = rc.get(side) or {}
        allv = got.get("all") or {}
        teamv = got.get("team") or {}
        if not allv and not teamv:
            continue
        rows_all = allv.get("rows") or []
        tid = _rv_team_id(rows_all, team.name)
        n = (allv.get("c") or {}).get("n") or len(rows_all)

        def pane(b: dict) -> str:
            rows = b.get("rows") or []
            if not rows:
                return ""
            return _rv_counts(b.get("c")) + C.table(
                _RV_HEAD, _rv_rows(rows, tid, team.name), cls="rv-t")

        body = _hc_tabs(f"rv-{m.match_id}-{side}",
                        [("全部", pane(allv)), ("主场", pane(teamv))],
                        lead=f'<h4 class="rv-h4">{C.esc(team.name)}（{n}场）</h4>')
        if not body:
            continue
        blocks.append(f'<div class="rv-col">{body}</div>')
    return (C.panel("近期战绩", f'<div class="rv-two">{"".join(blocks)}</div>')
            if blocks else "")


def _index_panel(m: Match) -> str:
    """指数分析：让球 / 让球 0 两档，初盘与即时并列，全部时点折叠在后。"""
    ox = (m.extras or {}).get("hc_odds") or {}
    if not ox:
        return ""

    def clock(t: int) -> str:
        try:
            return dt.datetime.fromtimestamp(int(t) / 1000).strftime("%m-%d %H:%M")
        except (TypeError, ValueError, OSError, OverflowError):
            return "—"

    def trs(rows: list[dict], limit: bool) -> list[str]:
        show = rows if not limit or len(rows) <= 2 else [rows[0], rows[-1]]
        out = []
        for i, r in enumerate(show):
            prev = show[i - 1] if i else None
            when = "初" if i == 0 else ("即时" if i == len(show) - 1 else clock(r.get("t")))
            cells = []
            for j, v in enumerate(r.get("o") or []):
                cls = ""
                pv = (prev or {}).get("o") or []
                if j < len(pv) and isinstance(pv[j], (int, float)) \
                        and isinstance(v, (int, float)):
                    cls = ' class="up"' if v > pv[j] else (
                        ' class="down"' if v < pv[j] else "")
                cells.append(f'<td{cls}>{v:.2f}</td>' if isinstance(v, (int, float))
                             else "<td>—</td>")
            out.append(f'<tr><td class="rv-tm">{when}</td>{"".join(cells)}</tr>')
        return out

    def group(label: str, handicap: str, rows: list[dict]) -> str:
        if not rows:
            return ""
        first = trs(rows, True)
        cells = f'<td class="rv-play" rowspan="{len(first)}">{label}<b>{handicap}</b></td>'
        first[0] = first[0].replace("<tr>", f"<tr>{cells}", 1)
        return f'<tbody class="rv-g">{"".join(first)}</tbody>'

    head = ('<thead><tr><th>玩法</th><th>时间</th><th>主胜</th><th>平</th>'
            '<th>客胜</th></tr></thead>')
    groups = (group("让球", str((ox.get("hhda") or {}).get("concede") or ""),
                    (ox.get("hhda") or {}).get("rows") or [])
              + group("让球", str((ox.get("hda") or {}).get("concede") or "0"),
                      (ox.get("hda") or {}).get("rows") or []))
    if not groups:
        return ""
    body = f'<div class="tw"><table class="rv-ix">{head}{groups}</table></div>'
    # 全部时点：初盘到即时的每一次变动
    hist = ""
    for key, label in (("hhda", "让球"), ("hda", "让球")):
        rows = (ox.get(key) or {}).get("rows") or []
        if len(rows) < 2:
            continue
        tr = "".join(trs(rows, False))
        hc = C.esc(str((ox.get(key) or {}).get("concede") or ""))
        hist += f'<tr class="rv-hh"><td colspan="5">{label} {hc}</td></tr>{tr}'
    if hist:
        body += (f'<details class="mt-hist" id="ix-{C.esc(m.match_id)}">'
                 f'<summary>全部时点</summary>'
                 f'<div class="tw"><table class="rv-ix">'
                 f'<thead><tr><th>时间</th><th>主胜</th><th>平</th><th>客胜</th></tr>'
                 f'</thead><tbody>{hist}</tbody></table></div></details>')
    tools = ('<span class="rv-tools">'
             f'<a href="#ix-{C.esc(m.match_id)}">查看变动历史</a>'
             '<a class="rv-bet" href="../bets.html">投注助手</a></span>')
    return (f'<section class="panel panel-ix"><h3>指数分析{tools}</h3>{body}</section>')


def _intel_section(m: Match) -> str:
    """情报（对齐红彩 App）：伤停状态 → 重点关注 → 新闻动态 → 球员情报。"""
    return "".join(p for p in (_injury_panel(m), _analyse_panel(m), _news_intel_panel(m),
                               _lineup_panel(m), _squad_panel(m)) if p)


# 近6 / 近12 / 同主客(主场近6) / 同赛事(同联赛6) 已在「近期战绩」四档里给过，
# 这里只留它没有的口径，同一组数字不在两处出现
_DISH_ROWS = (
    ("home12", "主场近12"),
    ("lg12", "同联赛12"),
    ("home_lg6", "主+联赛6"),
    ("home_lg12", "主+联赛12"),
)


def _seq_html(seq: str) -> str:
    """胜平负序列 → 小方块，红彩给的是 [3,1,0] 转出来的 WDL。"""
    zh = {"W": ("胜", "w"), "D": ("平", "d"), "L": ("负", "l")}
    items = "".join(f'<span class="sq {zh[c][1]}">{zh[c][0]}</span>'
                    for c in str(seq or "") if c in zh)
    return f'<span class="seq">{items}</span>' if items else ""


def _dish_sig(b: dict) -> tuple:
    """一组盘路数据的指纹（胜平负 + 进失），用于跨口径去重。"""
    if not b:
        return ()
    vals = tuple(b.get(k) for k in ("w", "d", "l", "gf", "ga"))
    return vals if any(v is not None for v in vals) else ()


def _dish_panel(m: Match) -> str:
    """盘路走势：近期战绩未覆盖的样本口径，各自的胜平负 / 赢盘率 / 进失 / 走势。"""
    dish = (m.extras or {}).get("hc_dish") or {}
    if not dish:
        return ""
    # 近期战绩四档已展示过的数字，这里按数值指纹跳过，避免同一组数据出现在两处
    shown = set()
    for side in ("home", "away"):
        d = dish.get(side) or {}
        for _, key in _FORM_TABS:
            sig = _dish_sig(d.get(key) or {})
            if sig:
                shown.add(sig)
    bodies = ""
    for side in ("home", "away"):
        d = dish.get(side) or {}
        if not d:
            continue
        team = m.home.name if side == "home" else m.away.name
        rows = ""
        for key, label in _DISH_ROWS:
            b = d.get(key)
            sig = _dish_sig(b or {})
            if not sig or sig in shown:
                continue
            shown.add(sig)
            rows += (
                f'<tr><td>{C.esc(label)}</td>'
                f'<td>{b.get("w")}胜{b.get("d")}平{b.get("l")}负</td>'
                f'<td>{_pct_or(b.get("win_rate"))}</td>'
                f'<td>{_pct_or(b.get("plate_rate"))}</td>'
                f'<td>{b.get("gf")}:{b.get("ga")}</td>'
                f'<td class="seq-cell">{_seq_html(str(b.get("seq") or ""))}</td></tr>'
            )
        if not rows:
            continue
        bodies += (f'<tbody><tr class="dish-hd"><td colspan="6">{C.esc(team)}</td></tr>'
                   f'{rows}</tbody>')
    if not bodies:
        return ""
    head = ('<thead><tr><th>样本</th><th>胜平负</th><th>胜率</th><th>赢盘率</th>'
            '<th>进/失</th><th>走势</th></tr></thead>')
    return C.panel(
        "盘路走势",
        f'<div class="tw"><table class="dish-t">{head}{bodies}</table></div>',
    )


def _bars_block(m: Match, kind: str) -> str:
    """一个时段口径的双柱图（kind=scored 进球 / conceded 丢球），橙=主队 蓝=客队。"""
    gd = (m.extras or {}).get("hc_goal_dist") or {}
    hs = (gd.get("home") or {}).get(kind) or []
    as_ = (gd.get("away") or {}).get(kind) or []
    if not hs and not as_:
        return ""
    n = max(len(hs), len(as_))
    bands: list[tuple[str, object, object]] = []
    vals: list[float] = []
    for i in range(n):
        a = hs[i] if i < len(hs) else {}
        b = as_[i] if i < len(as_) else {}
        lo = a.get("from", b.get("from", ""))
        hi = a.get("to", b.get("to", ""))
        bands.append((f"{lo}-{hi}", a.get("pct"), b.get("pct")))
        for v in (a.get("pct"), b.get("pct")):
            if isinstance(v, (int, float)):
                vals.append(float(v))
    maxv = max(vals) if vals else 0.0

    def bar(cls: str, v) -> str:
        p = float(v) if isinstance(v, (int, float)) else 0.0
        # 满分只到 86%，给柱顶的数值标签留出空间
        h = round(p / maxv * 86, 1) if maxv > 0 else 0.0
        text = f'<span class="pct flat">{p:g}%</span>' if isinstance(v, (int, float)) else "—"
        return (f'<div class="bh {cls}" style="--h:{h}%">'
                f'<b>{text}</b><i style="height:{h}%"></i></div>')

    cells = "".join(f'<div class="bg">{bar("h", hp)}{bar("a", ap)}</div>'
                    for _, hp, ap in bands)
    axis = "".join(f"<span>{C.esc(label)}′</span>" for label, _, _ in bands)
    legend = (f'<p class="panel-hint hc-dist-lg"><span class="lg h"></span>{C.esc(m.home.name)}'
              f'<span class="lg a"></span>{C.esc(m.away.name)}</p>')
    # 折线对比：同一批时段占比，两队走势叠一张图（悬浮复用 _IV_JS）
    band_html = ""
    if n >= 2:
        hpv = [float(b[1]) if isinstance(b[1], (int, float)) else 0.0 for b in bands]
        apv = [float(b[2]) if isinstance(b[2], (int, float)) else 0.0 for b in bands]
        labs = [f"{b[0]}′" for b in bands]
        hinfo = [f"占比 {v:g}%" for v in hpv]
        ainfo = [f"占比 {v:g}%" for v in apv]
        wide = C.momentum_svg(labs, hpv, apv, m.home.name, m.away.name,
                              w=1000, h=230, home_info=hinfo, away_info=ainfo,
                              aria="各时段占比折线对比")
        narrow = C.momentum_svg(labs, hpv, apv, m.home.name, m.away.name,
                                w=560, h=200, home_info=hinfo, away_info=ainfo,
                                aria="各时段占比折线对比")
        band_html = ('<div class="insight-viz">'
                     f'<div class="chart-wide">{wide}</div>'
                     f'<div class="chart-narrow">{narrow}</div>'
                     '<div class="iv-tip" hidden></div></div>')
    return (legend + f'<div class="hc-bars hc-dist">{cells}</div><div class="hc-axis">{axis}</div>'
            + band_html)


def _goaldist_panel(m: Match) -> str:
    """进球时段分布（红彩各 15 分钟段占比，双柱并排）。"""
    body = _bars_block(m, "scored")
    return C.panel("进球时段分布", body) if body else ""


def _conceded_panel(m: Match) -> str:
    """丢球时段分布（与进球时段同结构，对照看防线在哪个时段松）。"""
    body = _bars_block(m, "conceded")
    return C.panel("丢球时段分布", body) if body else ""


_HL_NUM = __import__("re").compile(r"(\d+(?:\.\d+)?(?:%|场|球|个|连胜|连败)?)")


def _focus_line(text: str) -> str:
    """重点关注短句：数字与百分号标红，贴合红彩 App 的呈现。"""
    esc = C.esc(text)
    # 百分比必须走 pct 类，避免裸百分比红线
    esc = __import__("re").sub(
        r"(\d+(?:\.\d+)?)%", lambda m: f'<span class="pct hl-num">{m.group(1)}%</span>', esc)
    return esc


def _analyse_panel(m: Match) -> str:
    """重点关注：红彩 analyse 短句，队徽 + 队名分组，每队一组要点。"""
    ana = (m.extras or {}).get("hc_analyse") or {}
    if not ana:
        return ""
    blocks = ""
    for key, team in (("home", m.home), ("guest", m.away)):
        rows = ana.get(key) or []
        if not rows:
            continue
        lis = "".join(f"<li>{_focus_line(x)}</li>" for x in rows)
        blocks += (
            '<div class="fc-team">'
            f'<h3>{C.crest_img(team, cls="crest", pre="../")}{C.esc(team.name)}</h3>'
            f'<ul>{lis}</ul></div>'
        )
    if not blocks:
        return ""
    return C.panel("重点关注", f'<div class="focus-list">{blocks}</div>')


_DIRS = (("home", "主胜"), ("draw", "平局"), ("away", "客胜"))
_GOAL_BANDS = ((0, 1, "0–1 球"), (2, 3, "2–3 球"), (4, 99, "4 球以上"))


def _goal_bands(lh: float, la: float) -> list[tuple[str, float]]:
    """双方预期进球 → 总进球三档概率（两个独立计数的联合分布）。"""

    def pmf(k: int, mu: float) -> float:
        return math.exp(-mu) * mu ** k / math.factorial(k)

    joint: dict[int, float] = {}
    for i in range(13):
        for j in range(13):
            joint[i + j] = joint.get(i + j, 0.0) + pmf(i, lh) * pmf(j, la)
    tot = sum(joint.values()) or 1.0
    return [
        (lab, sum(v for k, v in joint.items() if lo <= k <= hi) / tot)
        for lo, hi, lab in _GOAL_BANDS
    ]


def _mkt_probs(m: Match) -> dict[str, float] | None:
    """市场三方向概率：与赔率面板同取值顺序（时序最新 → 全玩法胜平负 → 基础赔率）。"""
    cand: list[dict] = []
    tk = (m.extras or {}).get("odds_ticks") or []
    if tk:
        cand.append(tk[-1] or {})
    of = (m.extras or {}).get("odds_full") or {}
    if of.get("spf"):
        cand.append(of["spf"] or {})
    if m.odds:
        cand.append({"胜": m.odds.home, "平": m.odds.draw, "负": m.odds.away})
    for c in cand:
        h, d, a = _tick_num(c.get("胜")), _tick_num(c.get("平")), _tick_num(c.get("负"))
        if h and d and a:
            tot = 1 / h + 1 / d + 1 / a
            return {"home": 1 / h / tot, "draw": 1 / d / tot, "away": 1 / a / tot}
    return None


def _model_panel(m: Match) -> str:
    """模型视角：总进球分布 / 三方向最可能比分 / 模型与市场 / 冷门评估。

    四块都取自模型快照 extras，缺哪块就不画哪块：
      lam_*      双方预期进球 → 主客占比与三档总进球概率
      quad_top   三个方向各自最可能比分
      prob_*     模型 1X2 概率，与去水后的市场概率并排看分歧
      upset_*    市场首选翻车概率与档位
    """
    ex = m.extras or {}
    lh, la, lt = ex.get("lam_home"), ex.get("lam_away"), ex.get("lam_total")
    probs = {
        "home": ex.get("prob_home"),
        "draw": ex.get("prob_draw"),
        "away": ex.get("prob_away"),
    }
    quad = ex.get("quad_top") or {}
    parts: list[str] = []

    # ① 预期进球：合计数 + 主客占比条 + 三档总进球概率
    if isinstance(lh, (int, float)) and isinstance(la, (int, float)) and (lh + la) > 0:
        total = lt if isinstance(lt, (int, float)) else lh + la
        share = lh / (lh + la)
        bands = "".join(
            f'<div class="mv-band"><span class="mv-band-l">{lab}</span>'
            f'<span class="bar-track"><i class="bar-fill b{i}"'
            f' style="width:{v * 100:.1f}%"></i></span>'
            f'<b class="pct">{v * 100:.1f}%</b></div>'
            for i, (lab, v) in enumerate(_goal_bands(float(lh), float(la)))
        )
        parts.append(
            '<div class="mv-block">'
            f'<div class="mv-goal"><span class="mv-goal-n">{total:.2f}<em>球</em></span>'
            '<span class="mv-goal-l">预期总进球</span></div>'
            '<div class="mv-stack">'
            f'<i class="h" style="width:{share * 100:.1f}%"></i>'
            f'<i class="a" style="width:{(1 - share) * 100:.1f}%"></i></div>'
            '<div class="mv-legend">'
            f'<span><b>{C.esc(m.home.name)}</b> {lh:.2f}</span>'
            f'<span><b>{C.esc(m.away.name)}</b> {la:.2f}</span></div>'
            f'<div class="mv-bands">{bands}</div></div>'
        )

    # ② 三方向最可能比分：每格 = 方向 / 比分 / 该比分概率 / 该方向概率
    cells = []
    for key, lab in _DIRS:
        q = quad.get(key)
        if not (isinstance(q, dict) and q.get("score")):
            continue
        dp = probs.get(key)
        sub = (
            f'<span class="mv-q-d">方向 <span class="pct">{dp:.1f}%</span></span>'
            if isinstance(dp, (int, float)) else ""
        )
        cells.append(
            f'<div class="mv-q"><span class="mv-q-lab">{lab}</span>'
            f'<span class="mv-q-score">{C.esc(str(q["score"]).replace(":", "-"))}</span>'
            f'<span class="pct mv-q-p">{q.get("prob", 0):g}%</span>{sub}</div>'
        )
    if cells:
        parts.append(
            '<div class="mv-block"><h4>三方向最可能比分</h4>'
            f'<div class="mv-quad">{"".join(cells)}</div></div>'
        )

    # ③ 模型与市场：同一方向的模型概率与去水市场概率并排
    imp = _mkt_probs(m)
    if imp and all(isinstance(probs[k], (int, float)) for k, _ in _DIRS):
        cells = "".join(
            f'<div class="mv-mk-c"><span class="mv-mk-l">{lab}</span>'
            f'<span class="mv-mk-v"><span class="pct">{probs[key]:.1f}%</span>'
            f'<em>模型</em></span>'
            f'<span class="mv-mk-v m"><span class="pct">{imp[key] * 100:.1f}%</span>'
            f'<em>市场</em></span></div>'
            for key, lab in _DIRS
        )
        parts.append(
            '<div class="mv-block"><h4>模型与市场</h4>'
            f'<div class="mv-mkt3">{cells}</div></div>'
        )

    # ④ 冷门评估：三档刻度 + 指针（<40 低 / 40–52 中 / ≥52 高，轴到 80%）
    if isinstance(ex.get("upset_prob"), (int, float)):
        up = float(ex["upset_prob"])
        pos = min(max(up / 80 * 100, 0.0), 100.0)
        parts.append(
            '<div class="mv-block">'
            '<div class="mv-up-h"><span class="mv-t">冷门评估</span>'
            f'<b>{C.esc(str(ex.get("upset_level") or "—"))}</b>'
            f'<span class="pct">{up:g}%</span></div>'
            '<div class="mv-scale"><i class="s1"></i><i class="s2"></i><i class="s3"></i>'
            f'<em style="width:2px;left:{pos:.1f}%"></em></div>'
            '<div class="mv-scale-l"><span>低</span><span>中</span><span>高</span></div>'
            "</div>"
        )

    body = "".join(parts) or (
        '<p class="panel-empty">模型过程数据尚未接入，框架已预留。</p>'
    )
    return C.panel("模型视角", body)


def _main_pick_block(m: Match) -> str:
    """一句话主推 + 方向评级。缺 main_pick 就整块不出现。"""
    if not m.main_pick:
        return ""
    tag = ""
    top = (m.forecasts_of("direction") or [None])[0]
    if top:
        tag = C.grade_tag(top.prob, m.confidence)
    return C.main_pick_bar(
        m.main_pick,
        tag=tag,
        hit=m.result.direction_hit if (m.result and m.result.full_score) else None,
    )


def _risk_panel(m: Match) -> str:
    r = m.risk
    if not r:
        return ""
    body = C.risk_note(r.level, r.note, r.factors)
    if not body:
        return ""
    if r.hit is not None:
        body += f'<p class="panel-hint">赛后核验：{"风险已兑现" if r.hit else "风险未兑现"}</p>'
    return C.panel("风险", body)


def _reference_panel(m: Match) -> str:
    """第三方对照。只在有对照数据时出现，且强制署名。"""
    ref = m.reference
    if not ref or not ref.items:
        return ""
    ours = {k: (v.label if v else "—") for k, v in m.headline.items()}
    titles = {"direction": "方向", "score": "比分", "goals": "进球", "htft": "半全场"}
    rows = []
    for it in ref.items:
        if it.kind not in titles:
            continue
        mark = ""
        if it.hit is True:
            mark = ' <span class="hit hit-y">中</span>'
        elif it.hit is False:
            mark = ' <span class="hit hit-n">未中</span>'
        rows.append((titles[it.kind], C.esc(ours.get(it.kind, "—")), C.esc(it.label) + mark))
    body = C.reference_table(rows, source=ref.source, url=ref.url, license_=ref.license)
    return C.panel("外部对照", body) if body else ""


def _settled_panel(m: Match) -> str:
    """赛后结算：只出赛果与四维命中，无指纹、无生成时间、无来源链接。

    「留档核验」整块已移除 —— 哈希指纹属于内部自证，不进公开页。
    """
    r = m.result
    if not (r and r.full_score):
        return ""
    marks = []
    for lab, v in (("方向", r.direction_hit), ("比分", r.score_hit),
                   ("进球", r.goals_hit), ("半全", r.htft_hit)):
        if v is None:
            continue
        cls = "hit-y" if v else "hit-n"
        marks.append(f'{C.esc(lab)} <span class="hit {cls}">{"中" if v else "未中"}</span>')
    body = (
        f'<p class="sub" style="margin:0">半场 {C.esc(r.half_score or "—")} · 全场 '
        f"<strong>{C.esc(r.full_score)}</strong></p>"
        + (f'<p class="panel-hint" style="margin-top:6px">{"　".join(marks)}</p>' if marks else "")
    )
    return C.panel("赛后结算", body)



# ESPN 事件类型 → 中文标签 + 图标类（FotMob 事件行：球员名 + 事件类型小标 + 分钟）
_MD_EV = {
    "goal":            ("进球", "goal"),
    "goal---header":   ("头球破门", "goal"),
    "goal---volley":   ("凌空破门", "goal"),
    "goal---free-kick": ("任意球破门", "goal"),
    "own-goal":        ("乌龙球", "goal"),
    "penalty---scored": ("点球命中", "goal"),
    "penalty---saved": ("点球被扑", "other"),
    "penalty---missed": ("点球罚失", "other"),
    "penalty---hit-woodwork": ("点球中框", "other"),
    "yellow-card":     ("黄牌", "yellow"),
    "red-card":        ("红牌", "red"),
    "substitution":    ("换人", "sub"),
}
# 流程/延误类非实质事件：目标站事件列表不展示，渲染时过滤（数据仍保留在 JSON）
_MD_EV_SKIP = {
    "start-delay", "end-delay", "kickoff", "halftime", "start-2nd-half",
    "end-regular-time", "start-shootout", "end-match", "whistle",
}


def _md_ev_meta(e: dict) -> tuple[str, str]:
    """从 ESPN 事件取 (中文标签, 图标类)。先按 type_key 精确匹配，再按原文兜底。"""
    key = str(e.get("type_key") or "").lower()
    if key in _MD_EV:
        return _MD_EV[key]
    typ = str(e.get("type") or "")
    tl = typ.lower()
    if key in _MD_EV_SKIP or any(
        s in tl for s in ("delay", "kickoff", "halftime", "2nd half",
                          "regular time", "shootout", "end match", "whistle")
    ):
        return ("", "skip")
    if "goal" in tl:
        return ("进球", "goal")
    if "yellow" in tl:
        return ("黄牌", "yellow")
    if "red" in tl:
        return ("红牌", "red")
    if "substitut" in tl:
        return ("换人", "sub")
    if "half" in tl or "whistle" in tl or "kickoff" in tl:
        return (typ, "other")
    return (typ, "other")


def _fm_data(m: Match) -> dict:
    """取本场 FotMob 官方数据（ESPN 无源字段），无则返回空 dict。"""
    return m.extras.get("fotmob") or {}


def _team_color(fm: dict, side: str, default: str) -> str:
    return str((fm.get("teams") or {}).get(side, {}).get("color") or default)


def _detail_key_stats(det: dict, m: Match) -> str:
    """FotMob「重点数据」1:1：控球率大对比条 + 三行数值胶囊。

    数据源优先 FotMob 官方（xG / 对方禁区触球为 FotMob 专有，ESPN 无），
    未采集到时回退 ESPN 统计并留「—」，不臆造。对比条左右与球队配色按
    FotMob teamColor（如赫尔城橙 #ED8B00 / 热刺深蓝 #132257）。
    """
    by = {str(s.get("label")): s for s in (det.get("stats") or [])}
    fm = _fm_data(m)
    top = fm.get("top_stats") or {}

    def pair(lab: str) -> tuple[str, str]:
        s = by.get(lab)
        return (str(s.get("home") or ""), str(s.get("away") or "")) if s else ("", "")

    def num(x: str) -> float:
        try:
            return float(x or 0)
        except ValueError:
            return 0.0

    # 控球率：FotMob 主队在左、客队在右；左主队色 / 右客队色
    pos = top.get("BallPossesion") or [pair("控球率")[0], pair("控球率")[1]]
    ph, pa = num(str(pos[0]) if len(pos) > 0 else ""), num(str(pos[1]) if len(pos) > 1 else "")
    tot = ph + pa
    hp = (ph / tot * 100) if tot else 50.0
    ap = 100.0 - hp
    hc = _team_color(fm, "home", "#1e3a6d")
    ac = _team_color(fm, "away", "#f59e0b")
    possession = (
        '<div class="kposs"><div class="kposs-bar">'
        f'<span class="kposs-seg home" style="width:{hp:.1f}%;background:{hc}">{hp:.0f}%</span>'
        f'<span class="kposs-seg away" style="width:{ap:.1f}%;background:{ac}">{ap:.0f}%</span>'
        '</div></div>')

    sh, sa = pair("射门次数") if "射门次数" in by else pair("射门")
    xg = top.get("expected_goals") or []
    xh, xa = (str(xg[0]), str(xg[1])) if len(xg) >= 2 else ("", "")
    bt = top.get("touches_opp_box") or []
    bh, ba = (str(bt[0]), str(bt[1])) if len(bt) >= 2 else ("", "")

    def row(lab: str, hv: str, av: str, hi: str = "away") -> str:
        pill = ac if hi == "away" else hc
        return ('<div class="kstat-row">'
                f'<span class="kr-v h">{C.esc(hv) or "—"}</span>'
                f'<span class="kr-lab">{C.esc(lab)}</span>'
                f'<span class="kr-v a"><b style="background:{pill}">{C.esc(av) or "—"}</b></span></div>')

    rows = (row("预期进球(xG)", xh, xa)
            + row("射门次数", sh, sa)
            + row("对方禁区内触球", bh, ba))
    return ('<div class="md-sub-hd">重点数据</div>'
            '<div class="kposs-lab">控球率</div>'
            + possession + rows)


def _detail_momentum(det: dict, m: Match) -> str:
    """FotMob「比赛势头」代码级 1:1：用 recharts AreaChart 渲染。

    目标站前端用 recharts（DOM 为 <g class="recharts-layer recharts-area">、
    <path class="recharts-curve recharts-area-area"> 等），这里同样引入本地 vendored
    的 React+recharts，把真实 momentum 数据注入容器，由 recharts 在浏览器渲染出
    与目标站一致的 DOM/CSS，而非手写 SVG 仿形状。

    数据：FotMob 官方逐分钟 momentum（content.momentum.main.data）优先；
    未采集到时用 ESPN 事件密度近似，并明确标注。
    主队深蓝向下 / 客队橙向上，中线 y=0，半场 x=45 虚线，进球/牌事件图标。
    """
    fm = _fm_data(m)
    points = fm.get("momentum") or []
    src = "FotMob"
    if points:
        seq = []
        for p in points:
            try:
                mi = float(p.get("minute"))
                va = float(p.get("value"))
            except (ValueError, TypeError):
                continue
            seq.append([round(mi, 1), va])
    else:
        # ESPN 事件密度近似（回退）：逐分钟事件权重，正=主队、负=客队
        src = "ESPN事件密度"
        events = det.get("events") or []
        home_en = str((det.get("espn_teams") or {}).get("home") or "")
        n = 91
        raw = [0.0] * n
        for e in events:
            label, ecls = _md_ev_meta(e)
            if ecls in ("skip", ""):
                continue
            mm = re.search(r"(\d+)", str(e.get("minute") or ""))
            if not mm:
                continue
            i = min(n - 1, int(mm.group(1)))
            side_h = (str(e.get("team") or "") == home_en or
                      str(e.get("team") or "") == m.home.name)
            raw[i] += (1.0 if side_h else -1.0)
        seq = []
        for i, v in enumerate(raw):
            if v:
                seq.append([float(i), v * 40.0])

    # 事件图标与 tooltip 全部由真实进球事件驱动：分钟 / 类型 / 进球后比分 / 球员 / 头像。
    # 目标站势头图只标进球（含乌龙球），不标黄/红牌。
    marks = []
    for e in (fm.get("events") or []):
        typ = str(e.get("type") or "")
        mm = re.search(r"(\d+)", str(e.get("minute") or ""))
        if not mm or typ != "Goal":
            continue
        mi = min(90.0, float(mm.group(1)))
        own = bool(e.get("own_goal"))
        sh, sa = e.get("new_home"), e.get("new_away")
        if sh is None or sa is None:
            sh, sa = e.get("home_score"), e.get("away_score")
        marks.append({
            "m": round(mi, 1),
            "kind": "own" if own else "goal",
            "title": ("乌龙球" if own else "进球") + f" ({C.esc(str(sh))} - {C.esc(str(sa))})",
            "player": str(e.get("player") or ""),
            "img": str(e.get("player_img") or ""),
        })

    payload = {"data": seq, "marks": marks,
               "home": m.home.name, "away": m.away.name, "src": src,
               "hc": _team_color(fm, "home", "#1e3a6d"),
               "ac": _team_color(fm, "away", "#f59e0b")}
    # 图例色块与面积同源：用真实队色 hc/ac（向上=主队色 / 向下=客队色），
    # 不再写死“主=深蓝/客=橙”，避免如赫尔城(橙) vs 热刺(深蓝) 这类场次图例标反。
    hc = C.esc(str(payload["hc"]))
    ac = C.esc(str(payload["ac"]))
    return (
        '<div class="md-sub-hd mm-title">比赛势头</div>'
        '<div class="mm-chart" data-mm=\'' + C.esc(json.dumps(payload, ensure_ascii=False))
        + '\'></div>'
        f'<div class="mm-legend">'
        f'<span class="h" style="--mm-c:{hc}">· {C.esc(m.home.name)}</span>'
        f'<span class="a" style="--mm-c:{ac}">· {C.esc(m.away.name)}</span>'
        f'</div>')


# 目标站事件图标 SVG（取自 FotMob 前端 DOM，代码级一致）
_FM_GOAL_ICON = ('<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14">'
    '<circle cx="7" cy="7" r="6" fill="none" stroke="#333" stroke-width="1.2"/>'
    '<path d="M7 3.6l2.1 1.5-.8 2.5H5.7l-.8-2.5z" fill="#333"/></svg>')
_FM_SUB_IN_ICON = ('<svg aria-hidden="true" width="12" height="12" viewBox="0 0 12 12" fill="none">'
    '<path d="M6 10V2M3 5l3-3 3 3" stroke="currentColor" stroke-width="1.6" '
    'stroke-linecap="round" stroke-linejoin="round"/></svg>')
_FM_YELLOW_ICON = '<span class="card-pill yellow"></span>'
_FM_RED_ICON = '<span class="card-pill red"></span>'


def _clean_assist(text: str) -> str:
    """助攻文本清洗：保留球员名，去掉 'with a through ball' 等方式描述。"""
    text = str(text or "").strip()
    text = re.sub(r"^assist(ed)? by\s+", "", text, flags=re.I)
    text = re.split(r"\s+with\s+|\s+following\s+|\s+after\s+", text)[0].strip()
    return text.rstrip(".,")


def _fm_events_rows(m: Match, hc: str, ac: str) -> list[str]:
    """FotMob 事件面板代码级 1:1：中轴分钟胶囊，主队事件在左（右对齐）、
    客队事件在右（左对齐）。进球带进球后比分+助攻副文本，换人带上场/下场
    双人（球队色），牌带图标+原因。全部取自 FotMob 官方真实字段。
    """
    fm = _fm_data(m)
    events = fm.get("events") or []
    rows: list[str] = []
    gh = ga = 0
    extra_seen: set[str] = set()
    for e in events:
        typ = str(e.get("type") or "")
        raw_min = str(e.get("minute") or "")
        mmin = re.search(r"(\d+)", raw_min)
        minute = mmin.group(1) if mmin else raw_min
        is_h = bool(e.get("is_home"))
        side = "h" if is_h else "a"
        # 补时标记
        ex = re.search(r"\+(\d+)", raw_min)
        if ex:
            tag = ex.group(1)
            if tag not in extra_seen:
                extra_seen.add(tag)
                rows.append(f'<li class="md-ev-split md-ev-extra">+{tag} 分钟补时</li>')
        if typ == "Half":
            rows.append(f'<li class="md-ev-split md-ev-half">半场 {gh} - {ga}</li>')
            continue
        if typ == "FullTime":
            rows.append(f'<li class="md-ev-split md-ev-half">全场 {gh} - {ga}</li>')
            continue

        ecls, label = "", ""
        main_html = ""
        sub_html = ""
        if typ == "Goal":
            # 进球后比分：优先采集的 new_home/new_away，回退本地累计
            nh, na = e.get("new_home"), e.get("new_away")
            if nh is not None and na is not None:
                gh, ga = int(nh), int(na)
            elif is_h:
                gh += 1
            else:
                ga += 1
            own = bool(e.get("own_goal"))
            ecls = "goal"
            label = "乌龙球" if own else "进球"
            pname = e.get("short") or str(e.get("player") or "").split()[-1]
            main_html = C.esc(pname) + f' <span class="md-ev-score">({gh} - {ga})</span>'
            assist = _clean_assist(e.get("assist") or "")
            if assist and not own:
                sub_html = f'<span class="md-ev-assist">{C.esc(assist)}的助攻</span>'
        elif typ == "Card":
            card = str(e.get("card") or "")
            ecls = "red" if card in ("Red", "RedYellow") else "yellow"
            label = "红牌" if ecls == "red" else "黄牌"
            pname = e.get("short") or str(e.get("player") or "").split()[-1]
            main_html = C.esc(pname)
            reason = str(e.get("card_reason") or "").strip()
            sub_html = f'<span class="md-ev-assist">{C.esc(reason)}</span>' if reason else ""
        elif typ == "Substitution":
            ecls, label = "sub", "换人"
            swap = e.get("swap") or []
            if len(swap) >= 2:
                inn, out = swap[0], swap[1]
                inn_n = str(inn.get("name") or "").split()[-1]
                out_n = str(out.get("name") or "").split()[-1]
                main_html = (
                    f'<span class="md-ev-sub-in" style="color:{hc if is_h else ac}">'
                    f'↑ {C.esc(inn_n)}</span>'
                    f'<span class="md-ev-sub-arrow">⇄</span>'
                    f'<span class="md-ev-sub-out">↓ {C.esc(out_n)}</span>')
            else:
                main_html = C.esc(str((swap[0].get("name") if swap else e.get("player")) or "").split()[-1]) or "—"
        else:
            continue

        # 目标站语义 class（取自 FotMob 前端 emotion 组件名，代码级对齐）
        if ecls == "goal":
            # 进球：足球SVG + 绿色进球后比分 + 助攻副文本(SecondaryText)
            score_bits = ""
            nh, na = e.get("new_home"), e.get("new_away")
            if nh is not None and na is not None:
                score_bits = (f' <span class="GoalStringCSS">('
                    f'<span class="GoalScoreNumber">{int(nh)}</span> - '
                    f'<span class="GoalScoreNumber">{int(na)}</span>)</span>')
            icon = _FM_GOAL_ICON
            inner = ('<span class="NameAndSubheader">'
                     f'<span>{C.esc(e.get("short") or str(e.get("player") or "").split()[-1])}{score_bits}</span>'
                     + (f'<span class="SecondaryText">{C.esc(_clean_assist(e.get("assist") or ""))}</span>'
                        if e.get("assist") and not e.get("own_goal") else "")
                     + "</span>")
            content = (f'<span class="EventItemCSS {side}">'
                       f'<span class="GoalIconWrapper">{icon}</span>{inner}</span>')
        elif ecls == "sub":
            swap = e.get("swap") or []
            inn_n = str((swap[0] if swap else {}).get("name") or "").split()[-1]
            out_n = str((swap[1] if len(swap) > 1 else {}).get("name") or "").split()[-1]
            content = (f'<span class="EventItemCSS {side}"><span class="SubInOutContainer">'
                       f'<span class="SubIn">{C.esc(inn_n)}</span>'
                       f'<span class="SubOut">{_FM_SUB_IN_ICON}{C.esc(out_n)}</span>'
                       '</span></span>')
        else:  # Card
            card_cls = "yellow" if ecls == "yellow" else "red"
            icon = _FM_YELLOW_ICON if ecls == "yellow" else _FM_RED_ICON
            reason = str(e.get("card_reason") or "").strip()
            content = (f'<span class="EventItemCSS {side}"><span class="NameAndSubheader">'
                       f'<span>{C.esc(e.get("short") or str(e.get("player") or "").split()[-1])}</span>'
                       + (f'<span class="SubText">{C.esc(reason)}</span>' if reason else "")
                       + f'</span><span class="CardIcon {card_cls}">{icon}</span></span>')
        # 中轴分钟胶囊：EventTimeWrapper > EventTimeMain（目标站 32px 灰底）
        minute_cell = (f'<span class="EventTimeWrapper"><span class="EventTimeMain">'
                       f'{C.esc(minute)}</span></span>')
        # MatchEventItemWrapper：grid 1fr auto 1fr，主队左/客队右，空侧占位
        left = content if is_h else '<span class="EventItemCSS h ph"></span>'
        right = '<span class="EventItemCSS a ph"></span>' if is_h else content
        rows.append('<li class="MatchEventItemWrapper">'
                    '<span class="EventContainer">' + left + minute_cell + right
                    + '</span></li>')
    return rows


def _detail_timeline_panel(det: dict, m: Match) -> str:
    """FotMob 实况页 1:1：比赛势头 + 重点数据 + 事件列表。
    事件优先 FotMob 官方（换人双人/比分精确），回退 ESPN；均为真实赛后数据。"""
    fm = _fm_data(m)
    hc = _team_color(fm, "home", "#1e3a6d")
    ac = _team_color(fm, "away", "#f59e0b")
    if fm.get("events"):
        rows = _fm_events_rows(m, hc, ac)
    else:
        events = det.get("events") or []
        if not events:
            return ""
        en2cn: dict[str, str] = {}
        for side, cn in (("home", m.home.name), ("away", m.away.name)):
            en = str((det.get("espn_teams") or {}).get(side) or "")
            if en:
                en2cn[en] = cn
        home_en = str((det.get("espn_teams") or {}).get("home") or "")

        def side_of(team: str) -> str:
            return "h" if team == home_en or team == en2cn.get("home") else "a"

        score_inline: dict[int, str] = {}
        gh, ga = 0, 0
        for i, e in enumerate(events):
            if e.get("scoring"):
                if side_of(str(e.get("team") or "")) == "h":
                    gh += 1
                else:
                    ga += 1
            if e.get("type_key") in ("goal", "goal---header", "goal---volley",
                                     "goal---free-kick", "own-goal", "penalty---scored"):
                score_inline[i] = f"({gh} - {ga})"

        rows = []
        gh = ga = 0
        extra_seen: set[str] = set()
        halftime_done = False
        ignored_goals = {"goal", "goal---header", "goal---volley",
                         "goal---free-kick", "own-goal", "penalty---scored"}
        for i, e in enumerate(events):
            key = str(e.get("type_key") or "")
            label, ecls = _md_ev_meta(e)
            minute = str(e.get("minute") or "")
            ex = re.search(r"\+(\d+)", minute)
            if ex:
                tag = ("1h" if i < 40 else "2h") + ex.group(1)
                if tag not in extra_seen:
                    extra_seen.add(tag)
                    rows.append(f'<li class="md-ev-split md-ev-extra">+{ex.group(1)} 分钟补时</li>')
            if key == "halftime" and not halftime_done:
                halftime_done = True
                rows.append(f'<li class="md-ev-split md-ev-half">半场 {gh} - {ga}</li>')
            if ecls == "skip":
                continue
            if e.get("scoring"):
                if side_of(str(e.get("team") or "")) == "h":
                    gh += 1
                else:
                    ga += 1
            player = str(e.get("player") or "")
            text = str(e.get("text") or "")
            if not player:
                player = re.sub(r"\s*\(.*?\).*$", "", text).strip()
            for en, cn in en2cn.items():
                player = player.replace(en, cn)
            score = score_inline.get(i, "")
            name_html = C.esc(player or "—") + (f' <span class="md-ev2-score">{score}</span>' if score else "")
            icon = ('<span class="md-ev-ico ' + ecls + '"></span>') if ecls in ignored_goals or ecls in ("yellow", "red", "sub") else ""
            rows.append(
                '<li class="md-ev2">'
                '<span class="md-ev2-mid">'
                '<span class="md-ev2-name-line">' + name_html + icon + '</span>'
                + f'<span class="md-ev2-type {ecls}">{C.esc(label)}</span></span>'
                + f'<span class="md-ev2-min">{C.esc(minute)}</span>'
                + '</li>')

    src = "FotMob 官方" if fm.get("events") else "ESPN"
    top = ('<div class="md-live-card"><div class="md-live-cols">'
           '<div class="md-live-col">' + _detail_momentum(det, m) + '</div>'
           '<div class="md-live-col">' + _detail_key_stats(det, m) + '</div>'
           '</div><a class="kstat-all" href="#tabpane-' + str(m.match_id)
           + '-技术统计">所有统计</a></div>')
    # 目标 FotMob：势头+重点数据 与 事件 是两块平级独立卡片，没有「比赛实况」
    # 统一外层标题框，也没有灰色 hint 行。这里直接返回两个顶层块，交给
    # matchPanes.ts 拆成两个独立 PaneNode，避免多包一层框架让内容显小。
    events_card = ('<div class="md-events-card"><div class="md-sub-hd md-events-hd">事件</div>'
                   f'<ul class="md-timeline2">{"".join(rows)}</ul></div>')
    return top + events_card


# ESPN 位置缩写 → 球场分层（0 门将 / 1 后卫 / 2 中场 / 3 前锋）
_MD_ROW = {
    "G": 0, "GK": 0,
    "CB": 1, "CD": 1, "CD-L": 1, "CD-R": 1, "LB": 1, "RB": 1,
    "LWB": 1, "RWB": 1, "SW": 1,
    "DM": 2, "CM": 2, "CM-L": 2, "CM-R": 2, "LM": 2, "RM": 2, "AM": 2,
    "F": 3, "CF": 3, "CF-L": 3, "CF-R": 3, "LF": 3, "RF": 3,
    "ST": 3, "LW": 3, "RW": 3,
}
# 分层纵向锚点（%）：门将最底、前锋最顶（对手半场在上）
_MD_ROW_Y = {0: 88, 1: 68, 2: 46, 3: 24}


def _md_short_name(name: str) -> str:
    """球员显示名：FotMob 用「号码 + 姓氏」，这里取英文名最后一段。"""
    name = str(name or "").strip()
    if not name:
        return ""
    parts = name.split()
    return parts[-1] if len(parts) > 1 else name


def _md_field_half(lineup: list[dict], is_home: bool, sub_min: dict[str, str]) -> str:
    """单侧首发 → 整块横向球场的一个半场节点集（目标图3）。

    站位映射：门将最靠本方底线、前锋最靠中线；层内按 left→right 分布。
    主队占左半场（x: 7%→45%），客队占右半场（x: 93%→55%）。
    """
    starters = [p for p in lineup if p.get("starter")]
    if not starters:
        return ""
    rows: dict[int, list[dict]] = {0: [], 1: [], 2: [], 3: []}
    for p in starters:
        pos = str(p.get("pos") or "")
        row = _MD_ROW.get(pos)
        if row is None:
            try:
                fp = int(p.get("place") or 99)
            except (ValueError, TypeError):
                fp = 99
            row = 0 if fp == 1 else (1 if fp <= 5 else (2 if fp <= 8 else 3))
        rows[row].append(p)

    def _lr(p: dict) -> int:
        pos = str(p.get("pos") or "")
        return 0 if "L" in pos else (2 if "R" in pos else 1)

    # 每层 x 锚点（占整块球场宽度百分比），客队镜像
    x_anchor = {0: 7, 1: 20, 2: 33, 3: 45}
    nodes = []
    for row in (0, 1, 2, 3):
        group = sorted(rows[row], key=lambda p: (p.get("place") or 99, _lr(p)))
        n = len(group)
        for i, p in enumerate(group):
            x = x_anchor[row] if is_home else 100 - x_anchor[row]
            y = (i + 1) / (n + 1) * 100 if n else 50
            shirt = C.esc(str(p.get("shirt") or ""))
            short = C.esc(_md_short_name(p.get("name")))
            head = str(p.get("headshot") or "")
            img = str(p.get("jerseyImg") or "")
            pic = (f'<img src="{C.esc(head)}" alt="" loading="lazy" onerror="this.style.display=\'none\'">' if head
                   else f'<img src="{C.esc(img)}" alt="" loading="lazy" onerror="this.style.display=\'none\'">' if img
                   else f'<span class="md-ph">{shirt}</span>')
            sub = ('<i class="md-sub out">↓</i>' if p.get("subOut")
                   else '<i class="md-sub in">↑</i>' if p.get("subIn") else "")
            # 目标图3在头像旁显示换人分钟角标（如 68'），来自真实 ESPN 换人事件
            minute = sub_min.get(str(p.get("name") or ""), "")
            mt = f'<i class="md-sub-min">{C.esc(minute)}</i>' if minute else ""
            import json as _j
            pdata = _j.dumps({
                "name": str(p.get("name") or ""), "shirt": str(p.get("shirt") or ""),
                "pos": str(p.get("pos") or ""), "img": head or img or "",
                "minute": minute, "side": "主队" if is_home else "客队",
            }, ensure_ascii=False)
            nodes.append(
                f'<div class="md-node mf-player" style="left:{x:.1f}%;top:{y:.1f}%"'
                f' data-p=\'{C.esc(pdata)}\'>'
                f'<span class="md-avatar">{pic}<b class="md-num">{shirt}</b>{sub}{mt}</span>'
                f'<span class="md-nm">{short}</span></div>'
            )
    return "".join(nodes)


def _fmt_money(v) -> str:
    """市场价值（欧元）→ 紧凑显示：M / K。"""
    try:
        n = float(v or 0)
    except (ValueError, TypeError):
        return "—"
    if not n:
        return "—"
    if n >= 1_000_000:
        return f"€{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"€{n/1_000:.0f}K"
    return f"€{int(n)}"


def _detail_lineup_panel(det: dict, m: Match) -> str:
    """FotMob 阵容页 1:1：横向整场 + 顶栏 + 可点击筛选按钮 + 替补双列 +
    教练 + 球员弹窗。数据源优先 FotMob（评分/年龄/国籍/市场价值/真实站位/
    逐球员统计），未采集到时回退 ESPN 阵容，不臆造。
    """
    fm = _fm_data(m)
    hc = _team_color(fm, "home", "#1e3a6d")
    ac = _team_color(fm, "away", "#f59e0b")
    lineup = det.get("lineup") or {}
    form = det.get("formation") or {}
    fm_lu = fm.get("lineup") or {}

    sub_min: dict[str, str] = {}
    for e in (det.get("events") or []):
        if str(e.get("type_key") or "") == "substitution":
            p = str(e.get("player") or "")
            mm = str(e.get("minute") or "")
            if p and mm:
                sub_min.setdefault(p, mm)

    def crest_of(name: str) -> str:
        u = logos.crest_url(name)
        return f'<img src="../{C.esc(u)}" alt="" loading="lazy">' if u else ""

    hf = str(form.get("home") or "")
    af = str(form.get("away") or "")

    # 统一球员结构
    def conv_fm(side: str, is_home: bool) -> list[dict]:
        out = []
        node = fm_lu.get(side) or {}
        for p in (node.get("starters") or []):
            x, y = p.get("x"), p.get("y")
            # FotMob 布局 x∈[0,1]：0=本方底线、1=前场；两队各以本方视角给坐标，
            # 客队需镜像到球场右半场。
            fx = float(x) if x is not None else 0.15
            left = (5 + fx * 43) if is_home else (95 - fx * 43)
            top = (float(y) if y is not None else 0.5) * 100
            fid = str(p.get("id") or "")
            pic = f"../assets/logo/players/{fid}.png" if fid.isdigit() else ""
            out.append({"name": p.get("name") or "", "shirt": str(p.get("shirt") or ""),
                        "rating": p.get("rating"), "age": p.get("age"),
                        "country": p.get("country") or "", "mv": p.get("market_value"),
                        "fid": fid, "head": pic, "img": pic, "x": left, "y": top,
                        "starter": True, "sub_in": p.get("sub_in")})
        for p in (node.get("subs") or []):
            fid = str(p.get("id") or "")
            pic = f"../assets/logo/players/{fid}.png" if fid.isdigit() else ""
            out.append({"name": p.get("name") or "", "shirt": str(p.get("shirt") or ""),
                        "rating": p.get("rating"), "age": p.get("age"),
                        "country": p.get("country") or "", "mv": p.get("market_value"),
                        "fid": fid, "head": pic, "img": pic, "starter": False,
                        "sub_in": p.get("sub_in")})
        return out

    def conv_espn(side: list[dict]) -> list[dict]:
        out = []
        for p in side:
            nm = str(p.get("name") or "")
            out.append({"name": nm, "shirt": str(p.get("shirt") or ""),
                        "rating": None, "age": None, "country": "", "mv": None,
                        "fid": "", "head": str(p.get("headshot") or ""),
                        "img": str(p.get("jerseyImg") or ""),
                        "pos": str(p.get("pos") or ""), "starter": bool(p.get("starter")),
                        "sub_in": sub_min.get(nm)})
        return out

    if fm_lu.get("home", {}).get("starters"):
        h_list, a_list = conv_fm("home", True), conv_fm("away", False)
        hf = str((fm_lu.get("home") or {}).get("formation") or "") or hf
        af = str((fm_lu.get("away") or {}).get("formation") or "") or af
        coach_h = (fm_lu.get("home") or {}).get("coach") or {}
        coach_a = (fm_lu.get("away") or {}).get("coach") or {}
    else:
        h_list = conv_espn(lineup.get("home") or [])
        a_list = conv_espn(lineup.get("away") or [])
        coach_h = coach_a = {}

    if not (h_list or a_list):
        return ""

    top = (
        '<div class="mf-top">'
        f'<div class="mf-side h">{crest_of(m.home.name)}<b>{C.esc(m.home.name)}</b>'
        + (f'<span class="mf-form">{C.esc(hf)}</span>' if hf else "")
        + '</div><div class="mf-side a">'
        + (f'<span class="mf-form">{C.esc(af)}</span>' if af else "")
        + f'<b>{C.esc(m.away.name)}</b>{crest_of(m.away.name)}</div></div>')

    # 筛选按钮：点击切换球员徽章显示值（赛季评分/转会价值/年龄/国家/Fantasy）
    FILTERS = [("rating", "赛季总计"), ("mv", "转会价值"), ("age", "年龄"),
               ("country", "国家"), ("fantasy", "Fantasy分数")]
    filters = ('<div class="mf-filters">'
               + "".join(f'<button type="button" class="{"on" if i == 0 else ""}"'
                         f' data-mf-filter="{k}">{lab}</button>'
                         for i, (k, lab) in enumerate(FILTERS))
               + '</div>')

    def filter_val(p: dict, key: str) -> str:
        if key == "rating":
            r = p.get("rating")
            return f"{float(r):.1f}" if r is not None else (p.get("shirt") or "")
        if key == "mv":
            return _fmt_money(p.get("mv"))
        if key == "age":
            return str(p.get("age") or "—")
        if key == "country":
            c = str(p.get("country") or "")
            codes = {"France": "FRA", "Algeria": "ALG", "Cameroon": "CMR", "England": "ENG",
                     "Spain": "ESP", "Germany": "GER", "Italy": "ITA", "Brazil": "BRA",
                     "Argentina": "ARG", "Netherlands": "NED", "Portugal": "POR"}
            return codes.get(c, c[:3].upper()) if c else "—"
        if key == "fantasy":
            fid = str(p.get("fid") or "")
            for g in ((fm.get("player_stats") or {}).get(fid) or {}).get("groups") or []:
                for k, v in (g.get("rows") or {}).items():
                    if "fantasy" in str(k).lower():
                        return str(v.get("v") if isinstance(v, dict) else v)
            return "—"
        return ""

    def field_side(players: list[dict], is_home: bool) -> str:
        nodes = []
        for p in players:
            if not p.get("starter"):
                continue
            x = p.get("x")
            if x is None:
                row = {"G": 0, "GK": 0, "CB": 1, "LB": 1, "RB": 1, "DM": 2, "CM": 2,
                       "AM": 2, "ST": 3, "CF": 3, "LW": 3, "RW": 3}.get(
                    str(p.get("pos") or ""), 1)
                x = {0: 8, 1: 22, 2: 35, 3: 44}[row]
                if not is_home:
                    x = 100 - x
            y = p.get("y")
            if y is None:
                y = 50
            shirt = C.esc(str(p.get("shirt") or ""))
            short = C.esc(_md_short_name(str(p.get("name") or "")))
            head = str(p.get("head") or "")
            img = str(p.get("img") or "")
            pic = (f'<img src="{C.esc(head)}" alt="" loading="lazy" onerror="this.style.display=\'none\'">' if head
                   else f'<img src="{C.esc(img)}" alt="" loading="lazy" onerror="this.style.display=\'none\'">' if img
                   else f'<span class="md-ph">{shirt}</span>')
            pd = {"name": str(p.get("name") or ""), "shirt": str(p.get("shirt") or ""),
                  "rating": p.get("rating"), "age": p.get("age"),
                  "country": str(p.get("country") or ""), "mv": p.get("mv"),
                  "fid": str(p.get("fid") or ""), "img": head or img or "",
                  "stats": ((fm.get("player_stats") or {}).get(str(p.get("fid") or "")) or {}).get("groups") or [],
                  "side": "主队" if is_home else "客队"}
            pdata = json.dumps(pd, ensure_ascii=False)
            sub_in = p.get("sub_in")
            badges = "".join(
                f'<b class="md-fv" data-fv="{k}" style="display:{"inline-flex" if i == 0 else "none"}">{C.esc(filter_val(p, k))}</b>'
                for i, (k, _) in enumerate(FILTERS))
            nodes.append(
                f'<div class="md-node mf-player" style="left:{float(x):.1f}%;top:{float(y):.1f}%"'
                f' data-p=\'{C.esc(pdata)}\'>'
                f'<span class="md-avatar">{pic}'
                f'<span class="md-fvs" style="--badge:{hc if is_home else ac}">{badges}</span>'
                + (f'<i class="md-sub-min">{C.esc(str(sub_in))}\'</i>' if sub_in else '')
                + '</span>'
                f'<span class="md-nm">{short}</span></div>')
        return "".join(nodes)

    field = ('<div class="mf-field"><div class="mf-midline"></div><div class="mf-circle"></div>'
             + field_side(h_list, True) + field_side(a_list, False) + '</div>')

    def bench(side: list[dict]) -> str:
        rows = []
        for p in side:
            if p.get("starter"):
                continue
            nm = str(p.get("name") or "")
            shirt = C.esc(str(p.get("shirt") or ""))
            head = str(p.get("head") or "")
            img = str(p.get("img") or "")
            pic = (f'<img src="{C.esc(head)}" alt="" loading="lazy" onerror="this.style.display=\'none\'">' if head
                   else f'<img src="{C.esc(img)}" alt="" loading="lazy" onerror="this.style.display=\'none\'">' if img
                   else f'<span class="md-ph">{shirt}</span>')
            minute = p.get("sub_in")
            mt = (f'<span class="mf-bench-min">{C.esc(str(minute))}↑</span>' if minute else "")
            pd = {"name": nm, "shirt": str(p.get("shirt") or ""), "rating": p.get("rating"),
                  "age": p.get("age"), "country": str(p.get("country") or ""),
                  "mv": p.get("mv"), "fid": str(p.get("fid") or ""),
                  "img": head or img or "", "stats": ((fm.get("player_stats") or {}).get(str(p.get("fid") or "")) or {}).get("groups") or [], "side": "替补"}
            rows.append(
                '<div class="mf-bench-row" data-p=\'' + C.esc(json.dumps(pd, ensure_ascii=False)) + '\'>'
                '<span class="mf-bench-av">' + pic + '</span>'
                f'<b class="mf-bench-no">{shirt}</b>'
                f'<span class="mf-bench-nm"><b>{C.esc(_md_short_name(nm))}</b>'
                f'<small>{filter_val(p, "rating")}</small></span>{mt}</div>')
        return "".join(rows)

    bench_html = ('<div class="mf-bench"><div class="mf-bench-col">' + bench(h_list)
                  + '</div><div class="mf-bench-col">' + bench(a_list) + '</div></div>')

    def coach_txt(c: dict) -> str:
        nm = str(c.get("name") or "")
        age = c.get("age")
        return f"{nm}（{age}岁）" if nm and age else (nm or "—")

    coach = ('<div class="mf-coach"><span>教练</span>'
             f'<span class="mf-coach-side">{C.esc(coach_txt(coach_h))}</span>'
             f'<span class="mf-coach-side">{C.esc(coach_txt(coach_a))}</span></div>')

    # 球员弹窗：热图/逐球员统计从 FotMob playerStats 填，无源留「—」
    modal = (
        '<div class="pdl-mask" id="pdl-mask"><div class="pdl-box">'
        '<div class="pdl-top"><button class="pdl-nav" data-d="-1">‹</button>'
        '<span class="pdl-avatar"><img alt="" id="pdl-img"></span>'
        '<button class="pdl-nav" data-d="1">›</button></div>'
        '<div class="pdl-name" id="pdl-name">—</div>'
        '<div class="pdl-meta"><div><b id="pdl-pos">—</b><small>位置</small></div>'
        '<div><b id="pdl-country">—</b><small>国家</small></div>'
        '<div><b id="pdl-age">—</b><small>年龄</small></div></div>'
        '<div class="pdl-hl">亮点<span id="pdl-hl">本场评分与逐项数据来自 FotMob</span></div>'
        '<div class="pdl-grid"><div class="pdl-card"><div class="pdl-card-h">热图</div>'
        '<div class="pdl-heat">—</div><div class="pdl-foot">越位次数 <b>—</b></div></div>'
        '<div class="pdl-card"><div class="pdl-card-h">重点数据</div>'
        '<div id="pdl-stats"></div></div></div>'
        '<div class="pdl-bottom"><span>◉ 球员档案</span><button class="pdl-close">完成</button></div>'
        '</div></div>')

    # 目标 FotMob：阵容区无「首发阵容」外层标题栏 + 灰色 hint，球场深绿 header
    # 直接平铺。用裸卡片容器去掉标题行与内边距，mf-top 的负 margin 才能正确贴边。
    return C.card_bare(
        '<div class="mf-wrap">' + top + filters + field + bench_html + coach + '</div>' + modal,
        cls="mf-bare")


def _detail_stats_panel(det: dict, m: Match) -> str:
    """FotMob 风格技术统计：按进攻/控球/防守分组的双向对比条。

    ESPN 只提供全场统计；FotMob 的「上/下半场」分段、xG/xGOT、射门散点图
    无公开可靠源，按「不臆造」原则不做。这里把 ESPN 真实统计按 FotMob 的
    「重点数据」口径组织成对比条（主队蓝向左 / 客队橙向右，与全站配色一致）。
    """
    stats = det.get("stats") or []
    if not stats:
        return ""
    by = {str(s.get("label") or ""): s for s in stats}

    def val(lab: str, side: str) -> str:
        s = by.get(lab)
        return str(s.get(side) or "") if s else ""

    def num(x: str) -> float:
        try:
            return float(x or 0)
        except ValueError:
            return 0.0

    # ---- 目标图7上半：筛选按钮 + 左射门地图卡 + 右重点数据卡 ----
    filters = ('<div class="ts-filters" data-ts-filter>'
               '<button type="button" class="on" data-ts="all">全部</button>'
               '<button type="button" data-ts="first">上半场</button>'
               '<button type="button" data-ts="second">下半场</button></div>')

    fm = _fm_data(m)
    fm_top = fm.get("top_stats") or {}
    shots = fm.get("shots") or []
    hc = _team_color(fm, "home", "#1e3a6d")
    ac = _team_color(fm, "away", "#f59e0b")

    def tv(key: str, side: str) -> str:
        v = fm_top.get(key) or []
        i = 0 if side == "home" else 1
        return str(v[i]) if len(v) > i else ""

    # 射门地图：优先 FotMob 逐脚真实坐标（x/y 为场地百分比），否则留空骨架
    dots = []
    for s in shots:
        try:
            sx = float(s.get("x")) / 100.0 * 100
            sy = float(s.get("y")) / 100.0 * 100
        except (ValueError, TypeError):
            continue
        col = s.get("team_color") or (ac if s.get("team_id") == str(
            (fm.get("teams") or {}).get("away", {}).get("id")) else hc)
        half = "first" if "First" in str(s.get("situation") or "") or (
            isinstance(s.get("min"), (int, float)) and s["min"] <= 45) else "second"
        cls = "ts-shot goal" if s.get("is_goal") else "ts-shot"
        dots.append(
            f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="5" class="{cls}"'
            f' style="fill:{col}" data-period="{half}"'
            f'><title>{C.esc(str(s.get("min") or "") + "\' " + str(s.get("player") or "") + " xG " + str(s.get("xg") or ""))}</title></circle>')
    shot_note = ("逐脚射门坐标与 xG 来自 FotMob" if dots
                 else "逐脚射门坐标 / xG 未采集，散点待补")
    shotmap = (
        '<div class="ts-card ts-shotmap"><div class="ts-card-h">射门地图</div>'
        f'<div class="ts-shot-empty">{shot_note}</div>'
        '<div class="ts-pitch"><div class="ts-pitch-box"></div>'
        + "".join(dots) + '</div></div>')

    # 重点数据卡：FotMob 优先，ESPN 回退
    key_labels = [
        ("控球率", "控球率", "BallPossesion"), ("预期进球(xG)", None, "expected_goals"),
        ("射门次数", "射门", "total_shots"), ("射中", "射正", "ShotsOnTarget"),
        ("对方禁区内触球", None, "touches_opp_box"), ("得分机会", None, "big_chance"),
        ("错失得分机会", None, "big_chance_missed_title"),
        ("精准传球", "成功传球", "accurate_passes"),
        ("黄牌", "黄牌", "yellow_cards"), ("角球", "角球", "corners"),
    ]
    krows = []
    for disp, src, fmkey in key_labels:
        hv, av = tv(fmkey, "home"), tv(fmkey, "away")
        if not hv or not av:
            hv, av = val(src, "home") if src else "", val(src, "away") if src else ""
        krows.append('<div class="ts-key-row">'
                     f'<span class="ts-kv h">{C.esc(hv) or "—"}</span>'
                     f'<span class="ts-kl">{C.esc(disp)}</span>'
                     f'<span class="ts-kv a">{C.esc(av) or "—"}</span></div>')
    ch, ca = tv("BallPossesion", "home"), tv("BallPossesion", "away")
    if not ch or not ca:
        ch, ca = val("控球率", "home"), val("控球率", "away")
    tot = num(ch) + num(ca)
    hp = (num(ch) / tot * 100) if tot else 50.0
    ap = 100.0 - hp
    keypanel = (
        '<div class="ts-card ts-keys"><div class="ts-card-h">重点数据</div>'
        '<div class="ts-poss"><div class="ts-poss-bar">'
        f'<span class="home" style="width:{hp:.1f}%;background:{hc}">{hp:.0f}%</span>'
        f'<span class="away" style="width:{ap:.1f}%;background:{ac}">{ap:.0f}%</span></div></div>'
        + "".join(krows) + '</div>')
    ts_top = ('<div class="ts-top">' + shotmap + keypanel + '</div>')

    # ---- 目标图7下半：体能指标卡 + 预期进球卡（FotMob 有源填值）----
    fitness = ('<div class="ts-card ts-extra"><div class="ts-card-h">体能指标</div>'
               '<div class="ts-extra-row"><span>跑动距离</span><b>—</b><b>—</b></div>'
               '<div class="ts-extra-row"><span>最高速度</span><b>—</b><b>—</b></div></div>')
    xg_h, xg_a = tv("expected_goals", "home"), tv("expected_goals", "away")
    xgc_h, xgc_a = tv("expected_goals_including_penalties", "home"), tv("expected_goals_including_penalties", "away")
    xgcard = ('<div class="ts-card ts-extra"><div class="ts-card-h">预期进球(xG)</div>'
              f'<div class="ts-extra-row"><span>预期进球</span><b>{C.esc(xg_h) or "—"}</b><b>{C.esc(xg_a) or "—"}</b></div>'
              f'<div class="ts-extra-row"><span>预期进球(含点球)</span><b>{C.esc(xgc_h) or "—"}</b><b>{C.esc(xgc_a) or "—"}</b></div></div>')
    extras = '<div class="ts-extra-grid">' + fitness + xgcard + '</div>'

    # ---- 所有统计：全部用 FotMob all_stats 7 组权威数据（真实逐项值）----
    # 每组 first row 是分组标题（stats=[None,None]），跳过；其余逐项渲染双向对比条。
    GROUP_CN = {
        "Top stats": "重点数据", "Shots": "射门", "Expected goals (xG)": "预期进球(xG)",
        "Passes": "传球", "Defence": "防守", "Duels": "对抗", "Discipline": "纪律",
    }
    LABEL_CN = {
        "Ball possession": "控球率", "Expected goals (xG)": "预期进球(xG)",
        "Total shots": "射门次数", "Shots on target": "射正", "Touches in opposition box": "对方禁区内触球",
        "Big chances": "绝佳机会", "Big chances missed": "错失绝佳机会", "Accurate passes": "精准传球",
        "Yellow cards": "黄牌", "Red cards": "红牌", "Corners": "角球",
        "Shots off target": "射偏", "Blocked shots": "射门被封堵", "Hit woodwork": "击中门框",
        "Shots inside box": "禁区内射门", "Shots outside box": "禁区外射门",
        "xG open play": "运动战xG", "xG set play": "定位球xG", "xG non-penalty": "非点球xG",
        "xG on target (xGOT)": "射正预期进球(xGOT)", "Passes": "传球", "Own half": "本方半场",
        "Opposition half": "对方半场", "Accurate long balls": "精准长传", "Accurate crosses": "精准传中",
        "Throws": "界外球", "Offsides": "越位", "Tackles": "抢断", "Interceptions": "拦截",
        "Blocks": "封堵", "Clearances": "解围", "Keeper saves": "门将扑救",
        "Duels won": "对抗成功", "Ground duels won": "地面对抗成功", "Aerial duels won": "空中对抗成功",
        "Successful dribbles": "成功过人", "Fouls committed": "犯规",
    }

    def parse_pct(x: str) -> float:
        """从 '206 (74%)' / '0.59' / 35 中取首位数值用于对比条宽度。"""
        mnum = re.search(r"-?\d+(?:\.\d+)?", str(x or ""))
        return float(mnum.group()) if mnum else 0.0

    all_stats = fm.get("all_stats") or []
    blocks = []
    for g in all_stats:
        gname = str(g.get("title") or "")
        rows = []
        for r in (g.get("rows") or []):
            pair = r.get("stats") or [None, None]
            if len(pair) < 2 or pair[0] is None and pair[1] is None:
                continue  # 分组标题行
            label_raw = str(r.get("title") or "")
            label = LABEL_CN.get(label_raw, label_raw)
            hs, as_ = str(pair[0]) if pair[0] is not None else "—", str(pair[1]) if pair[1] is not None else "—"
            hv, av = parse_pct(pair[0]), parse_pct(pair[1])
            total = hv + av
            hpct = (hv / total * 100) if total else 50.0
            rows.append(
                '<div class="md-stat">'
                f'<span class="md-stat-v h">{C.esc(hs)}</span>'
                f'<span class="md-stat-lab">{C.esc(label)}</span>'
                f'<span class="md-stat-v a">{C.esc(as_)}</span>'
                '<span class="md-stat-bar"><i class="h" style="width:'
                f'{hpct:.1f}%"></i><i class="a" style="width:{100 - hpct:.1f}%"></i></span>'
                "</div>")
        if rows:
            cn = GROUP_CN.get(gname, gname)
            blocks.append(f'<div class="md-stat-grp"><h4>{C.esc(cn)}</h4>{"".join(rows)}</div>')

    # 目标 FotMob：技术统计区无「统计」外层标题栏 + 灰色 hint，内容直接平铺。
    return C.card_bare(
        '<div class="md-teams-name"><span>' + C.esc(m.home.name) + '</span>'
        f'<span>{C.esc(m.away.name)}</span></div>'
        + filters + ts_top + extras
        + '<div class="ts-all-hd">所有统计</div><div class="md-stats">'
        + "".join(blocks) + '</div>',
        cls="ts-bare")


def render_match(cfg: Config, m: Match, standings_leagues: set[str] | None = None,
                 standings_alias: dict[str, str] | None = None) -> str:
    base = cfg.base_url.rstrip("/")
    url = f"{base}/matches/{m.match_id}.html"
    title = f"{m.home.name} vs {m.away.name} · {m.competition}"
    desc = f"{m.day} {m.competition} {m.code} {m.home.name} 对阵 {m.away.name} 的赛前量化数据与结论"
    settled = None
    if m.result and m.result.full_score:
        settled = m.result.direction_hit

    head_bits = [m.round or "", m.kickoff, m.venue]
    meta = " · ".join([b for b in head_bits if b])
    sample = ' <span class="mini">示例数据</span>' if m.extras.get("sample") else ""

    sr = f'<h1 class="sr-only">{C.esc(m.home.name)} vs {C.esc(m.away.name)}</h1>'

    def grp(*parts) -> str:
        return "".join(p for p in parts if p)

    # 数据与情报：按改造前的原方式与内容组织——数据下二级「对比 / 详情」，
    # 情报含伤停 / 重点关注 / 新闻动态 / 球员情报。这是未开赛时唯一呈现的两个标签。
    compare = grp(
        _rank_panel(m), _compare_panel(m), _h2h_panel(m),
        _form_panel(m), _goaldist_panel(m), _conceded_panel(m),
    )
    detail = grp(
        _index_panel(m), _dish_panel(m), _rank_brief_panel(m),
        _meeting_list_panel(m), _recent_list_panel(m), _streak_panel(m),
        _fixture_panel(m), _trend_panel(m),
    )
    data_tab = _hc_tabs(f"dv-{m.match_id}", [("对比", compare), ("详情", detail)])
    intel_tab = _intel_section(m)
    # 其余板块平铺：模型视角 / 进球威胁度走势 / 形势分析按用户要求移到页面最下方
    # （见下方 body_parts 的 tail_parts）；「综合赛果推演」整块取消。
    flat = grp(
        _main_pick_block(m),
        _risk_panel(m), _reference_panel(m), _settled_panel(m),
    )
    # 模型视角 / 进球威胁度走势 / 形势分析三块已移入「分析」标签页，不再平铺底部。
    tail_parts = ""

    # 赛中 / 赛后才有的维度：比赛开始时由前端按实时状态放开标签，赛后并入赛事文章。
    # 已结算且采集到 ESPN 赛后数据时，实况/阵容/技术统计显示真实内容；否则给占位，不臆造。
    det = m.extras.get("match_detail") or {}
    _live_real = _detail_timeline_panel(det, m) if det else ""
    _lineup_real = _detail_lineup_panel(det, m) if det else ""
    _stats_real = _detail_stats_panel(det, m) if det else ""
    _pending_note = ('<div class="fm-live-note panel"><p class="panel-hint">'
                     '暂无相关数据。</p></div>')
    tab_live = _live_real or _pending_note
    tab_lineup = (_lineup_real + grp(_injury_panel(m))) if _lineup_real else grp(
        _lineup_panel(m), _squad_panel(m), _injury_panel(m))
    tab_standings = grp(_standings_panel(m), _rank_brief_panel(m))
    tab_stats = (_stats_real + grp(_analyse_panel(m), _goaldist_panel(m),
                                   _conceded_panel(m), _trend_panel(m), _index_panel(m), _dish_panel(m))
                 if _stats_real else grp(
        _compare_panel(m), _analyse_panel(m), _goaldist_panel(m),
        _conceded_panel(m), _trend_panel(m), _index_panel(m), _dish_panel(m)))
    # 「对决」不复刻：原标签改为「分析」，放入模型视角 / 进球威胁度走势 / 形势分析。
    # 历史交锋、近期战绩等仍保留在「数据」标签的对比/详情子页里，不丢失。
    tab_analysis = grp(_model_panel(m), _charts_panel(m), _situation_panel(m))
    # 一级标签：数据 / 实况 / 阵容 / 积分榜 / 技术统计 / 分析 / 情报。
    # 数据 / 分析 / 情报始终可见；其余为赛中标签——未开赛隐藏，开赛后放开。
    views = _hc_tabs(
        f"tab-{m.match_id}",
        [("数据", data_tab), ("实况", tab_live), ("阵容", tab_lineup),
         ("积分榜", tab_standings), ("统计", tab_stats),
         ("分析", tab_analysis), ("情报", intel_tab)],
        top=True, live_labels={"实况", "阵容", "积分榜", "统计"},
    )
    hero = _fm_match_hero(m, pre="../")
    side = _fm_match_side(m, pre="../")
    review = _fm_match_review(m)
    # 两栏：主区（hero + 结论平铺 + 一级tabs + 赛事文章）/ 右栏（场馆/天气/裁判/联赛）
    # 已有赛果＝比赛开过，静态即放开赛中标签（赛后内容归入本赛事文章）。
    stage_started = bool(m.result and m.result.full_score)
    stage_cls = " stage-started" if stage_started else ""
    body_parts = [
        sr,
        # stage_cls 必须落在主区 class 上：CSS 靠 .stage-started 放开赛中标签；
        # 仅写 data-stage="done" 不够——刷新 JS 见到 done 会跳过，历史静态页
        # 于是永远没有 .stage-started，实况/阵容等 tab 隐藏（2026-12-14 实测）。
        '<div class="fm-match-layout"><div class="fm-match-main'
        f'{stage_cls}" data-stage="{"done" if stage_started else "pending"}">',
        hero,
        flat,
        views,
        review,
        tail_parts,
        "</div>",
        side,
        "</div>",
    ]

    jsonld = _match_jsonld(cfg, m, url, title, desc)
    return L.page(
        cfg,
        title=title,
        description=desc,
        body="".join(body_parts) + _IV_JS,   # 趋势点悬浮提示（无容器时空转）
        canonical=url,
        jsonld=jsonld,
        depth=1,
    )


# ---------------------------------------------------------------- 今日列表


# ---------------------------------------------------------------- 与 qiuxiaoce 同构的卡片部件


def _mc_header(m: Match, pre: str = "") -> str:
    """日期 / 联赛 / 编号 / 时间 + AI置信度 + 命中印章。

    结构与 class 名对齐 qiuxiaoce 的 `.mc-header`。印章只在有赛果时出现。
    """
    date_txt = ""
    if len(m.match_id) >= 10:
        date_txt = f"{int(m.match_id[5:7])}/{int(m.match_id[8:10])}"
    time_txt = m.kickoff[-5:] if m.kickoff else ""
    conf_cls = {"high": "high", "medium": "medium", "low": "low", "none": "cold"}.get(
        m.confidence, ""
    )
    conf_lab = {"high": "高", "medium": "中", "low": "低", "none": "冷门"}.get(
        m.confidence, "未评级"
    )
    # 印章：已结算出章（红✔/黑✘），未结算留隐藏占位，带预测方向供前端按实时比分现算
    top_dir = (m.forecasts_of("direction") or [None])[0]
    pick_attr = f' data-pick="{C.esc(top_dir.label)}"' if top_dir else ""
    if m.result and m.result.direction_hit is not None:
        stamp = (
            f'<div class="prediction-stamp stamp-red" data-live="stamp"{pick_attr}>✔</div>'
            if m.result.direction_hit
            else f'<div class="prediction-stamp stamp-black" data-live="stamp"{pick_attr}>✘</div>'
        )
    else:
        stamp = f'<div class="prediction-stamp" data-live="stamp"{pick_attr} hidden></div>'
    return (
        '<div class="mc-header"><div class="mc-meta">'
        f'<span class="date">{C.esc(date_txt)}</span>'
        f'<span class="league lg-link" data-goto="{pre}{_lg_href(m.competition)}">{C.esc(_lg_label(m.competition))}</span>'
        + (f'<span class="num">{C.esc(m.code)}</span>' if m.code else "")
        + f'<span class="time">{C.esc(time_txt)}</span>'
        '</div><div class="mc-status">'
        '<span class="mc-live" data-live="status" hidden></span>'
        f'<span class="mc-conf {conf_cls}">AI置信度:{C.esc(conf_lab)}</span>{stamp}'
        "</div></div>"
    )


def _lg_href(league: str) -> str:
    """联赛名 → 联赛页相对路径（站点根下 leagues/{联赛名}.html，页深前缀由调用方补）。"""
    # 「国际赛」是数据采集阶段给同一届世界杯留下的别名；两个键统一进唯一的 /worldcup/ 专题。
    if league in ("国际赛", "世界杯"):
        return "worldcup/"
    return f"leagues/{C.esc(league)}.html"


def _tm_href(team: str) -> str:
    """球队名 → 球队页相对路径（站点根下 teams/{队名}.html）。"""
    return f"teams/{C.esc(team)}.html"


def _mc_teams(m: Match, pre: str = "") -> str:
    """队徽 + 大比分（括号内半场）。未结算时中间出 VS。

    口径对齐球小策：未开赛上部为 VS、下部半场比分位出 (0-0) 占位；
    已完赛上部全场比分、下部半场比分（无半场比分时下部留空）。
    球队名/队徽用 span+data-goto 而非 <a>：列表卡片与单场页头部都处在
    整卡 <a> 内部，HTML 不允许嵌套 a，点击跳转交给全局事件委托。
    """
    if m.result and m.result.full_score:
        top = f'<div class="main">{C.esc(m.result.full_score)}</div>'
        sub = C.esc(m.result.half_score) if m.result.half_score else ""
    else:
        top = '<div class="vs">VS</div>'
        sub = "0-0"
    # 当场红牌方块（比分上方，主左客右）；旧式 match-card 与首页 fm-row 共用同一读取逻辑。
    red_html = _red_cards_html(m)
    score = (
        '<div class="mc-score" data-live="score">'
        + red_html
        + top
        + (f'<div class="sub">({sub})</div>' if sub else "")
        + "</div>"
    )

    def cell(t) -> str:
        return (
            f'<div class="mc-team"><span class="team-link" data-goto="{pre}{_tm_href(t.name)}">'
            f'{C.crest_img(t, pre=pre)}<span>{C.esc(t.name)}</span></span></div>'
        )

    return f'<div class="mc-teams">{cell(m.home)}{score}{cell(m.away)}</div>'


def _fm_goal_scorers(m: Match, det: dict, pre: str = "") -> str:
    """顶部比分下方的进球球员行（主队 | ⚽ | 客队）。

    数据来自 FotMob events 的 Goal 事件，球员名取姓（对齐目标站短名）；
    乌龙球按真实阵容判定：进球者在主队阵容却记客队得分（或反之）即为乌龙，
    Gatti 87' 这类由真实数据推断而非臆造。无进球事件时不渲染。
    """
    fm = _fm_data(m)
    events = fm.get("events") or det.get("events") or []
    lu = fm.get("lineup") or det.get("lineup") or {}
    home_names: set[str] = set()
    away_names: set[str] = set()
    for side, bucket in (("home", home_names), ("away", away_names)):
        node = lu.get(side) or {}
        for p in (node.get("starters") or []) + (node.get("subs") or []):
            if p.get("name"):
                bucket.add(str(p["name"]).strip())
    home_goals: list[str] = []
    away_goals: list[str] = []
    for e in events:
        if e.get("type") != "Goal" or not e.get("player"):
            continue
        name = str(e["player"]).strip()
        minute = e.get("minute")
        short = e.get("short") or (name.split()[-1] if name else name)
        own = bool(e.get("own_goal")) or (
            (name in home_names and not e.get("is_home"))
            or (name in away_names and e.get("is_home")))
        label = f"{short} {minute}'"
        if own:
            label += "（乌龙球）"
        (home_goals if e.get("is_home") else away_goals).append(label)
    if not home_goals and not away_goals:
        return ""
    def col(items: list[str], is_home: bool) -> str:
        inner = "<br>".join(C.esc(x) for x in items) if items else ""
        return f'<div class="fm-mh-sc col {"home" if is_home else "away"}">{inner}</div>'
    return (
        '<div class="fm-mh-scorers">'
        + col(home_goals, True)
        + '<span class="fm-mh-sc-ball">⚽</span>'
        + col(away_goals, False)
        + "</div>"
    )


def _fm_match_hero(m: Match, pre: str = "") -> str:
    """FotMob 顶部比赛卡 1:1：返回+比赛 / 赛事徽标+联赛轮次 / 关注，
    日历+日期时间、场馆图标+场馆，外侧队名内侧队徽+大比分+全场、进球球员行。
    数据取自真实字段（FotMob details / days），无真实源处显示 —，不臆造。
    """
    import datetime as _dt
    ex = m.extras or {}
    det = _fm_data(m)
    round_txt = str(m.round or ex.get("round") or det.get("round") or "").strip()
    league_line = C.esc(m.competition)
    if round_txt:
        rnum = "".join(ch for ch in round_txt if ch.isdigit())
        league_line += f' 第{C.esc(rnum or round_txt)}轮' if rnum else f' · {C.esc(round_txt)}'
    # 日期时间：2026-12-15 03:45 -> 12月15日周二, 03:45
    date_txt = ""
    ko = str(m.kickoff or "")[:16]
    try:
        d = _dt.datetime.strptime(ko, "%Y-%m-%d %H:%M")
        date_txt = f'{d.month}月{d.day}日周{"一二三四五六日"[d.weekday()]}, {d:%H:%M}'
    except (ValueError, TypeError):
        date_txt = ko
    # 场馆：FotMob details 优先（目标站同源），其次本站字段
    fv = det.get("venue") or {}
    venue = str(fv.get("name") or getattr(m, "venue", "") or ex.get("venue") or "").strip()
    # 赛事徽标：优先 FotMob 官方联赛标（目标站同源），回退本站 ESPN 映射
    import pathlib as _pl
    _fid = _FM_LEAGUE_ID.get(m.competition)
    fm_crest = f"assets/logo/competitions/leagues/{_fid}.png" if _fid else ""
    lg_crest = (fm_crest if (fm_crest and (_pl.Path(__file__).resolve().parents[2] / fm_crest).exists())
                else logos.league_crest_url(m.competition))
    lg_icon = (f'<img class="fm-mh-lg-icon" src="{pre}{C.esc(lg_crest)}" alt="">'
               if lg_crest else "")
    # 外侧队名 · 内侧队徽 · 大比分 · 全场（仅已结算场次标"全场"）
    fm_teams = det.get("teams") or {}
    def side_img(side_key: str, team_name: str) -> str:
        fid = str((fm_teams.get(side_key) or {}).get("id") or "")
        fm_path = (_pl.Path(__file__).resolve().parents[2] / "assets" / "logo" / "fmteams" / f"{fid}.png"
                   if fid.isdigit() else None)
        if fm_path is not None and fm_path.exists():
            return f'<img class="fm-mh-crest" src="{pre}assets/logo/fmteams/{fid}.png" alt="" loading="lazy">'
        c = C.crest_img(m.home if side_key == "home" else m.away, pre=pre)
        return f'<span class="fm-mh-crest fm-mh-crest-fb">{c}</span>'
    finished = bool(m.result and m.result.full_score)
    score_top = C.esc(m.result.full_score) if finished else "VS"
    # 复用同一红牌读取逻辑（ESPN extras 优先，缺失回退 FotMob 官方 Card/Red 事件）。
    red_html = _red_cards_html(m)
    score_area = (
        '<div class="fm-mh-score">'
        f'<span class="fm-mh-team home"><span class="fm-mh-tname">{C.esc(m.home.name)}</span>{side_img("home", m.home.name)}</span>'
        '<span class="fm-mh-score-mid">'
        + red_html
        + f'<span class="fm-mh-score-num" data-live="score">{score_top}</span>'
        + (f'<span class="fm-mh-ft">{"全场" if finished else C.esc(m.result.half_score) if m.result and m.result.half_score else "未开赛"}</span>' if finished else "")
        + "</span>"
        f'<span class="fm-mh-team away">{side_img("away", m.away.name)}<span class="fm-mh-tname">{C.esc(m.away.name)}</span></span>'
        "</div>"
    )
    scorers = _fm_goal_scorers(m, det, pre) if finished else ""
    info_bits = ""
    if date_txt or venue:
        parts = ""
        if date_txt:
            parts += (f'<span class="fm-mh-meta-cell">'
                      '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="3" y="5" width="18" height="16" rx="2"></rect><path d="M8 3v4M16 3v4M3 10h18"></path></svg>'
                      f'{C.esc(date_txt)}</span>')
        if venue:
            parts += (f'<span class="fm-mh-meta-cell">'
                      '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 20V9a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v11"></path><path d="M2 20h20M8 20v-6M16 20v-6M8 11h.01M16 11h.01"></path></svg>'
                      f'{C.esc(venue)}</span>')
        info_bits = f'<div class="fm-mh-info">{parts}</div>'
    return (
        '<div class="fm-mh card" data-live-match="' + C.esc(m.match_id) + '">'
        '<div class="fm-mh-top">'
        f'<a class="fm-mh-back" href="{pre}index.html" aria-label="返回赛事首页">'
        '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 18l-6-6 6-6"></path></svg>'
        '<span>比赛</span></a>'
        f'<span class="fm-mh-lg">{lg_icon}<span>{league_line}</span></span>'
        '<span class="fm-mh-fav">关注</span>'
        "</div>"
        + info_bits
        + score_area
        + scorers
        + "</div>"
    )


_SIDE_DAY_CACHE: dict[str, list[dict]] = {}


def _side_same_league(m: Match, det: dict) -> list[dict]:
    """同日同联赛其他场次（含比分），来自已落盘的 data/days/<day>.json。"""
    import json as _j
    from pathlib import Path as _P
    day = str(m.day or "")
    if not day:
        return []
    if day not in _SIDE_DAY_CACHE:
        p = _P(__file__).resolve().parents[2] / "data" / "days" / f"{day}.json"
        try:
            _SIDE_DAY_CACHE[day] = (_j.loads(p.read_text(encoding="utf-8")).get("matches") or [])
        except (OSError, ValueError):
            _SIDE_DAY_CACHE[day] = []
    rows = []
    for x in _SIDE_DAY_CACHE[day]:
        if x.get("match_id") == m.match_id or x.get("competition") != m.competition:
            continue
        res = x.get("result") or {}
        score = res.get("full_score") or ""
        # 只列已结束（有比分）的场次，对齐目标站同轮比分卡
        if not score:
            continue
        h = (x.get("home") or {}).get("name") or ""
        a = (x.get("away") or {}).get("name") or ""
        ch = logos.crest_url(h)
        ca = logos.crest_url(a)
        rows.append({
            "mid": x.get("match_id") or "",
            "home": h, "away": a, "score": score,
            "ch": ch, "ca": ca,
        })
    return rows[:6]


def _fm_venue_card(m: Match, det: dict) -> str:
    """场馆卡：名称 / 城市国家 / 容纳人数 / 观众 / 上座率 / 草皮 / 天气。
    数据源优先 FotMob infoBox（容量/草皮/观众真实值），ESPN 回退。缺项不臆造。"""
    fm = _fm_data(m)
    v = dict(det.get("venue") or {})
    fv = fm.get("venue") or {}
    # FotMob 优先补 ESPN 缺失字段
    for k in ("name", "city", "country", "capacity", "surface", "attendance"):
        if not v.get(k) and fv.get(k):
            v[k] = fv[k]
    # 目标站 FotMob 场馆名以官方 infoBox 为准（m.venue 的 ESPN 简称如 "Stade Bonal" 不作为首选）
    name = str(fv.get("name") or v.get("name") or "").strip()
    city = str(fv.get("city") or v.get("city") or "").strip()
    country = str(fv.get("country") or v.get("country") or "").strip()
    place = ", ".join(x for x in (city, country) if x)
    if not name and not place:
        return ""
    # 目标站观众数以 FotMob 官方 infoBox 为准（ESPN match_details 的旧值 25200 可能是过时数据）
    att = fv.get("attendance") or v.get("attendance")
    capacity = fv.get("capacity") or v.get("capacity") or ""      # ESPN 无源则为 ""
    surface = fv.get("surface") or v.get("surface") or ""        # ESPN 无源则为 ""
    def _cn(n) -> str:
        try:
            return f"{int(n):,}"
        except (ValueError, TypeError):
            return str(n or "")
    lines = []
    if name:
        lines.append(f'<div class="mvs-name">{L.ICON_STADIUM}<span>{C.esc(name)}</span></div>')
    if place:
        lines.append(f'<div class="mvs-place">{C.esc(place)}</div>')
    # 目标图：容纳人数 / 观众人数 双行（千分位）+ 上座率进度条
    if capacity:
        lines.append(f'<div class="mvs-row"><span>容纳人数</span><b>{C.esc(_cn(capacity))}</b></div>')
    if att:
        lines.append(f'<div class="mvs-row"><span>观众人数</span><b>{C.esc(_cn(att))}</b></div>')
    if capacity and att:
        try:
            pct = int(float(att) / float(capacity) * 100)
        except (ValueError, ZeroDivisionError):
            pct = 0
        lines.append('<div class="mvs-occ"><i style="width:' + str(min(100, pct))
                     + '%"></i><span>' + str(pct) + '%</span></div>')
    if surface:
        surf_cn = {"grass": "天然草皮", "artificial": "人工草皮", "hybrid": "混合草皮"}.get(
            str(surface).lower(), str(surface))
        lines.append(f'<div class="mvs-row"><span>场地表面</span><b>{C.esc(surf_cn)}</b></div>')
    # 天气：本站 Open-Meteo/红彩真实数据，压缩成一行塞进场馆卡（对齐目标站底行）
    w = (m.extras or {}).get("weather") or {}
    t = w.get("t_actual")
    wx = str(w.get("wx") or "").strip()
    wc = []
    if t is not None:
        wc.append(f'{t}℃')
    if wx:
        wc.append(C.esc(wx))
    if wc:
        lines.append(f'<div class="mvs-row mvs-wx"><span>天气</span><b>☁ {" / ".join(wc)}</b></div>')
    return ('<div class="fm-ms card mvs">'
            + "".join(lines) + "</div>")


def _fm_ref_card(m: Match, det: dict) -> str:
    """裁判卡：FotMob 裁判姓名/国旗/头像/执法统计，ESPN 回退。"""
    fm = _fm_data(m)
    fr = fm.get("referee") or {}
    v = det.get("venue") or {}
    en = str(fr.get("name") or v.get("referee_en") or "").strip()
    # 目标站 FotMob 裁判卡只显示官方英文名 + 国旗 + 国家，无中文译名、无执法统计行。
    shown = en
    if not shown:
        return ""
    code = str(fr.get("country_code") or "").upper()
    country = str(fr.get("country") or "")
    flag = "" if not code else "".join(chr(0x1F1E6 + ord(ch) - 65) for ch in code if ch.isalpha())
    img = str(fr.get("img") or "")
    avatar = (f'<img src="{C.esc(img)}" alt="" loading="lazy" onerror="this.style.display=\'none\'">' if img
              else (shown[:1] or "裁"))
    sub = " ".join(x for x in (flag, country) if x)
    return ('<div class="fm-ms card mref">'
            '<div class="mref-row"><span class="mref-av">' + avatar + '</span>'
            f'<span class="mref-nm"><b>{C.esc(shown)}</b>'
            + (f'<small>{C.esc(sub)}</small>' if sub else "")
            + "</span></div></div>")


def _fm_round_matches(m: Match) -> list[dict]:
    """同轮比分：从 data/fotmob_rounds.json 按 league_id + round 取，全部真实数据。
    league_id/round 优先取本场 FotMob details（fotmob_details.json），再回退 extras。"""
    import json as _j
    from pathlib import Path as _P
    root = _P(__file__).resolve().parents[2]
    # 联赛/轮次来源：本场 details 文件（_fm_data 为空时的权威回退）
    lid, rnd = "", ""
    try:
        from matlas.fmstore import one as _fm_one
        one = _fm_one(str(m.match_id)) or {}
        lid = str(one.get("league_id") or "")
        rnd = str(one.get("round") or "").strip()
    except (OSError, ValueError):
        pass
    fm = _fm_data(m)
    lid = lid or str(fm.get("league_id") or "")
    rnd = rnd or str(fm.get("round") or "").strip()
    if not lid or not rnd:
        return []
    try:
        data = _j.loads((root / "data" / "fotmob_rounds.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    rows = []
    for x in (data.get(lid) or {}).get("matches") or []:
        if str(x.get("round") or "") != rnd:
            continue
        if not x.get("finished"):
            continue
        rows.append(x)
    return rows


def _fm_league_card(m: Match, det: dict, pre: str) -> str:
    """联赛卡：联赛名 / 轮次 / 徽标 / 同轮已结束场次比分（FotMob 真实数据）。"""
    fm = _fm_data(m)
    crest = logos.league_crest_url(m.competition)
    ic = (f'<img src="{pre}{crest}" alt="" loading="lazy">' if crest else "")
    # 联赛名/轮次：details 权威（法乙=Ligue 2 / 第16轮），回退 extras、本站字段
    import json as _j
    from pathlib import Path as _P
    _det1 = {}
    try:
        from matlas.fmstore import one as _fm_one
        _det1 = _fm_one(str(m.match_id)) or {}
    except (OSError, ValueError):
        pass
    round_num = str(_det1.get("round") or fm.get("round") or m.round or "").strip()
    round_txt = (f"第{round_num}轮" if round_num.isdigit() else round_num)
    # 中文站：联赛名用本站中文赛事名（如「法乙」），不显示 FotMob 英文 "Ligue 2"。
    league_name = str(m.competition) or str(_det1.get("league_name") or fm.get("league_name") or "")
    hd = ('<div class="mlg-hd">' + ic
          + f'<span><b>{C.esc(league_name)}</b>'
          + (f'<small>{C.esc(round_txt)}</small>' if round_txt else "") + "</span></div>")
    rows = ""
    # 优先 FotMob 同轮比分；未采集到时回退同日同联赛
    round_matches = _fm_round_matches(m)
    if round_matches:
        for x in round_matches:
            home, away = str(x.get("home") or ""), str(x.get("away") or "")
            ch = str(x.get("home_crest") or "") or logos.crest_url(x.get("home_name") or home)
            ca = str(x.get("away_crest") or "") or logos.crest_url(x.get("away_name") or away)
            gh = (f'<img src="{pre}{ch}" alt="" loading="lazy">' if ch else "")
            ga = (f'<img src="{pre}{ca}" alt="" loading="lazy">' if ca else "")
            score = str(x.get("score") or "")
            parts = score.split("-")
            hs = parts[0].strip() if len(parts) == 2 else ""
            as_ = parts[1].strip() if len(parts) == 2 else ""
            is_cur = (str(x.get("id") or "") == str(fm.get("match_id") or ""))
            cls = "mlg-match cur" if is_cur else "mlg-match"
            rows += (
                f'<div class="{cls}">'
                f'<span class="mlg-line"><span class="mlg-team">{gh}<span>{C.esc(home)}</span></span>'
                f'<span class="mlg-score">{C.esc(hs)}</span></span>'
                f'<span class="mlg-line"><span class="mlg-team">{ga}<span>{C.esc(away)}</span></span>'
                f'<span class="mlg-score">{C.esc(as_)}</span></span>'
                '<span class="mlg-ft">全场</span></div>')
    else:
        for r in _side_same_league(m, det):
            gh = (f'<img src="{pre}{r["ch"]}" alt="" loading="lazy">' if r["ch"] else "")
            ga = (f'<img src="{pre}{r["ca"]}" alt="" loading="lazy">' if r["ca"] else "")
            parts = str(r["score"]).split("-")
            hs = parts[0].strip() if len(parts) == 2 else ""
            as_ = parts[1].strip() if len(parts) == 2 else ""
            rows += (
                f'<a class="mlg-match" href="{pre}matches/{C.esc(r["mid"])}.html">'
                f'<span class="mlg-line"><span class="mlg-team">{gh}<span>{C.esc(r["home"])}</span></span>'
                f'<span class="mlg-score">{C.esc(hs)}</span></span>'
                f'<span class="mlg-line"><span class="mlg-team">{ga}<span>{C.esc(r["away"])}</span></span>'
                f'<span class="mlg-score">{C.esc(as_)}</span></span>'
                '<span class="mlg-ft">全场</span></a>')
    if not rows:
        rows = '<div class="mlg-empty">同轮暂无其他已结束场次</div>'
    more = (f'<a class="fm-ms-more" href="{pre}{_lg_href(m.competition)}">'
            '联赛专题 →</a>')
    return '<div class="fm-ms card mlg">' + hd + rows + more + "</div>"


def _insight_cn(it: dict, m: Match) -> str:
    """FotMob insight → 中文，按 localizedTextId 模板 + 真实数值渲染。"""
    tpl = str(it.get("tpl") or "")
    v = it.get("values") or []
    def pv(i: int) -> str:
        return str(v[i]) if len(v) > i else "—"
    tmap = {
        "insights_goals_team": f"近 {pv(1)} 场打进 {pv(0)} 球",
        "insights_goalless_team": f"近 {pv(0)} 场未进球",
        "insights_conceded_team": f"近 {pv(1)} 场丢 {pv(0)} 球",
        "insights_clean_sheets": f"近 {pv(0)} 场零封",
        "h2h_no_draws_v2": f"双方近 {pv(2)} 次交锋没有平局",
        "h2h_no_wins_away": f"客队近 {pv(1)} 次客场未尝胜绩",
        "insights_unbeaten": f"近 {pv(1)} 场保持不败",
        "insights_win_streak": f"取得 {pv(0)} 连胜",
        "insights_losing_streak": f"遭遇 {pv(0)} 连败",
        "insights_scoring_first": f"近 {pv(1)} 场有 {pv(0)} 场率先破门",
        "insights_most_goals": f"近 {pv(2)} 场场均进球 {pv(0)}",
        "h2h_undefeated": f"近 {pv(4)} 次交锋保持不败（{pv(3)}胜{pv(2)}平）",
        "insights_player_saves_per_match_rank_in_competition": f"场均扑救 {pv(2)} 次，联赛排名第 {pv(1)}",
        "insights_player_most_shots_on_target_for_team": f"队内射正最多，场均 {pv(2)} 次",
    }
    if tpl in tmap:
        return tmap[tpl]
    # 兜底：原文正则替换
    s = str(it.get("text") or "")
    for pat, rep in (
        (r"Have scored (\d+) goals in their last (\d+) matches", r"近 \2 场打进 \1 球"),
        (r"Haven't scored in their last (\d+) matches", r"近 \1 场未进球"),
        (r"Have conceded (\d+) goals in their last (\d+) matches", r"近 \2 场丢 \1 球"),
        (r"Haven't conceded in their last (\d+) matches", r"近 \1 场零封"),
        (r"have not drawn any of their last (\d+) matches against each other", r"近 \1 次交锋无平局"),
        (r"(.+?) is ranked (\d+) in saves per match in the competition \(([\d.]+)\)",
         r"\1 场均扑救排名联赛第 \2（\3 次）"),
        (r"(.+?) has created the most big chances for (.+?) \((\d+)\)",
         r"\1 为\2创造绝佳机会最多（\3 次）"),
    ):
        s = re.sub(pat, rep, s, flags=re.I)
    return s


def _fm_insights_card(m: Match) -> str:
    """右栏「解析」：FotMob insights 真实赛前/赛后解读（含真实数值）。"""
    fm = _fm_data(m)
    items = (fm.get("insights") or [])[:6]
    if not items:
        return ""
    rows = []
    for it in items:
        # 中文站：用 localizedTextId 模板把 FotMob insight 翻成中文（无模板时回退原文）。
        txt = _insight_cn(it, m).strip()
        color = it.get("color") or ""
        dot = (f'<i class="mins-bar" style="background:{color}"></i>' if color else
               '<i class="mins-bar" style="background:var(--blue)"></i>')
        rows.append(f'<div class="mins-row mins-en">{dot}<span>{C.esc(txt)}</span></div>')
    return ('<div class="fm-ms card mins">'
            '<div class="mref-hd">解析</div>' + "".join(rows) + '</div>')


def _fm_match_side(m: Match, pre: str = "") -> str:
    """FotMob 单场右栏：场馆 / 裁判 / 联赛同轮比分 / 解析（全部真实数据）。"""
    ex = m.extras or {}
    det = ex.get("match_detail") or {}
    cards = _fm_venue_card(m, det)
    cards += _fm_ref_card(m, det)
    cards += _fm_league_card(m, det, pre)
    cards += _fm_insights_card(m)
    return f'<aside class="fm-match-side">{cards}</aside>'


def _fm_match_review(m: Match) -> str:
    """FotMob 的 Match review：用红彩本场资讯首条的标题/摘要做概述。"""
    news = ((m.extras or {}).get("hc_news") or [])
    if not news:
        return ""
    first = news[0]
    title = str(first.get("title") or "").strip()
    summary = str(first.get("summary") or first.get("desc") or "").strip()
    if not title and not summary:
        return ""
    thumb = ""
    img = str(first.get("img") or "")
    if img:
        thumb = (f'<img src="{C.esc(img)}?imageView&thumbnail=160y110&quality=85" '
                 'alt="" loading="lazy">')
    text = ""
    if title:
        text += f'<b>{C.esc(title)}</b>'
    if summary:
        text += f'<p>{C.esc(summary[:180])}</p>'
    return ('<div class="fm-review card"><div class="fm-review-h">Match review</div>'
            f'<div class="fm-review-b">{thumb}<div>{text}</div></div></div>')


def _actual_htft(m: Match) -> str:
    """已结算场次的「实际半全场」（halfScore+fullScore 推导，主/客/平组合）。

    这是实际赛果而非预测——历史日期没有 htft 预测存档，但赛果本身含半场比分，
    可如实展示。未结算 / 缺半场比分 / 比分格式异常时返回空。
    """
    r = m.result
    if not r or not r.half_score or not r.full_score:
        return ""
    try:
        fh, fa = (int(x) for x in r.half_score.split("-"))
        sh, sa = (int(x) for x in r.full_score.split("-"))
    except ValueError:
        return ""

    def side(a: int, b: int) -> str:
        return "主" if a > b else ("客" if a < b else "平")

    return f"{side(fh, fa)}/{side(sh, sa)}"


def _mc_tags(m: Match) -> str:
    """四个维度的图标标签，命中项加 .hit 提亮。

    图标统一走 L.ICON_* 单色线性 SVG（全站一套风格，不用彩色 emoji）。
    已结算的场次在每个标签上直接应用赛果状态：命中 ✓（红提亮）/ 未中 ✗（灰），
    让历史日期页一眼看出每条结论的命中情况。
    半全场：有预测结论就展示预测并标 ✓/✗；无预测但已结算的（历史日期），
    展示「实际半全场」——由半场/全场比分推导，属赛果数据而非预测。
    """
    icon = {
        "direction": L.ICON_TARGET, "score": L.ICON_HASH,
        "goals": L.ICON_SPORTS, "htft": L.ICON_TREND,
    }
    zh = {"direction": "方向", "score": "比分", "goals": "进球", "htft": "半全场"}
    hit_of = {
        "direction": "direction_hit", "score": "score_hit",
        "goals": "goals_hit", "htft": "htft_hit",
    }
    tags = []
    for kind in ("direction", "score", "goals", "htft"):
        f = m.headline.get(kind)
        if not f:
            if kind == "htft":
                act = _actual_htft(m)
                if act:
                    tags.append(
                        f'<div class="mc-tag" title="半全场（实际赛果）">'
                        f"{L.ICON_TREND} {act}</div>"
                    )
                else:
                    tags.append(
                        '<div class="mc-tag mc-tag-ph">半全场 · 待接入</div>'
                    )
            continue
        cls = ""
        state = ""
        if m.result:
            hv = getattr(m.result, hit_of[kind], None)
            if hv is True:
                cls = " hit"
                state = f'<span class="tag-state">{L.ICON_CHECK}</span>'
            elif hv is False:
                cls = " miss"
                state = f'<span class="tag-state">{L.ICON_CROSS}</span>'
        tags.append(
            f'<div class="mc-tag{cls}" title="{zh[kind]}">'
            f"{icon[kind]} {C.esc(f.label)}{state}</div>"
        )
    return f'<div class="mc-tags">{"".join(tags)}</div>' if tags else ""


def _mc_weather(m: Match) -> str:
    """列表卡片天气行：图标 + 气温 + 降雨 + 风 + 城市，取自当日天气快照。"""
    w = (m.extras or {}).get("weather")
    if not w:
        return ""

    def fmt(v) -> str:
        return f"{v:g}" if isinstance(v, (int, float)) else "—"

    name = str(w.get("wx") or "").strip()
    bits: list[str] = []
    t_act = w.get("t_actual")
    if isinstance(t_act, (int, float)):
        bits.append(f'<span class="mc-wx-temp">{fmt(t_act)}<small>℃</small></span>')
    else:
        lo, hi = w.get("t_min"), w.get("t_max")
        if isinstance(lo, (int, float)) and isinstance(hi, (int, float)):
            bits.append(f'<span class="mc-wx-temp">{fmt(lo)}~{fmt(hi)}<small>℃</small></span>')
        elif isinstance(hi, (int, float)):
            bits.append(f'<span class="mc-wx-temp">{fmt(hi)}<small>℃</small></span>')
    if name:
        bits.append(f'<span>{C.esc(name)}</span>')
    if not bits:
        return ""
    return (
        f'<div class="mc-weather" title="{C.esc(str(w.get("city") or ""))}">'
        f'<span class="mc-wx-ico">{_wx_icon(name, w)}</span>'
        + "".join(bits)
        + "</div>"
    )


def _card_focus(m: Match) -> str:
    """卡片左下角一句话：优先取红彩「重点关注」里最有判断价值的短句。

    analyse 按主/客分组，挑一条「N连胜/连败 > 胜率占比 > 战力佳」这类硬信息，
    加队名前缀后单行展示；全是套话或 analyse 缺失时回退 main_pick。
    只改渲染口径，不动数据管道（避免全站重导）。
    """
    ex = m.extras or {}
    ana = ex.get("hc_analyse") or {}
    bad = ("顺风能力", "逆风能力", "率先进球", "对方先进球")
    best, best_score = "", 0.0
    for key, team in (("home", m.home), ("guest", m.away)):
        for raw in (ana.get(key) or []):
            s = re.sub(r"\s+", "", str(raw or "")).strip(" ，。;；")
            if not s:
                continue
            score = 0.0
            if re.search(r"\d+连(胜|败)", s):
                score += 8
            if re.search(r"胜率\s*\d|占比\s*\d|平率\s*\d", s):
                score += 5
            if "赢盘率" in s or "连续赢盘" in s:
                score += 1  # 盘口信息对普通读者价值有限，降到最后
            if "战力佳" in s:
                score += 3
            if "主场" in s or "客场" in s:
                score += 1
            if any(w in s for w in bad):
                score -= 7
            n = len(s)
            if n <= 14:
                score += 3
            elif n <= 22:
                score += 1
            elif n > 26:
                score -= 5
            if score > best_score:
                best_score = score
                # 超长句按逗号裁到完整分句，优先留含胜率/连胜的分句，不留半截词
                if len(s) > 22:
                    parts = [p for p in re.split(r"[，,]", s) if p]
                    key_parts = [p for p in parts
                                 if re.search(r"连(胜|败)|胜率|占比|平率|战力佳", p)]
                    picked = (key_parts or parts)[:2]
                    s = "，".join(picked)
                    if len(s) > 24:
                        s = picked[0]
                best = s if s.startswith(team.name) else f"{team.name}·{s}"
    if best and best_score >= 5:
        return best if len(best) <= 26 else best[:26] + "…"
    return m.main_pick or ""


def _card(cfg: Config, m: Match, *, pre: str = "", lg: str = "") -> str:
    """首页/归档列表卡片。整卡结构与 class 名对齐 qiuxiaoce 的 `.match-card`。

    `lg` 是该场联赛在当日联赛列表里的下标，写进 `data-lg` 供纯 CSS 筛选使用。
    """
    url = f"{pre}matches/{m.match_id}.html"
    footer_left = ""
    focus = _card_focus(m)
    if focus:
        footer_left = (
            '<div class="mc-footer-left">'
            '<span class="mc-highlight-icon">💡</span>'
            f'<span class="mc-highlight-text">{_focus_line(focus)}</span>'
            "</div>"
        )
    weather = _mc_weather(m)
    if footer_left or weather:
        footer = f'<div class="mc-footer">{footer_left}{weather}</div>'
    else:
        footer = ""
    attr = f' data-lg="{C.esc(lg)}"' if lg else ""
    return (
        f'<a class="match-card" href="{url}" data-live-card="{C.esc(m.match_id)}"{attr}>'
        + _mc_header(m, pre=pre)
        + '<div class="mc-body">'
        + _mc_teams(m, pre=pre)
        + _mc_tags(m)
        + footer
        + "</div></a>"
    )


def compute_ranking(days: list[Day], top: int = 10) -> list[tuple[str, int, int]]:
    """赛事命中榜：按联赛统计方向命中率，返回 [(联赛, 命中, 已结算场次), ...]。

    口径固定为「方向命中」，与卡片上的 🧭 标签同一来源；只统计已结算场次，
    未回填赛果的联赛不进榜（不做 0/0 的假 100%）。样本量并列时场次多的在前，
    避免 1 场 1 中压过 20 场 15 中。
    """
    agg: dict[str, list[int]] = {}
    for d in days:
        for m in d.matches:
            if not m.competition or not m.result:
                continue
            if m.result.direction_hit is None:
                continue
            row = agg.setdefault(m.competition, [0, 0])
            row[1] += 1
            if m.result.direction_hit:
                row[0] += 1
    rows = [(lg, hit, n) for lg, (hit, n) in agg.items() if n > 0]
    rows.sort(key=lambda x: (-(x[1] / x[2]), -x[2], x[0]))
    return rows[:top]


def _months_before(date_str: str, months: int) -> str:
    """日期字符串往前推 N 个自然月；日号超出目标月天数时取月末。"""
    import calendar
    y, m, d = (int(x) for x in date_str.split("-")[:3])
    total = y * 12 + m - 1 - months
    ny, nm0 = divmod(total, 12)
    nm = nm0 + 1
    return f"{ny:04d}-{nm:02d}-{min(d, calendar.monthrange(ny, nm)[1]):02d}"


def compute_team_ranking(days: list[Day], top: int = 10) -> list[tuple[str, int, int]]:
    """球队命中榜：口径同上，但按参赛队聚合（一支队的已结算场次）。"""
    agg: dict[str, list[int]] = {}
    for d in days:
        for m in d.matches:
            if not m.result or m.result.direction_hit is None:
                continue
            for t in (m.home.name, m.away.name):
                row = agg.setdefault(t, [0, 0])
                row[1] += 1
                if m.result.direction_hit:
                    row[0] += 1
    rows = [(t, hit, n) for t, (hit, n) in agg.items() if n > 0]
    rows.sort(key=lambda x: (-(x[1] / x[2]), -x[2], x[0]))
    return rows[:top]


def _ranking_card(rows: list[tuple[str, int, int]], pre: str = "",
                  kind: str = "league") -> str:
    """右侧 Top10 卡：结构逐字对齐 qiuxiaoce 的 .ranking-card。

    rank-index + rank-logo（徽章，缺映射退化首字圆）+ rank-name +
    rank-bar（绿色进度条）+ rank-acc（1 位小数）。kind: league=🏆赛事 / team=🛡️球队。
    """
    if not rows:
        inner = '<div class="ranking-empty">暂无可统计的已结算赛事。</div>'
    else:
        items = []
        for i, (name, hit, n) in enumerate(rows, 1):
            acc = hit / n * 100
            if kind == "team":
                logo, alt = logos.crest_url(name), "队徽"
                goto = f"{pre}teams/{C.esc(name)}.html"
            else:
                logo, alt = logos.league_crest_url(name), "徽章"
                goto = f"{pre}{_lg_href(name)}"
            img = (
                f'<img src="{pre}{C.esc(logo)}" class="rank-logo" alt="{C.esc(name)}{alt}" loading="lazy">'
                if logo
                else f'<span class="rank-logo rank-logo-ph" aria-hidden="true">{C.esc(name[:1])}</span>'
            )
            items.append(
                f'<a class="ranking-item" href="{goto}">'
                f'<div class="rank-index">{i}</div>{img}'
                f'<span class="rank-name lg-link">{C.esc(name)}</span>'
                f'<div class="rank-bar-wrap">'
                f'<div class="rank-bar" style="width:{acc:.1f}%"></div></div>'
                f'<span class="rank-acc pct">{acc:.1f}%</span></a>'
            )
        inner = f'<div class="ranking-list">{"".join(items)}</div>'
    head = f"{L.ICON_SHIELD} 球队Top 10" if kind == "team" else f"{L.ICON_TROPHY} 赛事Top 10"
    return (
        f'<div id="{"team-ranking-card" if kind == "team" else "league-ranking-card"}" class="ranking-card">'
        f'<div class="card-header">{head}</div>'
        f"{inner}</div>"
    )


def _date_input(dates: list[str], cur: str, mode: str, pre: str = "") -> str:
    """原生日历选择控件（input[type=date]，点开即日历面板）。

    dates 为可选日期（YYYY-MM-DD）；选中无数据的日期时由全局 JS 吸附到
    最近的有数据日期。mode 决定 change 行为：jump=跳日期页 / ai=切 AI 卡
    radio / odds=重渲染赔率面板 / bets=仅存值待「添加场次」读取。
    """
    import json as _json

    return (
        '<input type="date" class="date-cal" '
        f'value="{cur}" min="{min(dates)}" max="{max(dates)}" '
        f'data-mode="{mode}" data-pre="{pre}" '
        f"data-dates='{_json.dumps(dates, separators=(',', ':'))}'>"
    )


def build_ai_digest(days: list[Day], top_n_dates: int = 6) -> list[tuple]:
    """右栏「AI 预测」卡数据：最近若干交易日的报告预测首选（方向/比分/进球/半全场）。

    每场取各维 rank==1 的首选结论 + 概率，与左侧卡片标签同一数据源（jinbet 报告）；
    某维缺失就少一颗 chip，不硬凑。返回 [(date, 场数, [item]), ...]，最新日期在前，
    item = {id, code, lg, home, away, picks: [(kind, label, prob)]}，lg 供卡内赛事筛选。
    """
    ds = sorted(days, key=lambda d: d.date)[-top_n_dates:]
    out = []
    for d in reversed(ds):
        items = []
        for m in sort_matches(d.matches):
            picks = []
            for kind in ("direction", "score", "goals", "htft"):
                fs = m.forecasts_of(kind)
                if fs:
                    picks.append((kind, fs[0].label, fs[0].prob))
            items.append({
                "id": m.match_id, "code": m.code, "lg": m.competition or "",
                "home": m.home.name, "away": m.away.name, "picks": picks,
            })
        out.append((d.date, len(items), items))
    return out


def _ai_card(digest: list[tuple], pre: str = "") -> str:
    """右栏「AI 预测」卡：筛选与左侧赛程完全同构，独立成条。

    结构 = 卡头标题 + 筛选条（‹ 日期 › + 「筛选」按钮，与左侧同款）+
    收起式面板（时间行 = 同款按月分组下拉；赛事行 = 同款芯片）+ 场次列表。
    隐藏 radio 只是状态载体：下拉/箭头经全局 JS 改其选中态，内容显隐仍走
    纯 CSS（body:has）规则。概率一律走 C.prob_tag（pct 红线口径）。
    """
    if not digest:
        return ""
    lg_idx: dict[str, str] = {}
    for _, _, items in digest:
        for it in items:
            if it["lg"] and it["lg"] not in lg_idx:
                lg_idx[it["lg"]] = str(len(lg_idx))

    radios, date_spans, bodies, rules = [], [], [], []
    dates_all: list[str] = []
    first = True
    for i, (date, n, items) in enumerate(digest):
        if not items:
            continue
        lab = f"{int(date[5:7])}月{int(date[8:10])}日 ({n}场)"
        checked = " checked" if first else ""
        first = False
        dates_all.append(date)
        radios.append(
            f'<input type="radio" name="aid" id="aid-{i}" class="fp-radio"{checked}>'
        )
        rules.append(f'body:has(#aid-{i}:checked) .ai-body-{i}{{display:block}}')
        # 筛选条日期随 radio 联动显隐（纯 CSS）
        date_spans.append(f'<span class="ai-date ai-date-{i}">{C.esc(lab)}</span>')
        rules.append(
            f'body:has(#aid-{i}:checked) .ai-date-{i}{{display:inline}}'
        )
        rows = []
        for it in items:
            chips = "".join(
                f'<span class="ai-chip">{icon} {C.esc(label)} {C.prob_tag(p)}</span>'
                for icon, (kind, label, p) in zip(
                    (L.ICON_TARGET, L.ICON_HASH, L.ICON_SPORTS, L.ICON_TREND),
                    it["picks"], strict=False,
                )
            )
            code = f'<span class="ai-m-code">{C.esc(it["code"])}</span>' if it["code"] else ""
            lg_attr = f' data-lg="{lg_idx[it["lg"]]}"' if it["lg"] in lg_idx else ""
            rows.append(
                f'<a class="ai-m" href="{pre}matches/{it["id"]}.html"{lg_attr}>'
                f'<div class="ai-m-head">{code}'
                f'<span class="ai-m-vs">{C.esc(it["home"])} vs {C.esc(it["away"])}</span></div>'
                f'<div class="ai-m-picks">{chips}</div></a>'
            )
        bodies.append(f'<div class="ai-body ai-body-{i}">{"".join(rows)}</div>')

    # 赛事行：全部（默认）+ 各联赛；选中某联赛时其余场次隐藏
    lg_opts = [
        '<input type="radio" name="ail" id="ail-all" class="fp-radio" checked>'
        '<label class="fp-opt" for="ail-all">全部</label>'
    ]
    for name, idx in lg_idx.items():
        lg_opts.append(
            f'<input type="radio" name="ail" id="ail-{idx}" class="fp-radio">'
            f'<label class="fp-opt" for="ail-{idx}">{C.esc(name)}</label>'
        )
        rules.append(
            f'body:has(#ail-{idx}:checked) #ai-pred-card '
            f'.ai-m:not([data-lg="{idx}"]){{display:none}}'
        )
    # 面板展开：#afp-toggle 与左侧 #fp-toggle 同机制但独立 id，互不影响
    rules.insert(0, "body:has(#afp-toggle:checked) #ai-filter-panel{display:block}")
    # 日期联动 span 在筛选条（.v4-date）里：默认全隐，选中项由 body:has 显示。
    # 注意筛选条已移出卡片，选择器必须是 .ai-bar 而非 .ai-pred-card
    rules.insert(0, ".ai-bar .ai-date{display:none}")

    # 筛选条：与左侧同款且完全独立在卡片外（‹ 更早一天 · 日期 · 更晚一天 › +
    # 筛选按钮）。列表最新在前：‹ = selectedIndex+1，› = selectedIndex-1（JS 处理）。
    bar = (
        '<div class="v4-filter-bar ai-bar">'
        '<div class="v4-date-nav">'
        f'<a class="v4-day-arrow" href="#" data-aid-step="1" aria-label="前一天">{L.ICON_CHEV_L}</a>'
        f'<div class="v4-date">{L.ICON_CALENDAR} {"".join(date_spans)}</div>'
        f'<a class="v4-day-arrow" href="#" data-aid-step="-1" aria-label="后一天">{L.ICON_CHEV_R}</a>'
        "</div>"
        '<label class="v4-filter-btn" for="afp-toggle">'
        f'<span>{L.ICON_FILTER} 筛选</span></label>'
        "</div>"
    )
    panel = (
        '<div id="ai-filter-panel">'
        '<div class="fp-row"><div class="fp-label">时间:</div>'
        f"{_date_input(dates_all, dates_all[0], 'ai')}"
        "</div>"
        '<div class="fp-row"><div class="fp-label">赛事:</div>'
        f'<div class="fp-options">{"".join(lg_opts)}</div></div>'
        "</div>"
    )
    return (
        "<style>" + "".join(rules) + "</style>"
        # 筛选条完全独立在卡片外：与左侧筛选条同级、同款白条
        f"{bar}"
        '<div id="ai-pred-card" class="ranking-card ai-pred-card">'
        f'{"".join(radios)}'
        f'<input type="checkbox" id="afp-toggle" class="fp-toggle">'
        f'<div class="card-header">{L.ICON_CPU} AI 预测</div>'
        f"{panel}"
        f'{"".join(bodies)}'
        "</div>"
    )


_FM_RED_CACHE: dict[str, tuple[int, int]] = {}


def _fotmob_red_counts(match_id: str) -> tuple[int, int]:
    """FotMob 明细里的当场红牌张数（主,客）；旧 ESPN extras 尚未回填时兜底。"""
    if match_id in _FM_RED_CACHE:
        return _FM_RED_CACHE[match_id]
    home = away = 0
    try:
        p = Path(__file__).resolve().parents[2] / "data" / "fotmob_details" / f"{match_id}.json"
        events = json.loads(p.read_text(encoding="utf-8")).get("events") or []
        for e in events:
            if e.get("type") == "Card" and "red" in str(e.get("card") or "").lower():
                if e.get("is_home"):
                    home += 1
                else:
                    away += 1
    except (OSError, ValueError, TypeError):
        pass
    _FM_RED_CACHE[match_id] = (home, away)
    return home, away


def _red_cards_count_html(home: object, away: object) -> str:
    """按主/客红牌张数渲染比分上方的小红卡；0-0 返回空串。"""
    try:
        h, a = int(home or 0), int(away or 0)
    except (TypeError, ValueError):
        return ""
    if h <= 0 and a <= 0:
        return ""
    def bars(n: int) -> str:
        return "".join('<i class="fm-rc-bar"></i>' for _ in range(min(n, 5)))
    return (
        '<span class="fm-redcards" title="当场红牌 主 '
        f'{h} · 客 {a}">'
        f'<span class="fm-rc-side home">{bars(h)}</span>'
        f'<span class="fm-rc-side away">{bars(a)}</span>'
        "</span>"
    )


def _red_cards_html(m: Match) -> str:
    """历史比分上方的当场红牌方块（FotMob 样式）。

    数据来自 ESPN 赛后事件（m.extras['red_cards']），只有真实赛后数据才显示。
    主队红牌方块在比分左侧上方，客队在右侧上方；几张牌几个红色小竖条。
    无数据或无红牌时不渲染，保持比分区干净。
    """
    rc = (m.extras or {}).get("red_cards") or {}
    try:
        h, a = int(rc.get("home") or 0), int(rc.get("away") or 0)
    except (TypeError, ValueError):
        return ""
    if h <= 0 and a <= 0:
        h, a = _fotmob_red_counts(str(getattr(m, "match_id", "") or ""))
    return _red_cards_count_html(h, a)


def _fm_match_row(m: Match, pre: str = "", *, show_date: bool = False,
                  day_date: str = "") -> str:
    """每场一个「灰头 + 白身」圆角矩形卡（对齐 FotMob）。

    灰头：联赛徽 + 联赛名 + 竞彩编号 + 开赛时间；右侧实时分钟徽章 /
    结束后的 ✔/✘ 命中印章 / 关注星标。
    白身：外侧队名 + 内侧队徽 + 比分（半场比分同行小字）+ 四维预测标签 + 情报天气。
    show_date：跨日列表在已结束场次无开赛时间时，用日期占位避免灰头状态栏空白。
    """
    if len(m.match_id) >= 10:
        date_txt = f"{int(m.match_id[5:7])}/{int(m.match_id[8:10])}"
    else:
        date_txt = ""
    time_txt = m.kickoff[-5:] if m.kickoff else ""
    finished = bool(m.result and m.result.full_score)
    live_cls = "live" if (m.result is None and time_txt) else ""
    kick_day = m.kickoff[:10] if len(m.kickoff) >= 10 else ""
    next_day = bool(day_date and kick_day and kick_day > day_date)
    if finished:
        state = "" if (time_txt or not show_date) else date_txt
        state_html = f'<small class="fm-next-day">+1天</small>{C.esc(state)}' if (next_day and state) else C.esc(state)
        score = C.esc(m.result.full_score)
    else:
        state, score = time_txt[:5], "VS"
        state_html = (f'<small class="fm-next-day">+1天</small>{C.esc(state)}' if next_day else C.esc(state))
    # 半场比分放在全场比分下方（两行）；由 CSS 绝对定位不撑高对齐，行高整体加高留位。
    half = ""
    if finished and m.result.half_score:
        half = f'<small class="fm-half">{C.esc(m.result.half_score)}</small>'
    url = f"{pre}matches/{m.match_id}.html"

    def side(t, away=False) -> str:
        # 队名/队徽整块与比分同属该场入口，点击一律进单场详情页（外侧队名、内侧队徽）。
        cls = "fm-side away" if away else "fm-side"
        crest = C.crest_img(t, cls="fm-crest", pre=pre)
        name = f'<span>{C.esc(t.name)}</span>'
        inner = (crest + name) if away else (name + crest)
        return f'<span class="{cls}" data-goto="{C.esc(url)}">{inner}</span>'

    # 白身下半：四维标签（居中）+ 重点短句 + 天气，实时刷新只换比分不动这里。
    tags = _mc_tags(m)
    focus = _card_focus(m)
    fl = ""
    if focus:
        fl = ('<div class="mc-footer-left"><span class="mc-highlight-icon">💡</span>'
              f'<span class="mc-highlight-text">{_focus_line(focus)}</span></div>')
    pred_parts = ""
    if tags:
        pred_parts += f'<div class="fm-pred-tags">{tags}</div>'
    if fl or _mc_weather(m):
        pred_parts += f'<div class="mc-footer">{fl}{_mc_weather(m)}</div>'
    pred = f'<div class="fm-pred">{pred_parts}</div>' if pred_parts else ""

    # 右侧结束印章：与旧卡片同一口径（方向命中红✔/未中黑✘）；实时刷新会盖章。
    top_dir = (m.forecasts_of("direction") or [None])[0]
    pick_attr = f' data-pick="{C.esc(top_dir.label)}"' if top_dir else ""
    if finished and m.result.direction_hit is not None:
        cls = "stamp-red" if m.result.direction_hit else "stamp-black"
        mark = "✔" if m.result.direction_hit else "✘"
        stamp = f'<div class="prediction-stamp {cls}" data-live="stamp"{pick_attr}>{mark}</div>'
    else:
        stamp = f'<div class="prediction-stamp" data-live="stamp"{pick_attr} hidden></div>'

    # 灰头：联赛徽 + 联赛名 + 编号 + 开赛时间；右侧一组放实时状态 / 印章（按用户要求不显示星标）。
    lg_crest = logos.league_crest_url(m.competition)
    lg_ic = (f'<img class="fm-card-lg" src="{pre}{lg_crest}" alt="" loading="lazy">'
             if lg_crest else "")
    lg_name = (f'<span class="fm-card-lgname">{C.esc(_lg_label(m.competition))}</span>'
               if m.competition else "")
    code = f'<span class="fm-card-code">{C.esc(m.code)}</span>' if m.code else ""
    kick = m.kickoff[-5:] if m.kickoff else ""
    head = (
        '<div class="fm-card-head">'
        f'{lg_ic}{lg_name}{code}'
        '<span class="fm-card-right">'
        f'<span class="fm-card-time {live_cls}" data-fm-state>{state_html}</span>'
        '<span class="mc-live" data-live="status" hidden></span>'
        f'{stamp}'
        '</span></div>'
    )
    return (
        f'<div class="fm-match" data-live-card="{C.esc(m.match_id)}"'
        f' data-goto="{C.esc(url)}"'
        f' data-home="{C.esc(m.home.name)}" data-away="{C.esc(m.away.name)}"'
        f' data-comp="{C.esc(m.competition)}">'
        f'{head}'
        f'<a class="fm-row" href="{url}">'
        f'{side(m.home)}'
        f'<span class="fm-score" data-live="score">{_red_cards_html(m)}{score}{half}</span>'
        f'{side(m.away, away=True)}'
        "</a>"
        f'{pred}'
        "</div>"
    )


def _fm_fixture_row(r: dict, pre: str = "", day_date: str = "") -> str:
    """只有竞彩赛程、尚无分析报告的场次（如周一001）。

    与 _fm_match_row 同构（编号 | 开赛时间 | 队名+徽 | VS | 徽+队名），
    但没有单场落地页，链接回比赛列表；整行标 fm-pending 以区别于已分析场次。
    """
    code = str(r.get("code") or "")
    raw_kick = str(r.get("kickoff") or r.get("time") or "").strip()
    time_txt = (raw_kick[-5:] if len(raw_kick) > 5 else raw_kick)[:5]
    kick_day = raw_kick[:10] if len(raw_kick) >= 10 and raw_kick[4:5] == "-" else ""
    next_day = bool(day_date and kick_day and kick_day > day_date)
    home, away = str(r.get("home") or ""), str(r.get("away") or "")
    league = str(r.get("league") or "")

    def crest(name: str) -> str:
        src = logos.crest_url(name)
        return (f'<img class="fm-crest" src="{pre}{src}" alt="" loading="lazy">'
                if src else f'<span class="fm-crest crest-ph">{C.esc(name[:1])}</span>')

    lg_crest = logos.league_crest_url(league) if league else ""
    lg_ic = (f'<img class="fm-card-lg" src="{pre}{lg_crest}" alt="" loading="lazy">'
             if lg_crest else "")
    lg_name = f'<span class="fm-card-lgname">{C.esc(_lg_label(league))}</span>' if league else ""
    code_html = f'<span class="fm-card-code">{C.esc(code)}</span>' if code else ""
    head = (
        '<div class="fm-card-head">'
        f'{lg_ic}{lg_name}{code_html}'
        '<span class="fm-card-right">'
        f'<span class="fm-card-time live" data-fm-state>'
        + (f'<small class="fm-next-day">+1天</small>{C.esc(time_txt)}' if next_day else C.esc(time_txt))
        + '</span>'
        '<span class="mc-live" data-live="status" hidden></span>'
        '</span></div>'
    )
    return (
        '<div class="fm-match fm-pending-card">'
        f'{head}'
        '<a class="fm-row fm-pending" href="' + pre + 'matches.html">'
        f'<span class="fm-side" data-goto="{pre}matches.html"><span>{C.esc(home)}</span>'
        f'{crest(home)}</span>'
        '<span class="fm-score" data-live="score">VS</span>'
        f'<span class="fm-side away" data-goto="{pre}matches.html">{crest(away)}'
        f'<span>{C.esc(away)}</span></span>'
        "</a></div>"
    )


def _fm_news_col(ms: list[Match], pre: str = "") -> str:
    """FotMob 右栏：汇总各场新闻动态，标题 + 缩略图 + 来源时间，取前若干条。"""
    items: list[tuple[str, str, str, str]] = []  # (title, meta, img, url)
    for m in ms:
        for n in ((m.extras or {}).get("hc_news") or [])[:3]:
            title = str(n.get("title") or "").strip()
            # 外部新闻标题中的百分比是新闻事实，不是站内预测概率；按红线口径转全角，避免误报裸百分比。
            title = re.sub(r"(\d+(?:\.\d+)?)%", r"\1％", title)
            if not title:
                continue
            when = str(n.get("time") or "")
            src = str(n.get("source") or "")
            meta = " · ".join(x for x in (src, when) if x)
            img = str(n.get("img") or "")
            url = f"{pre}news/{m.match_id}-{n.get('id')}.html" if n.get("id") else ""
            items.append((title, meta, img, url))
        if len(items) >= 24:
            break
    if not items:
        # 兜底：上游 hc_news 缺失时，从站内 news.json 汇总当日各场相关新闻
        try:
            _np = Path(__file__).resolve().parents[2] / "data" / "next" / "news.json"
            _news = json.loads(_np.read_text(encoding="utf-8")) if _np.exists() else []
        except (OSError, ValueError):
            _news = []
        ids = {m.match_id for m in ms}
        for n in _news if isinstance(_news, list) else []:
            if str(n.get("match_id") or "") not in ids:
                continue
            title = str(n.get("title") or "").strip()
            if not title:
                continue
            meta = " · ".join(x for x in (str(n.get("competition") or ""), str(n.get("time") or "")) if x)
            img = str(n.get("img") or "")
            url = f"{pre}news/{n.get('slug')}.html" if n.get("slug") else ""
            items.append((title, meta, img, url))
            if len(items) >= 20:
                break
    items = items[:20]
    if not items:
        return ""
    rows = ""
    for title, meta, img, url in items:
        thumb = (f'<img src="{C.esc(img)}?imageView&thumbnail=160y110&quality=85" '
                 'alt="" loading="lazy">') if img else ""
        head = f'<a href="{C.esc(url)}"><b>{C.esc(title)}</b></a>' if url else f"<b>{C.esc(title)}</b>"
        # 外层用 div 避免 <a> 嵌套导致 DOM 重排（标题本身已是链接）
        rows += (
            '<div class="fm-news-item">'
            f'<span class="fm-nt">{head}<small>{C.esc(meta)}</small></span>{thumb}'
            "</div>"
        )
    return rows


def _fm_standings_carousel(boards: dict[str, dict[str, list[dict]]],
                           pre: str = "") -> str:
    """FotMob 右栏底部：主流联赛积分榜轮播卡（含分页点与左右箭头）。

    boards 来自 standings_pages._load_boards；只取有数据的主流联赛，
    每卡展示完整联赛榜（全部球队：名次/队徽/队名/场次/净胜球/积分），点击进联赛积分榜页。
    """
    featured = [
        ("英超", "England"), ("欧冠", "International"), ("西甲", "Spain"),
        ("德甲", "Germany"), ("意甲", "Italy"),
    ]
    cards, dots = [], []
    idx = 0
    for lg, country in featured:
        groups = boards.get(lg) or {}
        # 只取单一最优源：优先场次最多且带进失球的组（如 sporttery「Regular Season」）。
        # 不同源的队名不一致（布莱顿/布赖顿）且轮次不同（10场/15场），混用会导致
        # 同一名次出现两次、球队重复。取最新最全的一组，保证名次唯一、数据自洽。
        best: list[dict] = []
        best_score = None
        for rs in groups.values():
            if not rs:
                continue
            has_ga = any(r.get("ga") is not None for r in rs)
            max_p = max((int(r.get("p") or 0) for r in rs), default=0)
            score = (1 if has_ga else 0, max_p, len(rs))
            if best_score is None or score > best_score:
                best_score, best = score, rs
        merged: dict[str, dict] = {}
        for r in best:
            name = str(r.get("name") or "").strip()
            if not name:
                continue
            cur = merged.setdefault(name, {})
            for k in ("rank", "p", "w", "d", "l", "gf", "ga", "gd", "pts"):
                if r.get(k) is not None and cur.get(k) is None:
                    cur[k] = r[k]
            cur["name"] = name
        # 净胜球：数据源 gd 可能是字符串（如 "+13"），先归一成数字；
        # 缺失时从 gf-ga 现算（与联赛专题页同口径）。都不臆造。
        for r in merged.values():
            gdv = r.get("gd")
            if isinstance(gdv, str) and gdv.strip():
                try:
                    r["gd"] = int(float(gdv.strip().lstrip("+")))
                except (ValueError, TypeError):
                    pass
            elif gdv is None and r.get("gf") is not None and r.get("ga") is not None:
                try:
                    r["gd"] = int(float(r["gf"]) - float(r["ga"]))
                except (ValueError, TypeError):
                    pass
        rows = sorted(merged.values(),
                      key=lambda r: (r.get("rank") is None, r.get("rank") or 999))
        if not rows:
            continue
        idx += 1
        dots.append(
            f'<button type="button" class="fm-st-dot{" is-active" if idx == 1 else ""}" '
            f'data-st-index="{idx}" aria-label="{C.esc(lg)}" aria-pressed="{"true" if idx == 1 else "false"}"></button>'
        )
        crest = logos.league_crest_url(lg)
        ic = (f'<img src="{pre}{crest}" alt="" loading="lazy">' if crest else "")
        trs = ""
        for r in rows:
            name = str(r.get("name") or r.get("zh") or "")
            team_crest = logos.crest_url(name)
            tc = (f'<img src="{pre}{team_crest}" alt="" loading="lazy">'
                  if team_crest else '<span class="fm-st-ph"></span>')
            gd = r.get("gd")
            gd_txt = f"{gd:+d}" if isinstance(gd, (int, float)) else "—"
            trs += (
                '<tr>'
                f'<td class="fm-st-rk">{C.esc(str(r.get("rank") or ""))}</td>'
                f'<td class="fm-st-tm"><span class="fm-st-wrap">{tc}<span>{C.esc(name)}</span></span></td>'
                f'<td class="fm-st-p">{C.esc(str(r.get("p") or "—"))}</td>'
                f'<td class="fm-st-gd">{C.esc(gd_txt)}</td>'
                f'<td class="fm-st-pts">{C.esc(str(r.get("pts") or "—"))}</td>'
                "</tr>"
            )
        cards.append(
            f'<div class="fm-st-card p{idx}{" is-active" if idx == 1 else ""}" data-st-card="{idx}">'
            f'<div class="fm-st-head"><div><b>{C.esc(lg)}</b><small>{C.esc(country)}</small></div>'
            f'<span class="fm-st-logo">{ic}</span></div>'
            '<table class="fm-st-tbl"><thead><tr>'
            '<th>#</th><th></th><th>场</th><th>净</th><th>分</th>'
            f'</tr></thead><tbody>{trs}</tbody></table>'
            "</div>"
        )
    if not cards:
        return ""
    n = len(cards)
    chev_left = ('<svg width="25" height="25" viewBox="0 0 25 25" aria-hidden="true">'
                 '<circle cx="12.5" cy="12.5" r="12.5" fill="#f5f5f5"/>'
                 '<path d="M14.1 7.1 8.7 12.5l5.4 5.4" fill="none" stroke="#222" '
                 'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    chev_right = ('<svg width="25" height="25" viewBox="0 0 25 25" aria-hidden="true">'
                  '<circle cx="12.5" cy="12.5" r="12.5" fill="#f5f5f5"/>'
                  '<path d="M10.9 7.1l5.4 5.4-5.4 5.4" fill="none" stroke="#222" '
                  'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    return (
        '<div class="fm-st-carousel" style="--fm-st-n:' + str(n) + '" aria-label="主流联赛积分榜轮播">'
        + '<div class="fm-st-nav">'
        + f'<button type="button" class="fm-st-arrow fm-st-prev" aria-label="上一个联赛">{chev_left}</button>'
        + '<div class="fm-st-dots">' + "".join(dots) + "</div>"
        + f'<button type="button" class="fm-st-arrow fm-st-next" aria-label="下一个联赛">{chev_right}</button>'
        + "</div>"
        + '<div class="fm-st-panes">' + "".join(cards) + "</div>"
        "</div>"
    )


_FM_TEAM_DIR = Path(__file__).resolve().parents[2] / "assets" / "logo" / "fmteams"
_FM_CC_COUNTRY = {
    "ENG": "England", "ITA": "Italy", "GER": "Germany", "NED": "Netherlands",
    "AUS": "Australia", "KSA": "Saudi Arabia", "USA": "United States",
    "ESP": "Spain", "FRA": "France", "JPN": "Japan", "KOR": "South Korea",
    "POR": "Portugal", "BRA": "Brazil", "NOR": "Norway", "SWE": "Sweden",
    "INT": "International",
}
_FM_COUNTRY_ZH = {en: zh for en, _flag, zh in _COUNTRIES}
_FM_PLACEHOLDER_RE = re.compile(r"^(winner|loser|tbd|tba|1st|2nd|3rd|group)\b", re.I)
_FM_TID_CACHE: dict[str, str] = {}
_FM_TEAM_ZH_CACHE: dict[str, str] | None = None


def _fm_team_zh(name: str) -> str:
    """非竞彩队名英文→中文：163 今日页核对表 + 既有 MANUAL_EN 中英对应；查不到保留原英文。"""
    global _FM_TEAM_ZH_CACHE
    if _FM_TEAM_ZH_CACHE is None:
        try:
            raw = json.loads((Path(__file__).resolve().parents[2] / "data" / "fotmob_team_zh.json")
                             .read_text(encoding="utf-8"))
            _FM_TEAM_ZH_CACHE = raw.get("names") or {}
        except (OSError, ValueError):
            _FM_TEAM_ZH_CACHE = {}
    return _FM_TEAM_ZH_CACHE.get(name, name)


def _fm_local(utc: str) -> dt.datetime | None:
    """FotMob utc 字符串 → 北京时间 datetime。"""
    s = str(utc or "").strip()[:19]
    if len(s) < 19:
        return None
    try:
        return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%S") + dt.timedelta(hours=8)
    except ValueError:
        return None


def _fm_round_label(round_: Any) -> str:
    s = str(round_ or "").strip()
    if not s:
        return ""
    if s.isdigit():
        return f"第{s}轮"
    t = s.lower()
    m = re.match(r"^group stage - round (\d+)$", t)
    if m:
        return f"小组赛第{m.group(1)}轮"
    m = re.match(r"^(\d+)(?:st|nd|rd|th) round$", t)
    if m:
        return f"第{m.group(1)}轮"
    if t == "final":
        return "决赛"
    if t == "bronze":
        return "季军赛"
    if t in ("semi-finals", "semi-final"):
        return "半决赛"
    if t in ("quarter-finals", "quarter-final"):
        return "四分之一决赛"
    if t == "8th finals":
        return "1/8决赛"
    if re.fullmatch(r"1/\d+", s):
        return "半决赛" if s == "1/2" else f"{s}决赛"
    if t == "preliminary round":
        return "预选赛"
    return s


def _fm_extra_groups(day_date: str, ms: list[Match],
                     fixtures: list[dict]) -> list[tuple[str, dict, list[dict]]]:
    """销售日（D 12:00 ~ D+1 12:00 北京时间）内的非竞彩赛程，按联赛分组。

    数据取自 FotMob 赛程库；已进入当日竞彩（站内场次 + 带编号赛程）的对阵剔除。
    """
    root = Path(__file__).resolve().parents[2] / "data"

    def _load(name: str) -> Any:
        try:
            return json.loads((root / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    fx = _load("fotmob_fixtures.json") or {}
    lgs = _load("fotmob_leagues.json") or {}
    ids = _load("fotmob_team_ids.json") or {}
    live = ((_load("fotmob_live.json") or {}).get("matches")) or {}
    red_history = ((_load("fotmob_red_cards.json") or {}).get("matches")) or {}
    try:
        lo = dt.datetime.fromisoformat(f"{day_date}T12:00:00")
    except ValueError:
        return []
    hi = lo + dt.timedelta(days=1)

    jc_pairs: list[tuple[str, str]] = [(m.home.name, m.away.name) for m in ms]
    for r in fixtures or []:
        if r.get("code"):
            jc_pairs.append((str(r.get("home") or ""), str(r.get("away") or "")))

    def tid_of(name: str) -> str:
        if name in _FM_TID_CACHE:
            return _FM_TID_CACHE[name]
        tid = str(ids.get(name) or "")
        if not tid:
            for k, v in ids.items():
                if _same_fx(k, name):
                    tid = str(v)
                    break
        _FM_TID_CACHE[name] = tid
        return tid

    jc_ids = {(tid_of(h), tid_of(a)) for h, a in jc_pairs if h and a}
    jc_ids = {p for p in jc_ids if p[0] and p[1]}

    out: dict[str, list[dict]] = {}
    for lg, info in (fx.get("leagues") or {}).items():
        for m in (info or {}).get("matches") or []:
            local = _fm_local(m.get("utc") or "")
            if not local or not (lo <= local < hi):
                continue
            hm, am = m.get("home") or {}, m.get("away") or {}
            hname = str(hm.get("name") or "").strip()
            aname = str(am.get("name") or "").strip()
            if not hname or not aname:
                continue
            if _FM_PLACEHOLDER_RE.match(hname) or _FM_PLACEHOLDER_RE.match(aname):
                continue
            if (str(hm.get("id") or ""), str(am.get("id") or "")) in jc_ids:
                continue
            if any(_same_fx(hname, h) and _same_fx(aname, a) for h, a in jc_pairs):
                continue
            row = dict(m)
            lv = live.get(str(m.get("id") or "")) if isinstance(live, dict) else None
            if isinstance(lv, dict):
                row["finished"] = bool(lv.get("finished"))
                row["started"] = bool(lv.get("started"))
                row["cancelled"] = bool(lv.get("cancelled"))
                if lv.get("score") and (row["finished"] or row["started"]):
                    row["score"] = str(lv["score"])
                row["minute"] = str(lv.get("minute") or "")
                if isinstance(lv.get("red_cards"), dict):
                    row["red_cards"] = lv["red_cards"]
            if not isinstance(row.get("red_cards"), dict):
                rc_hist = red_history.get(str(m.get("id") or ""))
                if isinstance(rc_hist, dict):
                    row["red_cards"] = rc_hist
            out.setdefault(lg, []).append(row)

    groups: list[tuple[str, str, dict, list[dict]]] = []
    for lg, arr in out.items():
        arr.sort(key=lambda m: str(m.get("utc") or ""))
        groups.append((str(arr[0].get("utc") or ""), lg, lgs.get(lg) or {}, arr))
    groups.sort(key=lambda x: (x[0], x[1]))
    return [(lg, info, arr) for _, lg, info, arr in groups]


def _fm_extra_card(idx: int, lg: str, league: dict, matches: list[dict],
                   day_date: str, pre: str = "") -> str:
    """非竞彩联赛分组卡：灰头（联赛徽 + 地区·联赛 + 轮次 + 折叠箭头）+ 行列表。"""
    label = _lg_label(lg)
    country = _LEAGUE_COUNTRY.get(lg) or _FM_CC_COUNTRY.get(
        str(league.get("country") or ""), "")
    zh = _FM_COUNTRY_ZH.get(country, "")
    title = f"{zh} - {label}" if zh and zh != "国际" else label
    rounds: list[str] = []
    for m in matches:
        rl = _fm_round_label(m.get("round"))
        if rl and rl not in rounds:
            rounds.append(rl)
    if rounds:
        title += " " + " / ".join(rounds[:1])

    crest = logos.league_crest_url(lg)
    ic = (f'<img class="fm-card-lg" src="{pre}{crest}" alt="" loading="lazy">'
          if crest else "")

    def crest_img(tid: str, name: str) -> str:
        if tid.isdigit() and (_FM_TEAM_DIR / f"{tid}.png").exists():
            return (f'<img class="fm-crest" src="{pre}assets/logo/fmteams/{tid}.png"'
                    ' alt="" loading="lazy">')
        return f'<span class="fm-crest crest-ph">{C.esc(name[:1])}</span>'

    after_cnt = 0
    locals_ = []
    for m in matches:
        local = _fm_local(m.get("utc") or "")
        locals_.append(local)
        if local and local.date().isoformat() > day_date:
            after_cnt += 1
    sep_pending = 0 < after_cnt < len(matches)
    rows_html: list[str] = []
    for m, local in zip(matches, locals_):
        if sep_pending and local and local.date().isoformat() > day_date:
            rows_html.append(
                f'<div class="fm-xsep">{after_cnt} 场比赛在午夜后开始</div>')
            sep_pending = False
        hm, am = m.get("home") or {}, m.get("away") or {}
        hname = _fm_team_zh(str(hm.get("name") or ""))
        aname = _fm_team_zh(str(am.get("name") or ""))
        finished = bool(m.get("finished"))
        started = bool(m.get("started"))
        cancelled = bool(m.get("cancelled"))
        score = str(m.get("score") or "").strip()
        hhmm = local.strftime("%H:%M") if local else ""
        next_day = bool(local and local.date().isoformat() > day_date)
        # 时间/状态一律放行右上角（与竞彩灰头的 .fm-card-time/.mc-live 位置一致）；
        # 中间与竞彩白身一致：未开赛显示 VS，进行中/已结束显示比分。
        if cancelled and not finished:
            pill, pill_cls, mid = "延期", "", "VS"
        elif finished:
            sc_disp = re.sub(r"\s*-\s*", " - ", score) if score else "VS"
            pill, pill_cls, mid = "全场", "", sc_disp
        elif started:
            minute = str(m.get("minute") or "")
            sc_disp = re.sub(r"\s*-\s*", " - ", score) if score else "VS"
            pill, pill_cls, mid = (minute or "进行中"), " live", sc_disp
        else:
            pill = (f'<small>+1天</small>{C.esc(hhmm)}' if next_day else C.esc(hhmm))
            pill_cls, mid = " time", "VS"
        mid_id = str(m.get("id") or "")
        rc0 = m.get("red_cards") or {}
        red_html = _red_cards_count_html(rc0.get("home") or 0, rc0.get("away") or 0)
        rows_html.append(
            f'<div class="fm-row fm-xrow" data-fx-live="fx-fm-{C.esc(mid_id)}"'
            f' data-fx-date="{C.esc(day_date)}" data-fx-kick="{C.esc(hhmm)}"'
            f' data-fx-next="{"1" if next_day else "0"}">'
            f'<span class="fm-xpill{pill_cls}" data-fx="pill">{pill}</span>'
            f'<span class="fm-side"><span>{C.esc(hname)}</span>'
            f'{crest_img(str(hm.get("id") or ""), hname)}</span>'
            f'<span class="fm-score" data-fx="score">{red_html}{C.esc(mid)}</span>'
            f'<span class="fm-side away">{crest_img(str(am.get("id") or ""), aname)}'
            f'<span>{C.esc(aname)}</span></span>'
            "</div>"
        )
    return (
        '<div class="fm-xcard">'
        f'<input type="checkbox" id="fm-xg-{idx}" class="fm-xg-toggle" checked>'
        f'<label for="fm-xg-{idx}" class="fm-card-head fm-xhead">'
        f'{ic}<span class="fm-card-lgname">{C.esc(title)}</span>'
        '<span class="fm-card-right"><span class="fm-xarrow">▾</span></span>'
        "</label>"
        f'<div class="fm-xbody">{"".join(rows_html)}</div>'
        "</div>"
    )


def _fm_home_body(cfg: Config, day: Day, ms: list[Match], *,
                  dates: list[str] | None = None, pre: str = "",
                  all_leagues: list[str] | None = None,
                  fixtures: list[dict] | None = None,
                  boards: dict[str, dict[str, list[dict]]] | None = None) -> str:
    """FotMob 三栏：顶级联赛导航 / 比赛行 / 新闻图文。

    pre 供 days/ 归档页复用（传 "../"），使链接深度与主页同构。
    all_leagues 为全站联赛，供左栏「所有联赛」原位展开面板使用。
    fixtures 为当天竞彩赛程，用于补入尚无分析报告的场次（如周一001）。
    比赛行按竞彩编号全程排序（001→002→…），不再按联赛分组。
    """
    import re as _re

    base = cfg.base_url.rstrip("/")
    leagues = sorted({m.competition for m in ms if m.competition})

    # 左：顶级联赛导航（取前 10 个联赛，配联赛徽标）——FotMob：Top leagues 卡
    # 与 All leagues（原位展开）各自独立成卡。
    nav = '<div class="fm-col fm-col-nav"><div class="fm-nav-group">'
    nav += '<div class="fm-sec-title">顶级联赛</div>'
    # FotMob 左栏是固定的 10 个顶级联赛，与当日是否有比赛无关；本站用对应中文名，
    # 链接到本站联赛专题页。顺序对齐 FotMob 截图。
    top_leagues = ["英超", "欧冠", "西甲", "德甲", "意甲",
                   "国际赛", "欧罗巴", "法甲", "荷甲", "欧协联"]
    for lg in top_leagues:
        crest = logos.league_crest_url(lg)
        label = _lg_label(lg)
        ic = (f'<img src="{pre}{crest}" alt="" loading="lazy">') if crest else (
            '<span class="fm-lg-ph">' + C.esc(label[:1]) + '</span>')
        nav += (f'<a class="fm-nav-item" href="{pre}{_lg_href(lg)}">'
                f'{ic}{C.esc(label)}</a>')
    nav += '</div>'

    # All leagues：FotMob 原位展开——按国家/地区分组（国旗 + 英文名），点国家展开
    # 其下联赛；有本站数据的联赛可点进专题页，其余灰显「暂无收录」。
    all_lg = all_leagues or leagues
    by_country: dict[str, list[str]] = {}
    seen_lg_labels: set[str] = set()
    for lg in all_lg:
        label = _lg_label(lg)
        if label in seen_lg_labels:
            continue
        seen_lg_labels.add(label)
        country = _LEAGUE_COUNTRY.get(_lg_label(lg), _LEAGUE_COUNTRY.get(lg, "International"))
        by_country.setdefault(country, []).append(lg)

    def lg_item(lg: str) -> str:
        crest = logos.league_crest_url(lg)
        label = _lg_label(lg)
        ic = (f'<img src="{pre}{crest}" alt="" loading="lazy">' if crest
              else '<span class="fm-lg-ph"></span>')
        return (
            f'<a class="fm-all-lg-item" href="{pre}{_lg_href(lg)}" '
            f'data-lg-name="{C.esc(label.lower())}">{ic}<span>{C.esc(label)}</span></a>'
        )

    groups_html = []
    for ci, (country, flag, zh) in enumerate(_COUNTRIES):
        subs = by_country.get(country, [])
        rows = "".join(lg_item(lg) for lg in sorted(subs, key=lambda x: _lg_label(x)))
        if not rows:
            rows = '<div class="fm-all-empty">暂无收录赛事</div>'
        groups_html.append(
            '<div class="fm-all-country" data-country="' + C.esc(country.lower()) + '" '
            f'data-zh="{C.esc(zh)}">'
            f'<input type="checkbox" id="fm-lg-c{ci}" class="fm-all-c-toggle fm-focus">'
            f'<label for="fm-lg-c{ci}" class="fm-all-c-head">'
            f'<span class="fm-all-c-flag">{_flag_img(country, pre) or flag}</span>'
            f'<span class="fm-all-c-name" title="{C.esc(zh)}（{C.esc(country)}）">{C.esc(zh)}（{C.esc(country)}）</span>'
            f'<span class="fm-all-c-n">{len(subs) if subs else ""}</span>'
            f'<span class="fm-all-c-arrow">›</span></label>'
            f'<div class="fm-all-c-body">{rows}</div>'
            "</div>"
        )
    # 兜底：本站有数据但不在 _COUNTRIES 里的国家
    known = {c for c, _, _ in _COUNTRIES}
    for country in sorted(by_country):
        if country in known:
            continue
        rows = "".join(lg_item(lg) for lg in sorted(by_country[country]))
        groups_html.append(
            '<div class="fm-all-country" data-country="' + C.esc(country.lower()) + '" data-zh="">'
            f'<input type="checkbox" id="fm-lg-x{abs(hash(country)) % 100000}" class="fm-all-c-toggle fm-focus">'
            f'<label for="fm-lg-x{abs(hash(country)) % 100000}" class="fm-all-c-head">'
            f'<span class="fm-all-c-flag">⚽</span>'
            f'<span class="fm-all-c-name">{C.esc(country)}</span>'
            f'<span class="fm-all-c-n">{len(by_country[country])}</span>'
            f'<span class="fm-all-c-arrow">›</span></label>'
            f'<div class="fm-all-c-body">{rows}</div>'
            "</div>"
        )
    nav += (
        '<div class="fm-nav-group fm-nav-all">'
        '<input type="checkbox" id="fm-all-toggle" class="fm-all-toggle" checked>'
        '<label class="fm-nav-more" for="fm-all-toggle">'
        '所有联赛 <span class="fm-all-arrow">▾</span></label>'
        '<div class="fm-all-panel">'
        '<input type="text" class="fm-all-filter" id="fm-all-filter" '
        'placeholder="筛选国家 / 联赛" aria-label="筛选联赛" autocomplete="off">'
        '<div class="fm-all-list" id="fm-all-list">' + "".join(groups_html) + "</div>"
        "</div></div>"
    )
    nav += '</div>'

    # 中：时间选择框（首页/归档首页） + 按联赛分组的比赛行
    week_cn = "一二三四五六日"
    date_lab = f"{int(day.date[5:7])}月{int(day.date[8:10])}日"
    if dates and day.date == dates[0]:
        time_title = "今天"
    else:
        wd = "周" + week_cn[dt.date.fromisoformat(day.date).weekday()]
        time_title = f"{wd} {day.date[5:]}"
    prev_d = next_d = None
    if dates and day.date in dates:
        i = dates.index(day.date)
        prev_d = dates[i + 1] if i + 1 < len(dates) else None
        next_d = dates[i - 1] if i > 0 else None

    def arrow(d, label, icon, cls=""):
        extra = f" ml-timenav {cls}".rstrip()
        return (f'<a class="fm-arrow{extra}" href="{pre}days/{d}.html" aria-label="{label}">{icon}</a>'
                if d else f'<span class="fm-arrow{extra} disabled" aria-hidden="true">{icon}</span>')

    cal = _date_input(dates, day.date, "jump", pre=pre) if dates else ""
    # 首页/归档首页时间选择框：沿用 .fm-day + .date-cal（自定义日历、dayfrag 原地切日脚本不动），
    # 第二行胶囊是赛程范围筛选：全部 / 竞彩 / 其他（默认全部），纯 CSS 筛选下方卡片。
    toolbar = (
        '<input type="radio" name="hmscope" id="ml-all" class="fp-radio" checked>'
        '<input type="radio" name="hmscope" id="ml-jc" class="fp-radio">'
        '<input type="radio" name="hmscope" id="ml-njc" class="fp-radio">'
        '<div class="ml-timebox">'
        '<div class="ml-timehead">'
        f'{arrow(prev_d, "前一天", L.ICON_CHEV_L, "ml-prev")}'
        '<div class="ml-timepick"><div class="fm-day ml-timelabel">'
        f'<span class="ml-time-title">{time_title}</span>'
        '<span class="ml-time-caret" aria-hidden="true">▾</span>'
        f'{cal}</div></div>'
        f'{arrow(next_d, "后一天", L.ICON_CHEV_R, "ml-next")}'
        '</div><div class="ml-timeopts">'
        '<label class="fp-opt" for="ml-all">全部</label>'
        '<label class="fp-opt" for="ml-jc">竞彩</label>'
        '<label class="fp-opt" for="ml-njc">其他</label>'
        "</div></div>"
    )
    # 比赛行按竞彩编号全程排序（周一001→002→…），不再按联赛分组。
    # 已分析场次 + 仅赛程场次按编号 + 主客队去重后合并，避免 001 缺失或重复。
    def _code_num(code: str) -> int:
        mm = _re.search(r"(\d+)", code or "")
        return int(mm.group(1)) if mm else 9999

    used_codes = {m.code for m in ms if m.code}
    used_pairs = {(m.home.name, m.away.name) for m in ms}
    rows: list[tuple[int, str, str]] = []
    for m in ms:
        rows.append((_code_num(m.code), str(m.code or ""), _fm_match_row(m, pre=pre, day_date=day.date)))
    for r in (fixtures or []):
        code = str(r.get("code") or "")
        home, away = str(r.get("home") or ""), str(r.get("away") or "")
        if not code or code in used_codes:
            continue
        if any(_same_fx(home, h) and _same_fx(away, a) for h, a in used_pairs):
            continue
        rows.append((_code_num(code), code, _fm_fixture_row(r, pre=pre, day_date=day.date)))
    rows.sort(key=lambda x: (x[0], x[1]))
    groups = "".join(html for _, _, html in rows)
    # 非竞彩赛程：销售日窗口内 FotMob 赛程，按联赛分组折叠，追加在竞彩下方。
    extra = "".join(
        _fm_extra_card(i, lg, info, arr, day.date, pre=pre)
        for i, (lg, info, arr) in enumerate(_fm_extra_groups(day.date, ms, fixtures or []))
    )
    if not groups and not extra:
        groups = '<div class="fm-hint">当日无赛事数据。</div>'
    # 每场一个独立「灰头+白身」圆角卡，按编号全程排序；不再用「赛事」总头包裹。
    list_body = (
        '<input type="checkbox" id="fm-list-fold" class="fm-list-fold-toggle" checked>'
        f'<div class="fm-list-body">{groups}{extra}</div>'
    )
    main = (
        '<div class="fm-col fm-col-main">'
        f"{toolbar}{list_body}"
        "</div>"
    )

    news_rows = _fm_news_col(ms, pre=pre)
    standings_carousel = _fm_standings_carousel(boards or {}, pre=pre)
    news_inner = (f'<div class="fm-sec-title">新闻</div>' + news_rows) if news_rows else ""
    news = f'<div class="fm-col fm-col-news">{news_inner}{standings_carousel}</div>' \
        if (news_inner or standings_carousel) else ""
    return f'<div class="fm-home">{nav}{main}{news}</div>'


def render_day(cfg: Config, day: Day, *, is_today: bool = False, rel: str = "",
               ranking: list[tuple[str, int, int]] | None = None,
               team_ranking: list[tuple[str, int, int]] | None = None,
               dates: list[str] | None = None,
               ai_digest: list[tuple] | None = None,
               all_leagues: list[str] | None = None,
               fixtures: list[dict] | None = None,
               boards: dict[str, dict[str, list[dict]]] | None = None) -> str:
    base = cfg.base_url.rstrip("/")
    ms = sort_matches(day.matches)
    if is_today:
        h1 = f"{day.date} 赛事量化分析"
        rel_url = f"{base}/"
    else:
        h1 = f"{day.date} 赛事量化归档"
        rel_url = f"{base}/{rel.lstrip('/')}"
    leagues = sorted({m.competition for m in ms if m.competition})
    desc = (
        f"{day.date} 共 {len(ms)} 场赛事的结构化量化数据与结论，"
        f"含 {C.esc('、'.join(leagues))}。"
    )
    lg_idx = {lg: str(i) for i, lg in enumerate(leagues)}
    cards = "".join(
        _card(cfg, m, pre="" if is_today else "../", lg=lg_idx.get(m.competition, ""))
        for m in ms
    ) or "<p>当日无赛事数据。</p>"

    # 筛选区：对齐 qiuxiaoce——主张条 + 「🔍 筛选」按钮 + 展开式两行面板
    # （类型 / 赛事）。纯 CSS：checkbox 控制面板展开，radio 控制选中态。
    # 类型行按真实数据出项（当前源全为竞彩；北单/其他类型无数据不放假选项）。
    has_jc = any(m.code for m in ms)
    type_opts = [
        '<input type="radio" name="ft" id="ft-all" class="fp-radio" checked>'
        '<label class="fp-opt" for="ft-all">全部</label>'
    ]
    if has_jc:
        type_opts.append(
            '<input type="radio" name="ft" id="ft-jc" class="fp-radio">'
            '<label class="fp-opt" for="ft-jc">竞彩</label>'
        )
    # 竞彩选中 = 全显示（数据全为竞彩），无需额外规则。
    date_lab = f"{int(day.date[5:7])}月{int(day.date[8:10])}日"
    league_row = ""
    filter_css = ""
    if len(leagues) > 1:
        opts = [
            '<input type="radio" name="lf" id="lf-all" class="fp-radio" checked>'
            '<label class="fp-opt" for="lf-all">全部</label>'
        ]
        rules = []
        for i, lg in enumerate(leagues):
            opts.append(
                f'<input type="radio" name="lf" id="lf-{i}" class="fp-radio">'
                f'<label class="fp-opt" for="lf-{i}">{C.esc(lg)}</label>'
            )
            # radio 在面板深处，不是 .cards 的兄弟，不能用 `~`；
            # 用 body:has() 从根上匹配，规则不受 DOM 层级限制。
            rules.append(
                f'body:has(#lf-{i}:checked) .cards .match-card:not([data-lg="{i}"])'
                "{display:none}"
            )
        league_row = (
            '<div class="fp-row"><div class="fp-label">赛事:</div>'
            f'<div class="fp-options">{"".join(opts)}</div></div>'
        )
        filter_css = "<style>" + "".join(rules) + "</style>"
    type_row = (
        '<div class="fp-row"><div class="fp-label">类型:</div>'
        f'<div class="fp-options">{"".join(type_opts)}</div></div>'
        if has_jc
        else ""
    )
    # 时间行：跨日期切换赛程（导航，不是本页过滤）。不用日期条——日期堆到
    # 成百上千时全量展开不可用；改按月分组的原生下拉（数量无上限、不占版面），
    # 配合筛选条上的 ‹ › 箭头做前后翻日。
    time_row = ""
    arrows = ""
    if dates:
        pre_d = "" if is_today else "../"
        idx = dates.index(day.date) if day.date in dates else -1
        prev_d = dates[idx + 1] if 0 <= idx < len(dates) - 1 else None  # 更早一天
        next_d = dates[idx - 1] if idx > 0 else None  # 更晚一天
        def arrow(d, label, icon):
            if d:
                return (f'<a class="v4-day-arrow" href="{pre_d}days/{d}.html" '
                        f'aria-label="{label}">{icon}</a>')
            return f'<span class="v4-day-arrow off" aria-hidden="true">{icon}</span>'

        arrows = (
            f'{arrow(prev_d, "前一天", L.ICON_CHEV_L)}'
            f'<div class="v4-date">{L.ICON_CALENDAR} {date_lab} ({len(ms)}场)</div>'
            f'{arrow(next_d, "后一天", L.ICON_CHEV_R)}'
        )
        time_row = (
            '<div class="fp-row"><div class="fp-label">时间:</div>'
            f"{_date_input(dates, day.date, 'jump', pre=pre_d)}"
            "</div>"
        )
    panel = (
        f'{filter_css}<input type="checkbox" id="fp-toggle" class="fp-toggle">'
        '<div id="filter-panel" class="filter-panel">'
        f"{time_row}{type_row}{league_row}"
        "</div>"
    )
    main_col = (
        '<div class="v4-main-col">'
        '<div class="v4-filter-bar">'
        f'<div class="v4-date-nav">{arrows or f"<div class=\"v4-date\">{L.ICON_CALENDAR} {date_lab} ({len(ms)}场)</div>"}</div>'
        '<label class="v4-filter-btn" for="fp-toggle">'
        f'<span>{L.ICON_FILTER} 筛选</span></label>'
        "</div>"
        f"{panel}"
        f'<div class="cards">{cards}</div>'
        "</div>"
    )
    if is_today:
        body = (
            f'<h1 class="sr-only">{C.esc(h1)}</h1>'
            + _fm_home_body(cfg, day, ms, dates=dates, all_leagues=all_leagues,
                            fixtures=fixtures, boards=boards)
        )
    else:
        # 归档子页：与主页同构的 FotMob 三栏（紧凑比赛行 + 实时比分 + 新闻），
        # 顶部保留一条日期/筛选导航，点比赛行进详情看预测与实时数据。
        body = (
            f'<h1 class="sr-only">{C.esc(h1)}</h1>'
            + _fm_home_body(cfg, day, ms, dates=dates, pre="../", all_leagues=all_leagues,
                            fixtures=fixtures, boards=boards)
        )
    jsonld = [
        _graph(cfg, {
            "@type": "CollectionPage",
            "@id": rel_url,
            "url": rel_url,
            "name": h1,
            "description": desc,
            "datePublished": day.date,
            "mainEntity": {
                "@type": "ItemList",
                "numberOfItems": len(ms),
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": i + 1,
                        "url": f"{base}/matches/{m.match_id}.html",
                        "name": m.title,
                    }
                    for i, m in enumerate(ms)
                ],
            },
        })
    ]
    return L.page(
        cfg, title=h1, description=desc, body=body, canonical=rel_url,
        jsonld=jsonld,
        depth=0 if is_today else 1,
        head=f"{cfg.site_name} · {cfg.site_tagline}" if is_today else None,
    )


def render_archive_index(cfg: Config, days: list[str],
                         leagues: list[tuple[str, int, dict]] | None = None,
                         teams: list[tuple[str, int, dict]] | None = None) -> str:
    """历史归档页：交易日 / 联赛 / 球队 三视图（纯 CSS radio 切换）。

    leagues / teams 元素为 (名称, 已收录场数, {维度: (命中数, 有存档场次)})。
    """
    base = cfg.base_url.rstrip("/")
    ds = sorted(days, reverse=True)
    months: dict[str, list[str]] = {}
    for d in ds:
        months.setdefault(d[:7], []).append(d)
    month_items = []
    for i, (ym, dts) in enumerate(months.items()):
        y, m = ym.split("-", 1)
        cards = "".join(
            f'<a class="arch-day" href="{d}.html">'
            f'<span class="arch-date">{C.esc(d)}</span><span class="arch-go">查看 →</span></a>'
            for d in dts
        )
        open_attr = " open" if i == 0 else ""
        month_items.append(
            f'<details class="arch-month"{open_attr}>'
            f'<summary><span class="arch-m-title">{y} 年 {int(m)} 月</span>'
            f'<span class="arch-m-n">{len(dts)} 个交易日</span></summary>'
            f'<div class="arch-days">{cards}</div></details>'
        )

    dim_labels = (("direction", "方向"), ("score", "比分"),
                  ("goals", "进球"), ("htft", "半全场"))

    def _dim_grid(items: list[tuple[str, int, dict]], kind: str, alt: str,
                  crest_fn) -> str:
        if not items:
            return ""
        cells = []
        seen_names: set[str] = set()
        for name, n, dims in items:
            disp = _lg_label(name) if kind == "leagues" else name
            if disp in seen_names:
                continue
            seen_names.add(disp)
            parts = []
            for key, label in dim_labels:
                hit, sample = (dims or {}).get(key, (0, 0))
                if sample:
                    val = f'<b class="pct flat">{hit / sample * 100:.1f}%</b>'
                    note = f'<em>{sample} 场</em>' if key == "htft" else ""
                else:
                    val = '<b class="pct flat na">—</b>'
                    note = ""
                parts.append(
                    f'<span class="arch-dim"><i>{label}</i>{val}{note}</span>')
            dims_html = "".join(parts)
            crest = crest_fn(name)
            badge = (
                f'<img class="arch-crest" src="../{C.esc(crest)}" '
                f'alt="{C.esc(disp)}{alt}" loading="lazy" decoding="async">'
                if crest
                else '<span class="arch-crest arch-crest-ph" aria-hidden="true">'
                     f'{C.esc(disp[:1])}</span>'
            )
            href = ("../worldcup/" if kind == "leagues" and name in ("国际赛", "世界杯")
                    else f"../{kind}/{C.esc(name)}.html")
            cells.append(
                f'<a class="arch-cell arch-lg" href="{href}">'
                f'<span class="arch-head">{badge}'
                f'<span class="arch-name">{C.esc(disp)}</span></span>'
                f'<span class="arch-n">已收录 {n} 场</span>'
                f'<span class="arch-dims">{dims_html}</span></a>'
            )
        return f'<div class="arch-grid arch-lg-grid">{"".join(cells)}</div>'

    lg_view = _dim_grid(leagues or [], "leagues", "徽章",
                        logos.league_crest_url) or '<p class="sub">暂无联赛数据。</p>'
    tm_view = _dim_grid(teams or [], "teams", "队徽",
                        logos.crest_url) or '<p class="sub">暂无球队数据。</p>'
    body = (
        L.page_title("days", "历史归档")
        + '<p class="sub arch-count">'
        f'<span class="ac-date">共 {len(ds)} 个交易日</span>'
        f'<span class="ac-lg">共 {len(leagues or [])} 项赛事</span>'
        f'<span class="ac-tm">共 {len(teams or [])} 支球队</span>'
        "</p>"
        '<div class="arch-tabs">'
        '<input type="radio" name="arch" id="at-date" class="fp-radio" checked>'
        '<label class="fp-opt" for="at-date">📅 按交易日</label>'
        '<input type="radio" name="arch" id="at-lg" class="fp-radio">'
        '<label class="fp-opt" for="at-lg">按联赛</label>'
        '<input type="radio" name="arch" id="at-tm" class="fp-radio">'
        '<label class="fp-opt" for="at-tm">按球队</label>'
        '<div class="arch-view av-date">'
        f'<div class="arch-months">{"".join(month_items)}</div>'
        "</div>"
        f'<div class="arch-view av-lg">{lg_view}</div>'
        f'<div class="arch-view av-tm">{tm_view}</div>'
        "</div>"
    )
    return L.page(
        cfg, title="历史归档", description="按日期、联赛、球队归档的全部赛事分析",
        body=body, canonical=f"{base}/days/", depth=1,
    )


# ---------------------------------------------------------------- Schema.org


def _graph(cfg: Config, node: dict[str, Any]) -> dict[str, Any]:
    return {"@context": "https://schema.org", **node}


def _match_jsonld(cfg: Config, m: Match, url: str, title: str, desc: str) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = [
        _graph(cfg, {
            "@type": ["Article", "AnalysisNewsArticle"],
            "@id": url,
            "url": url,
            "headline": title,
            "description": desc,
            "datePublished": (m.generated_at or m.kickoff or m.day)[:19],
            "dateModified": (m.generated_at or m.kickoff or m.day)[:19],
            "author": {"@type": "Organization", "name": cfg.author, "url": cfg.base_url},
            "publisher": {"@type": "Organization", "name": cfg.author, "url": cfg.base_url},
            "inLanguage": cfg.language,
        })
    ]
    blocks.append(
        _graph(cfg, {
            "@type": "SportsEvent",
            "name": f"{m.home.name} vs {m.away.name}",
            "startDate": m.kickoff,
            "location": {"@type": "Place", "name": m.venue or "—"},
            "competition": m.competition,
            "homeTeam": {"@type": "SportsTeam", "name": m.home.name},
            "awayTeam": {"@type": "SportsTeam", "name": m.away.name},
        })
    )
    return blocks


# ---------------------------------------------------------------- 独立页面
# 页头四按钮（📊数据 / 🧩功能 / 👤我的 / 🔍搜索）的真实落地页。
# 对齐 qiuxiaoce：每个导航项都有页面，不出现"点了跳首页"的死按钮。


# 洞察总结交互：折线图吸附最近点 + 横条图悬停明细，共用一个浮层。
# 纯原生 JS，不引外部库；百分比在动态 DOM 里仍用 class="pct" 包住。
_IV_JS = """<script>
(function(){
  document.querySelectorAll('.insight-viz').forEach(function(viz){
  viz.querySelectorAll('.trend-scroll').forEach(function(s){ s.scrollLeft = s.scrollWidth; });
  var tip=viz.querySelector('.iv-tip'); if(!tip) return;
  var locked=false, cur=null;
  function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){
    return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
  function clearMark(){
    viz.querySelectorAll('.itrend-dot.on,.mom-dot.on').forEach(function(d){
      d.classList.remove('on');
      if(d.dataset.ivR) d.setAttribute('r',d.dataset.ivR);
    });
    viz.querySelectorAll('.itrend-guide.on').forEach(function(g){g.classList.remove('on');});
    viz.querySelectorAll('.hbar-row.on,.t-col.on').forEach(function(r){r.classList.remove('on');});
  }
  function place(ax,ay,side){
    var box=viz.getBoundingClientRect(), tw=tip.offsetWidth, th=tip.offsetHeight;
    var rx=ax-box.left, ry=ay-box.top, x, y;
    if(side==='bar'){ x=rx+14; y=ry+16; }
    else { x=rx+16; y=ry-th/2; if(y<52) y=52; }
    if(x+tw>box.width-6) x=rx-tw-16;
    if(x<6) x=6;
    if(y+th>box.height-4) y=Math.max(4,box.height-th-4);
    if(y<4) y=4;
    tip.style.left=x+'px'; tip.style.top=y+'px';
  }
  function show(el,ev){
    var d=el.dataset, side=d.ivKind==='bar'?'bar':'line'; clearMark();
    if(d.ivHtml){ tip.innerHTML=d.ivHtml; }
    else{
      var html='<div class="iv-t'+(side==='bar'?' horiz':'')+'"><b>'+esc(d.ivLabel)+'</b>'
        +'<span>命中率 <b class="pct">'+esc(d.ivVal)+'%</b></span>'
        +'<span>样本 '+esc(d.ivN)+' 场</span>';
      if(d.ivH) html+='<span>命中约 '+esc(d.ivH)+' 场</span>';
      tip.innerHTML=html+'</div>';
    }
    tip.hidden=false;
    var ax,ay,r=el.getBoundingClientRect();
    if(d.ivKind==='bar'){
      el.classList.add('on');
      ax=(ev&&ev.clientX)||(r.left+r.width/2); ay=r.top;
    }else{
      var svg=el.ownerSVGElement;
      var dot=svg.querySelectorAll('.itrend-dot,.mom-dot')[Number(d.ivI)];
      if(dot){
        dot.dataset.ivR=dot.getAttribute('r');
        dot.setAttribute('r','5'); dot.classList.add('on');
        var dr=dot.getBoundingClientRect(); ax=dr.left+dr.width/2; ay=dr.top+dr.height/2;
      }else{ ax=r.left+r.width/2; ay=r.top; }
      var guide=svg.querySelector('.itrend-guide');
      if(guide){guide.setAttribute('x1',d.ivX);guide.setAttribute('x2',d.ivX);guide.classList.add('on');}
    }
    place(ax,ay,side); cur=el;
  }
  function hide(){if(locked)return;clearMark();tip.hidden=true;cur=null;}
  viz.addEventListener('pointermove',function(e){
    if(locked)return;
    var el=e.target.closest?e.target.closest('.itrend-hit,.hbar-row,.t-col,.mom-hit'):null;
    if(!el){hide();return;}
    if(el!==cur) show(el,e);
    else if(el.dataset.ivKind==='bar'){
      var r=el.getBoundingClientRect(); place(e.clientX,r.top,'bar');
    }
  });
  viz.addEventListener('pointerdown',function(e){
    var el=e.target.closest?e.target.closest('.itrend-hit,.hbar-row,.t-col,.mom-hit'):null;
    if(!el){if(locked){locked=false;hide();}return;}
    if(locked&&el===cur){locked=false;hide();return;}
    locked=true; show(el,e);
  });
  viz.addEventListener('pointerleave',hide);
  document.addEventListener('pointerdown',function(e){
    if(!viz.contains(e.target)&&locked){locked=false;hide();}
  });
  });
})();
</script>"""


def render_stats(cfg: Config, days: list[Day]) -> str:
    """📊数据统计：结构与球小策 /shu-ju-tong-ji/ 对齐。

    区块：口径说明 → 三大总览卡 → 四维明细卡 → 近10天走势 + 球队表现查询
    → 联赛/杯赛准确率排名 → 球队准确率 Top 30。
    全部数字实时从已发布数据计算，不造假；准确率主口径=方向命中。
    """
    import json as _json

    base = cfg.base_url.rstrip("/")
    ordered = sorted(days, key=lambda d: d.date)
    n_matches = sum(len(d.matches) for d in ordered)
    settled = [m for d in ordered for m in d.matches if m.result and m.result.full_score]
    hit = sum(1 for m in settled if m.result.direction_hit)
    acc = (hit / len(settled) * 100) if settled else 0.0

    # ---- 四维明细（仅统计有该维预测结论的已结算场次）----
    def _dim(name: str) -> tuple[int, int]:
        s = [m for m in settled if getattr(m.result, f"{name}_hit") is not None]
        h = sum(1 for m in s if getattr(m.result, f"{name}_hit"))
        return h, len(s)

    dims = [("direction", "方向"), ("score", "比分"), ("goals", "进球"), ("htft", "半全场")]
    # 整体准确率：已结算场次中至少命中一个维度即算命中
    hit_all = sum(1 for m in settled if any(getattr(m.result, f"{name}_hit") for name, _ in dims))
    acc_all = (hit_all / len(settled) * 100) if settled else 0.0
    dim_cards = ""
    for name, zh in dims:
        h, n = _dim(name)
        acc_txt = f'<span class="pct flat">{h / n * 100:.1f}%</span>' if n else "—"
        dim_cards += (
            f'<div class="stat-card"><div class="stat-num">{acc_txt}</div>'
            f'<div class="stat-lbl">{zh} · 命中 {h}/{n} 场</div></div>'
        )

    # ---- 近 10 个有结算样本的交易日走势（方向命中率）----
    trend = []
    for d in reversed(ordered):
        s = [m for m in d.matches if m.result and m.result.direction_hit is not None]
        if not s:
            continue
        h = sum(1 for m in s if m.result.direction_hit)
        trend.append((d.date[5:], h, len(s), h / len(s) * 100))
        if len(trend) >= 10:
            break
    trend.reverse()
    bars = "".join(
        f'<div class="t-col" data-iv-kind="bar" data-iv-label="{C.esc(lab)}"'
        f' data-iv-val="{a:.1f}" data-iv-n="{n}" data-iv-h="{h}">'
        f'<div class="t-val pct">{a:.0f}%</div>'
        f'<div class="t-area"><div class="t-bar" style="height:{max(a, 4):.0f}%"></div></div>'
        f'<div class="t-lbl">{C.esc(lab)}</div>'
        f'<div class="t-sub">{h}/{n}</div></div>'
        for lab, h, n, a in trend
    )
    trend_box = (
        '<div class="stats-box"><h3>📈 近10个交易日准确率走势</h3>'
        '<div class="insight-viz">'
        + (
            f'<div class="trend">{bars}</div>'
            if bars
            else '<p class="panel-empty">暂无已结算样本。</p>'
        )
        + '<div class="iv-tip" hidden></div></div>'
    )

    # ---- 球队表现查询（内嵌全量球队汇总，前端过滤）----
    team_agg: dict[str, dict] = {}
    for m in settled:
        if m.result.direction_hit is None:
            continue
        rec = m.result.direction_hit
        for t, opp in ((m.home.name, m.away.name), (m.away.name, m.home.name)):
            a = team_agg.setdefault(t, {"n": 0, "h": 0, "recent": []})
            a["n"] += 1
            a["h"] += 1 if rec else 0
            if len(a["recent"]) < 5:
                a["recent"].append([m.day, opp, m.result.full_score,
                                    "胜" if rec else "未中"])
    teams_js = _json.dumps(
        [[k, v["n"], v["h"], v["recent"]] for k, v in sorted(team_agg.items())],
        ensure_ascii=False, separators=(",", ":"),
    )
    search_box = (
        '<div class="stats-box"><h3>🔍 球队表现查询</h3>'
        '<input class="search-input" id="team-q" type="text" placeholder="输入球队名，如：皇马、拜仁、利物浦" style="width:100%">'
        '<div id="team-out" class="team-out"><p class="sub">暂无数据</p></div>'
        "<script>\n(function () {\n"
        f"  var DATA = {teams_js};\n"
        """  var out = document.getElementById("team-out");
  document.getElementById("team-q").addEventListener("input", function () {
    var q = this.value.trim();
    if (!q) { out.innerHTML = '<p class="sub">暂无数据</p>'; return; }
    var rows = DATA.filter(function (r) { return r[0].indexOf(q) !== -1; }).slice(0, 8);
    if (!rows.length) { out.innerHTML = '<p class="sub">未找到该球队</p>'; return; }
    var html = "";
    rows.forEach(function (r) {
      var acc = r[2] / r[1] * 100;
      html += '<div class="team-stat"><div class="ts-head"><b>' + r[0] + '</b>'
        + '<span>已结算 ' + r[1] + ' 场 · 方向命中 <span class="pct">' + acc.toFixed(1) + '%</span></span></div><table class="history-table"><tr><th>日期</th><th>对手</th><th>比分</th><th>方向</th></tr>';
      r[3].forEach(function (g) {
        html += '<tr><td>' + g[0] + '</td><td>' + g[1] + '</td><td>' + g[2] + '</td><td>' + g[3] + '</td></tr>';
      });
      html += '</table></div>';
    });
    out.innerHTML = html;
  });
})();
</script></div>"""
    )

    # ---- 联赛/杯赛排名（带四维）----
    lg_agg: dict[str, dict] = {}
    for m in settled:
        if not m.competition or m.result.direction_hit is None:
            continue
        a = lg_agg.setdefault(_lg_label(m.competition), {"n": 0, "h": 0})
        for name, _ in dims:
            v = getattr(m.result, f"{name}_hit")
            if v is not None:
                d = a.setdefault(name, [0, 0])
                d[1] += 1
                d[0] += 1 if v else 0
        a["n"] += 1
        a["h"] += 1 if m.result.direction_hit else 0
    lg_rows_list = sorted(
        lg_agg.items(), key=lambda kv: (-(kv[1]["h"] / kv[1]["n"]), -kv[1]["n"], kv[0])
    )

    def _rank_badge(name: str, src: str) -> str:
        """排名表名称前的徽章：有素材用真图，没有的用首字圆徽。"""
        if src:
            return (f'<img class="rank-crest" src="{C.esc(src)}" alt="" '
                    'loading="lazy" decoding="async">')
        ch = (name or "").strip()[:1] or "·"
        return (f'<span class="rank-crest rank-crest-ph" aria-hidden="true">'
                f'{C.esc(ch)}</span>')

    def _rank_name(name: str, src: str) -> str:
        return (f'<span class="rank-name" title="{C.esc(name)}">'
                f'{_rank_badge(name, src)}'
                f'<span>{C.esc(name)}</span></span>')

    def _pc(pair) -> str:
        h, n = pair
        return f'<span class="pct">{h / n * 100:.0f}%</span>' if n else "—"

    lg_rows = [
        [_rank_name(lg, logos.league_crest_url(lg)), str(a["n"]), f'<span class="pct">{a["h"] / a["n"] * 100:.1f}%</span>',
         _pc(a.get("direction", [0, 0])), _pc(a.get("score", [0, 0])),
         _pc(a.get("goals", [0, 0])), _pc(a.get("htft", [0, 0]))]
        for lg, a in lg_rows_list
    ]
    league_box = (
        '<div class="stats-box"><h3>🏆 各联赛、杯赛准确率排名</h3>'
        + (
            C.table(["赛事", "场次", "准确率", "方向", "比分", "进球", "半全场"], lg_rows, cls="history-table lg-rank-table")
            if lg_rows
            else '<p class="panel-empty">暂无已结算赛事，赛后自动回填。</p>'
        )
        + "</div>"
    )

    # ---- 球队 Top 30（近两个月，滚动窗口）----
    latest_date = ordered[-1].date if ordered else ""
    range_start = _months_before(latest_date, 2) if latest_date else ""
    recent_days = [d for d in ordered if d.date >= range_start] if range_start else []
    range_text = f"{range_start[5:]} ~ {latest_date[5:]}" if range_start else ""
    top_teams = compute_team_ranking(recent_days, top=30)
    t_rows = [
        [str(i), _rank_name(name, logos.crest_url(name)), str(n),
         f'<span class="pct">{h / n * 100:.1f}%</span>']
        for i, (name, h, n) in enumerate(top_teams, 1)
    ]
    team_box = (
        '<div class="stats-box"><h3>🛡️ 球队准确率排名 (Top 30 · 近两个月)'
        + (f'<span class="stats-range">{range_text}</span>' if range_text else "")
        + '</h3>'
        + (
            C.table(["#", "球队", "场次", "准确率"], t_rows, cls="history-table rank-team-table")
            if t_rows
            else '<p class="panel-empty">暂无已结算样本。</p>'
        )
        + "</div>"
    )

    # ---- 洞察总结：每日命中率线图（全量） + 维度横条 + 结论 chips（近10个交易日，居中） ----
    day_acc = []
    for d in ordered:
        dd = [m for m in d.matches if m.result and m.result.full_score]
        if dd:
            day_acc.append((d.date[5:], sum(1 for m in dd if m.result.direction_hit) / len(dd) * 100, len(dd)))

    # 维度横条与 chips 单独收窄到最近 10 个交易日，折线图仍用全量
    settled10 = [m for d in ordered[-10:] for m in d.matches
                 if m.result and m.result.full_score]
    hit10 = sum(1 for m in settled10 if m.result.direction_hit)
    acc10 = (hit10 / len(settled10) * 100) if settled10 else 0.0

    def _dim10(name: str) -> tuple[int, int]:
        s = [m for m in settled10 if getattr(m.result, f"{name}_hit") is not None]
        h = sum(1 for m in s if getattr(m.result, f"{name}_hit"))
        return h, len(s)

    dim_ok = [(zh, _dim10(name)[0] / _dim10(name)[1] * 100, _dim10(name)[1])
              for name, zh in dims if _dim10(name)[1] >= 5]
    by_lg_acc: dict[str, tuple[int, int]] = {}
    for m in settled10:
        if m.competition:
            h2, n2 = by_lg_acc.get(m.competition, (0, 0))
            by_lg_acc[m.competition] = (h2 + (1 if m.result.direction_hit else 0), n2 + 1)
    lg_ok = [(k, v[0] / v[1] * 100, v[1]) for k, v in by_lg_acc.items() if v[1] >= 5]

    # 折线图区块（全量）—— 洞察总结；横向滚动，每天固定步宽不挤压
    line_viz: list[str] = []
    if len(day_acc) >= 2:
        xs = [x[0] for x in day_acc]
        ys = [x[1] for x in day_acc]
        ns = [x[2] for x in day_acc]
        kw = dict(baseline=33.3, baseline_label="", average=acc, counts=ns)
        wide = max(1120, len(xs) * 30)
        trend = (
            '<div class="trend-scroll">'
            + C.line_svg(xs, ys, w=wide, h=240, **kw)
            + "</div>"
        )
        if trend:
            legend = (
                '<div class="itrend-legend">'
                '<span><i class="lg-bar"></i>当日场次</span>'
                '<span><i class="lg-avg"></i>整体均值 <b class="pct">'
                f'{acc:.1f}%</b></span>'
                '<span><i class="lg-base"></i>随机基线 33.3%</span>'
                "</div>"
            )
            line_viz.append('<div class="insight-block"><h4>每日命中率走势</h4>'
                            + legend + trend + "</div>")
    insight_box = ""
    if line_viz:
        insight_box = (
            '<div class="stats-box insight-box"><h3>🧾 洞察总结</h3>'
            '<div class="insight-viz">' + "".join(line_viz)
            + '<div class="iv-tip" hidden></div></div></div>'
        )

    # 维度横条 + chips 区块（近10个交易日）—— 与走势柱状图并排
    dim_viz: list[str] = []
    if dim_ok:
        bars = "".join(
            f'<div class="hbar-row" data-iv-kind="bar" data-iv-label="{C.esc(zh)}"'
            f' data-iv-val="{p:.1f}" data-iv-n="{n}" data-iv-h="{round(p * n / 100)}">'
            f'<span class="hbar-label">{C.esc(zh)}</span>'
            f'<span class="hbar-track"><span class="hbar-fill" style="width:{p:.1f}%"></span></span>'
            f'<span class="hbar-num"><span class="pct">{p:.1f}%</span></span>'
            f'<span class="hbar-n">{n} 场</span></div>'
            for zh, p, n in dim_ok
        )
        dim_viz.append('<div class="insight-block"><h4>单项维度准确率</h4>' + bars + "</div>")
    # 总体描述放到左侧柱状图下方；最佳赛事留在右侧维度卡片下方（左右高度对齐）
    overall_chip = ""
    if settled10:
        overall_chip = (
            f'🎯 已结算 <b>{len(settled10)}</b> 场 · 命中 <b>{hit10}</b> 场 · '
            f'整体 <span class="pct"><b>{acc10:.1f}%</b></span>'
        )
    best_chip = ""
    if lg_ok:
        blg = max(lg_ok, key=lambda x: x[1])
        best_chip = f'🏆 表现最佳赛事：「{C.esc(blg[0])}」<span class="pct"><b>{blg[1]:.1f}%</b></span>（{blg[2]} 场）'

    trend_box += (f'<div class="insight-chips"><span class="insight-chip">{overall_chip}</span></div>'
                  if overall_chip else "") + "</div>"
    best_chip_html = (
        f'<div class="insight-chips"><span class="insight-chip">{best_chip}</span></div>'
        if best_chip else ""
    )
    dim10_box = ""
    if dim_viz or best_chip_html:
        dim10_box = (
            '<div class="stats-box insight-box dim10-box"><h3>📊 单项维度准确率（近10个交易日）</h3>'
            '<div class="insight-viz">' + "".join(dim_viz) + best_chip_html
            + '<div class="iv-tip" hidden></div></div></div>'
        )

    # ---- 信心档与固定注额回报（原战绩公示独有维度，并入本页避免重复）----
    from .. import insights
    rec = insights.track_record(ordered)
    _conf_zh = {"high": "高", "medium": "中", "low": "低", "none": "冷门"}
    conf_rows = "".join(
        f"<tr><td>{C.esc(_conf_zh.get(r['conf'], r['conf']))}</td><td>{r['n']}</td>"
        f"<td>{r['hit']}</td><td><span class=\"pct\">{r['rate']:.1f}%</span></td></tr>"
        for r in rec["confs"]
    )
    conf_box = (
        '<div class="stats-box"><h3>🎚️ 信心档命中</h3>'
        + (
            '<div class="tbl-wrap"><table class="history-table">'
            '<thead><tr><th>信心</th><th>场次</th><th>命中</th><th>命中率</th></tr></thead>'
            f'<tbody>{conf_rows}</tbody></table></div>'
            if conf_rows
            else '<p class="panel-empty">暂无已结算样本。</p>'
        )
        + "</div>"
    )
    def _roi_card(val: float | None, lbl: str) -> str:
        """统一按前两个块样式：涨跌着色的大数字 + 灰色小标签。"""
        if val is None:
            return ('<div class="stat-card"><div class="stat-num">—</div>'
                    f'<div class="stat-lbl">{lbl}</div></div>')
        _cls = "pct up" if val > 0 else ("pct down" if val < 0 else "pct flat")
        _sign = "+" if val > 0 else ""
        return (f'<div class="stat-card"><div class="stat-num"><span class="{_cls}">'
                f'{_sign}{val:.1f}%</span></div>'
                f'<div class="stat-lbl">{lbl}</div></div>')

    def _money_card(val: float, lbl: str) -> str:
        _cls = "pct up" if val > 0 else ("pct down" if val < 0 else "pct flat")
        _sign = "+" if val > 0 else ""
        return (f'<div class="stat-card"><div class="stat-num"><span class="{_cls}">'
                f'{_sign}{val:.1f}</span></div>'
                f'<div class="stat-lbl">{lbl}</div></div>')

    roi_box = (
        '<div class="stats-box"><h3>💰 固定注额回报</h3><div class="stats-grid">'
        + _roi_card(rec["roi"], f'胜负回报率 · {rec["roi_n"]} 场')
        + _money_card(rec["profit"], "胜负净盈亏 · 单注")
        + _roi_card(rec["score_roi"], f'比分回报率 · {rec["score_roi_n"]} 场')
        + _money_card(rec["score_profit"], "比分净盈亏 · 单注")
        + "</div></div>"
    )

    body = (
        L.page_title("data", "数据统计")
        + '<div class="stats-grid stats-main">'
        f'<div class="stat-card"><div class="pct stat-num">{n_matches}</div><div class="stat-lbl">📊 总预测场次</div></div>'
        f'<div class="stat-card"><div class="pct stat-num">{acc_all:.1f}%</div><div class="stat-lbl">🎯 整体准确率</div></div>'
        f'<div class="stat-card"><div class="pct stat-num">{acc:.1f}%</div><div class="stat-lbl">🧭 方向命中率</div></div>'
        f'<div class="stat-card"><div class="pct stat-num">{hit_all}</div><div class="stat-lbl">✅ 整体命中场次</div></div>'
        "</div>"
        + insight_box
        + '<div class="stats-box"><h3>🔍 单项维度准确率</h3>'
        f'<div class="dim-grid">{dim_cards}</div></div>'
        f'<div class="stats-duo">{trend_box}{dim10_box}</div>'
        + conf_box
        + roi_box
        + search_box
        + f'<div class="stats-duo">{league_box}{team_box}</div>'
        + _IV_JS
    )
    return L.page(
        cfg, title="数据统计", description="站点赛事统计：总场次、四维准确率、信心档、固定注额回报、近10天走势、联赛与球队排名",
        body=body, canonical=f"{base}/data.html", depth=0,
    )


# ---------------------------------------------------------------- 每日赛事前瞻（独立模块 preview/，纯列表）


def _pv_sort_key(m: Match):
    """按编号里的数字排序（周四002 → 2），无编号的排最后。"""
    import re as _re

    mm = _re.search(r"(\d+)", m.code or "")
    return (int(mm.group(1)) if mm else 999, m.kickoff or "")


def _pv_wd(date: str) -> str:
    try:
        from datetime import date as _date

        y, mo, dy = (int(x) for x in date.split("-"))
        return "周" + "一二三四五六日"[_date(y, mo, dy).weekday()]
    except Exception:
        return ""


def render_preview_index(cfg: Config, ordered: list[Day]) -> str:
    """📅 每日赛事前瞻（独立模块 preview/）：**列表页**。

    每天一张卡片：日期 / 星期 / 场次 / 覆盖联赛，点开进站内当日报
    （preview/YYYY-MM-DD.html，六大板块成页留档）。
    """
    base = cfg.base_url.rstrip("/")
    days = [d for d in reversed(ordered) if d.matches]

    # 按年→月分组，<details> 原生展开收起；最新年/月默认展开
    def card(d: Day) -> str:
        lgs: list[str] = []
        for m in d.matches:
            if m.competition and m.competition not in lgs:
                lgs.append(m.competition)
        lg_txt = "、".join(lgs[:3]) + ("等" if len(lgs) > 3 else "")
        return (
            f'<a class="pv-day" href="{d.date}.html">'
            f'<span class="pv-d">{d.date}</span><span class="pv-w">{_pv_wd(d.date)}</span>'
            f'<span class="pv-n">共 {len(d.matches)} 场</span>'
            f'<span class="pv-lg">{C.esc(lg_txt)}</span>'
            f'<span class="pv-go">打开 AI 报告</span></a>'
        )

    years: dict[str, dict[str, list[Day]]] = {}
    for d in days:
        y, mo = d.date[:4], d.date[5:7]
        years.setdefault(y, {}).setdefault(mo, []).append(d)
    top_year = next(iter(years))
    top_month = next(iter(years[top_year]))
    year_blocks = []
    for y, months in years.items():
        month_blocks = []
        for mo, mds in months.items():
            open_m = ' open' if (y == top_year and mo == top_month) else ''
            month_blocks.append(
                f'<details class="pv-month"{open_m}>'
                f'<summary>{int(mo)} 月 <i>{len(mds)} 天报告</i></summary>'
                f'<div class="pv-grid">{"".join(card(d) for d in mds)}</div>'
                f"</details>"
            )
        open_y = ' open' if y == top_year else ''
        year_blocks.append(
            f'<details class="pv-year"{open_y}>'
            f'<summary>{y} 年 <i>{sum(len(v) for v in months.values())} 天报告</i></summary>'
            + "".join(month_blocks)
            + "</details>"
        )
    report_tabs = (
        '<nav aria-label="赛事报告" style="display:flex;gap:8px;margin:0 0 14px">'
        '<a href="../preview/" style="padding:7px 15px;border-radius:999px;background:#111;color:#fff;text-decoration:none">赛前前瞻</a>'
        '<a href="../review/" style="padding:7px 15px;border-radius:999px;background:#f3f4f6;color:#333;text-decoration:none">赛后复盘</a>'
        '</nav>'
    )
    body = (
        L.page_title("preview", "赛前前瞻")
        + report_tabs
        + '<p class="pv-lead">每日 AI 报告列表。</p>'
        '<div class="pv-tree">' + "".join(year_blocks) + "</div>"
    )
    return L.page(
        cfg, title="每日赛事前瞻",
        description="每日赛事前瞻列表：AI 报告逐日归档，方向、比分、总进球首选与信心分层",
        body=body, canonical=f"{base}/preview/", depth=1,
    )


def _ml_crest(name: str, tid: str = "", pre: str = "") -> str:
    """行内小队徽：赛程带的编号优先，再退站内已注入路径 / 队名映射。"""
    src = logos.crest_by_id(tid) if tid else ""
    src = src or pre or logos.crest_url(name)
    if src:
        return (f'<img class="ml-crest" src="{C.esc(src)}" alt="" '
                'loading="lazy" decoding="async" width="20" height="20">')
    return '<span class="ml-crest ml-crest-ph" aria-hidden="true"></span>'


def _ml_code(code: str) -> str:
    """竞彩完整编号，只有竞彩场次才有。"""
    return f'<em class="ml-code">{C.esc(code)}</em>' if code else ""


def _ml_form(board: dict | None, name: str) -> str:
    """队名旁五个点：该队近 5 场胜平负。榜里没有这队就不画。"""
    if not board or not name:
        return ""
    b = board.get(name)
    if b is None:
        b = next((v for k, v in board.items()
                  if len(k) >= 2 and len(name) >= 2 and (k in name or name in k)), None)
    if not b:
        return ""
    bits = [r.get("res") for r in (b.get("recent") or [])][-5:]
    if not bits:
        return ""
    dots = "".join(f'<i class="{C.esc(str(x))}"></i>' for x in bits)
    return f'<em class="mlf">{dots}</em>'


def _ml_row(m: Match, board: dict | None = None, t: str | None = None,
            date: str = "") -> str:
    """比赛列表的一行：已结算带比分与命中，未结算带方向与比分预测。"""
    crest_h = _ml_crest(m.home.name, pre=getattr(m.home, "logo", "") or "")
    crest_a = _ml_crest(m.away.name, pre=getattr(m.away, "logo", "") or "")
    time_txt = t if t is not None else ((m.kickoff or "")[-5:] or "—")
    fs = m.forecasts_of("direction") or []
    sc = m.forecasts_of("score") or []
    chips = "".join(
        f"<em>{C.esc(f[0].label)}</em>" for f in (fs, sc) if f
    )
    done = bool(m.result and m.result.full_score)
    if done:
        hit = m.result.direction_hit
        cls = "win" if hit else ("lose" if hit is False else "")
        stat = f'<span class="ml-st {cls}">{C.esc(m.result.full_score)}'
        stat += " 中" if hit else (" 未中" if hit is False else "")
        stat += "</span>"
    else:
        stat = '<span class="ml-st">待开赛</span>'
    live = (f' data-live-row="{C.esc(m.match_id)}" data-live-date="{C.esc(date)}"'
            if date else "")
    return (
        f'<a class="mline" data-jc="1" href="matches/{m.match_id}.html"{live}>'
        f'<span class="ml-t">{C.esc(time_txt)}'
        f'{_ml_code(m.code or "")}</span>'
        f'<span class="ml-lg">{C.esc(m.competition or "")}</span>'
        '<span class="ml-teams">'
        f'<span class="ml-h">{_ml_form(board, m.home.name)}'
        f'<span class="ml-nm" title="{C.esc(m.home.name)}">{C.esc(m.home.name)}</span>'
        f'{crest_h}</span>'
        '<span class="ml-v">VS</span>'
        f'<span class="ml-a">{crest_a}'
        f'<span class="ml-nm" title="{C.esc(m.away.name)}">{C.esc(m.away.name)}</span>'
        f'{_ml_form(board, m.away.name)}</span>'
        "</span>"
        f'<span class="ml-pick">{chips}</span>'
        f"{stat}</a>"
    )


def _same_fx(a: str, b: str) -> bool:
    """赛程库与站内队名对不上时的兜底：简称 / 全称 / 译名双向包含。"""
    clean = lambda s: re.sub(r"[\s\u3000·\-()（）队]", "", s or "")
    a, b = clean(a), clean(b)
    return bool(a and b and (a == b or (len(a) >= 2 and len(b) >= 2
                                        and (a in b or b in a))))


_ML_FX_CACHE: dict | None = None


def _ml_fx_result(home: str, away: str, day: str) -> str:
    """非竞彩场次赛果：按队名映射 FotMob teamId，在同一对阵的赛程里取已完赛比分。"""
    global _ML_FX_CACHE
    if _ML_FX_CACHE is None:
        ids, idx = {}, {}
        try:
            root = Path(__file__).resolve().parents[2] / "data"
            ids = json.loads((root / "fotmob_team_ids.json").read_text(encoding="utf-8"))
            fx = json.loads((root / "fotmob_fixtures.json").read_text(encoding="utf-8"))
            for lg in (fx.get("leagues") or {}).values():
                for m in lg.get("matches") or []:
                    h = str((m.get("home") or {}).get("id") or "")
                    a = str((m.get("away") or {}).get("id") or "")
                    utc = str(m.get("utc") or "")[:10]
                    if h and a and utc:
                        idx.setdefault((h, a), []).append(
                            (utc, bool(m.get("finished")), str(m.get("score") or "")))
        except (OSError, ValueError):
            ids, idx = {}, {}
        _ML_FX_CACHE = {"ids": ids, "idx": idx}
    ids, idx = _ML_FX_CACHE["ids"], _ML_FX_CACHE["idx"]
    hi, ai = str(ids.get((home or "").strip()) or ""), str(ids.get((away or "").strip()) or "")
    if not (hi and ai) or not day:
        return ""
    try:
        prev = (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()
    except ValueError:
        return ""
    for utc, fin, sc in idx.get((hi, ai), []):
        if utc in (day, prev) and fin and sc:
            return sc
    return ""


def _ml_pending(r: dict, board: dict | None = None, date: str = "") -> str:
    """只有赛程的行：竞彩场次标待分析，其它联赛标仅赛程。"""
    jc = 1 if r.get("jc") else 0
    score = str(r.get("score") or "").strip()
    if not jc and not score:
        score = _ml_fx_result(r.get("home") or "", r.get("away") or "", date)
    if jc:
        stat = '<span class="ml-st ml-cta">待分析</span>'
    elif score:
        stat = f'<span class="ml-st ml-score">{C.esc(score)}</span>'
    else:
        s = str(r.get("st") or "").strip()
        label = s if any(w in s for w in ("延期", "取消", "完场", "完赛")) else "仅赛程"
        stat = f'<span class="ml-st">{C.esc(label)}</span>'
    crest_h = _ml_crest(r.get("home") or "", str(r.get("hid") or ""))
    crest_a = _ml_crest(r.get("away") or "", str(r.get("aid") or ""))
    fid = str(r.get("fid") or r.get("mid") or "")
    key = ("fx-" + fid) if fid else f"{r.get('home')}|{r.get('away')}"
    live = (f' data-live-row="{C.esc(key)}" data-live-date="{C.esc(date)}"'
            f' data-live-home="{C.esc(r.get("home") or "")}"'
            f' data-live-away="{C.esc(r.get("away") or "")}"'
            if date else "")
    return (
        f'<div class="mline off" data-jc="{jc}"{live}>'
        f'<span class="ml-t">{C.esc(r.get("time") or "—")}'
        f'{_ml_code(str(r.get("code") or ""))}</span>'
        f'<span class="ml-lg">{C.esc(r.get("league") or "")}</span>'
        '<span class="ml-teams">'
        f'<span class="ml-h">{_ml_form(board, r.get("home") or "")}'
        f'<span class="ml-nm" title="{C.esc(r.get("home") or "")}">{C.esc(r.get("home") or "")}</span>'
        f'{crest_h}</span>'
        '<span class="ml-v">VS</span>'
        f'<span class="ml-a">{crest_a}'
        f'<span class="ml-nm" title="{C.esc(r.get("away") or "")}">{C.esc(r.get("away") or "")}</span>'
        f'{_ml_form(board, r.get("away") or "")}</span>'
        "</span>"
        '<span class="ml-pick"></span>'
        f"{stat}</div>"
    )


def _ml_time_of(m: Match, fx: list[dict]) -> str:
    """站内场次缺开赛时间时，从赛程库同编号 / 同主客队的场次借时间。"""
    t = (m.kickoff or "").strip()[-5:]
    if ":" in t:
        return t
    code = (m.code or "").strip()
    r = next((x for x in fx if code
              and str(x.get("code") or "").strip() == code), None)
    if r is None:
        r = next((x for x in fx
                  if _same_fx(x.get("home") or "", m.home.name)
                  and _same_fx(x.get("away") or "", m.away.name)), None)
    t = (str(r.get("time") or "").strip() if r else "")[:5]
    return t if ":" in t else "—"


def _ml_sort_key(t: str, code: str, kind: int) -> tuple:
    """竞彩营业日内排序：凌晨场属次日，排在当夜之后；无时间场次垫底。"""
    if not t or t == "—" or ":" not in t:
        return (2, "99:99", code == "", code, kind)
    h = int(t[:2]) if t[:2].isdigit() else 0
    if h < 9:
        return (1, f"{h + 24:02d}:{t[3:]}", code == "", code, kind)
    return (0, t, code == "", code, kind)


_ML_JUMP_JS = """<script>
(function(){
  var j=document.querySelector('.ml-jump'), t=document.querySelector('.ml-jump-a.today');
  if(j && t && j.scrollWidth > j.clientWidth){
    j.scrollLeft = t.offsetLeft - j.clientWidth/2 + t.offsetWidth/2;
  }
  function eagerize(root){
    var h = innerHeight + 300;
    root.querySelectorAll('.mline').forEach(function(r){
      var sec = r.closest('.ml-sec');
      if(sec && getComputedStyle(sec).display === 'none') return;
      if(getComputedStyle(r).display === 'none') return;
      var b = r.getBoundingClientRect();
      if(b.top < h && b.bottom > -300){
        r.querySelectorAll('img.ml-crest').forEach(function(i){ i.loading='eager'; });
      }
    });
  }
  eagerize(document);
  document.querySelectorAll('.ml-jump-a').forEach(function(a){
    a.addEventListener('click', function(){
      var day = a.getAttribute('for').slice(4);
      var sec = document.querySelector('.ml-sec[data-day="' + day + '"]');
      if(sec) setTimeout(function(){ eagerize(sec); }, 0);
    });
  });
})();
</script>"""


def render_matches(cfg: Config, days: list[Day],
                   fixtures: dict[str, list[dict]] | None = None,
                   board: dict | None = None) -> str:
    """比赛列表：按日平铺，一行一场，顶部切换竞彩 / 全部赛程。

    行态：已结算（比分 + 是否命中）、待开赛（方向与比分预测）、
    待分析（只有竞彩赛程）、仅赛程（竞彩未开售的场次）。
    站内已分析场次与赛程库按编号 + 主客队名去重，避免同一场出现两行。
    """
    base = cfg.base_url.rstrip("/")
    fixtures = fixtures or {}
    by_date = {d.date: d.matches for d in days}
    recent = sorted(by_date, reverse=True)[:4]
    dates = sorted({*recent, *fixtures}, reverse=True)[:12]
    head = L.page_title("matches", "比赛列表")
    if not dates:
        return L.page(
            cfg, title="比赛列表", description="按日浏览全部赛程与预测",
            body=head + '<p class="sub">暂无数据。</p>',
            canonical=f"{base}/matches.html", depth=0,
        )

    today = min(fixtures) if fixtures else (max(by_date) if by_date else "")
    counts: dict[str, int] = {}
    jc_counts: dict[str, int] = {}
    njc_counts: dict[str, int] = {}
    sections = []
    for d in dates:
        fx = fixtures.get(d) or []
        ms = list(by_date.get(d) or [])
        used_codes = {m.code for m in ms if m.code}
        pairs = [(m.home.name, m.away.name) for m in ms]
        pend = [r for r in fx
                if r.get("code") not in used_codes
                and not any(_same_fx(r.get("home") or "", h)
                            and _same_fx(r.get("away") or "", a) for h, a in pairs)]
        n = len(ms) + len(pend)
        jn = len(ms) + sum(1 for r in pend if r.get("jc"))
        counts[d] = n
        jc_counts[d] = jn
        njc_counts[d] = n - jn
        tag = ""
        if d > today:
            tag = '<span class="mini">未开赛</span>'
        elif d == today:
            tag = '<span class="mini">今日</span>'
        items = []
        for m in ms:
            t = _ml_time_of(m, fx)
            items.append((_ml_sort_key(t, str(m.code or ""), 0),
                          _ml_row(m, board, t, d),
                          (m.competition or "其他").strip() or "其他"))
        for r in pend:
            t = (str(r.get("time") or "").strip() or "—")[:5]
            items.append((_ml_sort_key(t, str(r.get("code") or ""), 1),
                          _ml_pending(r, board, d),
                          (str(r.get("league") or "其他")).strip() or "其他"))
        buckets: dict[str, list] = {}
        for it in items:
            buckets.setdefault(it[2], []).append(it)
        rows = ""
        for lg_name, rows_l in sorted(buckets.items(),
                                      key=lambda kv: min(x[0] for x in kv[1])):
            inner = "".join(html for _, html, _ in sorted(rows_l, key=lambda x: x[0]))
            rows += (
                f'<div class="ml-league" data-lg="{C.esc(lg_name)}">'
                f'<div class="ml-league-h"><span class="ml-league-n">{C.esc(lg_name)}</span>'
                f'<span class="ml-league-c">{len(rows_l)} 场</span></div>'
                f'<div class="mlines">{inner}</div></div>')
        rows_html = rows
        more = "" if jn else (
            f'<label class="ml-more" for="ml-all">{d[5:].replace("-", "/")}'
            f' · {n} 场赛程，查看全部</label>')
        sec_cls = "ml-sec" + ("" if jn else " empty-jc") + ("" if njc_counts[d] else " empty-njc")
        sections.append(
            f'<section class="{sec_cls}" id="d-{d}" data-day="{d}">'
            f'<h2 class="ml-day">{d[5:].replace("-", "/")} · '
            f'<span class="n-all">{n} 场</span>'
            f'<span class="n-jc">{jn} 场</span>'
            f'<span class="n-njc">{njc_counts[d]} 场</span>{tag}</h2>'
            f'{rows_html}{more}</section>'
        )

    week = "一二三四五六日"
    cells = []
    for d in sorted(dates):
        dow = "今天" if d == today else f"周{week[dt.date.fromisoformat(d).weekday()]}"
        cls = "ml-jump-a today" if d == today else "ml-jump-a"
        cells.append(f'<label class="{cls}" for="day-{d}">'
                     f'<span class="dow">{dow}</span>'
                     f'<span class="dm">{d[5:]}</span></label>')
    jump = "".join(cells)
    day_inputs = "".join(
        f'<input type="radio" name="mlday" id="day-{d}" class="fp-radio"'
        f'{" checked" if d == today else ""}>'
        for d in sorted(dates)
    )
    rules = []
    for d in sorted(dates):
        rules.append(
            f'#day-{d}:checked ~ .ml-panel .ml-sec[data-day="{d}"]{{display:block}}'
            f'#day-{d}:checked ~ .ml-panel label[for="day-{d}"]'
            f'{{background:#fff;border-color:#dbe6ff;'
            f'box-shadow:0 3px 12px rgba(37,99,235,.13)}}'
            f'#day-{d}:checked ~ .ml-panel label[for="day-{d}"] .dow,'
            f'#day-{d}:checked ~ .ml-panel label[for="day-{d}"] .dm'
            f'{{color:var(--accent)}}'
            f'#day-{d}:checked ~ .ml-panel .sub-{d}{{display:inline}}'
        )
    day_css = ("<style>.ml-sec{display:none}.sub-day{display:none}"
               + "".join(rules) + "</style>")
    legend = (
        '<p class="ml-legend"><span><i class="w"></i>胜</span>'
        '<span><i class="d"></i>平</span><span><i class="l"></i>负</span>'
        '<b>队名旁为近 5 场</b></p>'
    )
    sub_days = "".join(
        f'<span class="sub-day sub-{d}">'
        f'<span class="n-all">{counts.get(d, 0)}</span>'
        f'<span class="n-jc">{jc_counts.get(d, 0)}</span>'
        f'<span class="n-njc">{njc_counts.get(d, 0)}</span> 场</span>'
        for d in sorted(dates)
    )
    panel = (
        f'<p class="sub ml-sub">共 {sub_days}</p>'
        + f'<div class="ml-jump">{jump}</div>'
        + legend
        + "".join(sections)
    )
    body = (
        head
        + '<div class="ml-tabs">'
        + '<input type="radio" name="mlscope" id="ml-all" class="fp-radio" checked>'
        + '<label class="fp-opt" for="ml-all">全部</label>'
        + '<input type="radio" name="mlscope" id="ml-jc" class="fp-radio">'
        + '<label class="fp-opt" for="ml-jc">竞彩</label>'
        + '<input type="radio" name="mlscope" id="ml-njc" class="fp-radio">'
        + '<label class="fp-opt" for="ml-njc">非竞彩</label>'
        + day_inputs
        + day_css
        + f'<div class="ml-panel">{panel}</div>'
        + '</div>'
        + _ML_JUMP_JS
    )
    return L.page(
        cfg, title="比赛列表", description="按日浏览全部赛事，方向与比分旁边就是赛果",
        body=body, canonical=f"{base}/matches.html", depth=0,
    )


def render_features(cfg: Config) -> str:
    """功能页：站点功能清单，分组横线折叠列表（灰头分组 + 灰线分隔的功能行）。"""
    base = cfg.base_url.rstrip("/")
    # 世界杯属于联赛，不在此单列入口；专题页从「所有联赛」页的世界杯卡进入。
    items = [
        ("preview", "赛事前瞻", "每日 AI 报告列表，逐日归档可回溯", "preview/", "赛事"),
        ("matches", "比赛列表", "按日浏览全部赛事，方向与比分旁边就是赛果", "matches.html", "赛事"),
        ("days", "历史归档", "逐日归档，历史结论可回溯比对", "days/", "赛事"),
        ("depth", "深度数据", "各联赛球队六维战力、赔率与让球走势", "depth/", "赛事"),
        ("odds", "赔率数据", "竞彩赔率快照按日浏览，完赛对照高亮，附模型与市场分歧", "odds.html", "数据"),
        ("screen", "指标筛选", "按主胜概率、场均进失、射门转换率、大球率筛赛事", "screen.html", "数据"),
        ("trends", "趋势共振", "双方近五场走势对照：共振上行、共振下行、强弱分化", "trends.html", "数据"),
        ("elo", "Elo 评级", "全量赛果迭代的球队实力评级与未来赛程难度", "elo.html", "数据"),
        ("leagues", "联赛横比", "各联赛进球、胜负分布、大球与攻防节奏横比", "leagues/", "数据"),
        ("strategy", "策略回测", "五类赛前信号的注单数、命中率与回报率", "strategy.html", "数据"),
        ("bets", "投注助手", "投注记录本地留存，赛果自动结算与盈亏统计", "bets.html", "工具"),
        ("review", "赛事文章", "逐场赛前前瞻与赛后复盘，可独立索引", "review/", "赛事"),
    ]
    subs = [
        ("数据健康", "各数据源新鲜度、规模与完赛回填覆盖", "health.html"),
        ("机器可读数据", "llms.txt 与全量数据集，供工具直接取用", "llms.txt"),
        ("RSS 订阅", "最近赛后复盘的订阅源", "feed.xml"),
    ]
    from . import nav_icons as NI
    groups: dict[str, list[tuple[str, str, str, int]]] = {}
    for i, (_ico, name, desc, url, sec) in enumerate(items):
        groups.setdefault(sec, []).append((name, desc, url, i))
    groups["站点与数据"] = [(name, desc, url, -1) for name, desc, url in subs]
    secs = []
    for si, (sec_name, rows_) in enumerate(groups.items()):
        row_html = []
        for name, desc, url, idx in rows_:
            ic = (f'<span class="feat-ico">{NI.badge(items[idx][0], "-feat")}</span>' if idx >= 0
                  else '<span class="feat-ico feat-ico-dot"></span>')
            row_html.append(
                f'<a class="feat-row" href="{url}">'
                f'{ic}'
                f'<span class="feat-row-main"><span class="feat-name">{name}</span>'
                f'<span class="feat-desc">{desc}</span></span>'
                '<span class="feat-row-arrow">›</span></a>'
            )
        secs.append(
            '<div class="feat-sec">'
            f'<input type="checkbox" id="feat-s{si}" class="feat-sec-toggle" checked>'
            f'<label for="feat-s{si}" class="feat-sec-head">'
            f'<span class="feat-sec-name">{C.esc(sec_name)}</span>'
            f'<span class="feat-sec-n">{len(rows_)}</span>'
            '<span class="feat-sec-arrow">▾</span></label>'
            f'<div class="feat-sec-body">{"".join(row_html)}</div></div>'
        )
    body = f"<h1 class='page-h1'>{L.ICON_FUNCT} 功能</h1>" + "".join(secs)
    return L.page(
        cfg, title="功能", description="站点功能清单：每日前瞻、历史归档、深度数据、赛事文章",
        body=body, canonical=f"{base}/features.html", depth=0,
    )


def render_me(cfg: Config, teams: list[str], leagues: list[str],
              matches: list[list]) -> str:
    """👤我的：个人看板。收藏比赛（实时比分跟踪）/ 浏览历史 / 关注筛选，全部本地留存。

    收藏：全站比赛卡片右上角 ★ 一键收藏，「我的」页按 进行中 / 未开赛 / 已结束
    三段聚合，接入实时接口自动刷新比分与模型命中章。
    """
    import json as _json

    base = cfg.base_url.rstrip("/")
    data_js = _json.dumps(
        {"teams": teams, "leagues": leagues, "matches": matches},
        ensure_ascii=False, separators=(",", ":"),
    )
    body = (
        f"<h1 class='page-h1'>{L.ICON_USER} 我的</h1>"
        '<div class="me-sum" id="me-sum"></div>'
        '<h2 class="me-h2 me-h2-row">⭐ 收藏的比赛'
        '<button class="me-clear" id="me-star-clear" hidden>清空</button></h2>'
        '<p class="me-hint">在任意比赛卡片右上角点 ★ 收藏；进行中的比赛自动带实时比分，'
        '完赛后显示模型方向是否命中。</p>'
        '<div id="me-stars"></div>'
        '<h2 class="me-h2 me-h2-row">🕘 最近浏览'
        '<button class="me-clear" id="me-hist-clear" hidden>清空</button></h2>'
        '<div id="me-hist"></div>'
        '<h2 class="me-h2">🔍 我的关注</h2>'
        '<p class="me-hint">关注的球队出现在比赛列表时，卡片会亮金色左缘提示。</p>'
        '<div class="me-add-box">'
        '<input class="me-add-input" id="me-add-input" type="text" '
        'placeholder="搜索球队 / 联赛并添加关注，如：拜仁、英超、横滨水手" autocomplete="off">'
        '<div class="me-add-list" id="me-add-list" hidden></div>'
        "</div>"
        '<div class="me-my" id="me-my"></div>'
        '<h2 class="me-h2">📅 关注的赛事</h2>'
        '<div id="me-mine"></div>'
        '<script id="me-data" type="application/json">' + data_js + "</script>"
        "<script>" + _ME_JS + "</script>"
    )
    return L.page(
        cfg, title="我的", description="收藏比赛实时跟踪、浏览历史与关注球队赛事，本地留存",
        body=body, canonical=f"{base}/me.html", depth=0,
    )


_ME_JS = r"""
(function(){
  var DATA = JSON.parse(document.getElementById('me-data').textContent);
  var KEY = 'matlas_follow_v1';
  var state;
  try { state = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch(e) { state = {}; }
  state.teams = Array.isArray(state.teams) ? state.teams : [];
  state.leagues = Array.isArray(state.leagues) ? state.leagues : [];
  function save(){ try { localStorage.setItem(KEY, JSON.stringify(state)); } catch(e) {} }
  function esc(s){ return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];}); }
  var input = document.getElementById('me-add-input');
  var list = document.getElementById('me-add-list');
  var myEl = document.getElementById('me-my');
  var mineEl = document.getElementById('me-mine');
  var starsEl = document.getElementById('me-stars');
  var histEl = document.getElementById('me-hist');
  var sumEl = document.getElementById('me-sum');
  var LIVE = { map: null, at: 0 };

  // ---------- 摘要卡 ----------
  function readJSON(k, fb){ try { return JSON.parse(localStorage.getItem(k) || fb) || JSON.parse(fb); } catch(e){ return JSON.parse(fb); } }
  function renderSum(){
    var stars = (window.starGet ? window.starGet() : []).length;
    var hist = readJSON('matlas_hist_v1', '[]').length;
    var bets = readJSON('matlas_tickets_v1', '[]').length;
    var follow = state.teams.length + state.leagues.length;
    sumEl.innerHTML =
      '<a class="me-sum-c" href="bets.html"><b>' + bets + '</b><span>投注记录</span></a>' +
      '<a class="me-sum-c" href="matches.html"><b>' + stars + '</b><span>收藏比赛</span></a>' +
      '<a class="me-sum-c" href="search.html"><b>' + follow + '</b><span>关注</span></a>' +
      '<a class="me-sum-c" href="#me-hist"><b>' + hist + '</b><span>浏览记录</span></a>';
  }

  // ---------- 关注搜索 ----------
  function renderMy(){
    if (!state.teams.length && !state.leagues.length) {
      myEl.innerHTML = '<div class="me-empty">还没有关注。用上方搜索框添加球队或联赛，这里会保存你的关注（仅存本机浏览器）。</div>';
      return;
    }
    var h = '';
    state.teams.forEach(function(n){
      h += '<span class="me-chip on" data-kind="teams" data-name="' + esc(n) + '">' + esc(n) + '<i class="me-x" title="取消关注">×</i></span>';
    });
    state.leagues.forEach(function(n){
      h += '<span class="me-chip lg on" data-kind="leagues" data-name="' + esc(n) + '">' + esc(n) + '<i class="me-x" title="取消关注">×</i></span>';
    });
    myEl.innerHTML = h;
  }
  function renderSuggest(){
    var q = input.value.trim().toLowerCase();
    if (!q) { list.hidden = true; list.innerHTML = ''; return; }
    var hits = [];
    DATA.leagues.forEach(function(n){ if (n.toLowerCase().indexOf(q) >= 0) hits.push(['leagues', n]); });
    DATA.teams.forEach(function(n){ if (n.toLowerCase().indexOf(q) >= 0) hits.push(['teams', n]); });
    hits = hits.slice(0, 8);
    if (!hits.length) { list.hidden = true; list.innerHTML = ''; return; }
    list.innerHTML = hits.map(function(x){
      var on = state[x[0]].indexOf(x[1]) >= 0;
      return '<button class="me-sug' + (on ? ' on' : '') + '" data-kind="' + x[0] + '" data-name="' + esc(x[1]) + '">' +
             esc(x[1]) + '<em>' + (x[0] === 'leagues' ? '联赛' : '球队') + (on ? ' · 已关注' : '') + '</em></button>';
    }).join('');
    list.hidden = false;
  }
  function toggle(kind, name){
    var arr = state[kind], i = arr.indexOf(name);
    if (i >= 0) arr.splice(i, 1); else arr.push(name);
    save(); renderMy(); renderMine(); renderSuggest(); renderSum();
    if (window.markFollow) window.markFollow();
  }
  input.addEventListener('input', renderSuggest);
  input.addEventListener('focus', renderSuggest);
  document.addEventListener('click', function(e){
    var sug = e.target.closest('.me-sug');
    if (sug) { toggle(sug.getAttribute('data-kind'), sug.getAttribute('data-name')); return; }
    var chip = e.target.closest('.me-chip');
    if (chip) { toggle(chip.getAttribute('data-kind'), chip.getAttribute('data-name')); return; }
    var sx = e.target.closest('.me-sr-x');
    if (sx) {
      e.preventDefault(); e.stopPropagation();
      var id = sx.getAttribute('data-star');
      window.starSet((window.starGet() || []).filter(function(x){ return x.id !== id; }));
      renderStars(); renderSum();
      return;
    }
    if (!e.target.closest('.me-add-box')) list.hidden = true;
  });

  // ---------- 关注的赛事 ----------
  function renderMine(){
    if (!state.teams.length && !state.leagues.length) {
      mineEl.innerHTML = '<div class="me-empty">关注后，与你有关的比赛会出现在这里。</div>';
      return;
    }
    var rows = DATA.matches.filter(function(m){
      return state.teams.indexOf(m[3]) >= 0 || state.teams.indexOf(m[4]) >= 0 ||
             state.leagues.indexOf(m[2]) >= 0;
    }).slice(0, 120);
    if (!rows.length) { mineEl.innerHTML = '<div class="me-empty">近期没有你关注的比赛。</div>'; return; }
    var h = '', lastDate = '';
    rows.forEach(function(m){
      if (m[0] !== lastDate) { h += '<div class="me-day">' + esc(m[0]) + '</div>'; lastDate = m[0]; }
      h += '<a class="me-match" href="matches/' + esc(m[5]) + '.html">' +
           '<span class="me-mpair">' + esc(m[3]) + ' <em>vs</em> ' + esc(m[4]) + '</span>' +
           '<span class="me-mmeta"><b>' + esc(m[2]) + '</b>' + (m[1] ? esc(m[1]) : '') + '</span></a>';
    });
    mineEl.innerHTML = h;
  }

  // ---------- 收藏的比赛 ----------
  function todayStr(){
    var d = new Date();
    return d.getFullYear() + '-' + ('0'+(d.getMonth()+1)).slice(-2) + '-' + ('0'+d.getDate()).slice(-2);
  }
  function cntHm(date, time){
    // 距开赛倒计时（今天才显示）；解析失败返回空串
    if (date !== todayStr() || !time) return '';
    var p = time.split(':');
    if (p.length !== 2) return '';
    var k = parseInt(p[0],10) * 60 + parseInt(p[1],10) - (new Date()).getHours() * 60 - (new Date()).getMinutes();
    if (k <= 0) return '即将开赛';
    var h = Math.floor(k / 60), m = k % 60;
    return h > 0 ? ('距开赛 ' + h + '小时' + m + '分') : ('距开赛 ' + m + '分钟');
  }
  function starState(s, item){
    var date = (s.id || '').slice(0, 10);
    if (item) {
      var st = item.status || '';
      if (st.indexOf('结束') >= 0 || st.indexOf('完') >= 0) {
        var r = item.result || null;
        var hit = '';
        if (r && r.direction_hit === true) hit = '<span class="hit hit-y">方向命中</span>';
        else if (r && r.direction_hit === false) hit = '<span class="hit hit-n">未中</span>';
        return { kind: 'done', ord: date, html:
          '<span class="stl">已结束</span><b class="sc">' + esc(item.score || '') + '</b>' + hit };
      }
      if (st.indexOf('进行') >= 0) {
        return { kind: 'live', ord: date, html:
          '<span class="stl live">' + (item.minute ? '进行中 ' + esc(item.minute) + "'" : '进行中') +
          '</span><b class="sc">' + esc(item.score || '') + '</b>' };
      }
      var c = cntHm(date, s.time || item.time || '');
      return { kind: 'next', ord: date + ' ' + (s.time || item.time || ''), html:
        '<span class="stl">' + (date === todayStr() ? '今天' : esc(date.slice(5))) +
        ' ' + esc(s.time || item.time || '') + ' 开赛</span>' + (c ? '<span class="stl">' + esc(c) + '</span>' : '') };
    }
    if (date < todayStr()) return { kind: 'done', ord: date, html: '<span class="stl">已结束</span>' };
    var c2 = cntHm(date, s.time);
    return { kind: 'next', ord: date + ' ' + (s.time || ''), html:
      '<span class="stl">' + (date === todayStr() ? '今天' : esc(date.slice(5))) +
      ' ' + esc(s.time || '') + ' 开赛</span>' + (c2 ? '<span class="stl">' + esc(c2) + '</span>' : '') };
  }
  function renderStars(){
    var stars = window.starGet ? window.starGet() : [];
    var clearBtn = document.getElementById('me-star-clear');
    if (clearBtn) clearBtn.hidden = !stars.length;
    if (!stars.length) {
      starsEl.innerHTML = '<div class="me-empty">还没有收藏。去 <a href="matches.html">比赛列表</a> 或 <a href="days/">每日归档</a>，点卡片右上角的 ★ 收藏比赛。</div>';
      return;
    }
    var map = LIVE.map || {};
    var liveK = 0, nextK = 0, doneK = 0;
    var rows = stars.map(function(s){
      var st = starState(s, map[s.id]);
      if (st.kind === 'live') liveK++; else if (st.kind === 'next') nextK++; else doneK++;
      return { s: s, st: st };
    });
    var order = { live: 0, next: 1, done: 2 };
    rows.sort(function(a, b){
      if (order[a.st.kind] !== order[b.st.kind]) return order[a.st.kind] - order[b.st.kind];
      if (a.st.kind === 'done') return b.st.ord < a.st.ord ? -1 : 1;
      return a.st.ord < b.st.ord ? -1 : 1;
    });
    var h = '';
    if (liveK) h += '<div class="me-sr-day">🔴 进行中 · ' + liveK + '</div>';
    if (nextK) h += '<div class="me-sr-day">⏳ 未开赛 · ' + nextK + '</div>';
    if (doneK) h += '<div class="me-sr-day">✔ 已结束 · ' + doneK + '</div>';
    rows.forEach(function(r){
      var s = r.s;
      h += '<a class="me-star-row" href="matches/' + esc(s.id) + '.html">' +
           '<span class="me-sr-code">' + (s.code ? esc(s.code) + ' · ' : '') + esc(s.comp || '') + '</span>' +
           '<span class="me-sr-pair">' + esc(s.home || '') + ' <em>vs</em> ' + esc(s.away || '') + '</span>' +
           '<span class="me-sr-state">' + r.st.html + '</span>' +
           '<i class="me-sr-x" data-star="' + esc(s.id) + '" title="取消收藏">★</i></a>';
    });
    starsEl.innerHTML = h;
  }
  // 实时刷新：接入与全站同源的实时接口（light 快照），60s 一轮
  function refreshLive(){
    if (!window.liveGet) return;
    var stars = window.starGet ? window.starGet() : [];
    if (!stars.length) { LIVE.map = {}; return; }
    var dates = {};
    stars.forEach(function(s){ dates[(s.id || '').slice(0, 10)] = 1; });
    var pending = Object.keys(dates).length;
    var merged = {};
    Object.keys(dates).forEach(function(d){
      window.liveGet(d, true).then(function(res){
        pending--;
        if (res && res.matches) res.matches.forEach(function(m){ merged[m.match_id] = m; });
        if (pending <= 0) { LIVE.map = merged; LIVE.at = Date.now(); renderStars(); renderSum(); }
      });
    });
  }
  window.addEventListener('matlas-star', function(){ renderStars(); renderSum(); });
  window.addEventListener('storage', function(){ renderStars(); renderSum(); renderHist(); });
  document.getElementById('me-star-clear').addEventListener('click', function(){
    window.starSet([]); renderStars(); renderSum();
  });

  // ---------- 浏览历史 ----------
  function ts2d(ts){
    var d = new Date(ts);
    return ('0'+(d.getMonth()+1)).slice(-2) + '-' + ('0'+d.getDate()).slice(-2) + ' ' +
           ('0'+d.getHours()).slice(-2) + ':' + ('0'+d.getMinutes()).slice(-2);
  }
  function renderHist(){
    var h = readJSON('matlas_hist_v1', '[]');
    var clearBtn = document.getElementById('me-hist-clear');
    if (clearBtn) clearBtn.hidden = !h.length;
    if (!h.length) {
      histEl.innerHTML = '<div class="me-empty">浏览过的比赛会自动留在这里（仅存本机）。</div>';
      return;
    }
    histEl.innerHTML = h.slice(0, 12).map(function(x){
      return '<a class="me-hist-row" href="matches/' + esc(x.fn || '') + '">' +
             '<span class="me-sr-code">' + ts2d(x.ts) + '</span>' +
             '<span class="me-sr-pair">' + esc(x.t || x.fn || '') + '</span></a>';
    }).join('');
  }
  document.getElementById('me-hist-clear').addEventListener('click', function(){
    try { localStorage.setItem('matlas_hist_v1', '[]'); } catch(e) {}
    renderHist(); renderSum();
  });

  renderSum(); renderMy(); renderMine(); renderStars(); renderHist();
  setTimeout(refreshLive, 1800);
  setInterval(function(){ if (Date.now() - LIVE.at > 55000) refreshLive(); }, 60000);
})();
"""


def render_search(cfg: Config, days: list[Day]) -> str:
    """🔍搜索：内嵌全量比赛摘要 + 前端过滤。静态站无后端，JS 只做检索。"""
    import json as _json

    base = cfg.base_url.rstrip("/")
    items = [
        [d.date, m.code or "", m.competition or "", m.home.name, m.away.name, m.match_id]
        for d in days for m in d.matches
    ]
    data_js = _json.dumps(items, ensure_ascii=False, separators=(",", ":"))
    body = (
        f"<h1 class='page-h1'>{L.ICON_SEARCH} 站内搜索</h1>"
        f"""<div class="search-page-box">
<form class="site-search-form" action="search.html" method="get">
  <input class="search-input" id="q" name="q" type="text" placeholder="输入队名 / 联赛 / 编号，如：拜仁、欧冠、周三004">
  <button class="search-btn" type="submit">搜索</button>
</form>
<p class="sub" id="search-meta"></p>
<div class="search-quick" id="search-quick"></div>
<div id="search-results" class="cards"></div>
</div>
<script>
(function () {{
  var DATA = {data_js};
  var QUICK = ["欧冠", "英超", "西甲", "意甲", "德甲", "中超", "拜仁", "皇马"];
  var q = new URLSearchParams(location.search).get("q") || "";
  document.getElementById("q").value = q;
  var box = document.getElementById("search-results");
  var meta = document.getElementById("search-meta");
  var quick = document.getElementById("search-quick");
  if (!q.trim()) {{
    quick.innerHTML = QUICK.map(function (k) {{
      return '<a class="sq-chip" href="search.html?q=' + encodeURIComponent(k) + '">' + k + "</a>";
    }}).join("");
    return;
  }}
  quick.style.display = "none";
  var kw = q.trim().toLowerCase();
  var hits = DATA.filter(function (r) {{
    return r.some(function (v, i) {{ return i !== 5 && String(v).toLowerCase().indexOf(kw) !== -1; }});
  }}).slice(0, 50);
  meta.textContent = "共 " + hits.length + " 场匹配";
  if (!hits.length) {{ box.innerHTML = '<p class="sub">没有匹配的赛事</p>'; return; }}
  box.innerHTML = hits.map(function (r) {{
    return '<a class="match-card" href="' + "matches/" + r[5] + '.html">'
      + '<div class="mc-header"><div class="mc-meta"><span class="date">' + r[0].slice(5).replace("-", "/")
      + '</span><span class="league">' + r[2] + '</span><span class="num">' + r[1] + '</span></div></div>'
      + '<div class="mc-body"><div class="mc-teams"><div class="mc-team"><span>' + r[3]
      + '</span></div><div class="mc-score"><div class="vs">VS</div></div><div class="mc-team"><span>' + r[4]
      + "</span></div></div></div></a>";
  }}).join("");
}})();
</script>"""
    )
    return L.page(
        cfg, title="站内搜索", description="按队名、联赛、竞彩编号检索全部历史赛事",
        body=body, canonical=f"{base}/search.html", depth=0,
    )


# ---------------------------------------------------------------- 赔率 / 投注


def _odds_payload(ordered: list[Day]) -> tuple[list, list]:
    """全玩法赔率数据集：(倒序日期表, 场次行)。只收带 extras.odds_full 的场次。

    日期最新在前，每天内按竞彩编号升序。行内含赛果数字（未开赛为 null），
    赔率页用于对照高亮、投注页用于自动结算。
    """
    import re as _re

    rows = []
    for d in ordered:
        for m in d.matches:
            of = (m.extras or {}).get("odds_full")
            if not of:
                continue
            gh = ga = hh = ha = None
            res = m.result
            if res and res.full_score:
                parts = _re.split(r"[:\-]", str(res.full_score).strip())
                if len(parts) == 2:
                    try:
                        gh, ga = int(parts[0]), int(parts[1])
                    except ValueError:
                        gh = ga = None
                if res.half_score:
                    hp = _re.split(r"[:\-]", str(res.half_score).strip())
                    if len(hp) == 2:
                        try:
                            hh, ha = int(hp[0]), int(hp[1])
                        except ValueError:
                            hh = ha = None
            rows.append({
                "d": d.date, "id": m.match_id, "c": m.code or "",
                "lg": m.competition or "", "h": m.home.name, "a": m.away.name,
                "tm": (m.kickoff or "")[-5:],
                "gh": gh, "ga": ga, "hh": hh, "ha": ha, "of": of,
            })

    def _code_key(row: dict) -> tuple[int, int]:
        """竞彩编号「周一008」→(0,8)；无编号排最后，同编号维持原顺序。"""
        m = _re.search(r"[^\d](\d+)\s*$", row["c"] or "")
        return (0, int(m.group(1))) if m else (1, 0)

    grouped: dict[str, list] = {}
    for r in rows:
        grouped.setdefault(r["d"], []).append(r)
    rows = [r for day in sorted(grouped, reverse=True)
            for r in sorted(grouped[day], key=_code_key)]
    dates: list[str] = []
    for r in rows:
        if r["d"] not in dates:
            dates.append(r["d"])
    return dates, rows


def render_odds(cfg: Config, ordered: list[Day]) -> str:
    """📈盘口：竞彩全玩法赔率快照（胜平负/让球/比分/总进球/半全场）。

    版式对照原工具「赔率管理」：每场一卡、分区药丸（标签+数值），已完赛
    场次高亮命中项；数据 = jinbet/odds_data.json（经导入回填 extras.odds_full）。
    """
    import json as _json

    base = cfg.base_url.rstrip("/")
    dates, rows = _odds_payload(ordered)
    # 首屏只内联最近一日：历史日期的全玩法赔率按需拉 data/odds/<date>.json，
    # 避免把全部交易日的赔率（数百场、600KB+）一次性塞进 HTML 阻塞首屏。
    head_date = dates[0] if dates else ""
    head_rows = [r for r in rows if r["d"] == head_date]
    data_js = _json.dumps({"dates": dates, "rows": head_rows},
                          ensure_ascii=False, separators=(",", ":"))
    body = (
        L.page_title("odds", "赔率数据")
        + '<input type="date" class="date-cal" id="odds-dates" data-mode="odds" '
        f'value="{dates[0]}" min="{min(dates)}" max="{max(dates)}" '
        f"data-dates='{_json.dumps(dates, separators=(',', ':'))}'>"
        '<div id="odds-out"></div>'
        "<script>\n(function () {\n"
        f"  var DATA = {data_js};\n"
        '''  var out = document.getElementById("odds-out");
  var loading = {};
  if (!DATA.dates.length) { out.innerHTML = '<p class="sub">暂无盘口数据。</p>'; return; }
  function pill(lab, val, hit, cls) {
    if (val === undefined || val === null || val === "") return "";
    return '<span class="odds-pill' + (hit ? " hit" : "") + '"><b class="' + (cls || "") + '">'
      + lab + "</b><i>" + val + "</i></span>";
  }
  function sec(title, inner) {
    if (!inner) return "";
    return '<div class="odds-sec"><div class="odds-sec-t">' + title + '</div><div class="odds-pills">' + inner + "</div></div>";
  }
  function render(d) {
    var rows = DATA.rows.filter(function (r) { return r.d === d; });
    if (!rows.length && !loading[d] && window.fetch) {
      loading[d] = true;
      out.innerHTML = '<p class="sub">加载中…</p>';
      fetch("data/odds/" + d + ".json").then(function (resp) { return resp.json(); })
        .then(function (list) {
          if (!list || !list.length) {
            loading[d] = false;
            out.innerHTML = '<p class="sub">暂无盘口数据。</p>';
            return;
          }
          list.forEach(function (x) { DATA.rows.push(x); });
          loading[d] = false;
          render(d);
        })
        .catch(function () { loading[d] = false; out.innerHTML = '<p class="sub">暂无盘口数据。</p>'; });
      return;
    }
    var html = "";
    rows.forEach(function (r, i) {
      var of = r.of, done = r.gh !== null && r.gh !== undefined;
      var head = '<div class="odds-m-head">'
        + (r.c ? '<span class="odds-code">' + r.c + "</span>" : "")
        + (r.tm ? '<span class="odds-time">' + r.tm + "</span>" : "")
        + (r.lg ? '<span class="odds-lg">' + r.lg + "</span>" : "")
        + '<span class="odds-vs"><a href="matches/' + r.id + '.html"><b>' + r.h + "</b><i>VS</i><b>" + r.a + "</b></a></span>"
        + (done ? '<span class="odds-res">赛果 ' + r.gh + "-" + r.ga
          + (r.hh !== null && r.hh !== undefined ? " (半 " + r.hh + "-" + r.ha + ")" : "") + "</span>" : "")
        + "</div>";
      // 胜平负
      var w = done ? (r.gh > r.ga ? "胜" : r.gh < r.ga ? "负" : "平") : null;
      var s = pill("胜", of.spf && of.spf["胜"], w === "胜", "s-h")
        + pill("平", of.spf && of.spf["平"], w === "平", "s-d")
        + pill("负", of.spf && of.spf["负"], w === "负", "s-a");
      html += '<section class="odds-match" id="odds-m' + i + '">' + head + sec("胜平负", s);
      // 让球（多行；走水行不高亮）
      var rq = "";
      (of.rq || []).forEach(function (row) {
        var line = parseFloat(row.handicap), rw = null;
        if (done && line === line) {
          var adj = r.gh + line;
          rw = adj > r.ga ? "胜" : adj < r.ga ? "负" : "平";
        }
        rq += '<span class="rq-tag">让球' + row.handicap + "</span>"
          + pill("胜", row["胜"], rw === "胜", "s-h")
          + pill("平", row["平"], rw === "平", "s-d")
          + pill("负", row["负"], rw === "负", "s-a");
      });
      html += sec("让球", rq);
      // 比分：胜比分 / 平比分 / 负比分 三组分行（网易布局）
      function scoreGroup(k) {
        var mm = k.match(/^(\\d+):(\\d+)$/);
        if (mm) { var x = +mm[1], y = +mm[2]; return x > y ? "h" : x < y ? "a" : "d"; }
        return k.indexOf("胜") >= 0 ? "h" : k.indexOf("平") >= 0 ? "d" : k.indexOf("负") >= 0 ? "a" : "d";
      }
      var scG = {h: [], d: [], a: []};
      Object.keys(of.score || {}).forEach(function (k) {
        if (of.score[k]) scG[scoreGroup(k)].push(k);
      });
      var scT = {h: "胜比分", d: "平比分", a: "负比分"};
      ["h", "d", "a"].forEach(function (gk) {
        var s = "";
        scG[gk].forEach(function (k) {
          var v = of.score[k], hit = false, cls = gk === "h" ? "s-h" : gk === "a" ? "s-a" : "s-d";
          var mm = k.match(/^(\\d+):(\\d+)$/);
          if (mm) hit = done && r.gh === +mm[1] && r.ga === +mm[2];
          s += pill(k, v, hit, cls);
        });
        if (s) html += sec(scT[gk], s);
      });
      // 总进球
      var gl = "", tg = done ? r.gh + r.ga : null;
      Object.keys(of.goals || {}).forEach(function (k) {
        var hit = false;
        if (tg !== null) hit = k === "7+" ? tg >= 7 : +k === tg;
        gl += pill(k, of.goals[k], hit, "");
      });
      html += sec("总进球", gl);
      // 半全场（胜胜…负负）
      var ht = "", hr = done ? (r.hh > r.ha ? "胜" : r.hh < r.ha ? "负" : "平") : null;
      var fr = done ? w : null;
      Object.keys(of.htft || {}).forEach(function (k) {
        ht += pill(k, of.htft[k], done && k === hr + fr, "");
      });
      html += sec("半全场", ht) + "</section>";
    });
    var nav = rows.length > 1
      ? '<nav class="odds-nav">' + rows.map(function (r, i) {
          return '<a href="#odds-m' + i + '">' + (r.c || i + 1) + "</a>";
        }).join("") + "</nav>"
      : "";
    out.innerHTML = nav + html || '<p class="sub">当日无盘口数据。</p>';
  }
  window.renderOddsDay = render; // 日历控件 change 时由全局 JS 调用
  // 实时全玩法赔率：由全局实时脚本按 match_id 注入后重渲染当前日期
  window.updateOddsFull = function (map) {
    var n = 0;
    DATA.rows.forEach(function (r) {
      var of = map[r.id];
      if (of && of.spf) { r.of = of; n++; }
    });
    if (n) render(DATA.dates[0]);
    return n;
  };
  render(DATA.dates[0]);
})();
</script>''')

    # ---- 模型与市场分歧（原赔率异动独有维度，并入本页）----
    from .. import insights as _ins
    from . import insight_pages as _ip
    al = _ins.odds_alerts(ordered, cfg.data_dir)
    div_rows = "".join(
        f"<tr><td>{C.esc(r['date'])}</td><td>{C.esc(r['league'])}</td>"
        f"<td>{C.esc(r['pair'])}</td>"
        f"<td>{'/'.join(C.esc(x) for x in r['model'])}</td>"
        f"<td>{'/'.join(C.esc(x) for x in r['market'])}</td>"
        f"<td>{C.esc(r['edge_dir'])}</td>"
        f"<td>{_ip._signed(r['edge'])}</td>"
        f"<td><span class=\"pct\">{r['diff']:.1f}%</span></td></tr>"
        for r in al["diverges"]
    )
    div_box = (
        '<section class="ins-sec"><h2>模型与市场分歧</h2>'
        '<div class="tbl-wrap"><table class="history-table">'
        '<thead><tr><th>日期</th><th>联赛</th><th>对阵</th><th>模型%</th><th>市场%</th>'
        '<th>价值方向</th><th>差值</th><th>平均分歧</th></tr></thead>'
        f'<tbody>{div_rows}</tbody></table></div></section>'
        if div_rows
        else ""
    )
    body += div_box

    return L.page(
        cfg, title="赔率", description="竞彩全玩法赔率快照、模型与市场分歧：胜平负、让球、比分、总进球、半全场，完赛对照高亮",
        body=body, canonical=f"{base}/odds.html", depth=0,
    )


def render_bets(cfg: Config, ordered: list[Day]) -> str:
    """🎯记录本：赛程区照网易彩票竞彩页重做（赔率格点选 + 投注篮）。

    左侧按日历日期列出当日场次：编号/联赛徽章/开赛时间/对阵 + 胜平负与
    让球赔率格（点击选号，选中红底高亮；胜平负/让球同玩法单选，比分/总
    进球/半全场可多选）+「更多玩法」展开让球其余盘口/比分/总进球/半全场；
    右侧 sticky 投注篮：已选清单可删、过关方式 chips（场数不足自动禁用）、
    倍数 −/+、人员与倍数，实时算注数/金额/预计奖金区间后保存为投注票。
    下方沿用记录区：统计卡、个人汇总、载入赛果自动结算（五玩法判定与
    组合逻辑同原工具足彩记录）。记录存浏览器 localStorage。
    """
    import json as _json

    base = cfg.base_url.rstrip("/")
    dates, rows = _odds_payload(ordered)
    data_js = _json.dumps({"dates": dates, "rows": rows},
                          ensure_ascii=False, separators=(",", ":"))
    person_opts = "ABCDEF"
    body = (
        L.page_title("bets", "投注助手")
        + '<div class="bets-stats" id="bk-stats"></div>'
        '<div class="bets-card"><h3>📊 投注汇总</h3><div id="bk-person"></div></div>'
        '<div class="nb-layout">'
        '<div class="nb-main">'
        '<div class="nb-topbar">'
        + _date_input(dates, dates[0] if dates else "", "bets")
        + '<span class="nb-day" id="nb-day"></span>'
        '<span class="nb-count" id="nb-count"></span>'
        "</div>"
        '<div id="nb-list"></div>'
        "</div>"
        '<div class="nb-basket">'
        '<div class="nb-bk-t">已选 <span class="sub" id="nb-bk-n"></span>'
        '<a class="nb-bk-clear" id="nb-clear">清空</a></div>'
        '<div class="nb-bk-list" id="nb-bk-list"></div>'
        '<div class="nb-lab">过关方式</div>'
        '<div class="nb-pass" id="nb-pass"></div>'
        '<div class="nb-mult">倍数 '
        '<button type="button" id="nb-minus">−</button>'
        '<input id="nb-mult" type="number" value="1" min="1" step="1">'
        '<button type="button" id="nb-plus">＋</button></div>'
        '<div class="nb-pers">'
        '<div id="bk-persons" class="bf-persons"></div>'
        '<div class="bf-addperson"><select id="bk-psel"><option value="">— 人员 —</option>'
        + "".join(f"<option>{p}</option>" for p in person_opts)
        + '<option value="__c__">自定义</option></select>'
        '<input id="bk-pname" placeholder="名称" style="display:none;width:70px">'
        '<input id="bk-pmult" type="number" value="1" min="0" step="any" style="width:60px">'
        '<button id="bk-padd" type="button" class="bt-mini">添加</button></div>'
        "</div>"
        '<div class="nb-sum"><span>注数</span><b id="nb-n">0</b></div>'
        '<div class="nb-sum"><span>金额(元)</span><b id="nb-amt">0</b></div>'
        '<div class="nb-prize"><span>预计奖金(元)</span><b id="nb-prize">0.00</b></div>'
        '<button class="nb-save" id="nb-save" type="button">保 存</button>'
        '<div class="nb-msg" id="nb-msg"></div>'
        "</div>"
        "</div>"
        '<div class="bets-actions"><button id="bk-loadres" type="button" class="bt-go">⇩ 载入赛果并结算</button>'
        '<span id="bk-loadres-msg" class="sub"></span></div>'
        '<div class="bets-card"><h3>✏️ 自定义赛果结算</h3>'
        '<div class="cr-bar">'
        + _date_input(dates, dates[0] if dates else "", "bets")
        + '<button id="cr-load" type="button" class="bt-mini">📅 载入当日比赛</button>'
        '<button id="cr-save" type="button" class="bt-go">💾 保存自定义赛果并结算</button>'
        '<a class="nb-bk-clear" id="cr-clear">清空</a>'
        '<span id="cr-msg" class="sub"></span>'
        "</div>"
        '<div id="cr-list" class="cr-list"><p class="sub">暂无比赛</p></div></div>'
        '<div class="bets-filter"><label>🔍 状态筛选：</label>'
        '<select id="bk-st"><option value="all">全部</option>'
        '<option value="pending">⏳ 待开奖</option><option value="win">✅ 中奖</option>'
        '<option value="lose">❌ 未中奖</option></select></div>'
        '<div class="bets-twrap"><table class="bets-table"><thead><tr>'
        "<th>#</th><th>场次详情</th><th>过关方式</th><th>注数</th><th>总倍数</th>"
        "<th>预计中奖(元)</th><th>投注(元)</th><th>中奖(元)</th><th>状态</th><th>操作</th>"
        '</tr></thead><tbody id="bk-tbody"></tbody></table></div>'
        '<p class="bets-foot">记录保存在本浏览器；赛果由站内已回填数据自动结算。</p>'
        "<script>\n(function () {\n"
        f"  var DATA = {data_js};\n"
        '''  var $ = function (id) { return document.getElementById(id); };
  function esc(s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
  var LS = "matlas_tickets_v1";
  var MK_ZH = { spf: "胜平负", rq: "让球", goals: "总进球", score: "比分", htft: "半全场" };
  var MODES = ["单关", "2关", "3关", "4关", "5关", "6关", "7关", "8关"];
  var IDX = {};
  DATA.rows.forEach(function (r) { IDX[r.id] = r; });

  // ---- 存储与结算（同原工具足彩记录） ----
  function load() { try { return JSON.parse(localStorage.getItem(LS)) || []; } catch (e) { return []; } }
  function save(t) { localStorage.setItem(LS, JSON.stringify(t)); render(); }
  function legRes(p, row) {
    if (!row || row.gh === null || row.gh === undefined) return "pending";
    var gh = row.gh, ga = row.ga;
    if (p.mk === "spf") return p.opt === (gh > ga ? "胜" : gh < ga ? "负" : "平") ? "win" : "lose";
    if (p.mk === "rq") {
      var adj = gh + p.line;
      return p.pick === (adj > ga ? "胜" : adj < ga ? "负" : "平") ? "win" : "lose";
    }
    if (p.mk === "goals") { var t2 = gh + ga; return (p.opt === "7+" ? t2 >= 7 : +p.opt === t2) ? "win" : "lose"; }
    if (p.mk === "score") return p.opt === gh + ":" + ga ? "win" : "lose";
    if (p.mk === "htft") {
      if (row.hh === null || row.hh === undefined) return "pending";
      var h = row.hh > row.ha ? "胜" : row.hh < row.ha ? "负" : "平";
      var f = gh > ga ? "胜" : gh < ga ? "负" : "平";
      return p.opt === h + f ? "win" : "lose";
    }
    return "lose";
  }
  function kOf(mode) { return mode === "单关" ? 1 : +mode.charAt(0); }
  function combosOf(t) {
    var out = [];
    (t.passModes || []).forEach(function (mode) {
      var k = kOf(mode);
      var idxs = t.games.map(function (_, i) { return i; });
      function comb(start, acc) {
        if (acc.length === k) {
          function prod(i, accP) {
            if (i === acc.length) { out.push({ sp: accP.reduce(function (a, p) { return a * p.odds; }, 1), legs: accP.slice(), mode: mode }); return; }
            var gm = t.games[acc[i]];
            gm.picks.forEach(function (p) {
              var pc = {}; for (var key in p) pc[key] = p[key];
              pc.mid = gm.mid; // 腿上补 mid，结算时才能按场次查赛果
              accP.push(pc); prod(i + 1, accP); accP.pop();
            });
          }
          prod(0, []);
          return;
        }
        for (var i = start; i < idxs.length; i++) { acc.push(idxs[i]); comb(i + 1, acc); acc.pop(); }
      }
      comb(0, []);
    });
    return out;
  }
  function settle(t) {
    var cs = combosOf(t);
    var winSp = 0, anyPending = false;
    cs.forEach(function (c) {
      var win = true;
      c.legs.forEach(function (p) {
        var r = legRes(p, rowOf(p.mid));
        if (r === "pending") { anyPending = true; win = false; }
        else if (r === "lose") win = false;
      });
      if (win) winSp += c.sp;
    });
    var mult = (t.persons || []).reduce(function (a, p) { return a + (+p.mult || 0); }, 0);
    var gm = t.gmult || 1;
    var winAmt = 2 * mult * gm * winSp;
    var status = winAmt > 0 ? "win" : anyPending ? "pending" : "lose";
    return { betCount: cs.length, winAmt: winAmt, status: status,
      spMin: cs.length ? Math.min.apply(null, cs.map(function (c) { return c.sp; })) : 0,
      spMax: cs.reduce(function (a, c) { return a + c.sp; }, 0) };
  }
  function lgCls(lg) {
    lg = lg || "";
    if (lg.indexOf("欧冠") >= 0) return "lg-ucl";
    if (lg.indexOf("欧罗巴") >= 0 || lg.indexOf("欧联") >= 0) return "lg-uel";
    if (lg.indexOf("欧协") >= 0) return "lg-uecl";
    if (lg.indexOf("解放者") >= 0) return "lg-lib";
    if (lg.indexOf("日职") >= 0) return "lg-j1";
    if (lg.indexOf("英超") >= 0) return "lg-epl";
    var h = 0;
    for (var i = 0; i < lg.length; i++) h = (h * 31 + lg.charCodeAt(i)) % 5;
    return "lg-c" + h;
  }
  function pickName(p) { return p.mk === "rq" ? "让球(" + p.line + ") " + p.pick : MK_ZH[p.mk] + " " + p.opt; }
  function codeNum(c) {
    c = String(c || "");
    var n = 0;
    for (var i = 0; i < c.length; i++) {
      var ch = c.charAt(i);
      if (ch >= "0" && ch <= "9") n = n * 10 + (+ch);
    }
    return n;
  }
  // ---- 自定义赛果（手动闭环）：存 localStorage，优先于站内赛果 ----
  var CRS = {};
  try { CRS = JSON.parse(localStorage.getItem("matlas_custom_results_v1")) || {}; } catch (e) { CRS = {}; }
  function saveCRS() { localStorage.setItem("matlas_custom_results_v1", JSON.stringify(CRS)); }
  function rowOf(mid) {
    var r = IDX[mid], c = CRS[mid];
    if (c && c.gh !== undefined && c.gh !== null && c.gh !== "") {
      var m = Object.assign({}, r || {}, c);
      m.custom = true;
      return m;
    }
    return r;
  }

  // ===== 选号区：场次列表 + 赔率格点选 =====
  var picks = {}; // "mid|mk|opt" -> {mid, mk, opt, odds, line, pick}
  function pKey(p) { return p.mid + "|" + p.mk + "|" + p.opt; }
  function snapD(v) {
    if (DATA.dates.indexOf(v) >= 0) return v;
    var prev = null, next = null;
    DATA.dates.forEach(function (d) {
      if (d < v && (prev === null || d > prev)) prev = d;
      if (d > v && (next === null || d < next)) next = d;
    });
    return prev || next || v;
  }
  var cal = document.querySelector(".nb-topbar .date-cal");
  if (cal) cal.addEventListener("change", function () {
    var t = snapD(this.value); this.value = t; renderMatches(t);
  });
  function dayWk(d) {
    try { return "周" + "日一二三四五六".charAt(new Date(d + "T12:00:00").getDay()); } catch (e) { return ""; }
  }
  function cell(mid, mk, opt, odds, line, pick) {
    var cls = picks[mid + "|" + mk + "|" + opt] ? " on" : "";
    var a = '<a class="nb-cell' + cls + '" data-mid="' + mid + '" data-mk="' + mk + '" data-opt="' + esc(opt) + '"';
    if (odds !== undefined && odds !== null) a += ' data-odds="' + odds + '"';
    if (line !== undefined && line !== null) a += ' data-line="' + line + '" data-pick="' + esc(pick || "") + '"';
    return a + "><b>" + esc(pick || opt) + "</b><i>"
      + (odds !== undefined && odds !== null ? (+odds).toFixed(2) : "-") + "</i></a>";
  }
  function threeCells(mid, mk, row, withLine) {
    var s = "";
    ["胜", "平", "负"].forEach(function (w) {
      if (row[w]) s += cell(mid, mk, withLine ? "让" + row.handicap + " " + w : w, row[w],
        withLine ? parseFloat(row.handicap) : null, w);
    });
    return s;
  }
  function renderMatches(d) {
    var list = DATA.rows.filter(function (r) { return r.d === d; })
      .sort(function (a, b) { return codeNum(a.c) - codeNum(b.c); });
    $("nb-day").textContent = d + " " + dayWk(d);
    $("nb-count").textContent = list.length + "场比赛";
    if (!list.length) { $("nb-list").innerHTML = '<p class="sub">当日无盘口数据。</p>'; return; }
    var html = "";
    list.forEach(function (r, i) {
      var of = r.of, done = r.gh !== null && r.gh !== undefined;
      var head = '<div class="nb-mrow">'
        + '<div class="nb-mleft"><span class="nb-code">' + esc(r.c) + "</span>"
        + '<button type="button" class="nb-more" data-i="' + i + '">更多玩法 ▾</button></div>'
        + '<span class="bf-lg ' + lgCls(r.lg) + '">' + esc(r.lg) + "</span>"
        + '<span class="nb-time">' + esc(r.tm || "") + "</span>"
        + '<span class="nb-vs"><b>' + esc(r.h) + "</b><i>VS</i><b>" + esc(r.a) + "</b></span>"
        + (done ? '<span class="nb-done">赛果 ' + r.gh + "-" + r.ga + "</span>" : "");
      var plays = '<div class="nb-plays">'
        + '<div class="nb-blk"><span class="nb-blk-t">胜平负</span><div class="nb-cells">'
        + threeCells(r.id, "spf", of.spf || {}, false) + "</div></div>";
      if ((of.rq || []).length) {
        plays += '<div class="nb-blk"><span class="nb-blk-t">让球' + of.rq[0].handicap
          + '</span><div class="nb-cells">' + threeCells(r.id, "rq", of.rq[0], true) + "</div></div>";
      }
      head += plays + "</div>";
      head += "</div>";
      var ex = "";
      (of.rq || []).slice(1).forEach(function (row) {
        ex += '<div class="nb-ex-sec"><span class="nb-ex-t">让球' + row.handicap
          + '</span><div class="nb-cells">' + threeCells(r.id, "rq", row, true) + "</div></div>";
      });
      function kvSec(title, src, mk) {
        var s = "";
        Object.keys(src || {}).forEach(function (k) { if (src[k]) s += cell(r.id, mk, k, src[k]); });
        return s ? '<div class="nb-ex-sec"><span class="nb-ex-t">' + title
          + '</span><div class="nb-cells">' + s + "</div></div>" : "";
      }
      function scoreSecs(src, mk) {
        // 比分按 胜/平/负 三组分行（网易布局）
        var g = {h: [], d: [], a: []};
        Object.keys(src || {}).forEach(function (k) {
          if (!src[k]) return;
          var mm = k.match(/^(\\d+):(\\d+)$/);
          var grp;
          if (mm) { var x = +mm[1], y = +mm[2]; grp = x > y ? "h" : x < y ? "a" : "d"; }
          else grp = k.indexOf("胜") >= 0 ? "h" : k.indexOf("平") >= 0 ? "d" : "a";
          g[grp].push(k);
        });
        var t = {h: "胜比分", d: "平比分", a: "负比分"};
        return ["h", "d", "a"].map(function (gk) {
          if (!g[gk].length) return "";
          return '<div class="nb-ex-sec"><span class="nb-ex-t">' + t[gk]
            + '</span><div class="nb-cells">'
            + g[gk].map(function (kk) { return cell(r.id, mk, kk, src[kk]); }).join("")
            + "</div></div>";
        }).join("");
      }
      ex += scoreSecs(of.score, "score") + kvSec("总进球", of.goals, "goals") + kvSec("半全场", of.htft, "htft");
      html += '<div class="nb-match">' + head
        + '<div class="nb-ex" id="nb-ex-' + i + '" style="display:none">' + ex + "</div></div>";
    });
    $("nb-list").innerHTML = html;
  }
  function toggleCell(c) {
    var mid = c.getAttribute("data-mid"), mk = c.getAttribute("data-mk"), opt = c.getAttribute("data-opt");
    var od = c.getAttribute("data-odds");
    if (od === null) return;
    var key = mid + "|" + mk + "|" + opt;
    var had = !!picks[key];
    if (mk === "spf" || mk === "rq") {
      // 同玩法单选：先清掉该场该玩法的已选，再按需加入
      Object.keys(picks).forEach(function (k) { if (k.indexOf(mid + "|" + mk + "|") === 0) delete picks[k]; });
      if (!had) picks[key] = { mid: mid, mk: mk, opt: opt, odds: +od,
        line: c.getAttribute("data-line") !== null ? parseFloat(c.getAttribute("data-line")) : undefined,
        pick: c.getAttribute("data-pick") || undefined };
    } else if (had) delete picks[key];
    else picks[key] = { mid: mid, mk: mk, opt: opt, odds: +od };
    syncCells(); renderBasket();
  }
  function syncCells() {
    document.querySelectorAll("#nb-list .nb-cell").forEach(function (c) {
      c.classList.toggle("on", !!picks[c.getAttribute("data-mid") + "|" + c.getAttribute("data-mk") + "|" + c.getAttribute("data-opt")]);
    });
  }
  $("nb-list").addEventListener("click", function (e) {
    var c = e.target.closest(".nb-cell");
    if (c) { toggleCell(c); return; }
    var mb = e.target.closest(".nb-more");
    if (mb) {
      var ex = document.getElementById("nb-ex-" + mb.getAttribute("data-i"));
      if (ex) {
        var open = ex.style.display !== "none";
        ex.style.display = open ? "none" : "block";
        mb.textContent = open ? "更多玩法 ▾" : "收起 ▴";
      }
    }
  });

  // ===== 投注篮 =====
  function basketGames() {
    var by = {};
    Object.keys(picks).forEach(function (k) { var p = picks[k]; (by[p.mid] || (by[p.mid] = [])).push(p); });
    return DATA.rows.filter(function (r) { return by[r.id]; })
      .map(function (r) { return { mid: r.id, picks: by[r.id] }; });
  }
  var checkedModes = [];
  function validModes() { var n = basketGames().length; return checkedModes.filter(function (m) { return kOf(m) <= n; }); }
  function renderPass() {
    var n = basketGames().length;
    $("nb-pass").innerHTML = MODES.map(function (m) {
      var dis = !n || n < kOf(m);
      return '<label class="' + (dis ? "dis" : "") + '"><input type="checkbox" value="' + m + '"'
        + (checkedModes.indexOf(m) >= 0 ? " checked" : "") + ">" + m + "</label>";
    }).join("");
    $("nb-pass").querySelectorAll("input").forEach(function (x) {
      x.addEventListener("change", function () {
        if (x.checked) { if (checkedModes.indexOf(x.value) < 0) checkedModes.push(x.value); }
        else checkedModes = checkedModes.filter(function (mm) { return mm !== x.value; });
        updateSum();
      });
    });
  }
  function renderBasket() {
    var gs = basketGames(), items = [];
    gs.forEach(function (g) {
      var r = IDX[g.mid];
      g.picks.forEach(function (p) {
        items.push('<div class="nb-bk-item"><span class="m">' + esc(r ? r.c : "") + "</span>"
          + esc(pickName(p)) + '<span class="o">@' + (+p.odds).toFixed(2)
          + '</span><a data-k="' + esc(pKey(p)) + '" title="删除">✕</a></div>');
      });
    });
    $("nb-bk-list").innerHTML = items.join("") || '<div class="nb-bk-empty">暂无选号</div>';
    $("nb-bk-list").querySelectorAll("a[data-k]").forEach(function (a) {
      a.addEventListener("click", function () { delete picks[a.getAttribute("data-k")]; syncCells(); renderBasket(); });
    });
    $("nb-bk-n").textContent = gs.length ? "（" + gs.length + " 场）" : "";
    if (gs.length) {
      checkedModes = checkedModes.filter(function (m) { return kOf(m) <= gs.length; });
      if (!checkedModes.length) checkedModes.push(gs.length === 1 ? "单关" : Math.min(gs.length, 8) + "关");
    }
    renderPass();
    updateSum();
  }
  function updateSum() {
    var gs = basketGames(), modes = validModes();
    var mult = Math.max(1, Math.round(+$("nb-mult").value || 1));
    // 人员倍数：每人一份票，注数与金额同步放大（无人员时按 1 份展示）
    var psum = persons.reduce(function (a, p) { return a + (+p.mult || 0); }, 0);
    var factor = persons.length ? psum : 1;
    var n = 0, spMin = 0, spMax = 0;
    if (gs.length && modes.length) {
      var cs = combosOf({ passModes: modes, games: gs });
      n = cs.length;
      if (n) {
        spMin = Math.min.apply(null, cs.map(function (c) { return c.sp; }));
        spMax = cs.reduce(function (a, c) { return a + c.sp; }, 0);
      }
    }
    var nShow = n * factor;
    $("nb-n").textContent = nShow;
    $("nb-amt").textContent = (2 * factor * mult * n).toFixed(0);
    $("nb-prize").textContent = n ? (2 * factor * mult * spMin).toFixed(2) + " ~ " + (2 * factor * mult * spMax).toFixed(2) : "0.00";
  }
  $("nb-minus").addEventListener("click", function () {
    $("nb-mult").value = Math.max(1, Math.round(+$("nb-mult").value || 1) - 1); updateSum();
  });
  $("nb-plus").addEventListener("click", function () {
    $("nb-mult").value = Math.round(+$("nb-mult").value || 1) + 1; updateSum();
  });
  $("nb-mult").addEventListener("change", updateSum);
  $("nb-clear").addEventListener("click", function () { picks = {}; checkedModes = []; syncCells(); renderBasket(); });

  // ---- 人员与倍数 ----
  var persons = [];
  function renderPersons() {
    $("bk-persons").innerHTML = persons.map(function (p, i) {
      return '<span class="bf-person">' + esc(p.name) + ' × <input type="number" value="' + p.mult
        + '" min="0" step="any" data-i="' + i + '" class="bf-pmult"> <a class="bf-pdel" data-i="' + i + '">✕</a></span>';
    }).join("") || '<span class="sub">尚未添加人员</span>';
    $("bk-persons").querySelectorAll(".bf-pdel").forEach(function (a) {
      a.addEventListener("click", function () { persons.splice(+a.getAttribute("data-i"), 1); renderPersons(); });    });
    $("bk-persons").querySelectorAll(".bf-pmult").forEach(function (inp) {
      inp.addEventListener("change", function () { persons[+inp.getAttribute("data-i")].mult = +inp.value || 0; updateSum(); });
    });
    updateSum();
  }
  $("bk-psel").addEventListener("change", function () {
    var v = this.value;
    $("bk-pname").style.display = v === "__c__" ? "" : "none";
  });
  $("bk-padd").addEventListener("click", function () {
    var v = $("bk-psel").value;
    if (!v) return;
    var name = v === "__c__" ? ($("bk-pname").value || "自定义").trim() : v;
    if (name && !persons.some(function (p) { return p.name === name; })) persons.push({ name: name, mult: +$("bk-pmult").value || 0 });
    $("bk-pname").value = ""; renderPersons();
  });

  // ---- 保存投注票 ----
  $("nb-save").addEventListener("click", function () {
    var gs = basketGames(), modes = validModes();
    var bad = [];
    if (!modes.length) bad.push("过关方式");
    if (!persons.length) bad.push("人员");
    if (!gs.length) bad.push("选号");
    var msg = $("nb-msg");
    if (bad.length) { msg.style.color = "#dc2626"; msg.textContent = "请补全：" + bad.join("、"); return; }
    var t = { ts: Date.now(), passModes: modes, persons: persons.slice(),
      gmult: Math.max(1, Math.round(+$("nb-mult").value || 1)),
      games: JSON.parse(JSON.stringify(gs)) };
    var all = load(); all.unshift(t); save(all);
    picks = {}; checkedModes = []; syncCells(); renderBasket();
    var psum = (t.persons || []).reduce(function (a, p) { return a + (+p.mult || 0); }, 0);
    msg.style.color = "#16a34a";
    msg.textContent = "✅ 已保存 " + t.gmult + " 倍 × " + (t.persons.length ? psum : 1) + " 份，共 "
      + (combosOf(t).length * (t.persons.length ? psum : 1)) + " 注，见下方记录";
  });

  // ---- 📥 载入赛果并结算（按场次匹配站内赛果 → 逐腿判定 → 重算全部票） ----
  $("bk-loadres").addEventListener("click", function () {
    var ts = load(), matched = 0, tickets = 0;
    ts.forEach(function (t) {
      var touched = false;
      t.games.forEach(function (g) {
        var r = rowOf(g.mid);
        if (r && r.gh !== null && r.gh !== undefined) {
          g.result = r.gh + "-" + r.ga;
          g.resHalf = (r.hh !== null && r.hh !== undefined) ? r.hh + "-" + r.ha : "";
          g.isWin = (g.picks || []).some(function (p) { return legRes(p, r) === "win"; });
          matched += 1; touched = true;
        } else { g.result = ""; g.isWin = null; }
      });
      if (touched) tickets += 1;
    });
    localStorage.setItem(LS, JSON.stringify(ts));
    render();
    $("bk-loadres-msg").textContent = tickets
      ? "✅ 已为 " + tickets + " 票匹配 " + matched + " 场赛果并重新结算"
      : "暂无已保存的票";
  });

  // ---- ✏️ 自定义赛果：载入当日比赛 → 手填比分 → 保存即结算（站内未回填时的闭环） ----
  var crDate = document.querySelector(".cr-bar .date-cal");
  if (crDate) crDate.addEventListener("change", function () { this.value = snapD(this.value); });
  function renderCR() {
    if (!crDate) return;
    var d = crDate.value;
    var list = DATA.rows.filter(function (r) { return r.d === d; })
      .sort(function (a, b) { return codeNum(a.c) - codeNum(b.c); });
    if (!list.length) { $("cr-list").innerHTML = '<p class="sub">当日无比赛数据。</p>'; return; }
    $("cr-list").innerHTML = list.map(function (r) {
      var c = CRS[r.id] || {};
      var site = r.gh !== null && r.gh !== undefined;
      function v(k, siteVal) {
        if (c[k] !== undefined && c[k] !== null) return c[k];
        return site && siteVal !== null && siteVal !== undefined ? siteVal : "";
      }
      return '<div class="cr-row" data-mid="' + r.id + '">'
        + '<span class="nb-code">' + esc(r.c) + "</span>"
        + '<span class="bf-lg ' + lgCls(r.lg) + '">' + esc(r.lg) + "</span>"
        + '<span class="cr-vs"><b>' + esc(r.h) + "</b><i>VS</i><b>" + esc(r.a) + "</b></span>"
        + '<span class="cr-in">全场 <input class="cr-n" data-k="gh" value="' + v("gh", r.gh) + '">:<input class="cr-n" data-k="ga" value="' + v("ga", r.ga) + '"></span>'
        + '<span class="cr-in">半场 <input class="cr-n" data-k="hh" value="' + v("hh", r.hh) + '">:<input class="cr-n" data-k="ha" value="' + v("ha", r.ha) + '"></span>'
        + (site ? '<span class="cr-site">站内 ' + r.gh + "-" + r.ga + "</span>"
                : '<span class="cr-site cr-none">站内暂无</span>')
        + "</div>";
    }).join("");
  }
  $("cr-load").addEventListener("click", renderCR);
  function crSettleAll() {
    var games = 0;
    var ts = load();
    ts.forEach(function (t) {
      t.games.forEach(function (g) {
        var r = rowOf(g.mid);
        if (r && r.gh !== null && r.gh !== undefined) {
          g.result = r.gh + "-" + r.ga;
          g.resHalf = (r.hh !== null && r.hh !== undefined) ? r.hh + "-" + r.ha : "";
          g.isWin = (g.picks || []).some(function (p) { return legRes(p, r) === "win"; });
          games += 1;
        }
      });
    });
    localStorage.setItem(LS, JSON.stringify(ts));
    render();
    return games;
  }
  $("cr-save").addEventListener("click", function () {
    var n = 0;
    $("cr-list").querySelectorAll(".cr-row").forEach(function (row) {
      var mid = row.getAttribute("data-mid");
      var ins = row.querySelectorAll(".cr-n");
      function val(i) {
        var s = String(ins[i].value).trim();
        return s === "" ? null : (+s === +s ? +s : null);
      }
      var gh = val(0), ga = val(1), hh = val(2), ha = val(3);
      if (hh === null || ha === null) { hh = null; ha = null; }
      if (gh === null || ga === null) delete CRS[mid];
      else { CRS[mid] = { gh: gh, ga: ga, hh: hh, ha: ha }; n += 1; }
    });
    saveCRS();
    var games = crSettleAll();
    $("cr-msg").textContent = "✅ 已保存 " + n + " 场赛果并重新结算 " + games + " 场";
    renderCR();
  });
  $("cr-clear").addEventListener("click", function () {
    $("cr-list").innerHTML = '<p class="sub">暂无比赛</p>';
    $("cr-msg").textContent = "🗑 已清空载入的赛程";
  });

  // ---- 记录区：统计 / 个人汇总 / 明细表 ----
  function render() {
    var ts = load(), st = $("bk-st").value;
    var shown = ts.map(function (t) { return { t: t, s: settle(t) }; })
      .filter(function (x) { return st === "all" || x.s.status === st; });
    var totTickets = ts.length, totAmt = 0, totWin = 0, pending = 0;
    var byPerson = {};
    ts.forEach(function (t) {
      var s = settle(t);
      var mult = (t.persons || []).reduce(function (a, p) { return a + (+p.mult || 0); }, 0);
      var gm = t.gmult || 1;
      totAmt += 2 * mult * gm * s.betCount; totWin += s.winAmt;
      if (s.status === "pending") pending += 1;
      t.persons.forEach(function (p) {
        var b = byPerson[p.name] || (byPerson[p.name] = { amt: 0, win: 0, n: 0 });
        b.n += 1;
        b.amt += 2 * (+p.mult || 0) * gm * s.betCount;
        b.win += s.winAmt ? s.winAmt * (+p.mult || 0) / mult : 0;
      });
    });
    var pnl = totWin - totAmt;
    var badge = { win: '<span class="bt-chip bt-win">✅ 中奖</span>', lose: '<span class="bt-chip bt-lose">❌ 未中奖</span>', pending: '<span class="bt-chip bt-pending">⏳ 待开奖</span>' };
    $("bk-stats").innerHTML = ""
      + '<div class="stat-card"><div class="stat-num">' + totTickets + '</div><div class="stat-lbl">📋 总票数（待开 ' + pending + '）</div></div>'
      + '<div class="stat-card"><div class="stat-num">' + totAmt.toFixed(1) + '</div><div class="stat-lbl">💰 总投注(元)</div></div>'
      + '<div class="stat-card"><div class="stat-num">' + totWin.toFixed(1) + '</div><div class="stat-lbl">🏆 中奖(元)</div></div>'
      + '<div class="stat-card"><div class="stat-num ' + (pnl >= 0 ? "pnl-pos" : "pnl-neg") + '">' + (pnl >= 0 ? "+" : "") + pnl.toFixed(1) + '</div><div class="stat-lbl">📈 净收益(元)</div></div>';
    var pk = Object.keys(byPerson);
    $("bk-person").innerHTML = pk.length
      ? '<table class="bets-table bt-small"><thead><tr><th>人员</th><th>票数(张)</th><th>投注(元)</th><th>中奖(元)</th><th>净收益(元)</th></tr></thead><tbody>'
        + pk.map(function (k) {
          var b = byPerson[k], net = b.win - b.amt;
          return "<tr><td><b>" + esc(k) + "</b></td><td>" + b.n + "</td><td>" + b.amt.toFixed(1) + "</td><td>" + b.win.toFixed(1)
            + '</td><td class="' + (net >= 0 ? "pnl-pos" : "pnl-neg") + '">' + (net >= 0 ? "+" : "") + net.toFixed(1) + "</td></tr>";
        }).join("") + "</tbody></table>"
      : '<p class="sub">暂无记录。</p>';
    $("bk-tbody").innerHTML = shown.length ? shown.map(function (x, i) {
      var t = x.t, s = x.s;
      var mult = (t.persons || []).reduce(function (a, p) { return a + (+p.mult || 0); }, 0);
      var gm = t.gmult || 1;
      var detail = t.games.map(function (g) {
        var r = rowOf(g.mid);
        var done = r && r.gh !== null && r.gh !== undefined;
        var mark = "";
        if (done) {
          var win = (g.picks || []).some(function (p) { return legRes(p, r) === "win"; });
          mark = ' <b class="' + (win ? "hit-y" : "hit-n") + '">' + (win ? "✓" : "✗") + "</b> <span class='bf-res'>" + r.gh + "-" + r.ga + "</span>";
        }
        return (r ? r.c + " " : "") + g.picks.map(function (p) { return esc(pickName(p)); }).join("/") + mark;
      }).join("<br>");
      return "<tr><td>" + (i + 1) + "</td><td>" + detail + "</td><td>" + t.passModes.join("+") + "</td><td>"
        + (s.betCount * mult) + "</td><td>" + (mult * gm) + "</td><td>" + (2 * mult * gm * s.spMin).toFixed(2) + " ~ " + (2 * mult * gm * s.spMax).toFixed(2)
        + "</td><td>" + (2 * mult * gm * s.betCount).toFixed(1) + "</td><td>" + s.winAmt.toFixed(1) + "</td><td>"
        + badge[s.status] + '</td><td><a class="bt-del" data-ts="' + t.ts + '">删除</a></td></tr>';
    }).join("") : '<tr><td colspan="10"><p class="sub">暂无记录</p></td></tr>';
    $("bk-tbody").querySelectorAll(".bt-del").forEach(function (a) {
      a.addEventListener("click", function () {
        save(load().filter(function (x) { return String(x.ts) !== a.getAttribute("data-ts"); }));
      });
    });
  }
  $("bk-st").addEventListener("change", render);
  renderPersons();
  if (DATA.dates.length) renderMatches(DATA.dates[0]);
  renderBasket();
  render();
  // 实时全玩法赔率：由全局实时脚本按 match_id 注入后重渲染
  window.updateOddsFull = function (map) {
    var n = 0;
    DATA.rows.forEach(function (r) {
      var of = map[r.id];
      if (of && of.spf) { r.of = of; n++; }
    });
    if (!n) return 0;
    var cal = document.querySelector(".nb-topbar .date-cal");
    renderMatches(cal && cal.value ? cal.value : DATA.dates[0]);
    renderBasket();
    render();
    return n;
  };
})();
</script>'''
    )
    return L.page(
        cfg, title="投注", description="足彩投注：竞彩式赔率格选号、投注篮计注算奖、载入赛果自动结算与个人盈亏汇总",
        body=body, canonical=f"{base}/bets.html", depth=0,
    )


def _lt_header(name: str, *, logo: str, meta: str, ph_char: str = "") -> str:
    """联赛/球队专题页头部（对齐对方 .lt-header：徽章 + 标题 + 统计行）。"""
    img = (
        f'<img class="lt-logo" src="../{C.esc(logo)}" alt="{C.esc(name)}徽标" loading="lazy">'
        if logo
        else f'<div class="lt-logo lt-logo-ph" aria-hidden="true">{C.esc(ph_char or name[:1])}</div>'
    )
    return (
        '<div class="lt-header">'
        f"{img}"
        f'<div><h1 class="lt-title">{C.esc(name)}</h1>'
        f'<div class="lt-meta">{meta}</div></div>'
        "</div>"
    )


def _lg_form(team_name: str, matches: list[Match]) -> str:
    """从已收录赛果推导某队最近 5 场 W/D/L（旧在前→新在后），渲染小方块。"""
    played = []
    for m in matches:
        if not (m.result and m.result.full_score):
            continue
        try:
            hs, as_ = (int(x) for x in re.split(r"[-:]", m.result.full_score)[:2])
        except (ValueError, TypeError):
            continue
        if m.home.name == team_name:
            played.append((m.day, "w" if hs > as_ else ("d" if hs == as_ else "l")))
        elif m.away.name == team_name:
            played.append((m.day, "w" if as_ > hs else ("d" if hs == as_ else "l")))
    played.sort(key=lambda x: x[0])
    last = played[-5:]
    if not last:
        return ""
    zh = {"w": "胜", "d": "平", "l": "负"}
    return '<span class="lg-form" aria-label="近况">' + "".join(
        f'<i class="{r}" title="{zh[r]}">{zh[r][0]}</i>' for _, r in last
    ) + "</span>"


def _lg_standings_table(groups: dict[str, list[dict]], matches: list[Match]) -> str:
    """FotMob 紧凑积分榜：名次色条 / 队徽 / 队名 / 场胜平负 / 进失净 / 积分 / 近况。"""
    merged: dict[str, dict] = {}
    for rows in groups.values():
        for r in rows:
            name = str(r.get("name") or "").strip()
            if not name:
                continue
            cur = merged.setdefault(name, {})
            # 优先补全更全的字段（qq 组无进失球，fox/uefa 组有）
            for k in ("rank", "p", "w", "d", "l", "gf", "ga", "gd", "pts"):
                if r.get(k) is not None and (cur.get(k) is None):
                    cur[k] = r[k]
            cur["name"] = name
    if not merged:
        return ""
    rows = sorted(merged.values(), key=lambda r: (r.get("rank") is None, r.get("rank") or 999))
    n = len(rows)

    def fmt(x, sign: bool = False) -> str:
        if x is None or x == "":
            return "—"
        try:
            f = float(x)
            iv = int(f)
            s = str(iv) if f == iv else f"{f:g}"
            return ("+" + s) if (sign and f > 0) else s
        except (TypeError, ValueError):
            return C.esc(x)

    head = ["#", "球队", "场", "胜", "平", "负", "进", "失", "净", "积分", "近况"]
    body = []
    for idx, r in enumerate(rows):
        rank = idx + 1
        # 名次左侧色条：欧冠区(前4)蓝 / 欧联区(5)橙 / 降级区(末3)红
        bar = ""
        if rank <= 4:
            bar = "background:#2563eb"
        elif rank == 5:
            bar = "background:#f59e0b"
        elif rank > n - 3:
            bar = "background:#dd3636"
        bar_html = f'<i style="{bar}"></i>' if bar else ""
        name = r["name"]
        crest = logos.crest_url(name)
        ic = (f'<img src="../{C.esc(crest)}" alt="" loading="lazy">' if crest
              else f'<span class="lg-ph">{C.esc(name[:1])}</span>')
        team = (
            f'<a href="../teams/{C.esc(name)}.html">{ic}{C.esc(name)}</a>'
        )
        gf = fmt(r.get("gf"))
        ga = fmt(r.get("ga"))
        gd_v = r.get("gd")
        if gd_v is None and r.get("gf") is not None and r.get("ga") is not None:
            try:
                gd_v = float(r["gf"]) - float(r["ga"])
            except (TypeError, ValueError):
                gd_v = None
        gd = fmt(gd_v, sign=True)
        pts = fmt(r.get("pts"))
        body.append(
            "<tr>"
            f'<td class="c-rk">{bar_html}{rank}</td>'
            f'<td class="c-team">{team}</td>'
            + "".join(f"<td>{fmt(r.get(k))}</td>" for k in ("p", "w", "d", "l"))
            + f"<td>{gf}</td><td>{ga}</td><td class=\"c-gd\">{gd}</td>"
            f'<td class="c-pts">{pts}</td>'
            f'<td>{_lg_form(name, matches)}</td>'
            "</tr>"
        )
    return (
        '<div class="lg-card"><div class="lg-card-hd">积分榜</div>'
        '<div style="overflow-x:auto"><table class="lg-tbl">'
        + "<thead><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead>"
        + "<tbody>" + "".join(body) + "</tbody></table></div></div>"
    )


def render_league(cfg: Config, league: str, matches: list[Match],
                  stats: tuple[int, int] | None = None,
                  board: dict[str, list[dict]] | None = None) -> str:
    """联赛专题页：FotMob 风格头部 + Tab(概览/积分榜/赛程/数据) + 积分榜与赛程。

    - 头部：队徽 + 联赛名 + 已收录统计 + 操作胶囊
    - 概览：积分榜 + 联赛数据小卡
    - 积分榜：四源聚合紧凑表（队徽/名次色条/近况）
    - 赛程：该联赛全部已收录场次的紧凑比赛行
    - 数据：命中率/结算进度等汇总
    """
    base = cfg.base_url.rstrip("/")
    ordered = sorted(matches, key=lambda m: (m.day, m.code or ""), reverse=True)
    hit, total = stats or (0, 0)
    acc = (hit / total * 100) if total else 0.0
    logo = logos.league_crest_url(league)
    label = _lg_label(league)
    crest = (f'<img class="lg-hero-crest" src="../{C.esc(logo)}" alt="{C.esc(label)}徽标" loading="lazy">'
             if logo else f'<div class="lg-hero-ph">{C.esc(label[:1])}</div>')
    hero = (
        '<div class="lg-hero"><div class="lg-hero-top">'
        f"{crest}"
        f'<div><div class="lg-hero-title">{C.esc(label)}</div>'
        f'<div class="lg-hero-sub">赛事专题 · 已收录 {len(matches)} 场'
        + (f" · 已结算 {total} 场" if total else "")
        + "</div></div>"
        '<div class="lg-hero-actions">'
        + (f'<span class="lg-badge">方向命中 <span class="pct"><b>{acc:.1f}%</b></span></span>'
           if total else "")
        + '<a class="lg-pill" href="index.html">全部联赛</a>'
        '<a class="lg-pill lg-follow" href="../standings/index.html">积分榜</a>'
        "</div></div></div>"
    )

    # Tab 1 概览：积分榜 + 数据小卡
    table = _lg_standings_table(board or {}, matches) if board else ""
    settled = [m for m in ordered if m.result and m.result.full_score]
    upcoming = [m for m in ordered if not (m.result and m.result.full_score)]
    data_cards = (
        '<div class="lg-card"><div class="lg-card-hd">数据概览</div>'
        '<div class="lg-stat-row">'
        f'<div class="lg-stat"><b>{len(matches)}</b><span>已收录场次</span></div>'
        f'<div class="lg-stat"><b>{len(settled)}</b><span>已结算场次</span></div>'
        f'<div class="lg-stat"><b>{len(upcoming)}</b><span>待开赛场次</span></div>'
        f'<div class="lg-stat"><b><span class="pct">{acc:.1f}%</span></b><span>方向命中率</span></div>'
        "</div>"
        "</div>"
    )
    if table:
        overview = (
            '<div class="lg-grid">' + table
            + '<div class="lg-card"><div class="lg-card-hd">赛季数据</div>'
            '<div class="lg-stat-row">'
            f'<div class="lg-stat"><b>{len(settled)}</b><span>已结算</span></div>'
            f'<div class="lg-stat"><b>{len(upcoming)}</b><span>待开赛</span></div>'
            f'<div class="lg-stat"><b><span class="pct">{acc:.1f}%</span></b><span>方向命中</span></div>'
            f'<div class="lg-stat"><b>{len(matches)}</b><span>总场次</span></div>'
            "</div>"
            "</div></div>"
        )
    else:
        overview = '<div class="lg-grid">' + data_cards + "</div>"

    # Tab 2 积分榜
    table_pane = table or '<div class="lg-empty">该联赛暂无积分榜数据。</div>'

    # Tab 3 赛程：紧凑比赛行（按日期倒序）
    rows = "".join(_fm_match_row(m, pre="../", show_date=True) for m in ordered[:80])
    fixtures = ('<div class="fm-col fm-col-main">' + rows + "</div>") if rows else (
        '<div class="lg-empty">该联赛暂无已收录场次。</div>'
    )

    # Tab 4 数据
    data_pane = data_cards

    body = (
        '<div class="lg-page">'
        + hero
        + '<div class="lg-tabs">'
        '<input type="radio" name="lg-tab" class="lg-focus" id="lg-t1" checked>'
        '<input type="radio" name="lg-tab" class="lg-focus" id="lg-t2">'
        '<input type="radio" name="lg-tab" class="lg-focus" id="lg-t3">'
        '<input type="radio" name="lg-tab" class="lg-focus" id="lg-t4">'
        '<div class="lg-tabbar">'
        '<label for="lg-t1">概览</label>'
        '<label for="lg-t2">积分榜</label>'
        '<label for="lg-t3">赛程</label>'
        '<label for="lg-t4">数据</label>'
        "</div>"
        '<div class="lg-pane p1">' + overview + "</div>"
        '<div class="lg-pane p2">' + table_pane + "</div>"
        '<div class="lg-pane p3">' + fixtures + "</div>"
        '<div class="lg-pane p4">' + data_pane + "</div>"
        "</div></div>"
    )
    return L.page(
        cfg, title=f"{label} 赛事专题", description=f"{label} 积分榜、赛程与方向命中率",
        body=body, canonical=f"{base}/leagues/{league}.html", depth=1,
    )


def render_team(cfg: Config, team_name: str, matches: list[Match],
                stats: tuple[int, int] | None = None,
                board: dict | None = None) -> str:
    """球队专题页：六维战力 + 市场走势 + 该队全部已收录场次列表。"""
    base = cfg.base_url.rstrip("/")
    ordered = sorted(matches, key=lambda m: (m.day, m.code or ""), reverse=True)
    hit, total = stats or (0, 0)
    acc = (hit / total * 100) if total else 0.0
    meta = (
        f"已收录 <b>{len(matches)}</b> 场 · 已结算 <b>{total}</b> 场 · "
        f'方向命中 <span class="pct"><b>{acc:.1f}%</b></span>'
        if total
        else f"已收录 <b>{len(matches)}</b> 场 · 赛果回填后自动统计命中率"
    )
    logo = logos.crest_url(team_name)
    blocks = _team_depth_blocks(team_name, board or {}, ordered)
    cards = "".join(_card(cfg, m, pre="../") for m in ordered[:60]) or (
        '<p class="sub">该球队暂无已收录场次。</p>'
    )
    body = (
        _lt_header(team_name, logo=logo, meta=meta)
        + blocks
        + '<div class="cards">' + cards + "</div>"
    )
    return L.page(
        cfg, title=f"{team_name} 赛事专题", description=f"{team_name} 全部已收录场次的方向命中率与逐场分析",
        body=body, canonical=f"{base}/teams/{team_name}.html", depth=1,
    )


def _team_depth_blocks(team_name: str, b: dict, matches: list[Match]) -> str:
    """球队深度块：六维雷达 + 六轴数值 + 市场赔率/让球走势 + 近况。"""
    out = []
    met = b.get("metrics")
    if met:
        axes = [zh for _, zh in Metrics.AXES]
        vals = met.values()
        radar = C.radar_one(vals, axes, team_name, size=440)
        power = b.get("power")
        head = (f'<p class="sub">综合战力 <b>{power}</b></p>'
                if power is not None else "")
        out.append(C.panel("六维战力", radar + head))

    series = b.get("series") or []
    if len(series) >= 2:
        pts = [{"label": s["date"][5:], "price": s.get("price"),
                "hcp": s.get("hcp"), "res": s.get("res")} for s in series]
        chart = C.odds_trend_svg(pts)
        if chart:
            rows = []
            for s in reversed(series):
                res = {"w": "胜", "d": "平", "l": "负"}[s["res"]]
                price = f'{s["price"]:g}' if s.get("price") else "—"
                hcp = f'{s["hcp"]:+g}' if isinstance(s.get("hcp"), (int, float)) else "—"
                rows.append([s["date"][5:], f'{s["opp"]}（{"主" if s["ha"] == "home" else "客"}）',
                             f'{s["gf"]}-{s["ga"]}', res, price, hcp])
            out.append(C.panel(
                "市场走势",
                chart + C.table(["日期", "对手", "比分", "结果", "获胜赔率", "让球"], rows),
            ))

    if b.get("recent"):
        rec = b["recent"]
        n = len(rec)
        res = [x["res"] for x in rec]
        line = (f'近 {n} 场 {res.count("w")}胜 {res.count("d")}平 {res.count("l")}负 · '
                f'场均进 {sum(x["gf"] for x in rec) / n:.2f} 失 {sum(x["ga"] for x in rec) / n:.2f}')
        out.append(C.panel("近期战绩", C.form_dots(res) + f'<p class="sub">{line}</p>'))
    return "".join(out)


def render_depth(cfg: Config, days: list[Day], board: dict[str, dict], elo_html: str = "") -> str:
    """深度数据：各联赛各球队六维战力总览，点卡片进球队页看走势。"""
    base = cfg.base_url.rstrip("/")
    axes = [zh for _, zh in Metrics.AXES]
    rows = [dict(b, league=("世界杯" if b.get("league") == "国际赛" else b.get("league")))
            for b in board.values() if b.get("metrics")]
    lg_count: dict[str, int] = {}
    for b in rows:
        lg_count[b["league"]] = lg_count.get(b["league"], 0) + 1
    zones = sorted(lg_count.items(), key=lambda kv: (-kv[1], kv[0]))
    # 联赛成块（队多的在前）+ 组内按综合战力降序：全部视图自然分组，选联赛后仍是战力榜
    rows.sort(key=lambda b: (-lg_count[b["league"]], b["league"],
                             -(b.get("power") or 0), b["name"]))
    opts = "".join(
        f'<option value="{C.esc(z)}">{C.esc(z)}（{n}）</option>' for z, n in zones)

    cards = []
    for b in rows:
        mini = C.radar_one(b["metrics"].values(), axes, b["name"], size=88, small=True)
        total = b["settled"] or b["matches"]
        line = f'进 {b["gf_avg"]:.2f} 失 {b["ga_avg"]:.2f} · {total} 场'
        cards.append(
            f'<a class="dt-card" href="../teams/{b["name"]}.html" data-lg="{C.esc(b["league"])}">'
            f'<span class="dt-radar">{mini}</span>'
            '<span class="dt-main">'
            f'<span class="dt-name">{C.esc(b["name"])}</span>'
            f'<span class="dt-lg">{C.esc(b["league"])}</span>'
            f'<span class="dt-line">{line}</span>'
            "</span>"
            f'<span class="dt-power">{b["power"]}<small>战力</small></span>'
            "</a>"
        )
    body = (
        L.page_title("depth", "深度数据")
        + f'<p class="sub">{len(rows)} 支球队 · {len(zones)} 项赛事</p>'
        '<div class="depth-tools">'
        f'<select id="dt-lg" aria-label="按赛事筛选"><option value="">全部赛事</option>{opts}</select>'
        '<span class="sub" id="dt-count"></span>'
        "</div>"
        '<div class="depth-grid" id="depth-grid">' + "".join(cards) + "</div>"
        """<script>
(function () {
  var sel = document.getElementById("dt-lg");
  var grid = document.getElementById("depth-grid");
  var cnt = document.getElementById("dt-count");
  var cards = [].slice.call(grid.querySelectorAll(".dt-card"));
  function apply() {
    var v = sel.value, n = 0;
    for (var i = 0; i < cards.length; i++) {
      var ok = !v || cards[i].getAttribute("data-lg") === v;
      cards[i].style.display = ok ? "" : "none";
      if (ok) n++;
    }
    cnt.textContent = "共 " + n + " 支球队";
  }
  sel.addEventListener("change", apply);
  apply();
})();
</script>"""
        + elo_html
    )
    return L.page(
        cfg, title="深度数据",
        description=f"{len(rows)} 支球队六维战力、赔率与让球走势，按赛事分类浏览",
        body=body, canonical=f"{base}/depth/", depth=1,
    )
