"""完整联赛榜页面。

四源积分（qq / fox / uefa / 体彩官方）按联赛聚合，一行一队：
名次 / 球队 / 场次 / 胜 / 平 / 负 / 进球 / 失球 / 净胜球 / 积分。
分组赛（欧国联、解放者杯）按小组分节，组内排序即官方名次。

每队名可点进站内球队页；页首联赛导航可跳各联赛榜。
"""

from __future__ import annotations

import json
from pathlib import Path

from .. import logos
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
    # ESPN 全联赛积分（第五源）：覆盖四源缺失的中小联赛，让每个联赛专题页
    # 都有真实、赛果驱动、每小时可更新的积分榜（对齐世界杯小组积分的完整度）。
    # 放在最后：已有四源数据优先，ESPN 只补空缺，不覆盖更精确的既有数据。
    espn_path = data_dir / "standings" / "espn.json"
    if espn_path.exists():
        try:
            espn = json.loads(espn_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            espn = {}
        for lg, v in (espn.get("leagues") or {}).items():
            if "groups" in v:
                for g in v["groups"] or []:
                    gname = str(g.get("name") or "")
                    for t in g.get("teams") or []:
                        name = to_simplified(str(t.get("name") or "").strip())
                        if name:
                            put(lg, gname, {**t, "name": name})
            else:
                for t in v.get("teams") or []:
                    name = to_simplified(str(t.get("name") or "").strip())
                    if name:
                        put(lg, "", {**t, "name": name})
    return boards


def _merge(groups: dict[str, list[dict]]) -> list[dict]:
    """多源重复组按队名合并补全字段（qq 无进失球，fox/uefa 有）。"""
    merged: dict[str, dict] = {}
    for rows in groups.values():
        for r in rows:
            name = str(r.get("name") or "").strip()
            if not name:
                continue
            cur = merged.setdefault(name, {})
            for k in ("rank", "p", "w", "d", "l", "gf", "ga", "gd", "pts"):
                if r.get(k) is not None and cur.get(k) is None:
                    cur[k] = r[k]
            cur["name"] = name
    return sorted(merged.values(), key=lambda r: (r.get("rank") is None, r.get("rank") or 999))


def _fmt(v: object, sign: bool = False) -> str:
    if v is None or v == "":
        return "—"
    try:
        f = float(v)
        iv = int(f)
        s = str(iv) if f == iv else f"{f:g}"
        return ("+" + s) if (sign and f > 0) else s
    except (TypeError, ValueError):
        return _esc(v)


def _table(group: str, rows: list[dict]) -> str:
    """FotMob 紧凑积分榜：队徽 + 名次色条 + 进失球/净胜球 + 积分。"""
    rows = _merge({group or "": rows})
    n = len(rows)
    head = ["#", "球队", "场", "胜", "平", "负", "进", "失", "净", "积分"]
    body = []
    for idx, r in enumerate(rows):
        rank = idx + 1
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
        ic = (f'<img src="../{crest}" alt="" loading="lazy">' if crest
              else f'<span class="lg-ph">{_esc(name[:1])}</span>')
        team = f'<a href="../teams/{_esc(name)}.html">{ic}{_esc(name)}</a>'
        gf, ga = r.get("gf"), r.get("ga")
        gd = r.get("gd")
        if gd is None and gf is not None and ga is not None:
            try:
                gd = float(gf) - float(ga)
            except (TypeError, ValueError):
                pass
        body.append(
            "<tr>"
            f'<td class="c-rk">{bar_html}{rank}</td>'
            f'<td class="c-team">{team}</td>'
            + "".join(f"<td>{_fmt(r.get(k))}</td>" for k in ("p", "w", "d", "l"))
            + f"<td>{_fmt(gf)}</td><td>{_fmt(ga)}</td>"
            f'<td class="c-gd">{_fmt(gd, sign=True)}</td>'
            f'<td class="c-pts">{_fmt(r.get("pts"))}</td>'
            "</tr>"
        )
    caption = f'<h2 class="st-group">{_esc(group)}</h2>' if group else ""
    return (
        caption
        + '<div class="lg-card"><div style="overflow-x:auto"><table class="lg-tbl">'
        + "<thead><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead>"
        + "<tbody>" + "".join(body) + "</tbody></table></div></div>"
    )


def render_standings_index(cfg: Config, boards: dict[str, dict[str, list[dict]]]) -> str:
    base = cfg.base_url.rstrip("/")
    leagues = sorted(boards)
    if not leagues:
        body = "<h1 class='page-h1'>积分榜</h1>" + '<p class="lg-empty">暂无数据</p>'
        return L.page(cfg, title="积分榜", description="各联赛完整积分榜",
                      body=body, canonical=f"{base}/standings/index.html", depth=1)
    cards = []
    for lg in leagues:
        crest = logos.league_crest_url(lg)
        ic = (f'<img src="../{crest}" alt="" loading="lazy">' if crest
              else f'<span class="lgx-ph">{_esc(lg[:1])}</span>')
        n = len({t.get("name") for g in boards[lg].values() for t in g})
        cards.append(
            f'<a class="lgx-card" href="{_esc(lg)}.html">'
            f'<span class="lgx-top">{ic}<b>{_esc(lg)}</b></span>'
            f'<span class="lgx-sub">{n} 支球队</span></a>'
        )
    body = (
        "<h1 class='page-h1'>积分榜</h1>"
        '<p class="page-sub">各联赛完整积分榜：场次、胜平负、进失球与净胜球。</p>'
        '<div class="lgx-grid">' + "".join(cards) + "</div>"
    )
    return L.page(
        cfg, title="积分榜", description="各联赛完整积分榜，含场次、胜平负、进失球与净胜球",
        body=body, canonical=f"{base}/standings/index.html", depth=1,
    )


def render_standings_league(cfg: Config, league: str, groups: dict[str, list[dict]]) -> str:
    base = cfg.base_url.rstrip("/")
    rows = _merge(groups)
    n = len(rows)
    logo = logos.league_crest_url(league)
    crest = (f'<img class="lg-hero-crest" src="../{logo}" alt="{_esc(league)}徽标" loading="lazy">'
             if logo else f'<div class="lg-hero-ph">{_esc(league[:1])}</div>')
    hero = (
        '<div class="lg-hero"><div class="lg-hero-top">'
        f"{crest}"
        f'<div><div class="lg-hero-title">{_esc(league)} 积分榜</div>'
        f'<div class="lg-hero-sub">赛事积分 · {n} 支球队</div></div>'
        '<div class="lg-hero-actions">'
        f'<a class="lg-pill" href="index.html">全部积分榜</a>'
        f'<a class="lg-pill lg-follow" href="../leagues/{_esc(league)}.html">赛事专题</a>'
        "</div></div></div>"
    )
    # 去重合并：多源常产生 '' 与 'Regular Season' 两个重复组，统一并成一张榜；
    # 仅当存在多个真实不同小组（如小组赛）才分节展示。
    real_groups = {g: rs for g, rs in groups.items() if g}
    if len(real_groups) >= 2:
        sections = "".join(_table(g, rs) for g, rs in sorted(real_groups.items()))
    else:
        sections = _table("", rows)
    if not rows:
        sections = '<div class="lg-card"><div class="lg-empty">该联赛暂无积分榜数据。</div></div>'
    body = '<div class="lg-page">' + hero + sections + "</div>"
    return L.page(
        cfg, title=f"{league} 积分榜", description=f"{league}完整积分榜",
        body=body, canonical=f"{base}/standings/{_esc(league)}.html", depth=1,
    )
