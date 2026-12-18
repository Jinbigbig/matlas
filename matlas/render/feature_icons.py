"""功能页图标：扁平彩色符号（对齐目标站快捷入口的图标风格）。

目标站的功能入口图标是直接的彩色图形本身，没有底色方块。
这里 14 枚图标统一 48x48 视图，主体占 30-36px，纯色填充 + 少量明暗色，
无渐变无阴影，可离线内嵌、零外部依赖。

顺序与 render_features 的 items 一致。
"""
from __future__ import annotations

_S = 'xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"'

# 14 枚功能图标：直接输出彩色图形，不套底色方块。
_ICONS = [
    # 0 赛事前瞻 — 蓝色报表 + 白色上扬折线 + 绿色圆点
    '<rect x="7" y="8" width="34" height="32" rx="8" fill="#3b82f6"/>'
    '<path d="M14 29l7-7 5 4 7-8" stroke="#fff" stroke-width="3.4" fill="none" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="33" cy="18" r="2.6" fill="#34d399"/>',
    # 1 比赛列表 — 蓝色日历
    '<rect x="7" y="9" width="34" height="31" rx="8" fill="#3b82f6"/>'
    '<path d="M7 18.5h34" stroke="#fff" stroke-width="2.4" opacity=".55"/>'
    '<rect x="13" y="5" width="4.5" height="8" rx="2.2" fill="#1d4ed8"/>'
    '<rect x="30.5" y="5" width="4.5" height="8" rx="2.2" fill="#1d4ed8"/>'
    '<circle cx="16" cy="26" r="2.2" fill="#fff"/>'
    '<circle cx="24" cy="26" r="2.2" fill="#fff"/>'
    '<circle cx="32" cy="26" r="2.2" fill="#fff"/>'
    '<circle cx="16" cy="33" r="2.2" fill="#fff"/>'
    '<circle cx="24" cy="33" r="2.2" fill="#fff"/>',
    # 2 历史归档 — 灰蓝归档盒
    '<rect x="7" y="9" width="34" height="9" rx="3.5" fill="#64748b"/>'
    '<path d="M10 18h28v18a4 4 0 0 1-4 4H14a4 4 0 0 1-4-4z" fill="#94a3b8"/>'
    '<rect x="19" y="24" width="10" height="3.6" rx="1.8" fill="#fff"/>',
    # 3 深度数据 — 靛蓝柱状图
    '<rect x="9" y="24" width="8" height="16" rx="3" fill="#a5b4fc"/>'
    '<rect x="20" y="16" width="8" height="24" rx="3" fill="#6366f1"/>'
    '<rect x="31" y="9" width="8" height="31" rx="3" fill="#4338ca"/>',
    # 4 赔率数据 — 深蓝上扬曲线 + 端点
    '<path d="M8 34l10-10 7 6 13-16" stroke="#1d4ed8" stroke-width="4.5" fill="none" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="38" cy="14" r="4" fill="#1d4ed8"/>',
    # 5 指标筛选 — 青蓝漏斗
    '<path d="M8 12a3.5 3.5 0 0 1 3.5-3.5h25a3.5 3.5 0 0 1 2.6 5.8L28.4 25.7v10.6a2.8 2.8 0 0 1-4 2.5l-5-2.5a2.8 2.8 0 0 1-1.5-2.5V25.7L8.6 14.3A3.5 3.5 0 0 1 8 12z" fill="#0ea5c6"/>',
    # 6 站内搜索 — 蓝色放大镜
    '<circle cx="21" cy="21" r="11.5" fill="none" stroke="#3b82f6" stroke-width="5.2"/>'
    '<path d="M30 30l9.5 9.5" stroke="#2563eb" stroke-width="5.2" stroke-linecap="round"/>',
    # 7 趋势共振 — 青绿双波交汇
    '<path d="M7 19c6-7 11-7 17 0s11 7 17 0" stroke="#0d9488" stroke-width="4.2" fill="none" stroke-linecap="round"/>'
    '<path d="M7 29c6 7 11 7 17 0s11-7 17 0" stroke="#5eead4" stroke-width="4.2" fill="none" stroke-linecap="round"/>',
    # 8 Elo 评级 — 深蓝盾牌 + 对勾
    '<path d="M24 6l14 5v11c0 9-6 15-14 18-8-3-14-9-14-18V11z" fill="#1e293b"/>'
    '<path d="M17.5 24l4.8 4.8L31 19" stroke="#fff" stroke-width="3.8" fill="none" '
    'stroke-linecap="round" stroke-linejoin="round"/>',
    # 9 联赛横比 — 琥珀奖杯
    '<path d="M15 7h18v10a9 9 0 0 1-18 0z" fill="#f59e0b"/>'
    '<path d="M15 10H8v3.5A6.5 6.5 0 0 0 13 20M33 10h7v3.5A6.5 6.5 0 0 1 35 20" '
    'stroke="#f59e0b" stroke-width="3.2" fill="none" stroke-linecap="round"/>'
    '<rect x="21.5" y="26" width="5" height="7" fill="#f59e0b"/>'
    '<rect x="14" y="33" width="20" height="6" rx="2.5" fill="#d97706"/>',
    # 10 小众精选 — 绿色靶心
    '<circle cx="24" cy="24" r="16" fill="none" stroke="#10b981" stroke-width="4.6"/>'
    '<circle cx="24" cy="24" r="8.5" fill="none" stroke="#10b981" stroke-width="4.6"/>'
    '<circle cx="24" cy="24" r="3.4" fill="#059669"/>',
    # 11 策略回测 — 紫色坐标系 + 折线
    '<path d="M10 8v30h30" stroke="#8b5cf6" stroke-width="4.2" fill="none" stroke-linecap="round"/>'
    '<path d="M15.5 31l8-8 6 4 10-12" stroke="#6d28d9" stroke-width="4.2" fill="none" '
    'stroke-linecap="round" stroke-linejoin="round"/>',
    # 12 投注助手 — 蓝色钱包
    '<rect x="7" y="12" width="34" height="26" rx="6.5" fill="#3b82f6"/>'
    '<path d="M7 20h34" stroke="#2563eb" stroke-width="3"/>'
    '<rect x="28" y="24" width="13" height="8.5" rx="4.2" fill="#bfdbfe"/>'
    '<circle cx="34" cy="28.2" r="1.9" fill="#2563eb"/>',
    # 13 赛事文章 — 灰蓝文档
    '<path d="M11 7h17l9 9v24a3.5 3.5 0 0 1-3.5 3.5H11A3.5 3.5 0 0 1 7.5 40V10.5A3.5 3.5 0 0 1 11 7z" fill="#64748b"/>'
    '<path d="M28 7v9h9" fill="#94a3b8"/>'
    '<rect x="14.5" y="22" width="19" height="3.2" rx="1.6" fill="#fff"/>'
    '<rect x="14.5" y="29" width="13" height="3.2" rx="1.6" fill="#fff"/>',
]


def icon(index: int) -> str:
    if 0 <= index < len(_ICONS):
        body = _ICONS[index]
    else:
        body = _ICONS[0]
    return f'<svg {_S}>{body}</svg>'
