"""纯 SVG / HTML 组件库。

约束：
- 零第三方依赖（不引 Chart.js，不引 CDN），离线可跑、可长期归档；
- 所有图形都带文字标签，不靠颜色单独编码；
- 缺失数据直接省掉对应区块，不占位、不写「暂无」以外的解释句。
"""

from __future__ import annotations

import html
import json
import math
import re
from typing import Sequence

# 配色常量与 jinbet 报告页 CSS 变量一致（--home / --away / --ink / --muted / --rule）
HOME_COLOR = "#2563eb"
AWAY_COLOR = "#f59e0b"
INK = "#111111"
MUTED = "#6b7280"
LINE = "#e5e7eb"


def esc(s: object) -> str:
    return html.escape(str(s) if s is not None else "")


def pct(p: float, nd: int = 1) -> str:
    """概率唯一渲染口径：所有百分比都过这个函数，避免同页出现不同精度。"""
    return f"{p * 100:.{nd}f}%"


# ---------------------------------------------------------------- 徽标 / 标签


def confidence_badge(conf: str, settled: bool | None = None) -> str:
    """置信度徽标。词表与配色同 jinbet 的 tag-* 系列。"""
    label = {"high": "高", "medium": "中", "low": "低", "none": "冷门"}.get(conf, "未评级")
    tone = {
        "high": ("rgba(37,99,235,0.12)", "#2563eb"),
        "medium": ("rgba(245,158,11,0.14)", "#b45309"),
        "low": ("rgba(107,114,128,0.1)", "#6b7280"),
        "none": ("rgba(220,38,38,0.1)", "#dc2626"),
    }.get(conf, ("rgba(107,114,128,0.1)", "#6b7280"))
    bg, fg = tone
    hit = ""
    if settled is True:
        hit = '<span class="hit hit-y">命中</span>'
    elif settled is False:
        hit = '<span class="hit hit-n">未中</span>'
    return (
        f'<span class="badge" style="background:{bg};color:{fg}">置信度 {esc(label)}</span>{hit}'
    )


def prob_tag(p: float) -> str:
    """概率数字：>=60 强 / 45-60 中 / <45 弱。同一字形同一大小。"""
    cls = "p-hi" if p >= 0.60 else ("p-mid" if p >= 0.45 else "p-lo")
    return f'<span class="pct {cls}">{pct(p)}</span>'


def grade(prob: float, confidence: str = "medium") -> str:
    """方向评级。词表全局唯一：可用 / 慎用 / 别跟，不得另造。

    阈值与 jinbet 一致：
      ≥50% 且置信度非低 → 可用
      ≥42%             → 慎用
      其余              → 别跟
    """
    if prob >= 0.50 and confidence != "low":
        return "可用"
    if prob >= 0.42:
        return "慎用"
    return "别跟"


def grade_tag(prob: float, confidence: str = "medium") -> str:
    """评级标签，配色沿用 jinbet 的 tag-green / tag-yellow / tag-blue。"""
    g = grade(prob, confidence)
    bg = {
        "可用": "rgba(37,99,235,0.12)",
        "慎用": "rgba(245,158,11,0.14)",
        "别跟": "rgba(107,114,128,0.1)",
    }[g]
    fg = {"可用": "#2563eb", "慎用": "#b45309", "别跟": "#6b7280"}[g]
    return f'<span class="badge" style="background:{bg};color:{fg}">{g}</span>'


def mini_tag(text: str) -> str:
    return f'<span class="mini">{esc(text)}</span>'


# ---------------------------------------------------------------- 赔率九宫格


def odds_grid(items: Sequence[tuple[str, str, str]]) -> str:
    """jinbet 同款三列赔率格。items = (标签, 数值, 语调 win/draw/loss/'')。"""
    if not items:
        return ""
    cells = "".join(
        f'<div class="odds-item"><div class="label">{esc(lab)}</div>'
        f'<div class="value {tone}">{val if val.startswith("<") else esc(val)}</div></div>'
        for lab, val, tone in items
    )
    return f'<div class="odds-grid">{cells}</div>'


def insight(label: str, value: str) -> str:
    if value in (None, ""):
        return ""
    return (
        f'<div class="insight-card"><div class="insight-label">{esc(label)}</div>'
        f'<div class="insight-value">{value if value.startswith("<") else esc(value)}</div></div>'
    )


def insight_grid(items: Sequence[tuple[str, str]]) -> str:
    cells = "".join(insight(k, v) for k, v in items)
    return f'<div class="insight-grid">{cells}</div>' if cells else ""


# ---------------------------------------------------------------- 近况圆点


def form_dots(outcomes: Sequence[str]) -> str:
    """近几场胜平负：W/D/L 圆点。outcomes 取 'W'/'D'/'L' 或中文首字。"""
    zh = {"W": ("胜", "w"), "D": ("平", "d"), "L": ("负", "l"),
          "胜": ("胜", "w"), "平": ("平", "d"), "负": ("负", "l")}
    dots = []
    for o in outcomes:
        if o is None:
            continue
        key = str(o).strip()[:1].upper()
        if key not in zh and str(o).strip()[:1] not in zh:
            continue
        label, cls = zh.get(key) or zh[str(o).strip()[:1]]
        dots.append(f'<span class="form-dot {cls}">{label}</span>')
    return f'<div class="form-row">{"".join(dots)}</div>' if dots else ""


_LOGO_OK = re.compile(r"^(https?://|/|\.{0,2}/|assets/)")
_ABS_LOGO = re.compile(r"^(https?://|/)")


def crest_img(team, cls: str = "crest", pre: str = "") -> str:
    """队徽。有合法 logo 出 <img>，没有则用队名首字做**同尺寸**圆形占位。

    占位不是假数据：它就是队名首字，作用是把卡片高度撑到和有队徽时一致，
    否则列表里会有的一半高一半矮。协议只放行 http(s) 与相对路径。
    站点相对路径（assets/...）按页深补 pre 前缀；绝对 URL 与根路径原样使用。
    """
    logo = (getattr(team, "logo", "") or "").strip()
    if logo and _LOGO_OK.match(logo):
        src = logo if _ABS_LOGO.match(logo) else pre + logo
        return (
            f'<img class="{cls}" src="{esc(src)}" alt="{esc(team.name)}队徽"'
            f' loading="lazy" width="48" height="48">'
        )
    initial = (getattr(team, "name", "") or "?").strip()[:1] or "?"
    return f'<div class="{cls} crest-ph" aria-hidden="true">{esc(initial)}</div>'


def team_side(team, side: str = "home", pre: str = "") -> str:
    """行内单侧队伍展示（队徽与队名同一行，用于窄幅版面）。"""
    name = f'<span class="{side}">{esc(team.name)}</span>'
    logo = (getattr(team, "logo", "") or "").strip()
    if not logo or not _LOGO_OK.match(logo):
        return name
    src = logo if _ABS_LOGO.match(logo) else pre + logo
    img = (
        f'<img class="crest" src="{esc(src)}" alt="{esc(team.name)}队徽"'
        f' loading="lazy" width="32" height="32">'
    )
    return f'<span class="tm">{img}{name}</span>'


def card_header(*, match_id: str = "", league: str = "", time_: str = "", extra: str = "") -> str:
    left = " ".join(
        f'<span class="{cls}">{esc(v)}</span>'
        for cls, v in (("match-id", match_id), ("match-league", league), ("match-time", time_))
        if v
    )
    right = extra or ""
    if not left and not right:
        return ""
    return f'<div class="card-header"><div>{left}</div><div>{right}</div></div>'


# ---------------------------------------------------------------- 表格


def table(headers: Sequence[str], rows: Sequence[Sequence[str]], *, cls: str = "") -> str:
    if not rows:
        return ""
    head = "".join(f"<th>{esc(h)}</th>" for h in headers)
    body = []
    for r in rows:
        tds = "".join(f"<td>{c if c.startswith('<') else esc(c)}</td>" for c in r)
        body.append(f"<tr>{tds}</tr>")
    return (
        f'<div class="tw"><table class="{cls}"><thead><tr>{head}</tr></thead>'
        f'<tbody>{"".join(body)}</tbody></table></div>'
    )


def duo_table(
    title: str,
    row_labels: Sequence[str],
    left_vals: Sequence[str],
    right_vals: Sequence[str],
    left_name: str,
    right_name: str,
) -> str:
    """主 / 客对照表：项目 | 主队 | 客队。值缺就整行不画。"""
    rows = []
    for lab, a, b in zip(row_labels, left_vals, right_vals):
        if a in (None, "", "-") and b in (None, "", "-"):
            continue
        rows.append([lab, a, b])
    if not rows:
        return ""
    return table([title, left_name, right_name], rows, cls="duo")


# ---------------------------------------------------------------- 雷达图


def radar_svg(
    home_vals: Sequence[float],
    away_vals: Sequence[float],
    axes: Sequence[str],
    home_name: str,
    away_name: str,
    *,
    size: int = 320,
    max_val: float = 100.0,
) -> str:
    """六维战力雷达。纯 SVG，含图例与轴刻度，不依赖颜色单独区分两队。"""
    n = len(axes)
    if n < 3:
        return ""
    cx = cy = size / 2
    r = size / 2 - 46
    rings = (0.25, 0.5, 0.75, 1.0)

    def pt(i: int, ratio: float) -> tuple[float, float]:
        ang = -math.pi / 2 + 2 * math.pi * i / n
        return cx + r * ratio * math.cos(ang), cy + r * ratio * math.sin(ang)

    parts: list[str] = [
        f'<svg class="radar" viewBox="0 0 {size} {size}" role="img" '
        f'aria-label="{esc(home_name)} 与 {esc(away_name)} 六维战力对比">'
    ]

    for ring in rings:
        poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(i, ring) for i in range(n)))
        parts.append(
            f'<polygon points="{poly}" fill="none" stroke="{LINE}" stroke-width="1"/>'
        )
    for i in range(n):
        x, y = pt(i, 1.0)
        parts.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="{LINE}" stroke-width="1"/>')

    def series(vals: Sequence[float], color: str, dash: str) -> None:
        nonlocal parts
        poly = " ".join(
            f"{x:.1f},{y:.1f}"
            for x, y in (pt(i, max(0.0, min(1.0, v / max_val))) for i, v in enumerate(vals))
        )
        parts.append(
            f'<polygon points="{poly}" fill="{color}" fill-opacity="0.14" '
            f'stroke="{color}" stroke-width="1.6" stroke-dasharray="{dash}"/>'
        )
        for i, v in enumerate(vals):
            x, y = pt(i, max(0.0, min(1.0, v / max_val)))
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{color}"/>')

    series(away_vals, AWAY_COLOR, "0")
    series(home_vals, HOME_COLOR, "0")

    for i, name in enumerate(axes):
        x, y = pt(i, 1.13)
        anchor = "middle"
        if x > cx + 6:
            anchor = "start"
        elif x < cx - 6:
            anchor = "end"
        parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" dominant-baseline="central" '
            f'font-size="12" fill="{MUTED}">{esc(name)}</text>'
        )
    parts.append(f'<text x="10" y="{size - 10}" text-anchor="start" font-size="10" '
                 f'fill="{MUTED}">0–100</text>')
    parts.append("</svg>")

    legend = (
        '<div class="legend">'
        f'<span><i style="background:{HOME_COLOR}"></i>{esc(home_name)}（实线）</span>'
        f'<span><i style="background:{AWAY_COLOR}"></i>{esc(away_name)}（实线）</span>'
        "</div>"
    )
    return legend + "".join(parts)


# ---------------------------------------------------------------- 走势曲线


def momentum_svg(
    labels: Sequence[str],
    home: Sequence[float],
    away: Sequence[float],
    home_name: str,
    away_name: str,
    *,
    w: int = 560,
    h: int = 200,
    home_info: Sequence[str] | None = None,
    away_info: Sequence[str] | None = None,
    aria: str = "全场进球威胁度走势",
) -> str:
    """进球威胁度随时间变化。两条线用色 + 虚实 + 端点标记三重区分。

    home_info/away_info 提供每点悬浮文案（日期 主/客 vs 对手 进:失），
    有则在每个点挂透明命中区，配合页面 _IV_JS 出悬浮提示。
    aria 随用途变化（时段占比图复用本函数）。
    """
    if len(labels) < 2 or len(home) != len(labels) or len(away) != len(labels):
        return ""
    # 右侧留 26：末点圆点 + 端点队名 + 最后一个时间标签都要落在画布内
    pad_l, pad_r, pad_t, pad_b = 34, 26, 14, 26
    iw, ih = w - pad_l - pad_r, h - pad_t - pad_b
    top = max(1.0, max(home), max(away)) * 1.15

    def xy(i: int, v: float) -> tuple[float, float]:
        return pad_l + iw * i / (len(labels) - 1), pad_t + ih * (1 - v / top)

    parts = [f'<svg class="mom" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(aria)}">']
    for frac in (0.0, 0.5, 1.0):
        y = pad_t + ih * frac
        parts.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" stroke="{LINE}" stroke-width="1"/>')
        val = int(round(top * (1 - frac)))
        parts.append(
            f'<text x="{pad_l - 6}" y="{y:.1f}" text-anchor="end" dominant-baseline="central" '
            f'font-size="10" fill="{MUTED}">{val}</text>'
        )

    def hit_html(team: str, info: str | None, i: int, lab: str) -> str:
        if not info:
            return ""
        tip = (f'<div class="iv-t"><b>{esc(team)} · {esc(lab)}</b>'
               f'<span>{esc(info)}</span></div>')
        # 整段塞进 data-iv-html 属性：包装标签的引号也要转义（内层文本 esc 后已无裸引号）
        tip = tip.replace('"', "&quot;")
        return (f'<circle class="mom-hit" r="11" fill="transparent" data-iv-kind="mom" '
                f'data-iv-i="{i}" data-iv-html="{tip}"/>')

    hi = list(home_info or [])
    ai = list(away_info or [])

    def line(vals: Sequence[float], color: str, dash: str, name: str,
             infos: Sequence[str] | None, dot_off: int) -> None:
        pts = [xy(i, v) for i, v in enumerate(vals)]
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        parts.append(
            f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="2" '
            f'stroke-dasharray="{dash}" stroke-linejoin="round"/>'
        )
        for i, (x, y) in enumerate(pts):
            parts.append(f'<circle class="mom-dot" cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="#fff" stroke="{color}" stroke-width="1.6"/>')
            # 两条线的点混排在同一 SVG：客队命中区索引要加主队点数偏移
            parts.append(hit_html(name, infos[i] if infos and i < len(infos) else None,
                                  i + dot_off, labels[i]))
        lx, ly = pts[-1]
        parts.append(
            f'<text x="{lx - 4:.1f}" y="{ly - 8:.1f}" text-anchor="end" font-size="11" fill="{color}">{esc(name)}</text>'
        )

    line(home, HOME_COLOR, "0", home_name, hi, 0)
    line(away, AWAY_COLOR, "5 3", away_name, ai, len(home))

    for i, lab in enumerate(labels):
        x = pad_l + iw * i / (len(labels) - 1)
        parts.append(
            f'<text x="{x:.1f}" y="{h - 8}" text-anchor="middle" font-size="10" fill="{MUTED}">{esc(lab)}</text>'
        )
    parts.append("</svg>")
    legend = (
        '<div class="legend">'
        f'<span><i style="background:{HOME_COLOR}"></i>{esc(home_name)}（实线）</span>'
        f'<span><i style="background:{AWAY_COLOR}"></i>{esc(away_name)}（虚线）</span>'
        "</div>"
    )
    return legend + "".join(parts)


def line_svg(
    labels: Sequence[str],
    values: Sequence[float],
    *,
    w: int = 620,
    h: int = 200,
    baseline: float | None = None,
    baseline_label: str = "",
    average: float | None = None,
    counts: Sequence[int] | None = None,
    cls: str = "",
    color: str = "#2563eb",
) -> str:
    """每日命中率走势：折线 + 当日场次淡柱 + 整体均值线，宽屏与窄屏各出一版。"""
    n = len(values)
    if n < 2 or len(labels) != n:
        return ""
    dense = w >= 900
    pad_l, pad_r, pad_t, pad_b = (38, 12, 30, 34) if dense else (38, 12, 18, 26)
    fs = 10.5 if dense else 10
    has_counts = bool(counts) and len(counts) == n

    def _x(i: int) -> float:
        return pad_l + (w - pad_l - pad_r) * i / (n - 1)

    def _y(v: float) -> float:
        return pad_t + (h - pad_t - pad_b) * (1 - max(0.0, min(100.0, v)) / 100)

    parts = [f'<svg class="itrend {cls}" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">']

    # 当日场次：底部淡柱，先看样本量再看命中率
    if has_counts:
        cmax = max(counts) or 1  # type: ignore[arg-type]
        span = (w - pad_l - pad_r) / (n - 1)
        bw = max(2.0, span * 0.56)
        bar_h = 30 if dense else 18
        base = h - pad_b
        for i, c in enumerate(counts):  # type: ignore[arg-type]
            bh = bar_h * c / cmax
            x = max(pad_l, _x(i) - bw / 2)
            parts.append(
                f'<rect x="{x:.1f}" y="{base - bh:.1f}" width="{bw:.1f}" '
                f'height="{bh:.1f}" rx="1.5" fill="rgba(148,163,184,.32)"/>'
            )

    for gv, gl in ((0, "0"), (50, "50"), (100, "100")):
        y = _y(gv)
        parts.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" stroke="#e5e7eb" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{pad_l - 6}" y="{y + 3.5:.1f}" text-anchor="end" font-size="{fs}" fill="{MUTED}">{gl}</text>'
        )
    if baseline is not None:
        y = _y(baseline)
        parts.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" stroke="#f59e0b" '
            'stroke-width="1" stroke-dasharray="4 4"/>'
        )
        if baseline_label:
            parts.append(
                f'<text x="{w - pad_r}" y="{y - 4:.1f}" text-anchor="end" font-size="{fs}" fill="#b45309">{esc(baseline_label)}</text>'
            )
    if average is not None:
        y = _y(average)
        parts.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" '
            'stroke="#2563eb" stroke-width="1.2" stroke-dasharray="2 3"/>'
        )

    pts = " ".join(f"{_x(i):.1f},{_y(v):.1f}" for i, v in enumerate(values))
    area = f"{_x(0):.1f},{_y(0):.1f} {pts} {_x(n - 1):.1f},{_y(0):.1f}"
    parts.append(f'<polygon points="{area}" fill="rgba(37,99,235,.10)"/>')
    parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2"/>')
    for i, v in enumerate(values):
        tip = f"{labels[i]} · 命中 {v:.1f}%"
        if has_counts:
            tip += f" · {counts[i]} 场"  # type: ignore[index]
        parts.append(
            f'<circle class="itrend-dot" cx="{_x(i):.1f}" cy="{_y(v):.1f}" '
            f'r="{2.8 if dense else 3}" '
            f'fill="{color}"><title class="pct">{esc(tip)}</title></circle>'
        )

    # 最高 / 最低点直接标数值（窄屏空间不够，只留悬浮详情）
    if dense:
        hi = max(range(n), key=lambda i: values[i])
        lo = min(range(n), key=lambda i: values[i])
        for i, dy in ((hi, -9), (lo, 14)):
            x = min(max(_x(i), pad_l + 22), w - pad_r - 22)
            parts.append(
                f'<text class="pct" x="{x:.1f}" y="{_y(values[i]) + dy:.1f}" text-anchor="middle" '
                f'font-size="{fs + 1}" font-weight="700" fill="{color}">{values[i]:.1f}%</text>'
            )

    # 横轴日期：按像素密度抽稀，标签间距不小于约 80px（宽图多标、窄图少标）
    slots = max(2, int((w - pad_l - pad_r) // 80))
    step = max(1, round(n / slots))
    for i in sorted({*range(0, n, step), n - 1}):
        parts.append(
            f'<text x="{_x(i):.1f}" y="{h - 8}" text-anchor="middle" font-size="{fs}" '
            f'fill="{MUTED}">{esc(labels[i])}</text>'
        )

    # 交互层（最后绘制，位于最上层）：竖直参考线 + 每点一条透明命中带。
    # 命中带覆盖整幅高度，鼠标移到图上任意位置即吸附到最近的横轴点，
    # 不必精确指到 3px 的小圆点；具体提示由页面脚本读取 data-iv-* 生成。
    parts.append(
        f'<line class="itrend-guide" x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" '
        f'y2="{h - pad_b}" stroke="#94a3b8" stroke-width="1" stroke-dasharray="3 3"/>'
    )
    span = (w - pad_l - pad_r) / (n - 1)
    for i, v in enumerate(values):
        x0 = max(pad_l, _x(i) - span / 2)
        x1 = min(w - pad_r, _x(i) + span / 2)
        parts.append(
            f'<rect class="itrend-hit" x="{x0:.1f}" y="0" '
            f'width="{max(1.0, x1 - x0):.1f}" height="{h}" '
            f'fill="#fff" fill-opacity="0" data-iv-i="{i}" data-iv-x="{_x(i):.1f}" '
            f'data-iv-label="{esc(labels[i])}" data-iv-val="{v:.1f}" '
            f'data-iv-n="{counts[i] if has_counts else 0}"/>'
        )
    parts.append("</svg>")
    return "".join(parts)


def radar_one(
    vals: Sequence[float],
    axes: Sequence[str],
    name: str,
    *,
    size: int = 280,
    max_val: float = 100.0,
    small: bool = False,
    color: str = HOME_COLOR,
) -> str:
    """单队六维雷达。small=True 用于总览卡（无轴标签、无刻度文字）。"""
    n = len(axes)
    if n < 3 or len(vals) != n:
        return ""
    cx = cy = size / 2
    r = size / 2 - (6 if small else 56)

    def pt(i: int, ratio: float) -> tuple[float, float]:
        ang = -math.pi / 2 + 2 * math.pi * i / n
        return cx + r * ratio * math.cos(ang), cy + r * ratio * math.sin(ang)

    parts = [
        f'<svg class="radar{" radar-sm" if small else ""}" viewBox="0 0 {size} {size}" '
        f'role="img" aria-label="{esc(name)} 六维战力">'
    ]
    rings = (1.0,) if small else (0.25, 0.5, 0.75, 1.0)
    for ring in rings:
        poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(i, ring) for i in range(n)))
        parts.append(f'<polygon points="{poly}" fill="none" stroke="{LINE}" stroke-width="1"/>')
    if not small:
        for i in range(n):
            x, y = pt(i, 1.0)
            parts.append(
                f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="{LINE}" stroke-width="1"/>'
            )

    # 数据多边形：ratio 设下限避免个别维度趋零时形状坍成尖角
    r_min = 0.28 if small else 0.12
    poly = " ".join(
        f"{x:.1f},{y:.1f}"
        for x, y in (pt(i, max(r_min, min(1.0, v / max_val))) for i, v in enumerate(vals))
    )
    parts.append(
        f'<polygon points="{poly}" fill="{color}" fill-opacity="0.16" '
        f'stroke="{color}" stroke-width="{1.4 if small else 1.8}"/>'
    )
    if not small:
        for i, v in enumerate(vals):
            x, y = pt(i, max(0.0, min(1.0, v / max_val)))
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{color}"/>')
        for i, ax in enumerate(axes):
            x, y = pt(i, 1.16)
            anchor = "middle"
            if x > cx + 6:
                anchor = "start"
            elif x < cx - 6:
                anchor = "end"
            parts.append(
                f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" dominant-baseline="central" '
                f'font-size="12" fill="{MUTED}">{esc(ax)}</text>'
            )
            vx, vy = pt(i, 1.16)
            parts.append(
                f'<text x="{vx:.1f}" y="{vy + 14:.1f}" text-anchor="{anchor}" '
                f'dominant-baseline="central" font-size="11" fill="{INK}" font-weight="600">{vals[i]:.0f}</text>'
            )
    parts.append("</svg>")
    return "".join(parts)


RES_COLOR = {"w": "#ef4444", "d": "#9ca3af", "l": "#2563eb"}


def odds_trend_svg(points: Sequence[dict], *, w: int = 660, h: int = 240,
                   price_label: str = "获胜赔率") -> str:
    """赔率与让球走势：左轴该队获胜赔率（实线），右轴让球值（虚线阶梯）。

    points: [{label, price, hcp, res}]，price/hcp 可为 None。
    """
    n = len(points)
    if n < 2:
        return ""
    prices = [p["price"] for p in points if isinstance(p.get("price"), (int, float))]
    hcps = [p["hcp"] for p in points if isinstance(p.get("hcp"), (int, float))]
    if len(prices) < 2:
        return ""
    pad_l, pad_r, pad_t, pad_b = 46, 46, 16, 30
    iw, ih = w - pad_l - pad_r, h - pad_t - pad_b

    pmin, pmax = min(prices), max(prices)
    if pmax - pmin < 0.2:
        pmin, pmax = pmin - 0.1, pmax + 0.1
    span = (pmax - pmin) * 0.14
    pmin, pmax = pmin - span, pmax + span
    hmin = min(hcps) - 0.25 if hcps else -1.0
    hmax = max(hcps) + 0.25 if hcps else 1.0
    if hmax - hmin < 1.0:
        mid = (hmax + hmin) / 2
        hmin, hmax = mid - 0.5, mid + 0.5

    def x(i: int) -> float:
        return pad_l + iw * i / (n - 1)

    def y_price(v: float) -> float:
        return pad_t + ih * (1 - (v - pmin) / (pmax - pmin))

    def y_hcp(v: float) -> float:
        return pad_t + ih * (1 - (v - hmin) / (hmax - hmin))

    parts = [f'<svg class="trend" viewBox="0 0 {w} {h}" role="img" aria-label="赔率与让球走势">']
    for frac in (0.0, 0.5, 1.0):
        y = pad_t + ih * frac
        parts.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" stroke="{LINE}" stroke-width="1"/>'
        )
        pv = pmax - (pmax - pmin) * frac
        parts.append(
            f'<text x="{pad_l - 6}" y="{y:.1f}" text-anchor="end" dominant-baseline="central" '
            f'font-size="10" fill="{MUTED}">{pv:.2f}</text>'
        )
        if hcps:
            hv = hmax - (hmax - hmin) * frac
            parts.append(
                f'<text x="{w - pad_r + 6}" y="{y:.1f}" text-anchor="start" dominant-baseline="central" '
                f'font-size="10" fill="{MUTED}">{hv:+.1f}</text>'
            )

    if hcps:
        pts = []
        for i, p in enumerate(points):
            if not isinstance(p.get("hcp"), (int, float)):
                continue
            pts.append((x(i), y_hcp(p["hcp"])))
        if len(pts) >= 2:
            d = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
            parts.append(
                f'<polyline points="{d}" fill="none" stroke="{AWAY_COLOR}" stroke-width="1.8" '
                'stroke-dasharray="5 4"/>'
            )
            for px, py in pts:
                parts.append(
                    f'<rect x="{px - 3:.1f}" y="{py - 3:.1f}" width="6" height="6" fill="{AWAY_COLOR}"/>'
                )

    seq = [(x(i), y_price(p["price"]), p) for i, p in enumerate(points)
           if isinstance(p.get("price"), (int, float))]
    d = " ".join(f"{px:.1f},{py:.1f}" for px, py, _ in seq)
    parts.append(f'<polyline points="{d}" fill="none" stroke="{HOME_COLOR}" stroke-width="2"/>')
    for px, py, p in seq:
        parts.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.4" fill="#ffffff" '
            f'stroke="{RES_COLOR.get(p.get("res"), HOME_COLOR)}" stroke-width="2"/>'
        )
    idx = list(range(n)) if n <= 9 else sorted({0, n // 2, n - 1})
    for i in idx:
        parts.append(
            f'<text x="{x(i):.1f}" y="{h - 8}" text-anchor="middle" font-size="10" '
            f'fill="{MUTED}">{esc(points[i].get("label", ""))}</text>'
        )
    parts.append("</svg>")
    items = [f'<span><i style="background:{HOME_COLOR}"></i>{esc(price_label)}</span>']
    if hcps:
        items.append(f'<span><i style="background:{AWAY_COLOR}"></i>让球</span>')
    # 赛果着色只在球队走势里出现（盘口时序没有 res），没有就不摆图例
    if any(p.get("res") for p in points):
        items += ['<span><i style="background:#ef4444"></i>胜</span>',
                  '<span><i style="background:#9ca3af"></i>平</span>',
                  '<span><i style="background:#2563eb"></i>负</span>']
    legend = '<div class="legend">' + "".join(items) + "</div>"
    return legend + "".join(parts)


ODDS_SERIES = (
    ("home", "主胜", "#2563eb"),
    ("draw", "平", "#f59e0b"),
    ("away", "客胜", "#dc2626"),
)


def odds_lines_svg(points: Sequence[dict], *, w: int = 1000, h: int = 250) -> str:
    """胜平负三条赔率曲线 + 让球档位（右轴虚线阶梯）。

    points: [{label, home, draw, away, hcp}]，任一值可为 None。
    只有 1 个时点时也画（初盘那一秒），随快照累积自动连成曲线。
    """
    n = len(points)
    if not n:
        return ""
    if n == 1:
        h = min(h, 180)
    vals = [p[k] for p in points for k, _, _ in ODDS_SERIES
            if isinstance(p.get(k), (int, float))]
    if not vals:
        return ""
    hcps = [p["hcp"] for p in points if isinstance(p.get("hcp"), (int, float))]

    pad_l, pad_r, pad_t, pad_b = 48, 46, 18, 30
    iw, ih = w - pad_l - pad_r, h - pad_t - pad_b
    pmin, pmax = min(vals), max(vals)
    if pmax - pmin < 0.2:
        pmin, pmax = pmin - 0.1, pmax + 0.1
    span = (pmax - pmin) * 0.16
    pmin, pmax = pmin - span, pmax + span
    hmin = min(hcps) - 0.25 if hcps else -1.0
    hmax = max(hcps) + 0.25 if hcps else 1.0
    if hmax - hmin < 1.0:
        mid = (hmax + hmin) / 2
        hmin, hmax = mid - 0.5, mid + 0.5

    def x(i: int) -> float:
        return pad_l + iw / 2 if n == 1 else pad_l + iw * i / (n - 1)

    def y_price(v: float) -> float:
        return pad_t + ih * (1 - (v - pmin) / (pmax - pmin))

    def y_hcp(v: float) -> float:
        return pad_t + ih * (1 - (v - hmin) / (hmax - hmin))

    # 交互数据：悬停浮层与图例切换由全局 JS 读取 data-pts
    pts_json = esc(json.dumps([
        {"label": p.get("label", ""), "home": p.get("home"), "draw": p.get("draw"),
         "away": p.get("away"), "hcp": p.get("hcp")}
        for p in points
    ], ensure_ascii=False))
    parts = [f'<svg class="trend" data-pts="{pts_json}" viewBox="0 0 {w} {h}" '
             'role="img" aria-label="赔率时序变化">']
    for frac in (0.0, 0.5, 1.0):
        y = pad_t + ih * frac
        parts.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" '
                     f'stroke="{LINE}" stroke-width="1"/>')
        pv = pmax - (pmax - pmin) * frac
        parts.append(f'<text x="{pad_l - 6}" y="{y:.1f}" text-anchor="end" '
                     f'dominant-baseline="central" font-size="10" fill="{MUTED}">{pv:.2f}</text>')
        if hcps:
            hv = hmax - (hmax - hmin) * frac
            parts.append(f'<text x="{w - pad_r + 6}" y="{y:.1f}" text-anchor="start" '
                         f'dominant-baseline="central" font-size="10" fill="{MUTED}">{hv:+.1f}</text>')
    if n == 1:
        parts.append(f'<line x1="{x(0):.1f}" y1="{pad_t}" x2="{x(0):.1f}" y2="{pad_t + ih:.1f}" '
                     f'stroke="{LINE}" stroke-width="1" stroke-dasharray="3 4"/>')

    if hcps:
        seq = [(x(i), y_hcp(p["hcp"])) for i, p in enumerate(points)
               if isinstance(p.get("hcp"), (int, float))]
        if len(seq) >= 2:
            d = " ".join(f"{px:.1f},{py:.1f}" for px, py in seq)
            parts.append(f'<polyline class="tr-series tr-hcp" points="{d}" fill="none" '
                         'stroke="#6b7280" stroke-width="1.6" stroke-dasharray="5 4"/>')
        for i, (px, py) in enumerate(seq):
            parts.append(f'<rect class="tr-dot tr-hcp" data-i="{i}" x="{px - 3:.1f}" '
                         f'y="{py - 3:.1f}" width="6" height="6" fill="#6b7280"/>')

    for key, _lab, color in ODDS_SERIES:
        seq = [(x(i), y_price(p[key]), p[key]) for i, p in enumerate(points)
               if isinstance(p.get(key), (int, float))]
        if not seq:
            continue
        if len(seq) >= 2:
            d = " ".join(f"{px:.1f},{py:.1f}" for px, py, _ in seq)
            parts.append(f'<polyline class="tr-series tr-{key}" points="{d}" fill="none" '
                         f'stroke="{color}" stroke-width="2"/>')
        for i, (px, py, v) in enumerate(seq):
            parts.append(f'<circle class="tr-dot tr-{key}" data-i="{i}" cx="{px:.1f}" '
                         f'cy="{py:.1f}" r="3.4" fill="#ffffff" '
                         f'stroke="{color}" stroke-width="2"/>')
            if n <= 3:
                parts.append(f'<text x="{px:.1f}" y="{py - 9:.1f}" text-anchor="middle" '
                             f'font-size="10" font-weight="600" fill="{color}">{v:.2f}</text>')

    for i in range(n):
        parts.append(f'<text x="{x(i):.1f}" y="{h - 8}" text-anchor="middle" font-size="10" '
                     f'fill="{MUTED}">{esc(points[i].get("label", ""))}</text>')
    parts.append("</svg>")
    items = [f'<span><i style="background:{c}"></i>{esc(lab)}</span>' for _k, lab, c in ODDS_SERIES]
    if hcps:
        items.append('<span><i style="background:#6b7280"></i>让球</span>')
    return "".join(parts)


def odds_lines_legend(has_hcp: bool = True) -> str:
    """胜平负 + 让球的图例条（与 odds_lines_svg 同一套配色，可点击切换系列显隐）。"""
    items = [f'<span data-series="{k}"><i style="background:{c}"></i>{esc(lab)}</span>'
             for k, lab, c in ODDS_SERIES]
    if has_hcp:
        items.append('<span data-series="hcp"><i style="background:#6b7280"></i>让球</span>')
    return '<div class="legend">' + "".join(items) + "</div>"


def main_pick_bar(text: str, *, tag: str = "", hit: bool | None = None) -> str:
    """一句话主推。整页视觉重心之一，放在四宫格上方。

    `tag` 传已渲染好的评级标签（走 grade_tag，词表只有 可用/慎用/别跟）。
    """
    if not text:
        return ""
    mark = ""
    if hit is True:
        mark = '<span class="hit hit-y">命中</span>'
    elif hit is False:
        mark = '<span class="hit hit-n">未中</span>'
    return (
        f'<div class="mainpick"><div class="mp-lab">主推</div>'
        f'<div class="mp-txt">{esc(text)}</div>'
        f'<div class="mp-tag">{tag}{mark}</div></div>'
    )


def risk_note(level: str, note: str, factors: Sequence[str] = ()) -> str:
    """风险提示条。level: info / warn / block，决定左侧色条与标签。"""
    if not note and not factors:
        return ""
    label, cls = {
        "info": ("提示", "r-info"),
        "warn": ("注意", "r-warn"),
        "block": ("否决", "r-block"),
    }.get(level, ("提示", "r-info"))
    items = "".join(f"<li>{esc(f)}</li>" for f in factors if f)
    ul = f'<ul class="risk-factors">{items}</ul>' if items else ""
    body = f'<div class="risk-txt">{esc(note)}</div>' if note else ""
    return (
        f'<div class="risk-note {cls}">'
        f'<span class="risk-lab">{esc(label)}</span>{body}{ul}</div>'
    )


def reference_table(
    rows: Sequence[tuple[str, str, str]],
    *,
    source: str = "",
    url: str = "",
    license_: str = "",
) -> str:
    """第三方对照表。rows = (维度, 本站, 外部)。

    值按**已渲染 HTML** 处理，原样插入（调用方负责转义文本部分），
    这样才能在单元格里放 prob_tag / 命中徽标。
    """
    if not rows:
        return ""
    head = f'<th>维度</th><th>本站</th>'
    head += f"<th>{esc(source) or '外部'}</th>"
    trs = "".join(
        f"<tr><td>{esc(dim)}</td><td>{ours}</td><td>{theirs}</td></tr>"
        for dim, ours, theirs in rows
    )
    note = ""
    if source:
        src = f'<a href="{esc(url)}">{esc(source)}</a>' if url else esc(source)
        note = f'<p class="panel-hint">{src}</p>'
    return (
        f'<div class="tw"><table class="ref-table"><thead><tr>{head}</tr></thead>'
        f"<tbody>{trs}</tbody></table></div>{note}"
    )


# ---------------------------------------------------------------- 卡片


def panel(title: str, body: str, *, hint: str = "") -> str:
    if not body:
        return ""
    h = f'<p class="panel-hint">{esc(hint)}</p>' if hint else ""
    return (
        f'<section class="panel"><h3>{esc(title)}</h3>{h}{body}</section>'
    )


def card_bare(body: str, cls: str = "") -> str:
    """无标题、无 hint、无内边距的裸卡片容器。

    用于对齐 FotMob：阵容/技术统计等内容区块自带 header（如阵容的深绿横条），
    外面不应再套一层带 <h3> 标题 + 灰色 hint 的白色 panel —— 那是多余的外部框架，
    会让内容显得被框住、整体偏小。保留 .panel 容器以维持圆角/边框与 DOM 结构，
    仅去掉标题行与内边距；内部元素的负 margin 贴边写法因此仍成立。
    """
    if not body:
        return ""
    return f'<section class="panel panel-bare {cls}">{body}</section>'


def kv_rows(pairs: Sequence[tuple[str, str]]) -> str:
    rows = [[k, v] for k, v in pairs if v not in (None, "")]
    return table(["项目", "内容"], rows, cls="kv") if rows else ""
