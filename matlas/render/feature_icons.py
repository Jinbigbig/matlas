"""功能页图标：Lucide 开源图标库（ISC 协议，可商用）的简约线性图标。

来源：https://github.com/lucide-icons/lucide v0.468.0，14 枚语义对应图标
（趋势/日历/归档/柱状/盘口/筛选/搜索/共振/王冠/奖杯/精选/雷达/钱包/文档）。
风格：纯色主题蓝圆角底 + 白色中空线性符号，扁平无渐变高光阴影——对齐 FotMob App 图标观感。
每枚输出内联 <svg viewBox="0 0 48 48">，Lucide 24x24 路径居中嵌入。
ISC License: (c) 2023 Luca Barto and Lucide contributors.
"""
from __future__ import annotations

_S = 'xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"'
_WHITE = "#fff"


def _svg(body: str, bg: str = "#2563eb") -> str:
    """蓝底圆角方块 + 白色 Lucide 线性符号（24x24 路径居中）。"""
    return (
        f'<svg {_S}><rect x="2" y="2" width="44" height="44" rx="13" fill="{bg}"/>'
        f'<g transform="translate(12 12)" stroke="{_WHITE}" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round" fill="none">{body}</g></svg>')


# 14 枚功能图标（语义顺序与 render_features 的 items 一致）
_BODIES = [
    # 赛事前瞻 (chart-no-axes-combined)
    '<path d="M12 16v5" /> <path d="M16 14v7" /> <path d="M20 10v11" /> <path d="m22 3-8.646 8.646a.5.5 0 0 1-.708 0L9.354 8.354a.5.5 0 0 0-.707 0L2 15" /> <path d="M4 18v3" /> <path d="M8 14v7" />',
    # 比赛列表 (calendar-days)
    '<path d="M8 2v4" /> <path d="M16 2v4" /> <rect width="18" height="18" x="3" y="4" rx="2" /> <path d="M3 10h18" /> <path d="M8 14h.01" /> <path d="M12 14h.01" /> <path d="M16 14h.01" /> <path d="M8 18h.01" /> <path d="M12 18h.01" /> <path d="M16 18h.01" />',
    # 历史归档 (archive)
    '<rect width="20" height="5" x="2" y="3" rx="1" /> <path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8" /> <path d="M10 12h4" />',
    # 深度数据 (chart-column)
    '<path d="M3 3v16a2 2 0 0 0 2 2h16" /> <path d="M18 17V9" /> <path d="M13 17V5" /> <path d="M8 17v-3" />',
    # 赔率数据 (circle-dollar-sign)
    '<circle cx="12" cy="12" r="10" /> <path d="M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8" /> <path d="M12 18V6" />',
    # 指标筛选 (sliders-horizontal)
    '<line x1="21" x2="14" y1="4" y2="4" /> <line x1="10" x2="3" y1="4" y2="4" /> <line x1="21" x2="12" y1="12" y2="12" /> <line x1="8" x2="3" y1="12" y2="12" /> <line x1="21" x2="16" y1="20" y2="20" /> <line x1="12" x2="3" y1="20" y2="20" /> <line x1="14" x2="14" y1="2" y2="6" /> <line x1="8" x2="8" y1="10" y2="14" /> <line x1="16" x2="16" y1="18" y2="22" />',
    # 站内搜索 (search)
    '<circle cx="11" cy="11" r="8" /> <path d="m21 21-4.3-4.3" />',
    # 趋势共振 (trending-up)
    '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17" /> <polyline points="16 7 22 7 22 13" />',
    # Elo评级 (crown)
    '<path d="M11.562 3.266a.5.5 0 0 1 .876 0L15.39 8.87a1 1 0 0 0 1.516.294L21.183 5.5a.5.5 0 0 1 .798.519l-2.834 10.246a1 1 0 0 1-.956.734H5.81a1 1 0 0 1-.957-.734L2.02 6.02a.5.5 0 0 1 .798-.519l4.276 3.664a1 1 0 0 0 1.516-.294z" /> <path d="M5 21h14" />',
    # 联赛横比 (trophy)
    '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6" /> <path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18" /> <path d="M4 22h16" /> <path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22" /> <path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22" /> <path d="M18 2H6v7a6 6 0 0 0 12 0V2Z" />',
    # 小众精选 (gem)
    '<path d="M6 3h12l4 6-10 13L2 9Z" /> <path d="M11 3 8 9l4 13 4-13-3-6" /> <path d="M2 9h20" />',
    # 策略回测 (radar)
    '<path d="M19.07 4.93A10 10 0 0 0 6.99 3.34" /> <path d="M4 6h.01" /> <path d="M2.29 9.62A10 10 0 1 0 21.31 8.35" /> <path d="M16.24 7.76A6 6 0 1 0 8.23 16.67" /> <path d="M12 18h.01" /> <path d="M17.99 11.66A6 6 0 0 1 15.77 16.67" /> <circle cx="12" cy="12" r="2" /> <path d="m13.41 10.59 5.66-5.66" />',
    # 投注助手 (wallet)
    '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1" /> <path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4" />',
    # 赛事文章 (file-text)
    '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z" /> <path d="M14 2v4a2 2 0 0 0 2 2h4" /> <path d="M10 9H8" /> <path d="M16 13H8" /> <path d="M16 17H8" />',
]


def icon(index: int) -> str:
    if 0 <= index < len(_BODIES):
        return _svg(_BODIES[index])
    return _svg(_BODIES[0])
