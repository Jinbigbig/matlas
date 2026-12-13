"""每日 AI 报告（preview/YYYY-MM-DD.html）：单日成页留档。

六个板块与 jinbet 报告一一对应，数据、口径、分类都取自同一份
`pred_snapshot.json` 与站内 extras，不另算一套：

    一、比赛总览          当日全部场次的方向/比分/进球/半全场首选与信心
    二、市场信心指数对比  模型三率与市场三率并排，看两者分歧
    三、逐场深度分析      积分排名 / 交锋 / 战绩 / 对比 / 进球时段 / 盘路 / 伤停 / 情报 / 让球
    四、预测汇总          4.1 胜负 · 4.2 比分 · 4.3 进球 · 4.4 让球 · 4.5 冷门 · 4.6 大比分
    五、联赛与杯赛形势    按赛事分组的名次与积分位置
    六、串关推荐          方向串关 / 比分串关组合与综合概率

末附前日验证：已结算场次的方向、比分首选与实际比分。
版式沿用站点既有组件（pv-* / bets-table / an-tbl），深浅色随主题切换。
"""

from __future__ import annotations

import re
from datetime import date as _date
from typing import Any

from ..models import Day, Match
from . import components as C
from . import layout as L


# ---------------------------------------------------------------- 小工具


def _p(x: Any, nd: int = 1) -> str:
    """百分比：一律走 pct 类（红线口径），无值出破折号。"""
    if x is None or x == "":
        return "—"
    try:
        return f'<span class="pct">{float(x):.{nd}f}%</span>'
    except (TypeError, ValueError):
        return "—"


def _f(x: Any, nd: int = 2) -> str:
    try:
        return f"{float(x):.{nd}f}"
    except (TypeError, ValueError):
        return "—"


_PCT_RE = re.compile(r"(\d+(?:\.\d+)?)%")


def _pctify(txt: str) -> str:
    """外部稿件里的百分数补上 pct 标记（红线：概率数字必须走 pct 类）。"""
    return _PCT_RE.sub(r'<span class="pct">\1%</span>', txt)


def _ex(m: Match) -> dict:
    return m.extras or {}


def _dir(m: Match):
    fs = m.forecasts_of("direction")
    return fs[0] if fs else None


def _code_key(m: Match) -> tuple[int, str]:
    """编号里的数字排序（周四002 → 2），无编号排最后。"""
    import re

    mm = re.search(r"(\d+)", m.code or "")
    return (int(mm.group(1)) if mm else 999, m.kickoff or "")


def _wd(ds: str) -> str:
    try:
        y, mo, dy = (int(x) for x in ds.split("-"))
        return "周" + "一二三四五六日"[_date(y, mo, dy).weekday()]
    except Exception:
        return ""


def _conf_cls(c: str) -> str:
    return {"high": "pv-c-high", "medium": "pv-c-medium",
            "low": "pv-c-low", "none": "pv-c-none"}.get(c, "pv-c-none")


def _conf_lab(c: str) -> str:
    return {"high": "高", "medium": "中", "low": "低", "none": "冷门"}.get(c, "未评级")


DIR_ODDS = {"主胜": "胜", "平": "平", "客胜": "负"}
UPSET_CLS = {"低": "tg-up", "中": "tg-split", "高": "tg-down", "": "tg-flat"}


def _match_link(m: Match) -> str:
    return (f'<a class="rp-vs" href="../matches/{m.match_id}.html">'
            f'<b>{C.esc(m.home.name)}</b><i>VS</i><b>{C.esc(m.away.name)}</b></a>')


def _odds_key(o: Any) -> float | None:
    try:
        v = float(o)
        return v if v > 1 else None
    except (TypeError, ValueError):
        return None


def _spf(m: Match) -> dict[str, float] | None:
    """胜平负赔率三档，缺一档即视为缺失。"""
    o = m.odds
    if not o:
        return None
    d = {"胜": o.home, "平": o.draw, "负": o.away}
    if not all(_odds_key(v) for v in d.values()):
        return None
    return {k: float(v) for k, v in d.items()}


def _implied(m: Match) -> dict[str, float] | None:
    """去水后的市场三率（百分数），与模型三率同量纲。"""
    spf = _spf(m)
    if not spf:
        return None
    inv = {k: 1.0 / v for k, v in spf.items()}
    tot = sum(inv.values())
    return {k: v / tot * 100 for k, v in inv.items()}


def _probs(m: Match) -> dict[str, float] | None:
    """模型三率（百分数），取自 extras 的概率字段。"""
    ex = _ex(m)
    h, d, a = ex.get("prob_home"), ex.get("prob_draw"), ex.get("prob_away")
    if h is None or d is None or a is None:
        fs = m.forecasts_of("direction")
        if len(fs) < 3:
            return None
        got = {f.label: f.prob * 100 for f in fs}
        h, d, a = got.get("主胜"), got.get("平"), got.get("客胜")
    if h is None or d is None or a is None:
        return None
    return {"胜": float(h), "平": float(d), "负": float(a)}


def _pick_of(p: dict[str, float]) -> tuple[str, float]:
    k = max(p, key=lambda x: p[x])
    return k, p[k]


# ---------------------------------------------------------------- 一、比赛总览


def _sec_overview(ms: list[Match]) -> str:
    rows = []
    for m in ms:
        cells = []
        for kind in ("direction", "score", "goals", "htft"):
            fs = m.forecasts_of(kind)
            cells.append(
                f'<span class="rp-lb">{C.esc(fs[0].label)}</span> <i>{_p(fs[0].prob * 100)}</i>'
                if fs else "—"
            )
        rows.append([
            f'<b>{C.esc(m.code)}</b><span class="pv-lg2">{C.esc(m.competition)}</span>',
            f'<span class="pv-tm">{C.esc((m.kickoff or "")[-5:] or "—")}</span>',
            _match_link(m),
            *cells,
            f'<span class="pv-conf {_conf_cls(m.confidence)}">{C.esc(_conf_lab(m.confidence))}</span>',
        ])
    return C.table(
        ["编号 · 赛事", "开赛", "对阵", "方向首选", "比分首选", "总进球", "半全场", "信心"],
        rows, cls="an-tbl rp-tbl",
    )


# ---------------------------------------------------------------- 二、市场信心指数


def _bar(p: dict[str, float]) -> str:
    """三段堆叠条：主 / 平 / 客。宽度用内联百分比（CSS 属性，非概率数字）。"""
    w = {k: max(0.0, min(100.0, v)) for k, v in p.items()}
    return (
        '<span class="rp-bar">'
        f'<i class="rp-b-h" style="width:{w["胜"]:.1f}%"></i>'
        f'<i class="rp-b-d" style="width:{w["平"]:.1f}%"></i>'
        f'<i class="rp-b-a" style="width:{w["负"]:.1f}%"></i>'
        "</span>"
    )


def _sec_confidence(ms: list[Match]) -> str:
    cards = []
    for m in ms:
        model = _probs(m)
        if not model:
            continue
        mk, mp = _pick_of(model)
        lb = {"胜": "主胜", "平": "平局", "负": "客胜"}[mk]
        lines = [
            f'<div class="rp-cf-row"><span class="rp-k">模型</span>{_bar(model)}'
            f'<span class="rp-v">主 {_p(model["胜"])} · 平 {_p(model["平"])} · 客 {_p(model["负"])}</span></div>'
        ]
        mkt = _implied(m)
        gap = ""
        if mkt:
            qk, qp = _pick_of(mkt)
            qlb = {"胜": "主胜", "平": "平局", "负": "客胜"}[qk]
            lines.append(
                f'<div class="rp-cf-row"><span class="rp-k">市场</span>{_bar(mkt)}'
                f'<span class="rp-v">主 {_p(mkt["胜"])} · 平 {_p(mkt["平"])} · 客 {_p(mkt["负"])}</span></div>'
            )
            gap = (f'<div class="rp-cf-note">模型首选 {C.esc(lb)} {_p(mp)}，'
                   f'市场首选 {C.esc(qlb)} {_p(qp)}，'
                   f'分歧 {_pp(mp - qp)}</div>')
        else:
            gap = f'<div class="rp-cf-note">模型首选 {C.esc(lb)} {_p(mp)}</div>'
        cards.append(
            '<div class="rp-cf">'
            f'<div class="rp-cf-h"><em>{C.esc(m.code)}</em>{_match_link(m)}'
            f'<span class="pv-conf {_conf_cls(m.confidence)}">{C.esc(_conf_lab(m.confidence))}</span></div>'
            + "".join(lines) + gap + "</div>"
        )
    if not cards:
        return ""
    legend = (
        '<div class="rp-legend">'
        '<span><i class="rp-b-h"></i>主胜</span>'
        '<span><i class="rp-b-d"></i>平局</span>'
        '<span><i class="rp-b-a"></i>客胜</span>'
        "</div>"
    )
    return _sec("二、市场信心指数对比", legend + '<div class="rp-cfs">' + "".join(cards) + "</div>")


def _pp(x: float) -> str:
    return f'<span class="pct">{x:+.1f}</span>pp' if abs(x) >= 0.05 else "0.0pp"


def _sec(title: str, body: str) -> str:
    return f'<h2 class="rp-h2">{C.esc(title)}</h2>{body}'


# ---------------------------------------------------------------- 三、逐场深度分析


def _blk(title: str, inner: str, hint: str = "") -> str:
    if not inner.strip():
        return ""
    h = f'<span class="rp-bh-hint">{C.esc(hint)}</span>' if hint else ""
    return f'<div class="rp-blk"><h4>{C.esc(title)}{h}</h4>{inner}</div>'


def _b_rank(m: Match) -> str:
    ex = _ex(m)
    rg = ex.get("hc_range") or {}
    rows = []
    if rg:
        pairs = [
            ("赛季排名", "home_total", "away_total"),
            ("积分", "home_total", "away_total"),
            ("已赛场次", "home_total", "away_total"),
            ("胜-平-负", "home_total", "away_total"),
            ("进球-失球", "home_total", "away_total"),
            ("净胜球", "home_total", "away_total"),
            ("同主客排名", "home", "away"),
            ("同主客战绩", "home", "away"),
            ("同主客积分", "home", "away"),
        ]
        for label, hk, ak in pairs:
            h, a = rg.get(hk) or {}, rg.get(ak) or {}
            if not h or not a:
                continue
            if label == "赛季排名":
                val = (f'{h.get("rank", "—")}', f'{a.get("rank", "—")}')
            elif label == "积分":
                val = (f'{h.get("pts", "—")}', f'{a.get("pts", "—")}')
            elif label == "已赛场次":
                val = (f'{h.get("n", "—")}', f'{a.get("n", "—")}')
            elif label in ("胜-平-负", "同主客场战绩"):
                val = (f'{h.get("w", 0)}-{h.get("d", 0)}-{h.get("l", 0)}',
                       f'{a.get("w", 0)}-{a.get("d", 0)}-{a.get("l", 0)}')
            elif label == "进球-失球":
                val = (f'{h.get("gf", "—")}-{h.get("ga", "—")}',
                       f'{a.get("gf", "—")}-{a.get("ga", "—")}')
            elif label == "净胜球":
                val = (_gd(h.get("gd")), _gd(a.get("gd")))
            else:
                val = (f'{h.get("pts", "—")} 分', f'{a.get("pts", "—")} 分')
            rows.append([label, *val])
        inner = C.table(["项目", C.esc(m.home.name), C.esc(m.away.name)], rows, cls="an-tbl rp-duo")
    else:
        inner = ""

    tbl = ex.get("table") or []
    if len(tbl) >= 8:
        names = {m.home.name, m.away.name}
        top = tbl[:6]
        extra = [r for r in tbl[6:] if r.get("name") in names]
        shown = top + extra
        body = []
        for r in shown:
            cls = ' class="rp-hl"' if r.get("name") in names else ""
            body.append(f'<tr{cls}><td>{r.get("rank", "")}</td><td class="c-t">{C.esc(r.get("name", ""))}</td>'
                        f'<td>{r.get("p", "—") if r.get("p") is not None else "—"}</td>'
                        f'<td>{r.get("pts", "—")}</td></tr>')
        inner += (
            '<div class="tw rp-tblwrap"><table class="an-tbl rp-tbl"><thead><tr>'
            f'<th>#</th><th>球队</th><th>场次</th><th>积分</th></tr></thead><tbody>'
            + "".join(body) + "</tbody></table></div>"
        )
    return _blk("积分排名", inner)


def _seq_span(seq: str) -> str:
    """把 WWDLW 序列画成彩块，左旧右新。"""
    if not seq:
        return ""
    cls = {"W": "tg-up", "D": "tg-flat", "L": "tg-down"}
    lab = {"W": "胜", "D": "平", "L": "负"}
    return ('<span class="rp-seq">' + "".join(
        f'<i class="{cls.get(ch, "tg-flat")}">{lab.get(ch, ch)}</i>' for ch in seq
    ) + "</span>")


def _b_h2h(m: Match) -> str:
    mt = _ex(m).get("hc_meeting") or {}
    side = mt.get("home") or {}
    if not side:
        return ""
    rows = []
    for key, label in (("home6", "主队主场近 6 次"), ("home12", "主队主场近 12 次"),
                       ("all6", "全部交锋近 6 次"), ("all12", "全部交锋近 12 次"),
                       ("lg6", "同联赛近 6 次")):
        rec = side.get(key) or {}
        if not rec.get("n"):
            continue
        rows.append([
            label,
            f'{rec.get("w", 0)}-{rec.get("d", 0)}-{rec.get("l", 0)}',
            _p(rec.get("win_rate")),
            f'{rec.get("gf", 0)}-{rec.get("ga", 0)}',
            _p(rec.get("big_rate")),
            _seq_span(rec.get("seq", "")),
        ])
    if not rows:
        return ""
    inner = C.table(["维度", "胜-平-负", "胜率", "进球-失球", "大球率", "走势"],
                    rows, cls="an-tbl rp-tbl")
    return _blk("历史交锋", inner, f"{m.home.name} 视角")


def _b_form(m: Match) -> str:
    ex = _ex(m)
    fn = ex.get("form_net") or {}
    rows = []
    for label, hk, ak, cap in (("近 7 场", "home_7", "away_7", 7),
                               ("同主客场", "home_home", "away_away", 5)):
        hs, as_ = (fn.get(hk) or [])[:cap], (fn.get(ak) or [])[:cap]
        if not hs and not as_:
            continue
        def desc(seq: list[dict]) -> tuple[str, str, str]:
            if not seq:
                return "—", "—", "—"
            w = d = l = 0
            gf = ga = 0
            s = ""
            for g in seq:
                a, b = int(g.get("gf") or 0), int(g.get("ga") or 0)
                gf += a
                ga += b
                if a > b:
                    w += 1
                    s += "W"
                elif a == b:
                    d += 1
                    s += "D"
                else:
                    l += 1
                    s += "L"
            n = len(seq)
            return (f'{w}-{d}-{l}', f'{gf / n:.2f}-{ga / n:.2f}', s)
        hw, hgd, hseq = desc(hs)
        aw, agd, aseq = desc(as_)
        rows.append([label, hw, hgd, _seq_span(hseq), aw, agd, _seq_span(aseq)])
    inner = ""
    if rows:
        inner += (
            '<div class="tw rp-tblwrap"><table class="an-tbl rp-tbl"><thead><tr>'
            f'<th rowspan="2">维度</th><th colspan="3">{C.esc(m.home.name)}</th>'
            f'<th colspan="3">{C.esc(m.away.name)}</th></tr>'
            '<tr><th>胜-平-负</th><th>场均进-失</th><th>走势</th>'
            '<th>胜-平-负</th><th>场均进-失</th><th>走势</th></tr></thead><tbody>'
            + "".join(f'<tr><td class="c-t">{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td>{r[3]}</td>'
                      f'<td>{r[4]}</td><td>{r[5]}</td><td>{r[6]}</td></tr>' for r in rows)
            + "</tbody></table></div>"
        )
    return _blk("近期战绩", inner)


STAT_FIELDS = [
    ("控球率", "possession", 0, "%"),
    ("射门", "shots", 2, ""),
    ("被射门", "shots_against", 2, ""),
    ("角球", "corners", 2, ""),
    ("犯规", "fouls", 2, ""),
    ("任意球", "freekicks", 2, ""),
    ("黄牌", "yellow", 2, ""),
    ("红牌", "red", 2, ""),
    ("进攻效率", "attack_eff", 2, ""),
    ("防守效率", "defense_eff", 2, ""),
]


def _b_stats(m: Match) -> str:
    st = _ex(m).get("hc_stats") or {}
    h, a = st.get("home") or {}, st.get("away") or {}
    if not h or not a:
        return ""
    rows = []
    for label, key, nd, unit in STAT_FIELDS:
        hv, av = h.get(key), a.get(key)
        if hv is None and av is None:
            continue
        def fmt(v):
            if v is None:
                return "—"
            txt = f"{float(v):.{nd}f}"
            return f'<span class="pct">{txt}%</span>' if unit else txt
        rows.append([label, fmt(hv), fmt(av)])
    if not rows:
        return ""
    return _blk("数据对比", C.table(["项目", C.esc(m.home.name), C.esc(m.away.name)],
                                    rows, cls="an-tbl rp-duo"))


def _b_goaltime(m: Match) -> str:
    gd = _ex(m).get("hc_goal_dist") or {}
    h, a = gd.get("home") or {}, gd.get("away") or {}
    hs, hc = h.get("scored") or [], h.get("conceded") or []
    as_, ac = a.get("scored") or [], a.get("conceded") or []
    if not (hs or as_):
        return ""
    rows = []
    for i in range(6):
        def seg(lst):
            return lst[i] if i < len(lst) else {}
        s0 = seg(hs)
        label = f'{s0.get("from", "")}–{s0.get("to", "")} 分钟' if s0 else f"第 {i + 1} 段"
        rows.append([
            label,
            _p(seg(hs).get("pct")),
            _p(seg(hc).get("pct")),
            _p(seg(as_).get("pct")),
            _p(seg(ac).get("pct")),
        ])
    # 峰值段：主队进球占比最高的时段
    peak = ""
    if hs:
        idx = max(range(len(hs)), key=lambda i: (hs[i].get("pct") or 0))
        peak = (f'{m.home.name} 进球高峰 {hs[idx].get("from")}–{hs[idx].get("to")} 分钟'
                f'（{hs[idx].get("pct")}%，{hs[idx].get("n")} 球）')
    inner = (
        '<div class="tw rp-tblwrap"><table class="an-tbl rp-tbl"><thead><tr>'
        '<th>时段</th>'
        f'<th>{C.esc(m.home.name)} 进球</th><th>{C.esc(m.home.name)} 失球</th>'
        f'<th>{C.esc(m.away.name)} 进球</th><th>{C.esc(m.away.name)} 失球</th>'
        '</tr></thead><tbody>'
        + "".join(f'<tr><td class="c-t">{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td>'
                  f'<td>{r[3]}</td><td>{r[4]}</td></tr>' for r in rows)
        + "</tbody></table></div>"
    )
    return _blk("进球时段", inner + (f'<p class="rp-line">{C.esc(peak)}</p>' if peak else ""))


def _b_dish(m: Match) -> str:
    dish = _ex(m).get("hc_dish") or {}
    h, a = dish.get("home") or {}, dish.get("away") or {}
    if not h or not a:
        return ""
    keys = [("home6", "近 6 场"), ("home12", "近 12 场"),
            ("home_lg6", "同主客场近 6 场"), ("lg6", "同联赛近 6 场")]
    rows = []
    for key, label in keys:
        hr, ar = h.get(key) or {}, a.get(key) or {}
        if not hr.get("n") and not ar.get("n"):
            continue
        rows.append([
            label,
            _p(hr.get("plate_rate")),
            _p(ar.get("plate_rate")),
            _p(hr.get("big_rate")),
            _p(ar.get("big_rate")),
            f'{hr.get("gf", 0)}-{hr.get("ga", 0)}',
            f'{ar.get("gf", 0)}-{ar.get("ga", 0)}',
        ])
    if not rows:
        return ""
    inner = (
        '<div class="tw rp-tblwrap"><table class="an-tbl rp-tbl"><thead><tr>'
        f'<th rowspan="2">维度</th><th colspan="3">{C.esc(m.home.name)}</th>'
        f'<th colspan="3">{C.esc(m.away.name)}</th></tr>'
        '<tr><th>赢盘率</th><th>大球率</th><th>进球-失球</th>'
        '<th>赢盘率</th><th>大球率</th><th>进球-失球</th></tr></thead><tbody>'
        + "".join(
            f'<tr><td class="c-t">{r[0]}</td><td>{r[1]}</td><td>{r[3]}</td><td>{r[5]}</td>'
            f'<td>{r[2]}</td><td>{r[4]}</td><td>{r[6]}</td></tr>' for r in rows)
        + "</tbody></table></div>"
    )
    return _blk("盘路走势", inner)


def _b_injury(m: Match) -> str:
    inj = _ex(m).get("injuries") or {}
    if not inj:
        return ""
    parts = []
    for side, team in (("home", m.home.name), ("away", m.away.name)):
        rec = inj.get(side) or {}
        groups = [("缺阵", rec.get("out") or []),
                  ("存疑", rec.get("doubtful") or []),
                  ("停赛", rec.get("suspended") or [])]
        lines = []
        for label, ppl in groups:
            if not ppl:
                continue
            names = "、".join(
                f'{p.get("name", "")}（{p.get("reason", "")}）'.replace("（）", "")
                for p in ppl
            )
            lines.append(f'<span class="rp-inj-k">{label}</span>{C.esc(names)}')
        if lines:
            parts.append(
                f'<div class="rp-inj"><b>{C.esc(team)}</b>'
                + "".join(f'<div class="rp-inj-r">{x}</div>' for x in lines) + "</div>"
            )
    if not parts:
        return ""
    return _blk("伤停与缺阵", '<div class="rp-injs">' + "".join(parts) + "</div>")


def _b_intel(m: Match) -> str:
    intel = _ex(m).get("intel") or []
    if not isinstance(intel, list) or not intel:
        return ""
    items = []
    for it in intel[:4]:
        title = str(it.get("title") or "")
        src = str(it.get("source") or "")
        url = str(it.get("url") or "")
        text = str(it.get("text") or "")
        if not title:
            continue
        head = (f'<a href="{C.esc(url)}" target="_blank" rel="noopener">{C.esc(title)}</a>'
                if url else C.esc(title))
        items.append(
            f'<div class="rp-intel-item"><div class="rp-intel-t">{head}'
            f' <span class="rp-intel-s">{C.esc(src)}</span></div>'
            + (f'<div class="rp-intel-p">{_pctify(C.esc(text[:110]))}</div>' if text else "")
            + "</div>"
        )
    if not items:
        return ""
    return _blk("赛前情报", "".join(items))


def _b_rq(m: Match) -> str:
    ex = _ex(m)
    rq = ex.get("rq") or {}
    if rq:
        mar, mod, cal = rq.get("market") or {}, rq.get("model") or {}, rq.get("calibrated") or {}
        ev = rq.get("ev") or {}
        rows = []
        for k, label in (("W", "让球胜"), ("D", "让球平"), ("L", "让球负")):
            if k not in cal and k not in mar:
                continue
            rows.append([
                label,
                _p(mar.get(k)),
                _p(mod.get(k)),
                _p(cal.get(k)),
                _f(ev.get(k)),
            ])
        if not rows:
            return ""
        best = rq.get("best") or {}
        inner = C.table(["选项", "市场", "模型", "综合", "EV"], rows, cls="an-tbl rp-tbl")
        bits = []
        if best.get("pick"):
            bits.append(f'首选 {C.esc(best.get("pick"))}')
        if best.get("odds"):
            bits.append(f'赔率 {_f(best.get("odds"))}')
        if best.get("prob") is not None:
            bits.append(f'概率 {_p(best.get("prob"))}')
        if rq.get("div_pp") is not None:
            bits.append(f'市场分歧 {_pp(float(rq["div_pp"]))}')
        if rq.get("conf"):
            bits.append(f'可信度 {C.esc(rq["conf"])}')
        inner += f'<p class="rp-line">{" · ".join(bits)}</p>' if bits else ""
        return _blk("让球盘偏差", inner, f'让球 {rq.get("handicap", "")}')
    # 旧快照只有 best 三字段
    pick, odds, ev = ex.get("rq_best_pick"), ex.get("rq_best_odds"), ex.get("rq_best_ev")
    if not pick:
        return ""
    return _blk("让球盘偏差",
                f'<p class="rp-line">首选 {C.esc(pick)} · 赔率 {_f(odds)} · EV {_f(ev)}</p>')


def _sec_detail(ms: list[Match]) -> str:
    cards = []
    for m in ms:
        fs = {k: (m.forecasts_of(k) or [None])[0]
              for k in ("direction", "score", "goals", "htft")}
        kv = []
        for k, label in (("direction", "方向"), ("score", "比分"), ("goals", "总进球"), ("htft", "半全场")):
            f = fs[k]
            if f:
                kv.append(f'<span class="rp-kv"><i>{label}</i>{C.esc(f.label)} {_p(f.prob * 100)}</span>')
        blocks = "".join([
            _b_rank(m), _b_h2h(m), _b_form(m), _b_stats(m),
            _b_goaltime(m), _b_dish(m), _b_injury(m), _b_intel(m), _b_rq(m),
        ])
        picks = _ex(m).get("quad_top") or {}
        quad = ""
        if picks:
            lab = {"home": "主胜", "draw": "平局", "away": "客胜"}
            items = []
            for k in ("home", "draw", "away"):
                q = picks.get(k) or {}
                if q.get("score"):
                    items.append(f'<span class="rp-kv"><i>{lab[k]}</i>'
                                 f'{C.esc(str(q["score"]).replace(":", "-"))} {_p(q.get("prob"))}</span>')
            if items:
                quad = '<div class="rp-quad">' + "".join(items) + "</div>"
        n_blocks = sum(1 for b in blocks.split('<div class="rp-blk">') if b.strip())
        fold = ""
        if blocks:
            fold = (
                '<details class="rp-fold">'
                f'<summary>完整分析 <i>{n_blocks} 项 · 排名 / 交锋 / 战绩 / 对比 / 进球时段 / 盘路 / 伤停 / 情报 / 让球</i></summary>'
                f'<div class="rp-blks">{blocks}</div></details>'
            )
        cards.append(
            f'<div class="rp-m" id="m-{C.esc(m.match_id)}">'
            '<div class="rp-m-h">'
            f'<em>{C.esc(m.code)}</em><span>{C.esc(m.competition)}</span>'
            f'<span class="rp-m-tm">{(m.kickoff or "")[-5:] or ""}</span>'
            f'<span class="pv-conf {_conf_cls(m.confidence)}">{C.esc(_conf_lab(m.confidence))}</span>'
            f'<a class="rp-more" href="../matches/{m.match_id}.html">单场页 →</a>'
            "</div>"
            f'<div class="rp-m-vs">{_match_link(m)}{quad}</div>'
            + (f'<div class="rp-kvs">{"".join(kv)}</div>' if kv else "")
            + fold + "</div>"
        )
    if not cards:
        return ""
    return _sec("三、逐场深度分析", "".join(cards))


# ---------------------------------------------------------------- 四、预测汇总


def _gd(v: Any) -> str:
    """净胜球带符号；缺值出破折号。"""
    if v is None:
        return "—"
    try:
        return f"{int(v):+d}"
    except (TypeError, ValueError):
        return "—"


def _sub(title: str, headers: list[str], rows: list[list[str]], hint: str = "") -> str:
    if not rows:
        return ""
    head = f'<h3 class="rp-h3">{C.esc(title)}</h3>' if title else ""
    return (
        head
        + (f'<p class="rp-sub">{C.esc(hint)}</p>' if hint else "")
        + C.table(headers, rows, cls="an-tbl rp-tbl")
    )


def _sec_tables(ms: list[Match]) -> str:
    # 4.1 胜负
    rows = []
    for m in ms:
        p = _probs(m)
        if not p:
            continue
        k, v = _pick_of(p)
        lab = {"胜": "主胜", "平": "平局", "负": "客胜"}[k]
        rows.append([f'<b>{C.esc(m.code)}</b>', _match_link(m),
                     _p(p["胜"]), _p(p["平"]), _p(p["负"]),
                     f'<span class="rp-lb">{C.esc(lab)}</span> {_p(v)}'])
    t41 = _sub("4.1 胜负预测", ["编号", "对阵", "主胜", "平局", "客胜", "首选"], rows)

    # 4.2 比分
    rows = []
    for m in ms:
        fs = m.forecasts_of("score")
        if not fs:
            continue
        top3 = fs[:3]
        covered = sum(f.prob for f in top3) * 100
        lab = [str(f.label).replace("-", "-") for f in top3]
        rows.append([
            f'<b>{C.esc(m.code)}</b>', _match_link(m),
            f'<span class="rp-lb">{C.esc(lab[0])}</span> {_p(top3[0].prob * 100)}',
            C.esc(lab[1]) if len(lab) > 1 else "—",
            C.esc(lab[2]) if len(lab) > 2 else "—",
            _p(covered),
        ])
    t42 = _sub("4.2 比分预测", ["编号", "对阵", "首选", "次选", "三选", "前三合计"], rows)

    # 4.3 进球数
    rows = []
    for m in ms:
        gs = m.forecasts_of("goals")
        if not gs:
            continue
        lam = _ex(m).get("lam_total")
        rows.append([
            f'<b>{C.esc(m.code)}</b>', _match_link(m),
            _f(lam),
            f'<span class="rp-lb">{C.esc(gs[0].label)}</span> {_p(gs[0].prob * 100)}',
            f'<span class="rp-lb">{C.esc(gs[1].label)}</span> {_p(gs[1].prob * 100)}' if len(gs) > 1 else "—",
            f'<span class="rp-lb">{C.esc(gs[2].label)}</span> {_p(gs[2].prob * 100)}' if len(gs) > 2 else "—",
        ])
    t43 = _sub("4.3 进球数预测", ["编号", "对阵", "总进球均值", "首选", "次选", "三选"], rows)

    # 4.4 让球盘偏差
    pairs = []
    for m in ms:
        rq = _ex(m).get("rq") or {}
        if not rq:
            continue
        b = rq.get("best") or {}
        cal = (rq.get("calibrated") or {}).get(b.get("key") or "")
        prob = cal if cal is not None else b.get("prob")
        row = [
            f'<b>{C.esc(m.code)}</b>', _match_link(m),
            C.esc(str(rq.get("handicap") or "")),
            C.esc(str(b.get("pick") or "—")),
            _f(b.get("odds")),
            _p(prob),
            _f(b.get("ev")),
            _pp(float(rq["div_pp"])) if rq.get("div_pp") is not None else "—",
            C.esc(str(rq.get("conf") or "—")),
        ]
        pairs.append((float(prob) if prob is not None else -1.0, row))
    pairs.sort(key=lambda x: -x[0])
    t44 = _sub("4.4 让球盘偏差清单", ["编号", "对阵", "让球", "首选", "赔率", "概率", "EV", "分歧", "可信度"],
               [r for _, r in pairs])

    # 4.5 冷门风险
    rows = []
    for m in ms:
        u = _ex(m).get("upset") or {}
        if not u:
            continue
        rows.append([
            f'<b>{C.esc(m.code)}</b>', _match_link(m),
            f'<span class="tg {UPSET_CLS.get(str(u.get("level") or ""), "tg-flat")}">'
            f'{C.esc(str(u.get("level") or "—"))}</span>',
            _p(u.get("prob")),
            f'<span class="rp-lb">{C.esc(str(u.get("market_top") or "—"))}</span> {_p(u.get("market_top_prob"))}',
            _pp(float(u["div_pp"])) if u.get("div_pp") is not None else "—",
            _f(u.get("abs_handicap"), 0),
            _f(u.get("lam_sum")),
            _f(u.get("entropy"), 3),
        ])
    t45 = _sub("4.5 冷门风险明细", ["编号", "对阵", "风险", "冷门概率", "市场首选", "分歧",
                                    "让球绝对值", "总进球均值", "市场熵"], rows)

    # 4.6 大比分观察
    rows = []
    for m in ms:
        b = _ex(m).get("big") or {}
        if not b:
            continue
        rows.append([
            f'<b>{C.esc(m.code)}</b>', _match_link(m),
            _p(b.get("market6")),
            _p(b.get("cal6")),
            _p(b.get("cal7")),
            _f(b.get("odd6"), 1),
            _f(b.get("odd7"), 1),
            f'<span class="tg {UPSET_CLS.get(str(b.get("level") or ""), "tg-flat")}">'
            f'{C.esc(str(b.get("level") or "—"))}</span>',
        ])
    t46 = _sub("4.6 大比分观察", ["编号", "对阵", "市场 6+", "模型 6+", "模型 7+",
                                  "6 档赔率", "7+ 档赔率", "等级"], rows)

    body = t41 + t42 + t43 + t44 + t45 + t46
    if not body:
        return ""
    return _sec("四、预测汇总", body)


# ---------------------------------------------------------------- 五、联赛形势


def _sec_league(ms: list[Match]) -> str:
    """按赛事分组，给两队在本赛事的名次与积分位置（同场同源，不混多个榜单）。"""
    groups: dict[str, list[Match]] = {}
    for m in ms:
        groups.setdefault(m.competition or "其他", []).append(m)
    blocks = []
    for lg, ms_lg in groups.items():
        rows = []
        for m in ms_lg:
            rg = _ex(m).get("hc_range") or {}
            h, a = rg.get("home_total") or {}, rg.get("away_total") or {}
            if not (h.get("rank") and a.get("rank")):
                continue
            hh, aa = rg.get("home") or {}, rg.get("away") or {}
            rows.append([
                f'<b>{C.esc(m.code)}</b>', _match_link(m),
                f'第 {h.get("rank")}（{h.get("pts", "—")} 分，净胜 {_gd(h.get("gd"))}）',
                f'第 {a.get("rank")}（{a.get("pts", "—")} 分，净胜 {_gd(a.get("gd"))}）',
                f'{hh.get("rank", "—")} / {aa.get("rank", "—")}',
                f'{_f(h.get("gf"), 0)}-{_f(h.get("ga"), 0)} / {_f(a.get("gf"), 0)}-{_f(a.get("ga"), 0)}',
            ])
        if not rows:
            continue
        inner = C.table(
            ["编号", "对阵", "主队榜位", "客队榜位", "同主客名次", "进球-失球"],
            rows, cls="an-tbl rp-tbl")
        blocks.append(
            f'<div class="rp-lg"><h3 class="rp-h3">{C.esc(lg)}'
            f'<i>{len(ms_lg)} 场</i></h3>{inner}</div>'
        )
    if not blocks:
        return ""
    return _sec("五、联赛与杯赛形势", "".join(blocks))


# ---------------------------------------------------------------- 六、串关推荐


def _conf_rank(m: Match) -> int:
    return {"high": 0, "medium": 1, "low": 2, "none": 3}.get(m.confidence, 3)


def _parlay_pool(ms: list[Match]) -> list[Match]:
    pool = []
    for m in ms:
        d = _dir(m)
        if not d:
            continue
        lvl = str((_ex(m).get("upset") or {}).get("level") or _ex(m).get("upset_level") or "")
        if lvl == "高":
            continue
        pool.append(m)
    pool.sort(key=lambda m: (_conf_rank(m), -((_dir(m).prob) if _dir(m) else 0)))
    return pool


def _sec_parlay(ms: list[Match]) -> str:
    n = len(ms)
    legs = 3 if n >= 15 else 2
    groups = min(3, max(2, n // 8)) if n >= 4 else 1

    def chunk(pool: list[Match]) -> list[list[Match]]:
        out = []
        for i in range(groups):
            got = pool[i * legs:(i + 1) * legs]
            if len(got) >= 2:
                out.append(got)
        return out

    dir_pool = _parlay_pool(ms)
    dir_rows = []
    for idx, legs_ms in enumerate(chunk(dir_pool)):
        odds, prob, labels = 1.0, 1.0, []
        ok_odds = True
        for m in legs_ms:
            d = _dir(m)
            labels.append(f'[{C.esc(m.code)}]{C.esc(m.home.name)} vs {C.esc(m.away.name)} {C.esc(d.label)}')
            prob *= d.prob
            spf = _spf(m)
            o = spf.get(DIR_ODDS.get(d.label, "胜")) if spf else None
            if o:
                odds *= o
            else:
                ok_odds = False
        dir_rows.append([
            f'<b>方向串关 {"ABCD"[idx]}</b><br><span class="rp-sub">{len(legs_ms)} 串 1</span>',
            " × ".join(labels),
            _f(odds) if ok_odds else "—",
            _p(prob * 100, 2),
            C.esc(_conf_lab(min(legs_ms, key=_conf_rank).confidence)),
        ])
    dir_html = _sub("方向串关推荐", ["类型", "组合", "组合赔率", "综合概率", "最低信心"], dir_rows)

    score_rows = []
    score_pool = [m for m in ms if m.forecasts_of("score")]
    score_pool.sort(key=lambda m: (_conf_rank(m),
                                   -((m.forecasts_of("score")[0].prob) if m.forecasts_of("score") else 0)))
    for idx, legs_ms in enumerate(chunk(score_pool)):
        prob, labels = 1.0, []
        odds, ok_odds = 1.0, True
        for m in legs_ms:
            f = m.forecasts_of("score")[0]
            labels.append(f'[{C.esc(m.code)}]{C.esc(m.home.name)} vs {C.esc(m.away.name)} {C.esc(f.label)}')
            prob *= f.prob
            of = _ex(m).get("odds_full") or {}
            o = (of.get("score") or {}).get(str(f.label))
            o = _odds_key(o)
            if o:
                odds *= o
            else:
                ok_odds = False
        score_rows.append([
            f'<b>比分串关 {"ABCD"[idx]}</b><br><span class="rp-sub">{len(legs_ms)} 串 1</span>',
            " × ".join(labels),
            _f(odds) if ok_odds else "—",
            _p(prob * 100, 2),
            C.esc(_conf_lab(min(legs_ms, key=_conf_rank).confidence)),
        ])
    score_html = _sub("比分串关推荐", ["类型", "组合", "组合赔率", "综合概率", "最低信心"], score_rows)

    body = dir_html + score_html
    if not body:
        return ""
    return _sec("六、串关推荐", body)


# ---------------------------------------------------------------- 前日验证


def _sec_review(prev: Day | None) -> str:
    if not prev:
        return ""
    rows = []
    pms = sorted(prev.matches, key=_code_key)
    for m in pms:
        r = m.result
        if not (r and r.full_score):
            continue
        d = _dir(m)
        s = (m.forecasts_of("score") or [None])[0]
        def mark(x):
            if x is None:
                return ""
            return ' <b class="hit-y">✓</b>' if x else ' <b class="hit-n">✗</b>'
        rows.append([
            f'<b>{C.esc(m.code)}</b>', _match_link(m),
            f'<span class="rp-lb">{C.esc(d.label) if d else "—"}</span>{mark(r.direction_hit)}',
            f'<span class="rp-lb">{C.esc(s.label) if s else "—"}</span>{mark(r.score_hit)}',
            f'<span class="pv-act">{C.esc(r.full_score)}</span>',
        ])
    if not rows:
        return ""
    done = sum(1 for m in pms if m.result and m.result.full_score)
    hit = sum(1 for m in pms if m.result and m.result.direction_hit)
    hit_s = sum(1 for m in pms if m.result and m.result.score_hit)
    hint = f'{prev.date} 已结算 {done} 场 · 方向命中 {hit} 场 · 比分命中 {hit_s} 场'
    return _sec("前日验证", _sub("", ["编号", "对阵", "方向首选", "比分首选", "实际比分"],
                                 rows, hint))


# ---------------------------------------------------------------- 页面


def render_report_day(cfg, d: Day, prev: Day | None = None) -> str:
    """单日 AI 报告页：六大板块 + 前日验证。"""
    base = cfg.base_url.rstrip("/")
    ms = sorted(d.matches, key=_code_key)
    n = len(ms)
    lgs = sorted({m.competition for m in ms if m.competition})

    lg_txt = "、".join(lgs[:5]) + ("等" if len(lgs) > 5 else "")
    head = (
        '<a class="pv-back" href="index.html">← 返回报告列表</a>'
        '<div class="pv-head">'
        f'<span class="pv-w">{C.esc(_wd(d.date))}</span>'
        f'<span>{C.esc(d.date)}</span>'
        f'<span>{n} 场比赛 · {len(lgs)} 项赛事</span>'
        f'<span>{C.esc(lg_txt)}</span>'
        "</div>"
    )
    body = (
        f"<h1 class='page-h1'>{L.ICON_ARCHIVE} {C.esc(d.date)} AI 报告</h1>"
        + head
        + _sec("一、比赛总览", _sec_overview(ms))
        + _sec_confidence(ms)
        + _sec_detail(ms)
        + _sec_tables(ms)
        + _sec_league(ms)
        + _sec_parlay(ms)
        + _sec_review(prev)
    )
    return L.page(
        cfg, title=f"{d.date} AI 报告",
        description=f"{d.date} 竞彩赛事 AI 报告：{n} 场方向、比分、总进球与半全场首选，"
                    "含市场分歧、让球偏差、冷门风险与串关组合",
        body=body, canonical=f"{base}/preview/{d.date}.html", depth=1,
    )
