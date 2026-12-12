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
    """单场赛前前瞻 / 赛后复盘文章页：客观数据呈现，不编造文字。"""
    base = cfg.base_url.rstrip("/")
    ex = m.extras or {}
    r = m.result
    finished = bool(r and r.full_score)
    kind = "赛后复盘" if finished else "赛前前瞻"
    pair = f"{m.home.name} vs {m.away.name}"
    url = f"{base}/review/{m.match_id}.html"

    # 方向概率
    dirs = [f for f in (m.forecasts or []) if f.kind == "direction"]
    dir_cells = "".join(
        f"<tr><td>{_e(f.label)}</td><td>{_pct(round(f.prob * 100, 1))}</td><td>{f.rank}</td></tr>"
        for f in dirs
    )
    # 比分概率
    scores = [f for f in (m.forecasts or []) if f.kind == "score"][:5]
    score_cells = "".join(
        f"<tr><td>{_e(f.label)}</td><td>{_pct(round(f.prob * 100, 1))}</td></tr>"
        for f in scores
    )
    # 赔率
    spf = (ex.get("odds_full") or {}).get("spf") or {}
    odds_cells = "".join(
        f"<td>{_e(spf[k]) if spf.get(k) else '—'}</td>" for k in ("胜", "平", "负")
    )
    # 赛果
    if finished:
        result_html = (
            '<section class="ins-sec"><h2>赛果</h2><div class="tbl-wrap"><table>'
            '<thead><tr><th>全场</th><th>半场</th><th>方向</th><th>比分命中</th><th>进球命中</th></tr></thead>'
            f'<tbody><tr><td>{_e(r.full_score)}</td><td>{_e(r.half_score)}</td>'
            f'<td>{"中" if r.direction_hit else "未中"}</td>'
            f'<td>{"中" if r.score_hit else ("未中" if r.score_hit is False else "—")}</td>'
            f'<td>{"中" if r.goals_hit else ("未中" if r.goals_hit is False else "—")}</td>'
            '</tr></tbody></table></div></section>'
        )
    else:
        result_html = ""

    body = (
        f"<h1 class='page-h1'>{L.ICON_DOC} {pair} {kind}</h1>"
        f'<div class="ins-sec"><div class="stat-card"><div class="stat-lbl">'
        f"{_e(m.day)} · {_e(m.competition or '—')} · {_e(m.kickoff)}"
        '</div></div></div>'
        + '<section class="ins-sec"><h2>方向概率</h2><div class="tbl-wrap"><table>'
        '<thead><tr><th>方向</th><th>概率</th><th>排序</th></tr></thead>'
        f'<tbody>{dir_cells}</tbody></table></div></section>'
        + '<section class="ins-sec"><h2>比分概率</h2><div class="tbl-wrap"><table>'
        '<thead><tr><th>比分</th><th>概率</th></tr></thead>'
        f'<tbody>{score_cells}</tbody></table></div></section>'
        + '<section class="ins-sec"><h2>赔率</h2><div class="tbl-wrap"><table>'
        '<thead><tr><th>胜</th><th>平</th><th>负</th></tr></thead>'
        f'<tbody><tr>{odds_cells}</tr></tbody></table></div></section>'
        + result_html
        + f'<section class="ins-sec"><a class="feat-item" href="../matches/{m.match_id}.html">'
        '<span class="feat-txt"><span class="feat-name">完整赛事分析</span>'
        '<span class="feat-go">查看 →</span></span></a></section>'
    )
    title = f"{pair} {kind} {m.day}"
    desc = f"{m.competition or ''} {pair} {kind}：方向概率、比分概率、赔率与赛果"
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
