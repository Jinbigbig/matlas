"""洞察页渲染：战绩公示 / 赔率异动 / 数据健康。

纯展示层，数据来自 insights.py 现算结果。所有百分比用 class="pct"，
不含解释性文字、括号补充或实现细节。
"""

from __future__ import annotations

import html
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


def _pre_narrative(m, ex: dict) -> str:
    """赛前正文：全部由已发布字段生成的判断句，不编造、无解释性说明。"""
    ps: list[str] = []
    dirs = m.forecasts_of("direction")
    top = dirs[0] if dirs else None
    ph, pd, pa = ex.get("prob_home"), ex.get("prob_draw"), ex.get("prob_away")
    if top and all(isinstance(x, (int, float)) for x in (ph, pd, pa)):
        ps.append(
            f"模型方向概率主胜 {_pp(ph)}、平 {_pp(pd)}、客胜 {_pp(pa)}，"
            f"首选{_e(top.label)}{_pp(top.prob * 100)}。"
        )

    lh, la, lt = ex.get("lam_home"), ex.get("lam_away"), ex.get("lam_total")
    if all(isinstance(x, (int, float)) for x in (lh, la, lt)):
        if abs(lh - la) < 0.15:
            side = "两队进攻期望接近"
        else:
            side = f'{"主队" if lh > la else "客队"}进攻期望更高'
        ps.append(
            f"预期进球主队 {_num(lh)}、客队 {_num(la)}，合计 {_num(lt)} 球；{side}。"
        )

    goals = m.forecasts_of("goals")
    if goals:
        g = goals[0]
        ps.append(f"总进球首选{_e(g.label)}{_pp(g.prob * 100)}。")

    head = ex.get("headline") or {}
    if head.get("score") and isinstance(head.get("prob"), (int, float)):
        ps.append(f"全场首选比分 {_e(head['score'])}{_pp(head['prob'])}。")

    half = ex.get("htft_half") or {}
    hf = m.forecasts_of("htft")
    if all(isinstance(half.get(k), (int, float)) for k in ("home", "draw", "away")):
        zh = {"home": "主", "draw": "平", "away": "客"}
        hk = max(("home", "draw", "away"), key=lambda k: half[k])
        ps.append(f"半场方向以{zh[hk]}居首{_pp(half[hk])}。")
    elif hf:
        ps.append(f"半全场首选{_e(hf[0].label)}{_pp(hf[0].prob * 100)}。")

    spf = (ex.get("odds_full") or {}).get("spf") or {}
    mk = _implied(spf)
    if mk and all(isinstance(x, (int, float)) for x in (ph, pd, pa)):
        md = (ph, pd, pa)
        edge_i = max(range(3), key=lambda i: md[i] - mk[i])
        name = ("主胜", "平", "客胜")[edge_i]
        gap = md[edge_i] - mk[edge_i]
        rel = "高于" if gap >= 0 else "低于"
        ps.append(
            f"市场去水隐含主胜 {_pp(mk[0])}、平 {_pp(mk[1])}、客胜 {_pp(mk[2])}；"
            f"模型在{name}上{rel}市场 {abs(gap):.1f} 个百分点。"
        )

    rq_odds, rq_ev = ex.get("rq_best_odds"), ex.get("rq_best_ev")
    if isinstance(rq_odds, (int, float)) and isinstance(rq_ev, (int, float)):
        ps.append(f"让球盘口最优赔率 {_num(rq_odds)}，对应回报系数 {_num(rq_ev)}。")

    up = ex.get("upset_prob")
    if isinstance(up, (int, float)):
        ps.append(f"冷门判定概率 {_pp(up)}，等级{_e(ex.get('upset_level') or '—')}。")

    dn = ex.get("data_n") or {}
    if isinstance(dn.get("home"), int) and isinstance(dn.get("away"), int):
        ps.append(f"建模样本主队 {dn['home']} 场、客队 {dn['away']} 场。")

    if not ps:
        return ""
    return '<section class="ins-sec"><h2>赛前解读</h2>' + "".join(
        f'<p class="art-p">{p}</p>' for p in ps
    ) + "</section>"


def _post_narrative(m, ex: dict) -> str:
    """赛后正文：命中判定与关键比分对照，全部来自已回填赛果。"""
    r = m.result
    if not r or not r.full_score:
        return ""
    ps: list[str] = []
    ps.append(f"全场 {_e(r.full_score)}" + (f'，半场 {_e(r.half_score)}' if r.half_score else "") + "。")

    dirs = m.forecasts_of("direction")
    top = dirs[0] if dirs else None
    ds = r.direction_hit
    if top:
        verdict = "命中" if ds else ("未中" if ds is False else "—")
        ps.append(f"赛前方向首选{_e(top.label)}{_pp(top.prob * 100)}，全场方向{verdict}。")

    head = ex.get("headline") or {}
    if head.get("score") and isinstance(r.score_hit, bool):
        ps.append(
            f"首选比分 {_e(head['score'])}，全场比分{_e(r.full_score)}，"
            f"比分{'命中' if r.score_hit else '未中'}。"
        )

    goals = m.forecasts_of("goals")
    if goals and isinstance(r.goals_hit, bool):
        ps.append(f"总进球首选{_e(goals[0].label)}，进球数{'命中' if r.goals_hit else '未中'}。")

    hf = m.forecasts_of("htft")
    if hf and isinstance(r.htft_hit, bool):
        ps.append(f"半全场首选{_e(hf[0].label)}，半全场{'命中' if r.htft_hit else '未中'}。")

    return '<section class="ins-sec"><h2>赛后复盘</h2>' + "".join(
        f'<p class="art-p">{p}</p>' for p in ps
    ) + "</section>"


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
        f'<div class="stat-lbl">固定注额回报 {data["roi_n"]} 场</div></div>'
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
def render_health(cfg: Config, data: dict) -> str:
    base = cfg.base_url.rstrip("/")
    rows = "".join(
        f"<tr><td>{_e(r['label'])}</td><td>{_e(r['file'])}</td>"
        f"<td>{_e(r['detail'])}</td>"
        f"<td>{_e(r['mtime'])}</td>"
        f"<td>{'<span class=up>' + _e(r['status']) + '</span>' if r['status'] == '正常' else '<span class=down>' + _e(r['status']) + '</span>'}</td></tr>"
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


def render_article(cfg: Config, m) -> str:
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
    pre = _pre_narrative(m, ex)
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
        f"<h1 class='page-h1'>{L.ICON_DOC} {pair} {kind}</h1>"
        f'<p class="art-meta">{_e(meta)}</p>'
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
    """文章索引：按日期倒序列出全部赛前前瞻 / 赛后复盘。"""
    base = cfg.base_url.rstrip("/")
    groups = []
    for d in sorted(days, key=lambda x: x.date, reverse=True):
        links = "".join(
            f'<a class="review-link" href="{_e(m.match_id)}.html">'
            f'{_e(m.code)} {_e(m.home.name)} vs {_e(m.away.name)}'
            f'{" · 复盘" if (m.result and m.result.full_score) else ""}</a>'
            for m in d.matches
        )
        groups.append(f'<section class="ins-sec"><h2>{_e(d.date)}</h2><div class="review-grid">{links}</div></section>')
    n = sum(len(d.matches) for d in days)
    body = (
        f"<h1 class='page-h1'>{L.ICON_DOC} 赛事文章</h1>"
        f'<div class="stat-card"><div class="stat-num">{n}</div><div class="stat-lbl">文章总数</div></div>'
        + "".join(groups)
    )
    return L.page(
        cfg, title="赛事文章", description="逐场赛前前瞻与赛后复盘，可索引的赛事文章列表",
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
