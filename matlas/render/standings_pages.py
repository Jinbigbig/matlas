"""完整联赛榜页面。

四源积分（qq / fox / uefa / 体彩官方）按联赛聚合，一行一队：
名次 / 球队 / 场次 / 胜 / 平 / 负 / 进球 / 失球 / 净胜球 / 积分。
分组赛（欧国联、解放者杯）按小组分节，组内排序即官方名次。

每队名可点进站内球队页；页首联赛导航可跳各联赛榜。
"""

from __future__ import annotations

import json
from pathlib import Path

from ..config import Config
from ..t2s import to_simplified
from . import layout as L


def _esc(v: object) -> str:
    return str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _num(v: object) -> str:
    if v is None or v == "":
        return "—"
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else f"{f:g}"
    except (TypeError, ValueError):
        return _esc(v)


def _gd(v: object) -> str:
    if v is None or v == "":
        return "—"
    try:
        f = float(v)
        n = int(f) if f == int(f) else f
        return f"+{n}" if f > 0 else str(n)
    except (TypeError, ValueError):
        return _esc(v)


def _load_boards(data_dir: Path) -> dict[str, dict[str, list[dict]]]:
    """读取四源积分 → {联赛: {组名: [row, ...]}}。"""
    boards: dict[str, dict[str, list[dict]]] = {}

    def put(lg: str, group: str, row: dict) -> None:
        if not lg or not isinstance(row, dict):
            return
        boards.setdefault(lg, {}).setdefault(group or "", []).append(row)

    def load(path: Path, groups: bool, key: str = "name") -> None:
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        for lg, v in (d.get("leagues") or {}).items():
            if groups:
                for g in v.get("groups") or []:
                    gname = str(g.get("name") or "")
                    for t in g.get("teams") or []:
                        name = to_simplified(str(t.get(key) or t.get("name") or "").strip())
                        if name:
                            put(lg, gname, {**t, "name": name})
            else:
                for t in v.get("teams") or []:
                    name = to_simplified(str(t.get("name") or "").strip())
                    if name:
                        put(lg, "", {**t, "name": name})

    load(data_dir / "standings" / "qq.json", groups=False)
    load(data_dir / "standings" / "fox.json", groups=True, key="zh")
    load(data_dir / "standings" / "uefa.json", groups=True, key="zh")
    load(data_dir / "sporttery_standings.json", groups=True)
    return boards


def _table(group: str, rows: list[dict]) -> str:
    head = ["名次", "球队", "场次", "胜", "平", "负", "进球", "失球", "净胜球", "积分"]
    body = []
    for r in rows:
        name = r.get("name") or ""
        team = f'<a href="../teams/{_esc(name)}.html">{_esc(name)}</a>'
        rank = _num(r.get("rank"))
        pts = _num(r.get("pts"))
        body.append(
            "<tr>"
            f'<td class="c-rk">{rank}</td>'
            f'<td class="c-t">{team}</td>'
            + "".join(f"<td>{_num(r.get(k))}</td>" for k in ("p", "w", "d", "l", "gf", "ga"))
            + f"<td>{_gd(r.get('gd'))}</td>"
            f'<td class="c-pts">{pts}</td>'
            "</tr>"
        )
    caption = f"<h2 class=\"st-group\">{_esc(group)}</h2>" if group else ""
    return (
        caption
        + '<div class="tbl-wrap"><table class="an-tbl st-tbl">'
        + "<thead><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead>"
        + "<tbody>" + "".join(body) + "</tbody></table></div>"
    )


def render_standings_index(cfg: Config, boards: dict[str, dict[str, list[dict]]]) -> str:
    base = cfg.base_url.rstrip("/")
    leagues = sorted(boards)
    if not leagues:
        body = "<h1 class='page-h1'>联赛榜</h1>" + '<p class="an-empty">暂无数据</p>'
        return L.page(cfg, title="联赛榜", description="各联赛完整积分榜",
                      body=body, canonical=f"{base}/standings/index.html", depth=1)
    chips = "".join(
        f'<a class="st-chip" href="{_esc(lg)}.html">{_esc(lg)}</a>' for lg in leagues)
    cards = "".join(
        f'<a class="st-card" href="{_esc(lg)}.html">'
        f'<b>{_esc(lg)}</b><span>{len({t.get("name") for g in boards[lg].values() for t in g})} 队</span></a>'
        for lg in leagues)
    body = (
        '<h1 class="page-h1">联赛榜</h1>'
        f'<div class="st-chips">{chips}</div>'
        f'<div class="st-cards">{cards}</div>'
    )
    return L.page(
        cfg, title="联赛榜", description="各联赛完整积分榜，含场次、胜平负、进失球与净胜球",
        body=body, canonical=f"{base}/standings/index.html", depth=1,
    )


def render_standings_league(cfg: Config, league: str, groups: dict[str, list[dict]]) -> str:
    base = cfg.base_url.rstrip("/")
    n = len({t.get("name") for g in groups.values() for t in g})
    sections = "".join(
        _table(g, sorted(rows, key=lambda r: (r.get("rank") is None, r.get("rank") or 999)))
        for g, rows in sorted(groups.items())
    )
    body = (
        '<h1 class="page-h1">联赛榜</h1>'
        f'<h2 class="st-title">{_esc(league)} <span>{n} 队</span></h2>'
        f'<nav class="st-back"><a href="index.html">全部联赛</a></nav>'
        + sections
    )
    return L.page(
        cfg, title=f"{league} 积分榜", description=f"{league}完整积分榜",
        body=body, canonical=f"{base}/standings/{_esc(league)}.html", depth=1,
    )
