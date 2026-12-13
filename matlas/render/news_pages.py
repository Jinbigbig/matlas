"""新闻动态详情页：把红彩本场资讯流的每条标题做成可点开的站内页面。

红彩的资讯正文由 App 原生页（路由 117）提供，Web 侧没有对应的内容接口，
所以这里不编造正文：详情页给出该条资讯的全部真实元信息（标题 / 时间 /
评论数 / 配图 / 所属赛事），再挂上同一场比赛可核对的真实数据（重点关注、
伤停）与同场其他资讯，并提供「搜索原文」直达公开搜索。
"""

from __future__ import annotations

import re
import urllib.parse

from ..config import Config
from ..models import Day, Match
from . import layout as L
from . import pages as P
from .components import esc, crest_img, panel


_PCT_RE = re.compile(r"(\d+(?:\.\d+)?)%")


def _disp(t: object) -> str:
    """正文里的标题：百分比包进 pct，遵守站点红线。"""
    return _PCT_RE.sub(lambda m: f'<span class="pct">{m.group(1)}%</span>', esc(t))


def _plain(t: object) -> str:
    """<title> / meta 不能带标签：百分比用全角％呈现，避免裸百分比。"""
    return esc(t).replace("%", "％")


def news_slug(m: Match, n: dict) -> str:
    """详情页文件名：赛事 ID + 红彩 topicId，稳定且可回溯。"""
    return f"{m.match_id}-{n.get('id')}"


def _meta(m: Match, n: dict) -> str:
    when = str(n.get("time") or "").strip()
    cmt = n.get("comments")
    bits = [f"网易红彩 · {m.competition}" if m.competition else "网易红彩"]
    if when:
        bits.append(when)
    if isinstance(cmt, int):
        bits.append(f"{cmt}评论")
    return " · ".join(bits)


def _cover(n: dict) -> str:
    thumb = str(n.get("img") or "")
    if not thumb:
        return ""
    return (f'<div class="nw-cover"><img src="{esc(thumb)}?imageView&thumbnail=640y360'
            f'&quality=85" alt="" loading="lazy"></div>')


def _match_card(m: Match) -> str:
    url = f"../matches/{esc(m.match_id)}.html"
    when = str(m.kickoff or "")[:16].replace("T", " ")
    code = str(m.code or "")
    return (
        f'<a class="nw-match" href="{url}">'
        f'<span class="nw-match-l">{esc(m.competition)}'
        f'<b>{esc(code)}</b><i>{esc(when)}</i></span>'
        f'<span class="nw-match-r">'
        f'{crest_img(m.home, cls="crest", pre="../")}{esc(m.home.name)}'
        f'<em>VS</em>'
        f'{crest_img(m.away, cls="crest", pre="../")}{esc(m.away.name)}'
        f'</span><span class="nw-match-go">查看赛事 →</span></a>'
    )


def _focus(m: Match) -> str:
    ana = (m.extras or {}).get("hc_analyse") or {}
    blocks = ""
    for key, team in (("home", m.home), ("guest", m.away)):
        rows = ana.get(key) or []
        if not rows:
            continue
        lis = "".join(f"<li>{P._focus_line(str(x))}</li>" for x in rows)
        blocks += (f'<div class="fc-team"><h3>{crest_img(team, cls="crest", pre="../")}'
                   f'{esc(team.name)}</h3><ul>{lis}</ul></div>')
    return f'<div class="focus-list">{blocks}</div>' if blocks else ""


def _injuries(m: Match) -> str:
    if not m.injuries:
        return ""
    out = []
    for side, team in (("home", m.home), ("away", m.away)):
        names = [i.player for i in m.injuries if i.team == side]
        if not names:
            continue
        out.append(f'<p class="nw-inj"><b>{esc(team.name)}：</b>'
                   f'{esc("、".join(names))}</p>')
    return "".join(out)


def _others(m: Match, others: list[dict]) -> str:
    if not others:
        return ""
    rows = []
    for o in others:
        t = str(o.get("title") or "")
        when = str(o.get("time") or "")
        rows.append(
            f'<a class="nw-rel" href="{esc(news_slug(m, o))}.html">'
            f'<span class="nw-rel-t">{_disp(t)}</span><span class="nw-rel-m">{esc(when)}</span></a>')
    return f'<div class="nw-rels">{"".join(rows)}</div>'


def render_news_page(cfg: Config, m: Match, n: dict, others: list[dict]) -> str:
    title = str(n.get("title") or "").strip()
    slug = news_slug(m, n)
    base = cfg.base_url.rstrip("/")
    q = urllib.parse.quote(title)
    search = f"https://www.baidu.com/s?wd={q}"
    body = (
        '<div class="nw-page">'
        f'<div class="nw-top"><a href="../matches/{esc(m.match_id)}.html">← 返回赛事</a>'
        '<span>新闻动态</span></div>'
        '<article class="nw-art">'
        f'<h1 class="nw-h1">{_disp(title)}</h1>'
        f'<p class="nw-meta">{esc(_meta(m, n))}</p>'
        + _cover(n)
        + '<p class="nw-note">本条为网易红彩资讯流标题。正文由红彩 App 内页提供，'
          '本站只呈现标题与本场可核对的数据，不转载、不改写正文。</p>'
        f'<div class="nw-actions"><a class="nw-btn" href="{esc(search)}" '
        f'target="_blank" rel="noopener">搜索原文 ↗</a>'
        f'<a class="nw-btn ghost" href="../matches/{esc(m.match_id)}.html">赛事数据 →</a></div>'
        '</article>'
        + panel("关联赛事", _match_card(m))
        + panel("本场重点关注", _focus(m))
        + panel("本场伤停", _injuries(m))
        + panel("同场资讯", _others(m, others))
        + '</div>'
    )
    return L.page(cfg, title=_plain(title), description=_plain(f"{title}｜{m.home.name} vs {m.away.name}"),
                  body=body, canonical=f"{base}/news/{slug}.html", depth=1)


def render_news_index(cfg: Config, ordered: list[Day]) -> str:
    base = cfg.base_url.rstrip("/")
    groups = []
    n = 0
    for d in ordered:
        for m in d.matches:
            news = (m.extras or {}).get("hc_news") or []
            if not news:
                continue
            rows = []
            for x in news:
                rows.append(
                    f'<a class="nw-rel" href="{esc(news_slug(m, x))}.html">'
                    f'<span class="nw-rel-t">{_disp(x.get("title"))}</span>'
                    f'<span class="nw-rel-m">{esc(x.get("time") or "")}</span></a>')
                n += 1
            groups.append(
                f'<h4 class="rv-h4"><a href="../matches/{esc(m.match_id)}.html">'
                f'{esc(m.home.name)} VS {esc(m.away.name)}</a>（{len(news)}条）</h4>'
                + f'<div class="nw-rels">{"".join(rows)}</div>')
    body = (f"<h1 class='page-h1'>新闻动态</h1>"
            f'<p class="panel-hint">网易红彩本场资讯流，共 {n} 条 · {len(groups)} 场</p>'
            + "".join(groups)) if groups else \
           (f"<h1 class='page-h1'>新闻动态</h1><p class='panel-empty'>暂无资讯</p>")
    return L.page(cfg, title="新闻动态", description="网易红彩本场资讯流标题归档",
                  body=body, canonical=f"{base}/news/index.html", depth=1)


def write_all(cfg: Config, ordered: list[Day]) -> int:
    """生成全部资讯详情页 + 索引，返回写出文件数。"""
    n = 0
    for d in ordered:
        for m in d.matches:
            news = (m.extras or {}).get("hc_news") or []
            for x in news:
                others = [y for y in news if y is not x]
                L.write(cfg, f"news/{news_slug(m, x)}.html",
                        render_news_page(cfg, m, x, others))
                n += 1
    L.write(cfg, "news/index.html", render_news_index(cfg, ordered))
    return n + 1
