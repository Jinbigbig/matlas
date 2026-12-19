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
    """读取多源积分 → {联赛: {组名: [row, ...]}}。

    多源全量加载，但在入库时按「归一化队名 + 归一化组名」合并字段而非简单 append：
    这就是去重与补全的关键——qq 只有中文名/排名/积分、体彩用简称且带进失球、ESPN 部分
    英文全称也带进失球。先把别名归一（皇马=皇家马德里=Real Madrid、布赖顿=布莱顿），
    同一支球队的多源行合为一：字段互补（gf/ga/gd/pts 谁有就用谁），不会一队两行，
    也不会因单源缺 gf/ga 导致净胜球显示「—」（2026-12-15 实测回归修复）。
    """
    boards: dict[str, dict[str, dict[str, dict]]] = {}  # lg -> group -> normname -> row

    # 别名 → 规范名。中文简称 + 英文 ESPN 全称都归一到 qq 的中文规范名。
    alias = dict(getattr(logos, "_ALIAS", {}) or {})
    alias.update({
        "布赖顿": "布莱顿", "布伦特": "布伦特福德", "维拉": "阿斯顿维拉",
        "纽卡斯尔": "纽卡斯尔联", "热刺": "托特纳姆热刺",
        "诺丁汉": "诺丁汉森林", "伊普斯": "伊普斯维奇",
    })
    # ESPN 英文全称 → 中文规范名（主流联赛，覆盖五大联赛+英冠）
    alias.update({
        "Manchester City": "曼城", "Manchester United": "曼联",
        "Brighton & Hove Albion": "布莱顿", "AFC Bournemouth": "伯恩茅斯",
        "Leeds United": "利兹联", "Newcastle United": "纽卡斯尔联",
        "Tottenham Hotspur": "托特纳姆热刺", "Nottingham Forest": "诺丁汉森林",
        "West Ham United": "西汉姆联", "Wolverhampton Wanderers": "狼队",
        "Hull City": "赫尔城", "Ipswich Town": "伊普斯维奇",
        "Arsenal": "阿森纳", "Chelsea": "切尔西", "Liverpool": "利物浦",
        "Everton": "埃弗顿", "Fulham": "富勒姆", "Crystal Palace": "水晶宫",
        "Brentford": "布伦特福德", "Sunderland": "桑德兰", "Burnley": "伯恩利",
        "Aston Villa": "阿斯顿维拉", "Birmingham City": "伯明翰",
        "Sheffield United": "谢菲尔德联", "Stoke City": "斯托克城",
        "Middlesbrough": "米德尔斯堡", "Swansea City": "斯旺西",
        "Coventry City": "考文垂", "West Bromwich Albion": "西布罗姆维奇",
        "Real Madrid": "皇家马德里", "Barcelona": "巴塞罗那",
        "Atlético Madrid": "马德里竞技", "Athletic Club": "毕尔巴鄂竞技",
        "Real Betis": "皇家贝蒂斯", "Sevilla": "塞维利亚",
        "Real Sociedad": "皇家社会", "Villarreal": "比利亚雷亚尔",
        "Valencia": "瓦伦西亚", "Girona": "赫罗纳", "Getafe": "赫塔费",
        "Osasuna": "奥萨苏纳", "Celta Vigo": "塞尔塔", "Rayo Vallecano": "巴列卡诺",
        "Espanyol": "西班牙人", "Mallorca": "马略卡", "Alavés": "阿拉维斯",
        "Inter Milan": "国际米兰", "Internazionale": "国际米兰",
        "AC Milan": "AC米兰", "Juventus": "尤文图斯", "Napoli": "那不勒斯",
        "AS Roma": "罗马", "Lazio": "拉齐奥", "Atalanta": "亚特兰大",
        "Fiorentina": "佛罗伦萨", "Bologna": "博洛尼亚", "Torino": "都灵",
        "Genoa": "热那亚", "Monza": "蒙扎", "Lecce": "莱切", "Como": "科莫",
        "Bayern Munich": "拜仁慕尼黑", "Borussia Dortmund": "多特蒙德",
        "Bayer Leverkusen": "勒沃库森", "RB Leipzig": "RB莱比锡",
        "VfB Stuttgart": "斯图加特", "Eintracht Frankfurt": "法兰克福",
        "Borussia Mönchengladbach": "门兴格拉德巴赫", "Werder Bremen": "云达不莱梅",
        "SC Freiburg": "弗赖堡", "Mainz": "美因茨", "Union Berlin": "柏林联合",
        "Paris Saint-Germain": "巴黎圣日耳曼", "Marseille": "马赛",
        "AS Monaco": "摩纳哥", "Lyon": "里昂", "Lille": "里尔",
        "Stade Rennais": "雷恩", "Nice": "尼斯", "Lens": "朗斯",
        "Montpellier": "蒙彼利埃", "Toulouse": "图卢兹", "Strasbourg": "斯特拉斯堡",
        "Nantes": "南特", "Le Havre AC": "勒阿弗尔", "Saint-Étienne": "圣埃蒂安",
        "PSV Eindhoven": "PSV埃因霍温", "Ajax Amsterdam": "阿贾克斯",
        "Feyenoord Rotterdam": "费耶诺德", "FC Twente": "特温特",
        "SC Heerenveen": "海伦芬", "AZ Alkmaar": "AZ阿尔克马尔",
        "FC Utrecht": "乌德勒支", "Go Ahead Eagles": "前进之鹰",
        "NEC Nijmegen": "奈梅亨", "PEC Zwolle": "兹沃勒",
        "FC Porto": "波尔图", "Benfica": "本菲卡", "Sporting CP": "葡萄牙体育",
        "SC Braga": "布拉加", "Vitória de Guimaraes": "吉马良斯",
        # 中小联赛/边缘队（补净胜球用）
        "Deportivo La Coruña": "拉科鲁尼亚", "Racing Santander": "桑坦德竞技",
        "Frosinone": "弗罗西诺内", "Cagliari": "卡利亚里",
        "SV Elversberg": "埃弗斯堡", "TSG Hoffenheim": "霍芬海姆",
        "Hamburg SV": "汉堡", "SC Paderborn 07": "帕德博恩",
        "Schalke 04": "沙尔克04", "1. FC Union Berlin": "柏林联合",
        "1. FC Heidenheim 1846": "海登海姆", "VfL Bochum": "波鸿",
        "Dynamo Dresden": "德累斯顿", "Fortuna Düsseldorf": "杜塞尔多夫",
        "Kaiserslautern": "凯泽斯劳滕", "SV Darmstadt 98": "达姆施塔特",
        "Greuther Fürth": "菲尔特", "VfL Osnabruck": "奥斯纳布吕克",
    })

    def norm(name: str) -> str:
        return alias.get(name, name)

    # 各源独立收集：{源: {联赛: {组: {规范队名: row}}}}
    # 关键（2026-12-17 修复）：旧逻辑用 qq 先建基准再让其它源补字段，结果把 qq 的旧轮次
    # （10 场/27 分）和 ESPN 的 15 场进失球拼进同一行（阿森纳 10 场 27 分却净胜球 +13），
    # 场次、积分、净胜球互相矛盾。现在按联赛只取「单一完整源」的整张榜，绝不跨源拼字段。
    def collect(path: Path, groups: bool, key: str = "name") -> dict[str, dict[str, dict[str, dict]]]:
        out: dict[str, dict[str, dict[str, dict]]] = {}
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return out

        def add(lg: str, gname: str, t: object) -> None:
            if not lg or not isinstance(t, dict):
                return
            name = norm(to_simplified(str(t.get(key) or t.get("name") or "").strip()))
            if not name:
                return
            out.setdefault(lg, {}).setdefault(gname, {})[name] = {**t, "name": name}

        for lg, v in (d.get("leagues") or {}).items():
            if not isinstance(v, dict):
                continue
            if groups and v.get("groups"):
                for g in v.get("groups") or []:
                    if not isinstance(g, dict):
                        continue
                    gname = str(g.get("name") or "")
                    for t in g.get("teams") or []:
                        add(lg, gname, t)
            else:
                for t in v.get("teams") or []:
                    add(lg, "", t)
        return out

    # 源优先级：体彩官方（排名/场次/胜平负/进失球/积分齐全，覆盖 49 项赛事）优先，
    # 其次 ESPN（进失球齐全）、fox/uefa（分组赛事），qq 仅排名/积分且可能是旧轮次，兜底。
    src_tables = [
        collect(data_dir / "sporttery_standings.json", groups=True),
        collect(data_dir / "standings" / "espn.json", groups=True),
        collect(data_dir / "standings" / "fox.json", groups=True, key="zh"),
        collect(data_dir / "standings" / "uefa.json", groups=True, key="zh"),
        collect(data_dir / "standings" / "qq.json", groups=False),
    ]

    def quality(tbl: dict[str, dict[str, dict]]) -> tuple[int, int, int]:
        """同联赛多源择优：进失球齐全的行数 → 总队数 → 最大已赛场次。"""
        rows = [r for g in tbl.values() for r in g.values()]
        complete = sum(1 for r in rows if r.get("gf") is not None and r.get("ga") is not None)
        max_p = 0
        for r in rows:
            try:
                max_p = max(max_p, int(float(r.get("p") or 0)))
            except (TypeError, ValueError):
                pass
        return (complete, len(rows), max_p)

    # 归一化 dict → list（下游 _merge / 轮播按 list 处理）；每个联赛只保留最优源
    result: dict[str, dict[str, list[dict]]] = {}
    leagues = {lg for src in src_tables for lg in src}
    for lg in leagues:
        best_tbl: dict[str, dict[str, dict]] | None = None
        best_q: tuple[int, int, int] | None = None
        for src in src_tables:
            tbl = src.get(lg)
            if not tbl:
                continue
            q = quality(tbl)
            if best_q is None or q > best_q:
                best_q, best_tbl = q, tbl
        if best_tbl:
            result[lg] = {g: list(rows.values()) for g, rows in best_tbl.items()}
    return result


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
    # 「国际赛」与「世界杯」是同一赛事的采集别名/正式名，积分榜只保留世界杯一张入口。
    leagues = sorted(x for x in boards if x != "国际赛")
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
        f'<a class="lg-pill lg-follow" href="{"../worldcup/" if league in ("国际赛", "世界杯") else f"../leagues/{_esc(league)}.html"}">赛事专题</a>'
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
