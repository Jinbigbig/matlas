"""洞察页渲染：战绩公示 / 赔率异动 / 数据健康。

纯展示层，数据来自 insights.py 现算结果。所有百分比用 class="pct"，
不含解释性文字、括号补充或实现细节。
"""

from __future__ import annotations

import html
import re
from typing import Any

from ..config import Config
from . import layout as L


def _e(x: Any) -> str:
    return html.escape(str(x if x is not None else ""), quote=True)


def _pct(v: Any, suffix: str = "%") -> str:
    if v is None:
        return "—"
    return f'<span class="pct">{_e(v)}{suffix}</span>'


def _signed(v: Any, suffix: str = "") -> str:
    if v is None:
        return "—"
    n = float(v)
    cls = "pct up" if n > 0 else ("pct down" if n < 0 else "pct")
    sign = "+" if n > 0 else ""
    return f'<span class="{cls}">{sign}{_e(n)}{suffix}</span>'


def _pp(v: Any) -> str:
    """把一个百分数包进 pct 标签，供正文判断句使用。"""
    if not isinstance(v, (int, float)):
        return "—"
    return f'<span class="pct">{v:.1f}%</span>'


def _num(v: Any) -> str:
    return f"{v:g}" if isinstance(v, (int, float)) else "—"


def _implied(spf: dict) -> tuple[float, float, float] | None:
    try:
        raw = [1 / float(spf[k]) for k in ("胜", "平", "负")]
    except (KeyError, ValueError, ZeroDivisionError, TypeError):
        return None
    s = sum(raw) or 1
    return tuple(x / s * 100 for x in raw)  # type: ignore[return-value]


def _sec(title: str, ps: list[str]) -> str:
    """一个叙述分区：标题 + 若干段落。无内容时整块省略。"""
    if not ps:
        return ""
    return (
        f'<section class="ins-sec"><h2>{title}</h2>'
        + "".join(f'<p class="art-p">{p}</p>' for p in ps)
        + "</section>"
    )


def _named(x: Any) -> str:
    """外部文本转义，并把其中的百分数包进 pct。"""
    return re.sub(r"(\d+(?:\.\d+)?%)", r'<span class="pct">\1</span>', _e(x))


def _fnum(v: Any) -> str:
    try:
        return f"{float(v):g}"
    except (TypeError, ValueError):
        return "—"


def _recent_form(b: dict | None, m, opp: str) -> tuple[int, int, int, int, int, int] | None:
    """球队全量已结算战绩的近 10 场，剔除本场自己。返回 场次/胜/平/负/进/失。"""
    if not b:
        return None
    rows = [r for r in (b.get("recent") or [])
            if not (r.get("date") == m.day and r.get("opp") == opp)]
    rows = rows[-10:]
    if len(rows) < 3:
        return None
    w = sum(1 for r in rows if r.get("res") == "w")
    d = sum(1 for r in rows if r.get("res") == "d")
    gf = sum(int(r.get("gf") or 0) for r in rows)
    ga = sum(int(r.get("ga") or 0) for r in rows)
    return len(rows), w, d, len(rows) - w - d, gf, ga


def _sec_background(m, ex: dict, board: dict | None = None) -> str:
    """赛况背景：积分排名、近期战绩、近 6 场战绩、主客场、交锋、攻防数据、风格、进球时段。"""
    ps: list[str] = []
    h, a = m.home, m.away
    bd = board or {}

    rr = ex.get("hc_range") or {}
    ht, at = rr.get("home_total") or {}, rr.get("away_total") or {}

    def _rank(name: str, team, tot: dict) -> tuple[str | None, int | None]:
        rank = team.rank if team.rank is not None else tot.get("rank")
        pts = team.points if team.points is not None else tot.get("pts")
        n = team.played or tot.get("n")
        if rank is None or pts is None:
            return None, None
        seg = f"{_e(name)}第 {rank}、{pts} 分"
        if n:
            seg += f"，已赛 {n} 场"
        return seg, int(pts)

    hb, hp = _rank(h.name, h, ht)
    ab, ap = _rank(a.name, a, at)
    if hb and ab:
        gap = hp - ap  # type: ignore[operator]
        line = f"{hb}；{ab}。"
        if gap > 0:
            line += f"两队相差 {gap} 分，{_e(h.name)}在前。"
        elif gap < 0:
            line += f"两队相差 {abs(gap)} 分，{_e(a.name)}在前。"
        else:
            line += "两队同分。"
        ps.append(line)

    fh = _recent_form(bd.get(h.name), m, a.name)
    fa = _recent_form(bd.get(a.name), m, h.name)
    if fh and fa:
        ps.append(
            f"已结算的近 {fh[0]} 场，{_e(h.name)} {fh[1]} 胜 {fh[2]} 平 {fh[3]} 负，"
            f"场均进 {fh[4] / fh[0]:.1f} 失 {fh[5] / fh[0]:.1f}；"
            f"{_e(a.name)}近 {fa[0]} 场 {fa[1]} 胜 {fa[2]} 平 {fa[3]} 负，"
            f"场均进 {fa[4] / fa[0]:.1f} 失 {fa[5] / fa[0]:.1f}。"
        )

    dish = ex.get("hc_dish") or {}
    dh = (dish.get("home") or {}).get("all6") or {}
    da = (dish.get("away") or {}).get("all6") or {}
    if dh.get("n") and da.get("n"):
        ps.append(
            f"近 6 场赢盘率{_e(h.name)} {_pp(dh.get('plate_rate'))}、"
            f"{_e(a.name)} {_pp(da.get('plate_rate'))}。"
        )

    hh = rr.get("home_home") or {}
    ag = rr.get("away_guest") or {}
    if hh.get("n") and ag.get("n"):
        ps.append(
            f"主场{_e(h.name)} {hh.get('w', 0)} 胜 {hh.get('d', 0)} 平 {hh.get('l', 0)} 负，"
            f"进 {hh.get('gf', 0)} 失 {hh.get('ga', 0)}；"
            f"客场{_e(a.name)} {ag.get('w', 0)} 胜 {ag.get('d', 0)} 平 {ag.get('l', 0)} 负，"
            f"进 {ag.get('gf', 0)} 失 {ag.get('ga', 0)}。"
        )

    mt = (ex.get("hc_meeting") or {}).get("home") or {}
    s12, s6 = mt.get("all12") or {}, mt.get("all6") or {}
    if s12.get("n"):
        ps.append(
            f"两队近 {s12['n']} 次交锋，{_e(h.name)} {s12.get('w', 0)} 胜 "
            f"{s12.get('d', 0)} 平 {s12.get('l', 0)} 负，进球 {s12.get('gf', 0)} 比 {s12.get('ga', 0)}。"
        )
    if s6.get("n") and s6.get("n") != s12.get("n"):
        ps.append(
            f"最近 {s6['n']} 次交锋，{_e(h.name)} {s6.get('w', 0)} 胜 "
            f"{s6.get('d', 0)} 平 {s6.get('l', 0)} 负。"
        )
    h2h = list(m.h2h or [])[:3]
    if h2h:
        rows = []
        for x in h2h:
            rows.append(
                f"{_e(getattr(x, 'date', ''))} {_e(getattr(x, 'home', ''))} "
                f"{_e(getattr(x, 'score', ''))} {_e(getattr(x, 'away', ''))}"
            )
        ps.append("最近交手比分：" + "；".join(rows) + "。")

    hs = (ex.get("hc_stats") or {}).get("home") or {}
    as_ = (ex.get("hc_stats") or {}).get("away") or {}
    if isinstance(hs.get("possession"), (int, float)) and isinstance(as_.get("possession"), (int, float)):
        ps.append(
            f"场均控球 {_pp(hs['possession'])} 对 {_pp(as_['possession'])}，"
            f"射门 {_num(hs.get('shots'))} 对 {_num(as_.get('shots'))}，"
            f"被射 {_num(hs.get('shots_against'))} 对 {_num(as_.get('shots_against'))}，"
            f"角球 {_num(hs.get('corners'))} 对 {_num(as_.get('corners'))}。"
        )

    st = ex.get("hc_style") or {}
    sh_, sa_ = st.get("home") or {}, st.get("away") or {}
    if isinstance(sh_.get("overall"), (int, float)) and isinstance(sa_.get("overall"), (int, float)):
        dims = (("attack", "进攻"), ("defense", "防守"), ("possession", "控球"),
                ("duel", "对抗"), ("discipline", "纪律"))
        dk, dl = max(dims, key=lambda kv: abs(
            float(sh_.get(kv[0]) or 0) - float(sa_.get(kv[0]) or 0)))
        dv = float(sh_.get(dk) or 0) - float(sa_.get(dk) or 0)
        who = h.name if dv > 0 else a.name
        ps.append(
            f"综合风格评分 {sh_['overall']:.1f} 对 {sa_['overall']:.1f}，"
            f"差距最大的一项是{dl}，{_e(who)}高出 {abs(dv):.1f}。"
        )

    gd = ex.get("hc_goal_dist") or {}

    def _peak(side: str, kind: str) -> str | None:
        rows = [r for r in ((gd.get(side) or {}).get(kind) or []) if r.get("n")]
        if not rows:
            return None
        r = max(rows, key=lambda x: x.get("pct") or 0)
        return f"{r.get('from')}-{r.get('to')} 分钟"

    seg = []
    for side, who, kind, lab in (("home", h.name, "scored", "进球"),
                                 ("home", h.name, "conceded", "失球"),
                                 ("away", a.name, "scored", "进球")):
        pk = _peak(side, kind)
        if pk:
            seg.append(f"{_e(who)}{lab}集中在 {pk}")
    if seg:
        ps.append("；".join(seg) + "。")

    return _sec("赛况背景", ps)


def _sec_personnel(m, ex: dict) -> str:
    """人员与情报：伤停缺阵、赛前公开消息、主裁数据。"""
    ps: list[str] = []
    inj = ex.get("injuries") or {}

    def _fmt(lst: list[dict]) -> str:
        names = []
        for x in lst[:4]:
            nm = str(x.get("name") or "").strip()
            if not nm:
                continue
            rs = str(x.get("reason") or "").strip()
            names.append(_named(nm) + (f"，{_named(rs)}" if rs else ""))
        more = f"，另有 {len(lst) - 4} 人" if len(lst) > 4 else ""
        return "、".join(names) + more

    ho = (inj.get("home") or {}).get("out") or []
    ao = (inj.get("away") or {}).get("out") or []
    segs = []
    if ho:
        segs.append(f"{_e(m.home.name)}缺阵 {len(ho)} 人，{_fmt(ho)}")
    if ao:
        segs.append(f"{_e(m.away.name)}缺阵 {len(ao)} 人，{_fmt(ao)}")
    if segs:
        ps.append("；".join(segs) + "。")

    titles = []
    for it in (ex.get("intel") or [])[:2]:
        t = str(it.get("title") or "").strip()
        if not t:
            continue
        src = str(it.get("source") or "").strip()
        titles.append(_named(t) + (f"，{_named(src)}" if src else ""))
    if titles:
        ps.append("赛前公开消息：" + "；".join(titles) + "。")

    ref = ex.get("referee") or {}
    if ref.get("ref") and isinstance(ref.get("n"), int):
        ps.append(
            f"主裁{_named(ref['ref'])}本季执法 {ref['n']} 场，场均黄牌 {_num(ref.get('yellow'))} 张、"
            f"红牌 {_num(ref.get('red'))} 张、点球 {_num(ref.get('pen'))} 个。"
        )

    w = ex.get("weather") or {}
    if w.get("city"):
        seg = f"比赛地{_named(w['city'])}"
        if w.get("wx"):
            seg += f"，{_named(w['wx'])}"
        t = w.get("t_actual") if w.get("t_actual") is not None else w.get("t_max")
        if isinstance(t, (int, float)):
            seg += f"，气温 {_num(t)} 度"
        if isinstance(w.get("pop"), (int, float)):
            seg += f"，降雨概率 {_pp(w['pop'])}"
        if isinstance(w.get("wind"), (int, float)):
            seg += f"，风速 {_num(w['wind'])} 公里每小时"
        ps.append(seg + "。")

    return _sec("人员与情报", ps)


def _lowest(d: dict) -> tuple[str, str] | None:
    """取赔率表里最低的一项，代表市场最看好的选项。"""
    items: list[tuple[str, float]] = []
    for k, v in (d or {}).items():
        try:
            items.append((str(k), float(v)))
        except (TypeError, ValueError):
            continue
    if not items:
        return None
    k, v = min(items, key=lambda kv: kv[1])
    return k, f"{v:g}"


def _sec_market(m, ex: dict) -> str:
    """盘口与模型：初盘至临场变化、让球盘、模型与市场分歧、冷门概率。"""
    ps: list[str] = []
    ticks = ex.get("odds_ticks") or []
    if len(ticks) >= 2:
        t0, t1 = ticks[0], ticks[-1]
        moves = []
        for k, lab in (("胜", "主胜"), ("平", "平"), ("负", "客胜")):
            v0, v1 = t0.get(k), t1.get(k)
            if isinstance(v0, (int, float)) and isinstance(v1, (int, float)) and v0 != v1:
                moves.append(f"{lab} {_fnum(v0)} 至 {_fnum(v1)}，{'上升' if v1 > v0 else '下降'}")
        head = f"初盘 {_e(t0.get('t', ''))} 至临场 {_e(t1.get('t', ''))}，"
        ps.append(head + ("，".join(moves) + "。" if moves else "胜平负赔率未变。"))

        h0 = (t0.get("让球") or [{}])[0]
        h1 = (t1.get("让球") or [{}])[0]
        if h0.get("handicap") and h1.get("handicap"):
            same = str(h0["handicap"]) == str(h1["handicap"])
            tail = f"维持 {_e(h0['handicap'])}" if same else f"由 {_e(h0['handicap'])} 调整为 {_e(h1['handicap'])}"
            pay_same = _fnum(h0.get("胜")) == _fnum(h1.get("胜"))
            pay = (f"主队赔付维持 {_fnum(h0.get('胜'))}" if pay_same
                   else f"主队赔付 {_fnum(h0.get('胜'))} 至 {_fnum(h1.get('胜'))}")
            ps.append(f"让球盘{tail}，{pay}。")

    spf = (ex.get("odds_full") or {}).get("spf") or {}
    mk = _implied(spf)
    md = (ex.get("prob_home"), ex.get("prob_draw"), ex.get("prob_away"))
    if mk and all(isinstance(x, (int, float)) for x in md):
        idx = max(range(3), key=lambda i: md[i] - mk[i])  # type: ignore[index]
        name = ("主胜", "平", "客胜")[idx]
        gap = md[idx] - mk[idx]  # type: ignore[index]
        if abs(gap) >= 3:
            ps.append(
                f"模型与市场分歧最大的是{name}，模型给 {_pp(md[idx])}，"
                f"市场去水只给 {_pp(mk[idx])}，相差 {abs(gap):.1f} 个百分点。"
            )
        else:
            ps.append(
                f"模型与市场基本一致，{name}一档相差 {abs(gap):.1f} 个百分点。"
            )

    of = ex.get("odds_full") or {}
    rq = of.get("rq") or []
    if rq and len(ticks) < 2:
        r0 = rq[0]
        ps.append(
            f"让球盘 {_e(r0.get('handicap'))}，主胜 {_fnum(r0.get('胜'))}、"
            f"平 {_fnum(r0.get('平'))}、客胜 {_fnum(r0.get('负'))}。"
        )
    g_top = _lowest(of.get("goals") or {})
    if g_top:
        ps.append(f"总进球盘最被看好 {_e(g_top[0])} 球，赔率 {_e(g_top[1])}。")
    s_ranked = []
    for k, v in (of.get("score") or {}).items():
        try:
            s_ranked.append((str(k), float(v)))
        except (TypeError, ValueError):
            continue
    if s_ranked:
        s_ranked.sort(key=lambda kv: kv[1])
        top2 = s_ranked[:2]
        ps.append(
            "比分盘最被看好 "
            + " 与 ".join(_e(k) for k, _ in top2)
            + "，赔率分别 " + "、".join(f"{v:g}" for _, v in top2) + "。"
        )
    h_top = _lowest(of.get("htft") or {})
    if h_top:
        ps.append(f"半全场盘最被看好{_e(h_top[0])}，赔率 {_e(h_top[1])}。")

    rq_odds, up = ex.get("rq_best_odds"), ex.get("upset_prob")
    tail: list[str] = []
    if isinstance(rq_odds, (int, float)):
        tail.append(f"让球盘最优赔率 {_num(rq_odds)}")
    if isinstance(up, (int, float)):
        tail.append(f"冷门概率 {_pp(up)}，等级{_e(ex.get('upset_level') or '—')}")
    if tail:
        ps.append("，".join(tail) + "。")

    return _sec("盘口与模型", ps)


def _sec_verdict(m, ex: dict) -> str:
    """结论：四个维度的首选，以及需要留意的风险点。"""
    ps: list[str] = []
    parts: list[str] = []
    dirs = m.forecasts_of("direction")
    if dirs:
        parts.append(f"方向首选{_e(dirs[0].label)}，概率 {_pp(dirs[0].prob * 100)}")
    head = ex.get("headline") or {}
    if head.get("score") and isinstance(head.get("prob"), (int, float)):
        parts.append(f"比分首选 {_e(head['score'])}，概率 {_pp(head['prob'])}")
    goals = m.forecasts_of("goals")
    if goals:
        parts.append(f"总进球首选 {_e(goals[0].label)}，概率 {_pp(goals[0].prob * 100)}")
    hf = m.forecasts_of("htft")
    if hf:
        parts.append(f"半全场首选{_e(hf[0].label)}，概率 {_pp(hf[0].prob * 100)}")
    if parts:
        ps.append("；".join(parts) + "。")

    risk: list[str] = []
    up = ex.get("upset_prob")
    if isinstance(up, (int, float)) and up >= 45:
        risk.append(f"冷门概率 {_pp(up)}")
    dn = ex.get("data_n") or {}
    for side, who in (("home", m.home.name), ("away", m.away.name)):
        n = dn.get(side)
        if isinstance(n, int) and n < 10:
            risk.append(f"{_e(who)}建模样本仅 {n} 场")
    if risk:
        ps.append("需要留意的是，" + "，".join(risk) + "。")

    return _sec("结论", ps)


def _pre_narrative(m, ex: dict, board: dict | None = None) -> str:
    """赛前正文：赛况背景 → 人员情报 → 盘口模型 → 结论，缺字段的段落自动省略。"""
    return "".join((
        _sec_background(m, ex, board),
        _sec_personnel(m, ex),
        _sec_market(m, ex),
        _sec_verdict(m, ex),
    ))


def _post_narrative(m, ex: dict) -> str:
    """赛后复盘：赛果、四维命中判定、实际进球与赛前预期的偏离。"""
    r = m.result
    if not r or not r.full_score:
        return ""
    ps: list[str] = []
    half = f"，半场 {_e(r.half_score)}" if r.half_score else ""
    ps.append(f"全场 {_e(r.full_score)}{half}。")

    dirs = m.forecasts_of("direction")
    if dirs and isinstance(r.direction_hit, bool):
        ps.append(
            f"赛前方向首选{_e(dirs[0].label)}，概率 {_pp(dirs[0].prob * 100)}，"
            f"{'命中' if r.direction_hit else '未中'}。"
        )

    head = ex.get("headline") or {}
    if head.get("score") and isinstance(r.score_hit, bool):
        ps.append(f"首选比分 {_e(head['score'])}，{'命中' if r.score_hit else '未中'}。")

    goals = m.forecasts_of("goals")
    if goals and isinstance(r.goals_hit, bool):
        ps.append(f"总进球首选 {_e(goals[0].label)}，{'命中' if r.goals_hit else '未中'}。")

    hf = m.forecasts_of("htft")
    if hf and isinstance(r.htft_hit, bool):
        ps.append(f"半全场首选{_e(hf[0].label)}，{'命中' if r.htft_hit else '未中'}。")

    lt = ex.get("lam_total")
    actual = None
    try:
        nums = [int(x) for x in str(r.full_score).replace(" ", "").split("-")[:2]]
        if len(nums) == 2:
            actual = nums[0] + nums[1]
    except (ValueError, TypeError):
        actual = None
    if isinstance(lt, (int, float)) and actual is not None:
        d = actual - lt
        word = "高于" if d > 0 else ("低于" if d < 0 else "持平于")
        ps.append(f"实际总进球 {actual}，{word}赛前预期 {lt:.2f} 球。")

    return _sec("赛后复盘", ps)


# ---------------------------------------------------------------- 战绩公示
def render_record(cfg: Config, data: dict) -> str:
    base = cfg.base_url.rstrip("/")
    cards = (
        f'<div class="stats-grid">'
        f'<div class="stat-card"><div class="stat-num">{_pct(data["dir_rate"])}</div>'
        f'<div class="stat-lbl">方向命中 {data["dir_hit"]}/{data["total"]}</div></div>'
        f'<div class="stat-card"><div class="stat-num">{_pct(data["score_rate"])}</div>'
        f'<div class="stat-lbl">比分命中 {data["score_hit"]}</div></div>'
        f'<div class="stat-card"><div class="stat-num">{_pct(data["goals_rate"])}</div>'
        f'<div class="stat-lbl">进球数命中 {data["goals_hit"]}</div></div>'
        f'<div class="stat-card"><div class="stat-num">{_signed(data["roi"], "%") if data["roi"] is not None else "—"}</div>'
        f'<div class="stat-lbl">胜负回报率 · 单注 · {data["roi_n"]} 场</div></div>'
        f'</div>'
    )

    conf_rows = "".join(
        f"<tr><td>{_e(r['conf'])}</td><td>{r['n']}</td><td>{r['hit']}</td>"
        f"<td>{_pct(r['rate'])}</td></tr>"
        for r in data["confs"]
    )

    league_rows = "".join(
        f"<tr><td>{_e(r['league'])}</td><td>{r['n']}</td><td>{r['hit']}</td>"
        f"<td>{_pct(r['rate'])}</td><td>{_signed(r['roi'], '%')}</td></tr>"
        for r in data["leagues"]
    )

    recent_rows = "".join(
        f"<tr><td>{_e(r['date'])}</td><td>{_e(r['league'])}</td>"
        f"<td>{_e(r['pair'])}</td>"
        f"<td>{_e(r['pick'])}<span class='sub'> {_pct(r['pick_prob'])}</span></td>"
        f"<td>{_e(r['score'])}</td>"
        f"<td>{'<b class=up>中</b>' if r['hit'] else '<span class=down>未中</span>'}</td></tr>"
        for r in data["recent"]
    )

    body = (
        f"<h1 class='page-h1'>{L.ICON_TARGET} 战绩公示</h1>"
        + cards
        + '<section class="ins-sec"><h2>信心档</h2><div class="tbl-wrap"><table>'
        '<thead><tr><th>信心</th><th>场次</th><th>命中</th><th>命中率</th></tr></thead>'
        f'<tbody>{conf_rows}</tbody></table></div></section>'
        + '<section class="ins-sec"><h2>联赛战绩</h2><div class="tbl-wrap"><table>'
        '<thead><tr><th>联赛</th><th>场次</th><th>命中</th><th>命中率</th><th>回报</th></tr></thead>'
        f'<tbody>{league_rows}</tbody></table></div></section>'
        + '<section class="ins-sec"><h2>近期逐场</h2><div class="tbl-wrap"><table class="history-table">'
        '<thead><tr><th>日期</th><th>联赛</th><th>对阵</th><th>首选</th><th>赛果</th><th>结果</th></tr></thead>'
        f'<tbody>{recent_rows}</tbody></table></div></section>'
    )
    return L.page(
        cfg, title="战绩公示",
        description="模型历史预测命中率与固定注额回报，按信心档与联赛统计",
        body=body, canonical=f"{base}/record.html", depth=0,
    )


# ---------------------------------------------------------------- 赔率异动
def render_alert(cfg: Config, data: dict) -> str:
    base = cfg.base_url.rstrip("/")

    def move_rows(rows: list[dict]) -> str:
        out = []
        for r in rows:
            ch = r["change"]
            cells = "".join(
                f"<td>{_signed(ch[i])}</td>" for i in range(3)
            )
            out.append(
                f"<tr><td>{_e(r['date'])}</td><td>{_e(r['league'])}</td>"
                f"<td>{_e(r['pair'])}</td>"
                f"<td>{'/'.join(_e(x) for x in r['first'])}</td>"
                f"<td>{'/'.join(_e(x) for x in r['last'])}</td>"
                f"{cells}<td>{r['n']}</td></tr>"
            )
        return "".join(out)

    def div_rows(rows: list[dict]) -> str:
        out = []
        for r in rows:
            m, k = r["model"], r["market"]
            out.append(
                f"<tr><td>{_e(r['date'])}</td><td>{_e(r['league'])}</td>"
                f"<td>{_e(r['pair'])}</td>"
                f"<td>{'/'.join(_e(x) for x in m)}</td>"
                f"<td>{'/'.join(_e(x) for x in k)}</td>"
                f"<td>{_e(r['edge_dir'])}</td><td>{_signed(r['edge'])}</td>"
                f"<td>{_pct(r['diff'])}</td></tr>"
            )
        return "".join(out)

    cards = (
        '<div class="stats-grid">'
        f'<div class="stat-card"><div class="stat-num">{data["move_total"]}</div>'
        '<div class="stat-lbl">赔率时序场次</div></div>'
        f'<div class="stat-card"><div class="stat-num">{data["diverge_total"]}</div>'
        '<div class="stat-lbl">模型分歧场次</div></div>'
        f'<div class="stat-card"><div class="stat-num">{_e(data["ticks_updated"] or "—")}</div>'
        '<div class="stat-lbl">时序更新</div></div>'
        '<div class="stat-card"><div class="stat-num">3</div>'
        '<div class="stat-lbl">采集时点</div></div>'
        '</div>'
    )

    body = (
        f"<h1 class='page-h1'>{L.ICON_TREND} 赔率异动</h1>"
        + cards
        + '<section class="ins-sec"><h2>初盘至临场变化</h2><div class="tbl-wrap"><table class="history-table">'
        '<thead><tr><th>日期</th><th>联赛</th><th>对阵</th><th>初盘</th><th>临场</th>'
        '<th>胜</th><th>平</th><th>负</th><th>时点</th></tr></thead>'
        f'<tbody>{move_rows(data["moves"])}</tbody></table></div></section>'
        + '<section class="ins-sec"><h2>模型与市场分歧</h2><div class="tbl-wrap"><table class="history-table">'
        '<thead><tr><th>日期</th><th>联赛</th><th>对阵</th><th>模型%</th><th>市场%</th>'
        '<th>价值方向</th><th>差值</th><th>平均偏离</th></tr></thead>'
        f'<tbody>{div_rows(data["diverges"])}</tbody></table></div></section>'
    )
    return L.page(
        cfg, title="赔率异动",
        description="初盘至临场赔率变化排行，模型概率与市场隐含概率分歧排行",
        body=body, canonical=f"{base}/alert.html", depth=0,
    )


# ---------------------------------------------------------------- 数据健康
def _health_status_cell(status: str) -> str:
    """数据源状态的语义色：正常=绿，缺失/异常=红，其余（滞后/陈旧）=橙。

    修正此前误用 up/down（涨跌色）导致“正常显示红色、故障显示绿色”的反转。
    """
    s = status or ""
    if s == "正常":
        cls = "src-st-ok"
    elif any(k in s for k in ("缺失", "异常", "失败", "超时", "过期", "错误", "无数据")):
        cls = "src-st-bad"
    else:
        cls = "src-st-warn"
    return f'<span class="{cls}">{_e(s)}</span>'


def render_health(cfg: Config, data: dict) -> str:
    base = cfg.base_url.rstrip("/")
    rows = "".join(
        f"<tr><td>{_e(r['label'])}</td><td>{_e(r['file'])}</td>"
        f"<td>{_e(r['detail'])}</td>"
        f"<td>{_e(r['mtime'])}</td>"
        f"<td>{_health_status_cell(r['status'])}</td></tr>"
        for r in data["rows"]
    )
    cards = (
        '<div class="stats-grid">'
        f'<div class="stat-card"><div class="stat-num">{data["days"]}</div>'
        '<div class="stat-lbl">交易日</div></div>'
        f'<div class="stat-card"><div class="stat-num">{data["total"]}</div>'
        '<div class="stat-lbl">比赛总数</div></div>'
        f'<div class="stat-card"><div class="stat-num">{data["done"]}</div>'
        '<div class="stat-lbl">完赛回填</div></div>'
        f'<div class="stat-card"><div class="stat-num">{sum(1 for r in data["rows"] if r["status"] == "正常")}/{len(data["rows"])}</div>'
        '<div class="stat-lbl">数据源正常</div></div>'
        '</div>'
    )
    body = (
        f"<h1 class='page-h1'>{L.ICON_ACTIVITY} 数据健康</h1>"
        + cards
        + '<section class="ins-sec"><h2>数据源</h2><div class="tbl-wrap"><table class="history-table">'
        '<thead><tr><th>数据源</th><th>文件</th><th>规模</th><th>更新</th><th>状态</th></tr></thead>'
        f'<tbody>{rows}</tbody></table></div></section>'
    )
    return L.page(
        cfg, title="数据健康",
        description="各数据源新鲜度、规模与完赛回填覆盖情况",
        body=body, canonical=f"{base}/health.html", depth=0,
    )


# ---------------------------------------------------------------- 赛前/赛后文章页
def _graph(cfg: Config, node: dict[str, Any]) -> dict[str, Any]:
    return {"@context": "https://schema.org", **node}


def article_jsonld(cfg: Config, m, url: str, title: str, desc: str) -> list[dict[str, Any]]:
    date_iso = (m.generated_at or m.kickoff or m.day)[:19]
    return [
        _graph(cfg, {
            "@type": ["Article", "AnalysisNewsArticle"], "@id": url, "url": url,
            "headline": title, "description": desc,
            "datePublished": date_iso, "dateModified": date_iso,
            "author": {"@type": "Organization", "name": cfg.author, "url": cfg.base_url},
            "publisher": {"@type": "Organization", "name": cfg.author, "url": cfg.base_url},
            "inLanguage": cfg.language,
        }),
        _graph(cfg, {
            "@type": "SportsEvent", "name": f"{m.home.name} vs {m.away.name}",
            "startDate": m.kickoff,
            "location": {"@type": "Place", "name": m.venue or "—"},
            "competition": m.competition or "",
            "homeTeam": {"@type": "SportsTeam", "name": m.home.name},
            "awayTeam": {"@type": "SportsTeam", "name": m.away.name},
        }),
    ]


def render_article(cfg: Config, m, board: dict | None = None) -> str:
    """单场赛前前瞻 / 赛后复盘文章页：正文判断句 + 支撑数据表。

    正文全部由已发布字段生成，赛前用 forecast/extras，赛后用回填赛果；
    没有对应字段就省略该句，不编造、不写解释性说明。
    """
    base = cfg.base_url.rstrip("/")
    ex = m.extras or {}
    r = m.result
    finished = bool(r and r.full_score)
    kind = "赛后复盘" if finished else "赛前前瞻"
    pair = f"{m.home.name} vs {m.away.name}"
    url = f"{base}/review/{m.match_id}.html"

    lead = m.main_pick or ""
    meta = " · ".join(x for x in (m.day, m.competition or "", m.code or "", m.kickoff) if x)
    pre = _pre_narrative(m, ex, board)
    post = _post_narrative(m, ex)

    # 赛果表
    result_html = ""
    if finished:
        result_html = (
            '<section class="ins-sec"><h2>赛果</h2><div class="tbl-wrap"><table>'
            '<thead><tr><th>全场</th><th>半场</th><th>方向</th><th>比分命中</th><th>进球命中</th><th>半全场</th></tr></thead>'
            f'<tbody><tr><td>{_e(r.full_score)}</td><td>{_e(r.half_score)}</td>'
            f'<td>{"中" if r.direction_hit else "未中"}</td>'
            f'<td>{"中" if r.score_hit else ("未中" if r.score_hit is False else "—")}</td>'
            f'<td>{"中" if r.goals_hit else ("未中" if r.goals_hit is False else "—")}</td>'
            f'<td>{"中" if r.htft_hit else ("未中" if r.htft_hit is False else "—")}</td>'
            '</tr></tbody></table></div></section>'
        )

    # 支撑数据表
    dirs = m.forecasts_of("direction")
    dir_cells = "".join(
        f"<tr><td>{_e(f.label)}</td><td>{_pct(round(f.prob * 100, 1))}</td><td>{f.rank}</td></tr>"
        for f in dirs
    )
    scores = m.forecasts_of("score")[:5]
    score_cells = "".join(
        f"<tr><td>{_e(f.label)}</td><td>{_pct(round(f.prob * 100, 1))}</td></tr>"
        for f in scores
    )
    spf = (ex.get("odds_full") or {}).get("spf") or {}
    mk = _implied(spf)
    odds_rows = "".join(
        f"<tr><td>{zh}</td><td>{_e(spf[k]) if spf.get(k) else '—'}</td>"
        f"<td>{_pp(mk[i]) if mk else '—'}</td></tr>"
        for i, (k, zh) in enumerate((("胜", "主胜"), ("平", "平"), ("负", "客胜")))
    )

    def table_sec(title: str, head: str, rows: str) -> str:
        if not rows:
            return ""
        return (
            f'<section class="ins-sec"><h2>{title}</h2><div class="tbl-wrap"><table>'
            f"<thead>{head}</thead><tbody>{rows}</tbody></table></div></section>"
        )

    head_line = f'<p class="art-lead">{_e(lead)}</p>' if lead else ""
    body = (
        L.page_title("review", f"{pair} {kind}")
        + f'<p class="art-meta">{_e(meta)}</p>'
        + head_line
        + (post if finished else "")
        + pre
        + result_html
        + table_sec("方向概率", '<tr><th>方向</th><th>概率</th><th>排序</th></tr>', dir_cells)
        + table_sec("比分概率", '<tr><th>比分</th><th>概率</th></tr>', score_cells)
        + table_sec("胜平负赔率与市场隐含",
                    '<tr><th>方向</th><th>赔率</th><th>市场隐含</th></tr>', odds_rows)
        + f'<section class="ins-sec"><a class="feat-item" href="../matches/{m.match_id}.html">'
        '<span class="feat-txt"><span class="feat-name">完整赛事分析</span>'
        '<span class="feat-go">查看 →</span></span></a></section>'
    )
    title = f"{pair} {kind} {m.day}"
    desc = f"{m.competition or ''} {pair} {kind}：{(lead + '。') if lead else ''}方向概率、比分概率、赔率与赛果"
    return L.page(
        cfg, title=title, description=desc, body=body,
        canonical=url, depth=1,
        jsonld=article_jsonld(cfg, m, url, title, desc),
    )


def render_review_index(cfg: Config, days: list[Day]) -> str:
    """文章索引：按日期倒序折叠列出全部赛前前瞻 / 赛后复盘，默认只展开最近一天。"""
    base = cfg.base_url.rstrip("/")
    ordered = sorted(days, key=lambda x: x.date, reverse=True)
    groups = []
    for i, d in enumerate(ordered):
        links = "".join(
            f'<a class="review-link" href="{_e(m.match_id)}.html">'
            f'{_e(m.code)} {_e(m.home.name)} vs {_e(m.away.name)}'
            f'{" · 复盘" if (m.result and m.result.full_score) else ""}</a>'
            for m in d.matches
        )
        cnt = len(d.matches)
        open_attr = " open" if i == 0 else ""
        groups.append(
            f'<details class="rev-day"{open_attr}>'
            f'<summary>{_e(d.date)}<span class="rev-cnt">{cnt} 篇</span></summary>'
            f'<div class="review-grid">{links}</div></details>'
        )
    n = sum(len(d.matches) for d in days)
    report_tabs = (
        '<nav aria-label="赛事报告" style="display:flex;gap:8px;margin:0 0 14px">'
        '<a href="../preview/" style="padding:7px 15px;border-radius:999px;background:#f3f4f6;color:#333;text-decoration:none">赛前前瞻</a>'
        '<a href="../review/" style="padding:7px 15px;border-radius:999px;background:#111;color:#fff;text-decoration:none">赛后复盘</a>'
        '</nav>'
    )
    body = (
        L.page_title("review", "赛事报告")
        + report_tabs
        + f'<div class="stat-card"><div class="stat-num">{n}</div><div class="stat-lbl">文章总数</div></div>'
        + "".join(groups)
    )
    return L.page(
        cfg, title="赛事报告", description="逐场赛前前瞻与赛后复盘，可索引的赛事文章列表",
        body=body, canonical=f"{base}/review/", depth=1,
    )


def build_feed(cfg: Config, days: list[Day], limit: int = 60) -> str:
    """RSS 2.0：最近已完赛文章，供订阅器消费。"""
    base = cfg.base_url.rstrip("/")
    items = []
    for d in sorted(days, key=lambda x: x.date, reverse=True):
        for m in d.matches:
            if not (m.result and m.result.full_score):
                continue
            url = f"{base}/review/{m.match_id}.html"
            title = f"{m.home.name} vs {m.away.name} {m.result.full_score} · {m.day}"
            desc = f"{m.competition or ''} {m.home.name} vs {m.away.name} 赛果 {m.result.full_score}"
            items.append(
                "<item>"
                f"<title>{_e(title)}</title><link>{_e(url)}</link>"
                f"<guid isPermaLink=\"true\">{_e(url)}</guid>"
                f"<pubDate>{_e(d.date)}</pubDate><description>{_e(desc)}</description>"
                "</item>"
            )
            if len(items) >= limit:
                break
        if len(items) >= limit:
            break
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0"><channel>'
        f"<title>{_e(cfg.site_name)} 赛事复盘</title>"
        f"<link>{_e(base)}/review/</link>"
        f"<description>{_e(cfg.site_name)} 赛前前瞻与赛后复盘</description>"
        + "".join(items)
        + "</channel></rss>\n"
    )
