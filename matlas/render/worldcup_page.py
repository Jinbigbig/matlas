"""世界杯专题页：FotMob 风格，全部数据来自 data/worldcup.json（ESPN fifa.world）。

数据源与更新链路（对齐用户口径）：
  外部源 ESPN fifa.world scoreboard
    → scripts/collectors/_fetch_worldcup.py（cloud_collector 每小时档）
    → data/worldcup.json（真实赛果：比分 / 点球 / 加时 / 小组积分）
    → 本模块渲染静态页；每次采集 + 重建后，积分榜 / 淘汰赛树 / 冠军自动更新。
  赛后能否完全更新：能——重跑采集器即按最新赛果重算，无需手改页面。
  不臆造：ESPN 单场无球员评分，故「本周最佳阵容评分」不伪造，改以真实的
  「冠军 / 淘汰赛进程 / 小组积分」呈现；如后续接入评分源再补。
"""
from __future__ import annotations

import html

from ..config import Config
from . import layout as L


def _e(v):
    return html.escape(str(v if v is not None else ""))


def _flag(flag: str, pre: str = "") -> str:
    if not flag:
        return '<span class="wc-flag-ph">⚽</span>'
    return f'<img class="wc-flag" src="{pre}assets/logo/flags/{flag}.png" alt="" loading="lazy">'


def _score(m: dict) -> str:
    if not m.get("final") or not m.get("hs"):
        return "–"
    return f"{m['hs']}-{m['as']}"


def _team_name(m: dict, side: str) -> str:
    return m.get(f"{side}_cn") or m.get(side) or "?"


def _flag_of(m: dict, side: str) -> str:
    return m.get(f"{side}_flag") or ""


def _bracket_col(matches: list[dict], label: str, pre: str) -> str:
    rows = "".join(
        f'<div class="wc-bracket-match" title="{_e(m.get("date", ""))}">'
        f'<span class="wc-bm-team {_team_win(m, "home")}">{_flag(_flag_of(m, "home"), pre)}'
        f'<span>{_e(_team_name(m, "home"))}</span><b>{m.get("hs") or "-"}</b></span>'
        f'<span class="wc-bm-team {_team_win(m, "away")}">{_flag(_flag_of(m, "away"), pre)}'
        f'<span>{_e(_team_name(m, "away"))}</span><b>{m.get("as") or "-"}</b></span>'
        '</div>'
        for m in matches
    )
    return (f'<div class="wc-bracket-col"><div class="wc-bracket-label">{_e(label)}</div>'
            f'<div class="wc-bracket-games">{rows}</div></div>')


def _team_win(m: dict, side: str) -> str:
    if not m.get("final") or not m.get("hs") or not m.get("as"):
        return ""
    try:
        hg, ag = int(m["hs"]), int(m["as"])
    except (ValueError, TypeError):
        return ""
    win = (side == "home" and hg > ag) or (side == "away" and ag > hg)
    return "win" if win else ""


def _standings(groups: dict, pre: str) -> str:
    blocks = []
    for g in sorted(groups):
        rows = groups[g]
        tr = "".join(
            f'<tr><td class="wc-rk">{r.get("rank", "")}</td>'
            f'<td class="wc-tm">{_flag(r.get("flag", ""), pre)}<span>{_e(r.get("name_cn") or r.get("team"))}</span></td>'
            f'<td>{r.get("p", "")}</td><td>{r.get("w", "")}</td><td>{r.get("d", "")}</td>'
            f'<td>{r.get("l", "")}</td><td>{r.get("gf", "")}</td><td>{r.get("ga", "")}</td>'
            f'<td>{r.get("gd", "")}</td><td class="wc-pts">{r.get("pts", "")}</td></tr>'
            for r in rows
        )
        blocks.append(
            f'<div class="wc-group"><h3 class="wc-group-h">{_e(g)} 组</h3>'
            '<table class="wc-table"><thead><tr><th>#</th><th>球队</th><th>场</th><th>胜</th>'
            '<th>平</th><th>负</th><th>进</th><th>失</th><th>净</th><th>分</th></tr></thead>'
            f'<tbody>{tr}</tbody></table></div>'
        )
    return '<div class="wc-groups">' + "".join(blocks) + "</div>"


def render_worldcup(cfg: Config, data: dict) -> str:
    base = cfg.base_url.rstrip("/")
    pre = "../"  # 页面在 /worldcup/index.html，资源在站点根 /assets/
    ko = data.get("knockout", {})
    champion = data.get("champion") or "—"
    runner = data.get("runner_up") or "—"
    fetched = data.get("fetched_at", "")

    hero = (
        '<div class="wc-hero"><div class="wc-hero-glow"></div>'
        '<div class="wc-hero-inner">'
        f'<div class="wc-crest"><img src="{pre}assets/logo/competitions/leagues/77.png" alt="世界杯"></div>'
        '<div><div class="wc-title">World Cup</div><div class="wc-sub">International · 2026</div></div>'
        '<div class="wc-champ"><span class="wc-champ-trophy">🏆</span>'
        f'<div><span class="wc-champ-lab">冠军</span><span class="wc-champ-name">{_e(champion)}</span></div>'
        '<span class="wc-champ-run">亚军 ' + _e(runner) + '</span></div>'
        '</div></div>'
    )

    # 按 ESPN 实际 32→16→8→4→2 切分：R32=32强16场→R16=16强8场→QF=8强4场→SF=半决赛2场。
    rounds = [("R32", "32 强"), ("R16", "16 强"), ("QF", "1/4 决赛"),
              ("SF", "半决赛"), ("TP", "季军赛"), ("F", "决赛")]
    cols = "".join(_bracket_col(ko.get(k, []), lab, pre) for k, lab in rounds)

    body = (
        '<div class="wc-page">'
        + hero
        + '<div class="wc-tabs">'
        '<input type="radio" name="wc-tab" class="fm-focus" id="wc-t1" checked>'
        '<input type="radio" name="wc-tab" class="fm-focus" id="wc-t2">'
        '<div class="wc-tabbar"><label for="wc-t1">淘汰赛</label><label for="wc-t2">小组积分</label></div>'
        '<div class="wc-pane p1"><div class="wc-section-h">淘汰赛对阵图</div>'
        f'<div class="wc-bracket">{cols}</div></div>'
        '<div class="wc-pane p2">' + _standings(data.get("groups", {}), pre) + '</div>'
        '</div>'
        f'<p class="wc-note">数据源：ESPN fifa.world · 赛后采集自动更新（最近更新 {_e(fetched)}）。'
        '逐分钟事件与球员评分当前数据源未提供，不做臆造。</p>'
        '</div>'
    )
    return L.page(
        cfg, title="世界杯 · 2026 淘汰赛与积分榜",
        description="2026 世界杯淘汰赛对阵图、小组积分榜与冠军，赛后自动更新",
        body=body, canonical=f"{base}/worldcup/index.html", depth=1,
    )
