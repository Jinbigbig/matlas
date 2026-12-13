"""新增分析页渲染。

指标筛选、趋势共振、小众精选、策略回测、Elo 评级、联赛横比。
六个页面全部读 analytics 现算结果，不带解释性文字，概率一律走 pct 标签。
"""

from __future__ import annotations

import html
from typing import Any

from .. import analytics as A
from ..config import Config
from . import layout as L


# ---------------------------------------------------------------- 小工具


def _e(v: Any) -> str:
    return html.escape(str(v if v is not None else ""))


def _f(v: Any, nd: int = 1) -> str:
    if v is None or v == "":
        return "—"
    try:
        return f"{float(v):.{nd}f}"
    except (TypeError, ValueError):
        return _e(v)


def _pct(v: Any, nd: int = 1, cls: str = "") -> str:
    """概率必须走这里：包一层 class="pct" 的标签。"""
    if v is None:
        return "—"
    try:
        n = float(v)
    except (TypeError, ValueError):
        return "—"
    c = "pct" + (f" {cls}" if cls else "")
    return f'<span class="{c}">{n:.{nd}f}%</span>'


def _signed(v: Any, nd: int = 1, suffix: str = "") -> str:
    """涨红跌绿：金融页口径。"""
    if v is None:
        return "—"
    try:
        n = float(v)
    except (TypeError, ValueError):
        return "—"
    cls = "pct up" if n > 0 else ("pct down" if n < 0 else "pct")
    sign = "+" if n > 0 else ""
    return f'<span class="{cls}">{sign}{n:.{nd}f}{suffix}</span>'


def _seq(seq: list[str]) -> str:
    """近况序列：W/D/L 小方块。"""
    if not seq:
        return "—"
    return "".join(
        f'<b class="sq sq-{x.lower()}">{x}</b>' for x in seq
    )


def _tag_cls(tag: str) -> str:
    return {
        "共振上行": "tg-up",
        "共振下行": "tg-down",
        "强弱分化": "tg-split",
    }.get(tag, "tg-flat")


def _table(head: list[str], rows: list[str], *, cls: str = "") -> str:
    extra = f" {cls}" if cls else ""
    th = "".join(f"<th>{h}</th>" for h in head)
    return (
        f'<div class="tbl-wrap"><table class="an-tbl{extra}">'
        f"<thead><tr>{th}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
    )


def _empty(text: str = "暂无数据") -> str:
    return f'<p class="an-empty">{text}</p>'


# ---------------------------------------------------------------- 指标筛选


SCREEN_KEYS = [
    ("hw", "主胜概率", 0, 95, 5, "%", 1),
    ("hg", "主队场均进球", 0, 40, 1, "", 10),
    ("ag", "客队场均失球", 0, 40, 1, "", 10),
    ("goals", "预期总进球", 0, 60, 1, "", 10),
    ("big", "合计大球率", 0, 100, 5, "%", 1),
    ("conv", "最高射门转换率", 0, 400, 5, "%", 10),
    ("upset", "冷门概率", 0, 100, 5, "%", 1),
]


def render_screen(cfg: Config, rows: list[A.ScreenRow], limit: int = 400) -> str:
    """指标筛选器：顶部阈值滑块，前端按 data 属性过滤。"""
    base = cfg.base_url.rstrip("/")
    rows = rows[:limit]

    def _disp(v: int, scale: int) -> str:
        return f"{v / scale:.1f}" if scale > 1 else str(v)

    sliders = "".join(
        f'<label class="scr-f"><span class="scr-fl">{name}</span>'
        f'<input type="range" class="scr-r" data-k="{k}" data-scale="{scale}" '
        f'min="{lo}" max="{hi}" step="{st}" value="{lo}">'
        f'<span class="scr-v"><span class="pct" id="v-{k}">{_disp(lo, scale)}</span>{unit}</span></label>'
        for k, name, lo, hi, st, unit, scale in SCREEN_KEYS
    )

    body_rows = []
    for r in rows:
        conv = max(r.home_conv, r.away_conv)
        body_rows.append(
            f'<tr data-hw="{r.home_win:.1f}" data-hg="{r.home_gf * 10:.0f}" '
            f'data-ag="{r.away_ga * 10:.0f}" data-goals="{r.goals_expect * 10:.0f}" '
            f'data-big="{r.over3_rate:.1f}" data-conv="{conv * 10:.0f}" data-upset="{r.upset:.1f}">'
            f'<td class="c-d">{_e(r.day)}</td>'
            f'<td class="c-c">{_e(r.code)}</td>'
            f'<td class="c-l">{_e(r.league)}</td>'
            f'<td class="c-t"><a href="matches/{_e(r.match_id)}.html">'
            f'{_e(r.home)} <span class="c-vs">vs</span> {_e(r.away)}</a></td>'
            f"<td>{_pct(r.home_win)}</td><td>{_pct(r.away_win)}</td>"
            f"<td>{_f(r.goals_expect, 2)}</td>"
            f"<td>{_f(r.home_gf, 2)}</td><td>{_f(r.away_gf, 2)}</td>"
            f"<td>{_f(r.home_ga, 2)}</td><td>{_f(r.away_ga, 2)}</td>"
            f"<td>{_f(r.home_shots)}</td><td>{_f(r.away_shots)}</td>"
            f"<td>{_f(r.home_conv)}</td><td>{_f(r.away_conv)}</td>"
            f"<td>{_pct(r.over3_rate)}</td><td>{_pct(r.upset)}</td>"
            f'<td class="c-r">{_pct(r.home_poss, 0)}</td>'
            "</tr>"
        )

    table = _table(
        ["日期", "编号", "联赛", "对阵", "主胜", "客胜", "预期进球",
         "主均进", "客均进", "主均失", "客均失", "主射门", "客射门",
         "主转换", "客转换", "大球率", "冷门", "主控球"],
        body_rows,
        cls="scr-tbl",
    )

    js = """<script>
(function(){
  var rs = document.querySelectorAll('.scr-r');
  var trs = document.querySelectorAll('.scr-tbl tbody tr');
  var cnt = document.getElementById('scr-cnt');
  function apply(){
    var th = {};
    rs.forEach(function(r){
      var v = parseFloat(r.value);
      th[r.dataset.k] = v;
      var o = document.getElementById('v-' + r.dataset.k);
      var sc = parseInt(r.dataset.scale || '1', 10);
      if (o) o.textContent = sc > 1 ? (v / sc).toFixed(1) : String(v);
    });
    var n = 0;
    trs.forEach(function(tr){
      var ok = true;
      for (var k in th) {
        if ((parseFloat(tr.dataset[k]) || 0) < th[k]) { ok = false; break; }
      }
      tr.style.display = ok ? '' : 'none';
      if (ok) n++;
    });
    if (cnt) cnt.textContent = n;
  }
  rs.forEach(function(r){ r.addEventListener('input', apply); });
  apply();
})();
</script>"""

    body = (
        f"<h1 class='page-h1'>{L.ICON_FILTER} 指标筛选</h1>"
        f'<div class="scr-panel">{sliders}</div>'
        f'<p class="scr-sum">匹配 <span class="pct" id="scr-cnt">{len(rows)}</span> 场'
        f'<a class="dl-btn" href="data/csv/matches.csv" download>下载 CSV</a></p>'
        + table
        + js
    )
    return L.page(
        cfg, title="指标筛选", description="按主胜概率、场均进失、射门转换率、大球率等指标筛选赛事",
        body=body, canonical=f"{base}/screen.html", depth=0,
    )


# ---------------------------------------------------------------- 趋势共振


def render_trends(cfg: Config, rows: list[A.TrendRow]) -> str:
    base = cfg.base_url.rstrip("/")
    if not rows:
        body = f"<h1 class='page-h1'>{L.ICON_ACTIVITY} 趋势共振</h1>" + _empty()
        return L.page(cfg, title="趋势共振", description="双方近期走势对照",
                      body=body, canonical=f"{base}/trends.html", depth=0)

    # 共振上行/下行优先，其次分化
    order = {"共振上行": 0, "共振下行": 1, "强弱分化": 2, "均势": 3}
    rows = sorted(rows, key=lambda r: (order.get(r.tag, 9), r.day))

    body_rows = []
    for r in rows:
        if r.match_id:
            pair = (f'<a href="matches/{_e(r.match_id)}.html">'
                    f"{_e(r.home)} <span class=\"c-vs\">vs</span> {_e(r.away)}</a>")
        else:
            pair = f"{_e(r.home)} <span class=\"c-vs\">vs</span> {_e(r.away)}"
        body_rows.append(
            "<tr>"
            f'<td class="c-d">{_e(r.day)}</td>'
            f'<td class="c-c">{_e(r.code)}</td>'
            f'<td class="c-l">{_e(r.league)}</td>'
            f'<td class="c-t">{pair}</td>'
            f'<td class="c-q">{_seq(r.home_seq)}</td><td>{_pct(r.home_mom * 100, 0)}</td>'
            f'<td class="c-q">{_seq(r.away_seq)}</td><td>{_pct(r.away_mom * 100, 0)}</td>'
            f'<td><span class="tg {_tag_cls(r.tag)}">{_e(r.tag)}</span></td>'
            "</tr>"
        )

    table = _table(
        ["日期", "编号", "联赛", "对阵", "主队近5", "主得分率", "客队近5", "客得分率", "判定"],
        body_rows,
    )
    body = f"<h1 class='page-h1'>{L.ICON_ACTIVITY} 趋势共振</h1>" + table
    return L.page(
        cfg, title="趋势共振", description="双方近期走势对照：共振上行、共振下行、强弱分化",
        body=body, canonical=f"{base}/trends.html", depth=0,
    )


# ---------------------------------------------------------------- 小众精选


def render_niche(cfg: Config, rows: list[A.NicheRow]) -> str:
    base = cfg.base_url.rstrip("/")
    if not rows:
        body = f"<h1 class='page-h1'>{L.ICON_TARGET} 小众精选</h1>" + _empty()
        return L.page(cfg, title="小众精选", description="非主流联赛中冷门信号偏高的场次",
                      body=body, canonical=f"{base}/niche.html", depth=0)

    body_rows = []
    for r in rows:
        body_rows.append(
            "<tr>"
            f'<td class="c-d">{_e(r.day)}</td>'
            f'<td class="c-c">{_e(r.code)}</td>'
            f'<td class="c-l">{_e(r.league)}</td>'
            f'<td class="c-t"><a href="matches/{_e(r.match_id)}.html">'
            f"{_e(r.home)} <span class=\"c-vs\">vs</span> {_e(r.away)}</a></td>"
            f"<td>{_pct(r.home_win)}</td><td>{_pct(r.draw)}</td><td>{_pct(r.away_win)}</td>"
            f'<td>{_pct(r.upset, 0, "up")}</td>'
            f'<td class="c-l">{_e(r.level)}</td>'
            f'<td>{_e(r.pick)}</td><td>{_pct(r.pick_prob)}</td>'
            "</tr>"
        )

    table = _table(
        ["日期", "编号", "联赛", "对阵", "主胜", "平", "客胜", "冷门概率", "等级", "首选", "首选概率"],
        body_rows,
    )
    body = f"<h1 class='page-h1'>{L.ICON_TARGET} 小众精选</h1>" + table
    return L.page(
        cfg, title="小众精选", description="非主流联赛中冷门判定概率偏高的场次",
        body=body, canonical=f"{base}/niche.html", depth=0,
    )


# ---------------------------------------------------------------- 策略回测


def _spark(points: list[float]) -> str:
    """累计净利曲线，纯内联 SVG。"""
    if len(points) < 2:
        return ""
    w, h = 260, 56
    lo, hi = min(0.0, min(points)), max(0.0, max(points))
    span = (hi - lo) or 1.0
    step = w / (len(points) - 1)
    coords = []
    for i, v in enumerate(points):
        x = i * step
        y = h - (v - lo) / span * h
        coords.append(f"{x:.1f},{y:.1f}")
    zero_y = h - (0 - lo) / span * h
    color = "#dc2626" if points[-1] >= 0 else "#059669"
    return (
        f'<svg class="spark" viewBox="0 0 {w} {h}" preserveAspectRatio="none" '
        f'aria-hidden="true">'
        f'<line x1="0" y1="{zero_y:.1f}" x2="{w}" y2="{zero_y:.1f}" '
        f'stroke="#e5e7eb" stroke-width="1"/>'
        f'<polyline points="{" ".join(coords)}" fill="none" stroke="{color}" '
        f'stroke-width="1.6" vector-effect="non-scaling-stroke"/>'
        "</svg>"
    )


def render_strategy(cfg: Config, tracks: list[A.Track], total: int) -> str:
    base = cfg.base_url.rstrip("/")

    cards = []
    for t in tracks:
        cards.append(
            '<div class="trk-card">'
            f'<div class="trk-h"><span class="trk-n">{_e(t.name)}</span>'
            f'<span class="trk-r">{_e(t.rule)}</span></div>'
            '<div class="trk-grid">'
            f'<div><b>{t.n}</b><span>注单</span></div>'
            f'<div><b>{t.hit}</b><span>命中</span></div>'
            f'<div><b>{_pct(t.hit_rate)}</b><span>命中率</span></div>'
            f'<div><b>{_signed(t.roi, 1, "%")}</b><span>回报率</span></div>'
            f'<div><b>{_signed(t.profit, 1)}</b><span>净利</span></div>'
            "</div>"
            + _spark(t.curve)
        )
    body = (
        f"<h1 class='page-h1'>{L.ICON_TARGET} 策略回测</h1>"
        f'<div class="trk-wrap">{"".join(cards)}</div>'
        f'<p class="an-empty">归集 {total} 场已结算赛事，单注 1 单位</p>'
    )
    return L.page(
        cfg, title="策略回测", description="固定注额回测五类赛前信号的命中率与回报率",
        body=body, canonical=f"{base}/strategy.html", depth=0,
    )


# ---------------------------------------------------------------- Elo 评级


def render_elo(cfg: Config, elo: dict[str, A.EloRow],
               diff: dict[str, A.FixtureDifficulty], top: int = 80,
               teams: set[str] | None = None) -> str:
    base = cfg.base_url.rstrip("/")
    teams = teams or set()
    rows = sorted(elo.values(), key=lambda r: -r.rating)
    rows = [r for r in rows if r.played >= 5][:top]
    if not rows:
        body = f"<h1 class='page-h1'>{L.ICON_SHIELD} Elo 评级</h1>" + _empty()
        return L.page(cfg, title="Elo 评级", description="全量赛果迭代的球队实力评级",
                      body=body, canonical=f"{base}/elo.html", depth=0)

    hi = rows[0].rating
    lo = rows[-1].rating
    span = (hi - lo) or 1.0

    body_rows = []
    for i, r in enumerate(rows, 1):
        w = max(2.0, (r.rating - lo) / span * 100)
        name = (f'<a href="teams/{_e(r.name)}.html">{_e(r.name)}</a>'
                if r.name in teams else _e(r.name))
        body_rows.append(
            "<tr>"
            f"<td>{i}</td>"
            f'<td class="c-t">{name}</td>'
            f'<td class="c-l">{_e(r.league)}</td>'
            f'<td class="c-elo">{_f(r.rating, 0)}</td>'
            f'<td class="c-bar"><span class="ebar" style="width:{w:.1f}%"></span></td>'
            f"<td>{_f(r.peak, 0)}</td>"
            f"<td>{r.played}</td>"
            "</tr>"
        )

    elo_tbl = _table(["#", "球队", "联赛", "评级", "强度", "峰值", "场次"], body_rows)

    drows = sorted(diff.values(), key=lambda d: -d.avg_elo)[:60]
    diff_rows = []
    for d in drows:
        diff_rows.append(
            "<tr>"
            f'<td class="c-t">{_e(d.name)}</td>'
            f"<td>{d.games}</td>"
            f"<td class='c-elo'>{_f(d.avg_elo, 0)}</td>"
            f'<td class="c-l">{_e(d.next_opp)}</td>'
            f"<td>{_f(d.next_elo, 0)}</td>"
            f'<td class="c-d">{_e(d.next_day)}</td>'
            "</tr>"
        )
    diff_tbl = _table(["球队", "未来场次", "对手均评级", "下一对手", "对手评级", "日期"], diff_rows)

    body = (
        f"<h1 class='page-h1'>{L.ICON_SHIELD} Elo 评级</h1>"
        + elo_tbl
        + '<section class="ins-sec"><h2>赛程难度</h2>'
        + diff_tbl
        + "</section>"
    )
    return L.page(
        cfg, title="Elo 评级", description="全量赛果迭代的球队实力评级与未来赛程对手强度",
        body=body, canonical=f"{base}/elo.html", depth=0,
    )


# ---------------------------------------------------------------- 联赛横比


def render_league_index(cfg: Config, rows: list[A.LeagueRow],
                        standings: set[str] | None = None,
                        alias: dict[str, str] | None = None) -> str:
    base = cfg.base_url.rstrip("/")
    if not rows:
        body = f"<h1 class='page-h1'>{L.ICON_TROPHY} 联赛横比</h1>" + _empty()
        return L.page(cfg, title="联赛横比", description="各联赛进球、胜负分布与攻防节奏对比",
                      body=body, canonical=f"{base}/leagues/index.html", depth=1)

    def board_of(name: str) -> str:
        """联赛名 → 积分榜页名；没有榜页就返回空。"""
        if not standings:
            return ""
        if name in standings:
            return name
        alt = (alias or {}).get(name, "")
        return alt if alt in standings else ""

    body_rows = []
    for r in rows:
        link = f'<a href="{_e(r.name)}.html">{_e(r.name)}</a>'
        bg = board_of(r.name)
        jump = (f'<a href="../standings/{_e(bg)}.html">积分榜</a>' if bg else "—")
        body_rows.append(
            "<tr>"
            f'<td class="c-t">{link}</td>'
            f'<td class="st-jump-cell">{jump}</td>'
            f"<td>{r.n}</td>"
            f'<td class="c-elo">{_f(r.goals_pg, 2)}</td>'
            f"<td>{_pct(r.home_rate, 0)}</td>"
            f"<td>{_pct(r.draw_rate, 0)}</td>"
            f"<td>{_pct(r.away_rate, 0)}</td>"
            f"<td>{_pct(r.over3_rate, 0)}</td>"
            f"<td>{_pct(r.btts_rate, 0)}</td>"
            f"<td>{_f(r.shots_avg)}</td>"
            f"<td>{_f(r.corners_avg)}</td>"
            f"<td>{_f(r.yellow_avg, 2)}</td>"
            "</tr>"
        )

    table = _table(
        ["联赛", "完整榜", "场次", "场均进球", "主胜", "平", "客胜", "大球率", "双方进球",
         "射门", "角球", "黄牌"],
        body_rows,
    )
    body = (f"<h1 class='page-h1'>{L.ICON_TROPHY} 联赛横比</h1>"
            f'<p class="page-sub">「完整榜」为该联赛积分榜页：四源积分聚合，'
            f"队名、积分、主客分项一页看全。</p>" + table)
    return L.page(
        cfg, title="联赛横比", description="各联赛进球、胜负分布、大球与攻防节奏对比",
        body=body, canonical=f"{base}/leagues/index.html", depth=1,
    )
