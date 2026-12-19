"""新增分析页渲染。

指标筛选、趋势共振、小众精选、策略回测、Elo 评级、联赛横比。
六个页面全部读 analytics 现算结果，不带解释性文字，概率一律走 pct 标签。
"""

from __future__ import annotations

import html
from typing import Any

from .. import analytics as A
from .. import logos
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


def render_screen(cfg: Config, rows: list[A.ScreenRow], limit: int = 400,
                  trends: dict[str, A.TrendRow] | None = None) -> str:
    """指标筛选器：顶部阈值滑块 + 合并后的近5场趋势共振筛选，前端按 data 属性过滤。"""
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
        tr = (trends or {}).get(r.match_id)
        tag = tr.tag if tr else ""
        league_label = "世界杯" if r.league == "国际赛" else r.league
        body_rows.append(
            f'<tr data-hw="{r.home_win:.1f}" data-hg="{r.home_gf * 10:.0f}" '
            f'data-ag="{r.away_ga * 10:.0f}" data-goals="{r.goals_expect * 10:.0f}" '
            f'data-big="{r.over3_rate:.1f}" data-conv="{conv * 10:.0f}" data-upset="{r.upset:.1f}" '
            f'data-trend="{_e(tag)}">'
            f'<td class="c-d">{_e(r.day)}</td>'
            f'<td class="c-c">{_e(r.code)}</td>'
            f'<td class="c-l">{_e(league_label)}</td>'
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
            f'<td>{_e(tag) or "—"}</td>'
            "</tr>"
        )

    table = _table(
        ["日期", "编号", "联赛", "对阵", "主胜", "客胜", "预期进球",
         "主均进", "客均进", "主均失", "客均失", "主射门", "客射门",
         "主转换", "客转换", "大球率", "冷门", "主控球", "趋势共振"],
        body_rows,
        cls="scr-tbl",
    )

    trend_btns = "".join(
        f'<button type="button" class="scr-tb{" on" if not t else ""}" data-trend="{t}">{t or "全部"}</button>'
        for t in ["", "共振上行", "共振下行", "强弱分化", "均势"])
    js = """<script>
(function(){
  var rs = document.querySelectorAll('.scr-r');
  var trs = document.querySelectorAll('.scr-tbl tbody tr');
  var tabs = document.querySelectorAll('.scr-tb');
  var trend = '';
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
      if (ok && trend && tr.dataset.trend !== trend) ok = false;
      tr.style.display = ok ? '' : 'none';
      if (ok) n++;
    });
    if (cnt) cnt.textContent = n;
  }
  rs.forEach(function(r){ r.addEventListener('input', apply); });
  tabs.forEach(function(b){ b.addEventListener('click', function(){
    trend = b.dataset.trend || '';
    tabs.forEach(function(x){ x.classList.toggle('on', x === b); });
    apply();
  }); });
  apply();
})();
</script>"""

    body = (
        L.page_title("screen", "指标筛选")
        + f'<div class="scr-panel">{sliders}</div>'
        + '<style>.scr-tb{border:1px solid #e5e7eb;background:#fff;border-radius:999px;padding:5px 12px;cursor:pointer;font:inherit;color:#444}.scr-tb.on{background:#111;color:#fff;border-color:#111}</style>'
        + '<div class="scr-trends" style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:10px 0 14px">'
        + '<span>趋势共振：</span>' + trend_btns + '</div>'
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
        body = L.page_title("trends", "趋势共振") + _empty()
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
            f'<td class="c-l">{_e("世界杯" if r.league == "国际赛" else r.league)}</td>'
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
    body = L.page_title("trends", "趋势共振") + table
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
        L.page_title("strategy", "策略回测")
        + f'<div class="trk-wrap">{"".join(cards)}</div>'
        f'<p class="an-empty">归集 {total} 场已结算赛事，单注 1 单位</p>'
    )
    return L.page(
        cfg, title="策略回测", description="固定注额回测五类赛前信号的命中率与回报率",
        body=body, canonical=f"{base}/strategy.html", depth=0,
    )


# ---------------------------------------------------------------- Elo 评级


def render_elo_body(cfg: Config, elo: dict[str, A.EloRow],
                    diff: dict[str, A.FixtureDifficulty], top: int = 80,
                    teams: set[str] | None = None, pre: str = "") -> str:
    """Elo评级与赛程难度正文；可独立成页，也可直接嵌入深度数据页。"""
    teams = teams or set()
    rows = sorted(elo.values(), key=lambda r: -r.rating)
    rows = [r for r in rows if r.played >= 5][:top]
    if not rows:
        return L.page_title("elo", "Elo 评级") + _empty()

    hi = rows[0].rating
    lo = rows[-1].rating
    span = (hi - lo) or 1.0

    body_rows = []
    for i, r in enumerate(rows, 1):
        w = max(2.0, (r.rating - lo) / span * 100)
        name = (f'<a href="{pre}teams/{_e(r.name)}.html">{_e(r.name)}</a>'
                if r.name in teams else _e(r.name))
        body_rows.append(
            "<tr>"
            f"<td>{i}</td>"
            f'<td class="c-t">{name}</td>'
            f'<td class="c-l">{_e("世界杯" if r.league == "国际赛" else r.league)}</td>'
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

    return (
        '<section id="elo">'
        + L.page_title("elo", "Elo 评级")
        + elo_tbl
        + '<section class="ins-sec"><h2>赛程难度</h2>'
        + diff_tbl
        + "</section>"
        + "</section>"
    )


def render_elo(cfg: Config, elo: dict[str, A.EloRow],
               diff: dict[str, A.FixtureDifficulty], top: int = 80,
               teams: set[str] | None = None) -> str:
    base = cfg.base_url.rstrip("/")
    body = render_elo_body(cfg, elo, diff, top=top, teams=teams)
    return L.page(
        cfg, title="Elo 评级", description="全量赛果迭代的球队实力评级与未来赛程对手强度",
        body=body, canonical=f"{base}/elo.html", depth=0,
    )


# ---------------------------------------------------------------- 联赛横比


def render_league_index(cfg: Config, rows: list[A.LeagueRow],
                        standings: set[str] | None = None,
                        alias: dict[str, str] | None = None) -> str:
    base = cfg.base_url.rstrip("/")
    # 「国际赛」是数据采集时给同一届世界杯起的别名，不是另一项赛事；
    # 旧赛果行和下方 worldcup.json 的完整世界杯卡只能保留后者，避免重复计数/重复卡片。
    rows = [r for r in rows if r.name not in ("国际赛", "世界杯")]
    if not rows:
        body = L.page_title("leagues", "联赛横比") + _empty()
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

    # FotMob 风格「所有联赛」：白色圆角卡 + 联赛网格（徽章 + 名称 + 场次 + 场均进球），
    # 点卡片进联赛专题页；卡片下沿小字给出大球率便于横比。
    cards = []
    for r in rows:
        crest = logos.league_crest_url(r.name)
        # 本页在 /leagues/index.html（depth=1），徽标路径需加 ../ 前缀，否则 404 显示为问号。
        ic = (f'<img src="../{_e(crest)}" alt="" loading="lazy">' if crest
              else f'<span class="lgx-ph">{_e(r.name[:1])}</span>')
        home_rate = (r.home_w / r.n * 100) if r.n else 0
        cards.append(
            f'<a class="lgx-card" href="{_e(r.name)}.html">'
            f'<span class="lgx-top">{ic}<b>{_e(r.name)}</b></span>'
            f'<span class="lgx-sub">{r.n} 场 · 场均 {_f(r.goals_pg, 2)} 球</span>'
            f'<span class="lgx-foot">大球率 {_pct(r.over3_rate, 0)}</span>'
            "</a>"
        )
    # 世界杯与其他联赛同等对待：作为一张普通联赛卡进入网格，不单独置顶。
    # 统计口径与英超等完全一致（场次/场均进球/大球率），数据来自 worldcup.json 真实赛果。
    try:
        import json as _json
        from pathlib import Path as _Path
        _wc = _json.loads((_Path(__file__).resolve().parents[2] / "data" / "worldcup.json")
                          .read_text(encoding="utf-8"))
        _wcm = [x for x in (_wc.get("matches") or []) if x.get("final")]
        if _wcm:
            _n = len(_wcm)
            _goals = sum(int(x.get("hs") or 0) + int(x.get("as") or 0) for x in _wcm)
            _over3 = sum(1 for x in _wcm if (int(x.get("hs") or 0) + int(x.get("as") or 0)) > 3)
            _wc_row = A.LeagueRow(name="世界杯", n=_n, goals=_goals, over3=_over3)
            _crest = logos.league_crest_url("世界杯")
            _ic = (f'<img src="../{_e(_crest)}" alt="" loading="lazy">' if _crest else "")
            _wc_card = (
                '<a class="lgx-card" href="../worldcup/">'
                f'<span class="lgx-top">{_ic}<b>世界杯</b></span>'
                f'<span class="lgx-sub">{_n} 场 · 场均 {_f(_wc_row.goals_pg, 2)} 球</span>'
                f'<span class="lgx-foot">大球率 {_pct(_wc_row.over3_rate, 0)}</span>'
                '</a>')
            # 按场次插入网格正确位置（与 rows 同口径排序）
            _pos = sum(1 for r in rows if r.n > _n)
            cards.insert(min(_pos, len(cards)), _wc_card)
    except (OSError, ValueError, TypeError):
        pass

    body = (
        L.page_title("leagues", "联赛横比")
        + '<p class="page-sub">按已收录场次排序，点联赛查看积分榜、赛程与逐场分析。</p>'
        + '<div class="lgx-grid">' + "".join(cards) + "</div>"
    )
    return L.page(
        cfg, title="所有联赛", description="全部联赛一览：场均进球、大球率与场次，点击进入联赛专题",
        body=body, canonical=f"{base}/leagues/index.html", depth=1,
    )
