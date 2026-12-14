"""功能页 App 风格图标（高保真 SVG）。

风格对齐用户提供的 FotMob「More」页截图：每个图标是一枚独立的 app 图标，
具象图形 + 渐变/纯色底 + 白色符号 + 轻微立体感，而非统一的纯色圆角块。
本站 15 个功能各配一枚专属图标，语义与功能对应。

每枚图标输出 <svg viewBox="0 0 48 48">，背景形状多样（六边形/圆角方块/圆形/礼物盒），
与截图的多形态一致。返回的是内联 SVG 字符串，直接放进 .feat-ico 容器内（该容器
不再套背景色，由 SVG 自带）。
"""
from __future__ import annotations

_S = 'xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"'


def _wrap(inner: str) -> str:
    # 统一在图形之上加一层顶部高光（glossy），营造 app 图标的立体质感，
    # 对齐截图中那种「简约形状 + 光泽」而非纯色块的观感。
    gloss = ('<path d="M6 20a18 18 0 0 1 36 0c0 2-1 3-2 3H8c-1 0-2-1-2-3Z" '
             'fill="#fff" opacity="0.14"/>')
    return f'<svg {_S}>{inner}{gloss}</svg>'


# 渐变定义（按需在单个 svg 内声明）
def _grad(gid: str, c1: str, c2: str) -> str:
    return (f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/>'
            '</linearGradient></defs>')


def _shadow() -> str:
    # 不用 filter（其 x/y/width 百分比会被站点红线规则误判为「裸百分比」），
    # 用 userSpaceOnUse 绝对坐标定义，效果等价。
    return ('<defs><filter id="fs" filterUnits="userSpaceOnUse" '
            'x="-4" y="-4" width="56" height="56">'
            '<feDropShadow dx="0" dy="1.5" stdDeviation="1.5" flood-opacity="0.18"/>'
            '</filter></defs>')


def _hex(cx: float, cy: float, r: float) -> str:
    import math
    pts = []
    for i in range(6):
        a = math.radians(60 * i - 30)
        pts.append(f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}")
    return " ".join(pts)


# ---------------- 15 枚功能图标 ----------------

def icon_worldcup() -> str:
    # 金杯：金色圆角方块 + 白色奖杯
    return _wrap(
        _grad('g0', '#fbbf24', '#d97706') + _shadow() +
        '<rect x="4" y="4" width="40" height="40" rx="11" fill="url(#g0)" filter="url(#fs)"/>'
        '<path d="M18 13h12v6c0 5-2.7 8-6 8s-6-3-6-8v-6Z" fill="#fff"/>'
        '<path d="M18 15h-4v3c0 3 1.5 5 4 5M30 15h4v3c0 3-1.5 5-4 5" fill="none" stroke="#fff" stroke-width="2.2"/>'
        '<path d="M24 27v5m-5 0h10m-8 3h6" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/>'
    )


def icon_preview() -> str:
    # 赛事前瞻：蓝绿渐变六边形 + 白色 F 状旗帜（对齐截图 Predict）
    return _wrap(
        _grad('g1', '#3b82f6', '#06b6d4') + _shadow() +
        f'<polygon points="{_hex(24,24,20)}" fill="url(#g1)" filter="url(#fs)"/>'
        '<path d="M18 13v22M18 14h13l-3 6h-10" fill="none" stroke="#fff" stroke-width="3.4" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M28 20h8l-2.6 5.2H28" fill="#fff" opacity=".9"/>'
    )


def icon_calendar() -> str:
    # 比赛列表：青色圆角方块 + 白色日历
    return _wrap(
        _grad('g2', '#22d3ee', '#0891b2') + _shadow() +
        '<rect x="4" y="4" width="40" height="40" rx="11" fill="url(#g2)" filter="url(#fs)"/>'
        '<rect x="13" y="15" width="22" height="20" rx="3" fill="#fff"/>'
        '<path d="M13 21h22" stroke="#0e7490" stroke-width="2"/>'
        '<path d="M18 12v6M30 12v6" stroke="#fff" stroke-width="3" stroke-linecap="round"/>'
        '<circle cx="19" cy="27" r="1.8" fill="#0891b2"/><circle cx="24" cy="27" r="1.8" fill="#0891b2"/>'
        '<circle cx="29" cy="27" r="1.8" fill="#0891b2"/>'
    )


def icon_archive() -> str:
    # 历史归档：石板色圆角方块 + 白色档案盒
    return _wrap(
        _grad('g3', '#64748b', '#334155') + _shadow() +
        '<rect x="4" y="4" width="40" height="40" rx="11" fill="url(#g3)" filter="url(#fs)"/>'
        '<path d="M13 17h22v18H13z" fill="#fff"/>'
        '<path d="M11 12h26v5H11z" fill="#fff" opacity=".85"/>'
        '<path d="M20 25h8" stroke="#475569" stroke-width="2.4" stroke-linecap="round"/>'
    )


def icon_depth() -> str:
    # 深度数据：靛蓝圆角方块 + 白色柱状图
    return _wrap(
        _grad('g4', '#818cf8', '#4f46e5') + _shadow() +
        '<rect x="4" y="4" width="40" height="40" rx="11" fill="url(#g4)" filter="url(#fs)"/>'
        '<rect x="13" y="26" width="5" height="9" rx="1.5" fill="#fff"/>'
        '<rect x="22" y="19" width="5" height="16" rx="1.5" fill="#fff"/>'
        '<rect x="31" y="14" width="5" height="21" rx="1.5" fill="#fff"/>'
    )


def icon_odds() -> str:
    # 赔率数据：橙色圆角方块 + 白色趋势线
    return _wrap(
        _grad('g5', '#fb923c', '#ea580c') + _shadow() +
        '<rect x="4" y="4" width="40" height="40" rx="11" fill="url(#g5)" filter="url(#fs)"/>'
        '<path d="M12 33l8-9 6 4 10-12" fill="none" stroke="#fff" stroke-width="3" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M30 16h6v6" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def icon_filter() -> str:
    # 指标筛选：紫色圆形 + 白色漏斗
    return _wrap(
        _grad('g6', '#a78bfa', '#7c3aed') + _shadow() +
        '<circle cx="24" cy="24" r="20" fill="url(#g6)" filter="url(#fs)"/>'
        '<path d="M14 16h20l-8 9v9l-4 2v-11l-8-9Z" fill="#fff"/>'
    )


def icon_search() -> str:
    # 站内搜索：蓝色圆形 + 白色放大镜
    return _wrap(
        _grad('g7', '#60a5fa', '#2563eb') + _shadow() +
        '<circle cx="24" cy="24" r="20" fill="url(#g7)" filter="url(#fs)"/>'
        '<circle cx="22" cy="22" r="7" fill="none" stroke="#fff" stroke-width="3"/>'
        '<path d="M27 27l7 7" stroke="#fff" stroke-width="3.4" stroke-linecap="round"/>'
    )


def icon_resonance() -> str:
    # 趋势共振：玫红圆角方块 + 双线交汇
    return _wrap(
        _grad('g8', '#fb7185', '#e11d48') + _shadow() +
        '<rect x="4" y="4" width="40" height="40" rx="11" fill="url(#g8)" filter="url(#fs)"/>'
        '<path d="M12 30c6 0 8-14 14-14s7 10 10 10" fill="none" stroke="#fff" stroke-width="2.8" stroke-linecap="round"/>'
        '<path d="M12 18c6 0 8 12 14 12s7-8 10-8" fill="none" stroke="#fff" stroke-width="2.8" '
        'stroke-linecap="round" opacity=".65"/>'
    )


def icon_elo() -> str:
    # Elo：深蓝圆形 + 白色盾牌评级
    return _wrap(
        _grad('g9', '#3b82f6', '#1e40af') + _shadow() +
        '<circle cx="24" cy="24" r="20" fill="url(#g9)" filter="url(#fs)"/>'
        '<path d="M24 13l9 4v8c0 6-4 9-9 11-5-2-9-5-9-11v-8l9-4Z" fill="#fff"/>'
        '<path d="M20 24l3 3 5-6" fill="none" stroke="#1e40af" stroke-width="2.6" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )


def icon_leagues() -> str:
    # 联赛横比：琥珀圆角方块 + 白色奖杯阵列
    return _wrap(
        _grad('g10', '#fbbf24', '#d97706') + _shadow() +
        '<rect x="4" y="4" width="40" height="40" rx="11" fill="url(#g10)" filter="url(#fs)"/>'
        '<path d="M17 14h14v5c0 4-3 7-7 7s-7-3-7-7v-5Z" fill="#fff"/>'
        '<path d="M17 16h-4v3c0 2 1.5 3.5 4 3.5M31 16h4v3c0 2-1.5 3.5-4 3.5" '
        'fill="none" stroke="#fff" stroke-width="2"/>'
        '<path d="M24 26v5m-6 0h12" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/>'
    )


def icon_niche() -> str:
    # 小众精选：紫罗兰圆形 + 白色钻石
    return _wrap(
        _grad('g11', '#c084fc', '#9333ea') + _shadow() +
        '<circle cx="24" cy="24" r="20" fill="url(#g11)" filter="url(#fs)"/>'
        '<path d="M24 13l10 11-10 11-10-11 10-11Z" fill="#fff"/>'
        '<path d="M14 24h20M24 13v22" stroke="#9333ea" stroke-width="1.6" opacity=".5"/>'
    )


def icon_strategy() -> str:
    # 策略回测：天蓝圆角方块 + 白色计算表
    return _wrap(
        _grad('g12', '#38bdf8', '#0284c7') + _shadow() +
        '<rect x="4" y="4" width="40" height="40" rx="11" fill="url(#g12)" filter="url(#fs)"/>'
        '<rect x="13" y="13" width="22" height="23" rx="3" fill="#fff"/>'
        '<path d="M18 20h3m6 0h3M18 26h3m6 0h3M18 32h3m6 0h3" '
        'stroke="#0284c7" stroke-width="2.4" stroke-linecap="round"/>'
    )


def icon_wallet() -> str:
    # 投注助手：红色圆形 + 白色钱包
    return _wrap(
        _grad('g13', '#f87171', '#dc2626') + _shadow() +
        '<circle cx="24" cy="24" r="20" fill="url(#g13)" filter="url(#fs)"/>'
        '<path d="M13 17h20a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H15a2 2 0 0 1-2-2V17Z" fill="#fff"/>'
        '<path d="M13 19h20v4H13z" fill="#fca5a5"/>'
        '<circle cx="28" cy="28" r="2" fill="#dc2626"/>'
    )


def icon_article() -> str:
    # 赛事文章：靛蓝圆角方块 + 白色文档
    return _wrap(
        _grad('g14', '#818cf8', '#4338ca') + _shadow() +
        '<rect x="4" y="4" width="40" height="40" rx="11" fill="url(#g14)" filter="url(#fs)"/>'
        '<path d="M15 12h13l5 5v19H15z" fill="#fff"/>'
        '<path d="M28 12v5h5" fill="#c7d2fe"/>'
        '<path d="M19 24h10M19 28h10M19 32h7" stroke="#4338ca" stroke-width="2" stroke-linecap="round"/>'
    )


# 与 render_features.items 顺序一一对应
ICONS = [
    icon_worldcup, icon_preview, icon_calendar, icon_archive, icon_depth,
    icon_odds, icon_filter, icon_search, icon_resonance, icon_elo,
    icon_leagues, icon_niche, icon_strategy, icon_wallet, icon_article,
]


def icon(index: int) -> str:
    if 0 <= index < len(ICONS):
        return ICONS[index]()
    return icon_preview()
