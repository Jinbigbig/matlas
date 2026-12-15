"""联赛专题页——按 FotMob 目标站代码结构 1:1 复刻（6 个板块）。

数据全部来自 data/fotmob_leagues.json（scripts/collectors/_fetch_fotmob_leagues.py
采集自 FotMob 官方 /api/data/leagues，与网页版本身同源，赛后自动更新）。

目标站联赛页 6 个 tab（pageProps.tabs）：
    overview 概览 / table 积分榜 / fixtures 赛程 / stats 数据 / transfers 转会 / seasons 赛季

复刻的板块（全部真实数据，缺失显示「—」不臆造）：
  头部：联赛徽标 + 名称 + 国家 + 赛季 + 主题色
  概览：积分榜（all）+ 右侧「评分榜 / 射手榜 / 助攻榜」Top3（带球员头像/球队色）
  积分榜：all/home/away/form/xg 五维切换 + 欧冠/欧联/降级色例 + 近况 WDL + 下轮对手
  赛程：近期赛果（leagueOverviewMatches）
  数据：球员统计榜 + 球队统计榜（每项 Top3）
  转会：近期转会（球员/位置/转出→转入）
  赛季：历届赛季列表
本站自有「方向命中率」作为徽章保留在头部（不丢自有能力）。

无 FotMob 数据的联赛回退到 pages.render_league（保证 39 个联赛都有页面）。
"""
from __future__ import annotations

import html
import json
from pathlib import Path

from .. import logos
from ..config import Config
from . import layout as L

_DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "fotmob_leagues.json"
_CACHE: dict | None = None


def _e(v) -> str:
    return html.escape(str(v if v is not None else ""))


def load_leagues() -> dict:
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    try:
        _CACHE = json.loads(_DATA_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        _CACHE = {}
    return _CACHE


def has(league: str) -> bool:
    return league in load_leagues()


# ---------- 队徽 / 头像 ----------
def _team_crest(tid, pre: str = "../") -> str:
    """FotMob 队徽（离线到 assets/logo/fmteams/<id>.png），缺则首字占位。"""
    key = str(tid or "")
    if key.isdigit():
        return (f'<img class="lg6-crest" src="{pre}assets/logo/fmteams/{key}.png" '
                f'alt="" loading="lazy" onerror="this.style.display=\'none\'">')
    return ""


def _player_head(pid, pre: str = "../") -> str:
    key = str(pid or "")
    if key.isdigit():
        return (f'<img class="lg6-head" src="{pre}assets/logo/players/{key}.png" '
                f'alt="" loading="lazy" onerror="this.style.display=\'none\'">')
    return ""


def _fmt_val(val, fractions=None) -> str:
    """数值格式化：避免大数显示成科学计数法（目标站用千分位）。"""
    if val is None:
        return "—"
    if isinstance(val, (int, float)):
        if abs(val) >= 10000 and float(val).is_integer():
            return f"{int(val):,}"
        if isinstance(fractions, int) and fractions > 0:
            return f"{val:.{fractions}f}"
        return f"{val:g}"
    return str(val)


def _hex_color(colors: dict, dark: bool = False) -> str:
    if not isinstance(colors, dict):
        return ""
    key = "darkMode" if dark else "lightMode"
    c = colors.get(key) or colors.get("fontLightMode") or ""
    return c if isinstance(c, str) and c.startswith("#") else ""


# ---------- 头部 ----------
def _hero(lg: dict, league_cn: str, crest_url: str, acc: float | None) -> str:
    name = _e(lg.get("name") or league_cn)
    crest = (f'<img class="lg6-hero-crest" src="../{_e(crest_url)}" alt="{name}">'
             if crest_url else f'<div class="lg6-hero-crest lg6-ph">{_e(league_cn[:1])}</div>')
    country = _e(lg.get("country") or "")
    season = _e(lg.get("season") or "")
    badge = (f'<span class="lg6-badge">方向命中 <b>{acc:.1f}%</b></span>'
             if acc is not None else "")
    return (
        '<div class="lg6-hero">'
        f'{crest}<div class="lg6-hero-txt">'
        f'<div class="lg6-hero-title">{name}</div>'
        f'<div class="lg6-hero-sub">{country + " · " if country else ""}{season}</div>'
        '</div>'
        f'{badge}'
        '<a class="lg6-pill" href="index.html">全部联赛</a>'
        '</div>'
    )


# ---------- 积分榜 ----------
_LABEL_FIX = {"#": "#", "Team": "球队", "PL": "场", "W": "胜", "D": "平", "L": "负",
              "+/-": "进/失", "GD": "净", "PTS": "分", "Form": "近况", "Next": "下轮"}


def _legend_map(legend: list[dict]) -> dict[int, str]:
    """名次（0-based）→ 色例颜色。"""
    mp: dict[int, str] = {}
    for g in legend or []:
        color = g.get("color") or ""
        for idx in g.get("indices") or []:
            if isinstance(idx, int):
                mp[idx] = color
    return mp


def _form_cells(team_id, form: dict) -> str:
    cells = ""
    if not team_id or not isinstance(form, dict):
        return '<span class="lg6-none">—</span>'
    seq = form.get(str(team_id)) or []
    for x in seq:
        if not isinstance(x, dict):
            continue
        r = x.get("result")
        cls = "w" if r == 1 else ("d" if r == 0 else "l")
        cells += f'<i class="{cls}" title="{_e(x.get("resultString") or "")}">{_e(x.get("resultString") or "")}</i>'
    return f'<span class="lg6-form">{cells}</span>' if cells else '<span class="lg6-none">—</span>'


def _table_rows(rows: list[dict], legend: dict[int, str], form: dict, nextopp: dict) -> str:
    out = []
    for i, r in enumerate(rows):
        color = legend.get(i, "")
        bar = f'<i style="background:{_e(color)}"></i>' if color else ""
        gf = _e(r.get("gf")) if r.get("gf") is not None else "—"
        gd = r.get("gd")
        gd_s = (f"+{gd}" if isinstance(gd, int) and gd > 0 else str(gd)) if gd is not None else "—"
        out.append(
            '<tr>'
            f'<td class="lg6-rk">{bar}{i + 1}</td>'
            f'<td class="lg6-team">{_team_crest(r.get("id"))}<span>{_e(r.get("name"))}</span></td>'
            f'<td>{_e(r.get("played", "—"))}</td>'
            f'<td>{_e(r.get("wins", "—"))}</td>'
            f'<td>{_e(r.get("draws", "—"))}</td>'
            f'<td>{_e(r.get("losses", "—"))}</td>'
            f'<td>{gf}</td>'
            f'<td class="lg6-gd">{gd_s}</td>'
            f'<td>{_form_cells(r.get("id"), form)}</td>'
            f'<td class="lg6-pts">{_e(r.get("pts", "—"))}</td>'
            '</tr>'
        )
    return "".join(out)


def _standings_pane(lg: dict) -> str:
    tab = lg.get("table") or {}
    tables = tab.get("tables") or {}
    legend = _legend_map(tab.get("legend") or [])
    form = tab.get("form") or {}
    nextopp = tab.get("next") or {}
    header = tab.get("header") or {}
    cols = header.get("static") or ["#", "Team", "PL", "W", "D", "L", "+/-", "GD", "PTS"]
    cols = list(cols) + ["Form"] if "Form" in (header.get("dynamic") or []) else list(cols)
    th = "".join(f'<th title="{_e(c)}">{_e(_LABEL_FIX.get(c, c))}</th>' for c in cols)
    # 色例图例
    leg_html = ""
    seen: dict[str, str] = {}
    for g in tab.get("legend") or []:
        t = g.get("tKey") or ""
        c = g.get("color") or ""
        if c and t and t not in seen:
            seen[t] = c
            title = {"championsleague": "欧冠区", "europaleague": "欧联区",
                     "relegation": "降级区", "europa_conference_league": "欧协联区",
                     "tr_afcchampionsleague": "亚冠区"}.get(t, t)
            leg_html += f'<span class="lg6-leg"><i style="background:{_e(c)}"></i>{_e(title)}</span>'
    leg_html = f'<div class="lg6-legend">{leg_html}</div>' if leg_html else ""

    dims = [("all", "总榜"), ("home", "主场"), ("away", "客场"), ("form", "近况"), ("xg", "xG")]
    radios = "".join(
        f'<input type="radio" name="lg6-dim" class="lg6-focus" id="lg6-d{i}"'
        + (" checked" if i == 0 else "") + ">" for i in range(len(dims)))
    labels = "".join(
        f'<label for="lg6-d{i}">{lab}</label>' for i, (_, lab) in enumerate(dims))
    panes = ""
    for i, (key, _) in enumerate(dims):
        rows = tables.get(key) or []
        body = _table_rows(rows, legend if key in ("all", "xg") else {}, form, nextopp)
        panes += (f'<div class="lg6-pane p{i + 1}">'
                  '<table class="lg6-tbl"><thead><tr>' + th + '</tr></thead>'
                  f'<tbody>{body}</tbody></table></div>')
    # dim radio 与主 tab radio 同处 .lg6-root，nth-of-type 会把主 tab 的 6 个 input
    # 也算进去，故必须用 id 精确定位（#lg6-d{i}），否则五维面板会全部同时显示。
    css_selectors = "".join(
        f'#lg6-d{i}:checked ~ .lg6-dimlabel label:nth-of-type({i + 1})'
        + '{color:#111;font-weight:700;border-bottom-color:#111;}'
        f'#lg6-d{i}:checked ~ .lg6-pane.p{i + 1}{{display:block;}}'
        for i in range(len(dims)))
    return (
        '<div class="lg6-tabs lg6-dim">' + radios
        + f'<style>{css_selectors}</style>'
        + '<div class="lg6-dimlabel">' + labels + '</div>'
        + panes + leg_html + '</div>'
    )


# ---------- 概览：积分榜 + 三榜 ----------
def _top_card(title: str, players: list[dict], stat: str) -> str:
    rows = ""
    for i, p in enumerate(players[:3], 1):
        color = _hex_color(p.get("colors") or {})
        dot = f'<i class="lg6-dot" style="background:{_e(color)}"></i>' if color else ""
        val_s = _fmt_val(p.get("value"), 2 if stat == "rating" else None)
        rows += (
            '<div class="lg6-toprow">'
            f'<span class="lg6-rank">{i}</span>'
            f'{_player_head(p.get("id"))}'
            f'<span class="lg6-tn"><b>{_e(p.get("name"))}</b>{dot}<small>{_e(p.get("team"))}</small></span>'
            f'<span class="lg6-tv">{_e(val_s)}</span>'
            '</div>'
        )
    if not rows:
        rows = '<div class="lg6-none">暂无数据</div>'
    return f'<div class="lg6-mini"><div class="lg6-mini-h">{_e(title)}</div>{rows}</div>'


def _overview_pane(lg: dict, acc: float | None) -> str:
    table = lg.get("table") or {}
    rows = (table.get("tables") or {}).get("all") or []
    legend = _legend_map(table.get("legend") or [])
    th = '<tr><th>#</th><th>球队</th><th>场</th><th>胜</th><th>平</th><th>负</th><th>进/失</th><th>净</th><th>近况</th><th>分</th></tr>'
    body = _table_rows(rows, legend, table.get("form") or {}, table.get("next") or {})
    top = lg.get("top") or {}
    cards = (
        _top_card("评分最高", top.get("rating") or [], "rating")
        + _top_card("射手榜", top.get("goals") or [], "goals")
        + _top_card("助攻榜", top.get("assists") or [], "assists")
    )
    return (
        '<div class="lg6-grid">'
        '<div class="lg6-maincol"><div class="lg6-card">'
        '<table class="lg6-tbl"><thead>' + th + '</thead><tbody>' + body + '</tbody></table>'
        '</div></div>'
        '<div class="lg6-sidecol">' + cards + '</div>'
        '</div>'
    )


# ---------- 赛程 ----------
def _fixtures_pane(lg: dict) -> str:
    matches = lg.get("recent") or []
    rows = ""
    for m in matches:
        home = m.get("home") or {}
        away = m.get("away") or {}
        hs = home.get("score") if home.get("score") is not None else "—"
        as_ = away.get("score") if away.get("score") is not None else "—"
        when = (m.get("time") or "")[:10]
        status = "完场" if m.get("finished") else ("进行中" if m.get("started") else _e(when))
        rows += (
            '<div class="lg6-fixrow">'
            f'<span class="lg6-fixstatus">{_e(status)}</span>'
            f'<span class="lg6-fixteam">{_team_crest(home.get("id"))}<span>{_e(home.get("name"))}</span></span>'
            f'<span class="lg6-fixscore">{_e(hs)} - {_e(as_)}</span>'
            f'<span class="lg6-fixteam">{_team_crest(away.get("id"))}<span>{_e(away.get("name"))}</span></span>'
            '</div>'
        )
    if not rows:
        rows = '<div class="lg6-none">暂无赛程数据</div>'
    return f'<div class="lg6-card lg6-pad">{rows}</div>'


# ---------- 数据：球员榜 / 球队榜 ----------
def _stats_group(items: list[dict], kind: str) -> str:
    cards = ""
    for it in items[:24]:
        top = it.get("top3") or []
        if not top:
            continue
        leader = top[0]
        val_s = _fmt_val(leader.get("value"), it.get("fractions"))
        names = " · ".join(f'{_e(t.get("name"))} {_e(_fmt_val(t.get("value")))}' for t in top[:3])
        cards += (
            '<div class="lg6-statcard">'
            f'<div class="lg6-sc-h">{_e(it.get("header") or it.get("stat") or "")}</div>'
            f'<div class="lg6-sc-top"><b>{_e(leader.get("name"))}</b>'
            f'<span class="lg6-sc-v">{_e(val_s)}</span></div>'
            f'<div class="lg6-sc-sub">{names}</div>'
            '</div>'
        )
    title = "球员数据榜" if kind == "players" else "球队数据榜"
    return (f'<div class="lg6-sec-h">{title}</div>'
            f'<div class="lg6-statgrid">{cards or "<div class=lg6-none>暂无数据</div>"}</div>')


def _stats_pane(lg: dict) -> str:
    stats = lg.get("stats") or {}
    return (_stats_group(stats.get("players") or [], "players")
            + _stats_group(stats.get("teams") or [], "teams"))


# ---------- 转会 ----------
def _transfers_pane(lg: dict) -> str:
    rows = ""
    for t in lg.get("transfers") or []:
        pos = ((t.get("position") or {}).get("label") or "") if isinstance(t.get("position"), dict) else ""
        fee = t.get("fee")
        if isinstance(fee, dict):
            kind = fee.get("feeText") or ""
            val = fee.get("value")
            if kind == "fee" and isinstance(val, (int, float)):
                fee_s = f"€{val:,.0f}"
            elif kind == "on loan":
                fee_s = "租借"
            elif kind == "free transfer":
                fee_s = "自由转会"
            else:
                fee_s = "—"
        else:
            fee_s = "—"
        date = (t.get("transferDate") or "")[:10]
        rows += (
            '<div class="lg6-trrow">'
            f'<span class="lg6-trname">{_e(t.get("name"))}{" <small>" + _e(pos) + "</small>" if pos else ""}</span>'
            f'<span class="lg6-trfrom">{_e(t.get("fromClubFullName") or t.get("fromClub"))}</span>'
            '<span class="lg6-trarrow">→</span>'
            f'<span class="lg6-trto">{_e(t.get("toClubFullName") or t.get("toClub"))}</span>'
            f'<span class="lg6-trfee" title="{_e(date)}">{_e(fee_s)}</span>'
            '</div>'
        )
    if not rows:
        rows = '<div class="lg6-none">暂无转会数据</div>'
    return f'<div class="lg6-card lg6-pad">{rows}</div>'


# ---------- 赛季 ----------
def _seasons_pane(lg: dict) -> str:
    items = lg.get("seasons") or []
    chips = ""
    for s in items:
        name = _e(s.get("name"))
        champ = _e(s.get("champion"))
        inner = name + (f' <small>🏆 {champ}</small>' if champ else "")
        chips += f'<span class="lg6-season">{inner}</span>'
    if not chips:
        chips = '<div class="lg6-none">暂无赛季数据</div>'
    return (f'<div class="lg6-sec-h">历届赛季</div>'
            f'<div class="lg6-card lg6-pad"><div class="lg6-seasons">{chips}</div></div>')


def render_league_fotmob(cfg: Config, league_cn: str, lg: dict,
                         stats: tuple[int, int] | None = None) -> str:
    """用 FotMob 真实数据渲染联赛专题页（目标站 6 tab 结构）。"""
    base = cfg.base_url.rstrip("/")
    acc = None
    if stats and stats[1]:
        acc = stats[0] / stats[1] * 100
    crest = logos.league_crest_url(league_cn) or ""
    hero = _hero(lg, league_cn, crest, acc)
    fetched = lg.get("fetched_at") or ""
    note = (f'<p class="lg6-note">数据源：FotMob 官方接口（与网页版同源）· 赛后自动更新'
            f'（最近更新 {_e(fetched)}）。无真实数据源的字段显示「—」，不做臆造。</p>')

    tabs = ["概览", "积分榜", "赛程", "数据", "转会", "赛季"]
    radios = "".join(
        f'<input type="radio" name="lg6-tab" class="lg6-focus" id="lg6-t{i}"'
        + (" checked" if i == 0 else "") + ">" for i in range(len(tabs)))
    bar = "".join(f'<label for="lg6-t{i}">{t}</label>' for i, t in enumerate(tabs))
    panes = (
        '<div class="lg6-pane-wrap p1">' + _overview_pane(lg, acc) + '</div>'
        '<div class="lg6-pane-wrap p2">' + _standings_pane(lg) + '</div>'
        '<div class="lg6-pane-wrap p3">' + _fixtures_pane(lg) + '</div>'
        '<div class="lg6-pane-wrap p4">' + _stats_pane(lg) + '</div>'
        '<div class="lg6-pane-wrap p5">' + _transfers_pane(lg) + '</div>'
        '<div class="lg6-pane-wrap p6">' + _seasons_pane(lg) + '</div>'
    )
    sel = "".join(
        f'.lg6-root > input:nth-of-type({i + 1}):checked ~ .lg6-tabbar label:nth-of-type({i + 1})'
        + '{color:#111;font-weight:700;border-bottom-color:#111;}'
        f'.lg6-root > input:nth-of-type({i + 1}):checked ~ .lg6-panes .lg6-pane-wrap.p{i + 1}{{display:block;}}'
        for i in range(len(tabs)))

    body = (
        '<div class="lg-page lg6-page">'
        + hero
        + '<div class="lg6-root">' + radios + f'<style>{sel}</style>'
        + '<div class="lg6-tabbar">' + bar + '</div>'
        + '<div class="lg6-panes">' + panes + '</div>'
        + '</div>' + note + '</div>'
    )
    return L.page(
        cfg, title=f"{_e(lg.get('name') or league_cn)} 赛事专题 · {_e(lg.get('season') or '')}",
        description=f"{league_cn} 积分榜、射手榜、评分榜、赛程与转会，赛后自动更新",
        body=body, canonical=f"{base}/leagues/{league_cn}.html", depth=1,
    )
