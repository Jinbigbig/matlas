"""功能页图标（FotMob App 扁平简约风格）。

对齐用户提供的 FotMob「More」页截图：每枚图标是一枚独立的 app 图标——
纯色圆角方块/圆形底 + 单个简约白色几何符号，扁平、无渐变、无高光、无阴影。
截图里的「预测 / 阵容构建器 / 电视节目表 / 转会中心」正是这种观感。

本站 14 个功能各配一枚语义对应的图标（世界杯已归入联赛，不单列）。
主色沿用全站主题蓝 #2563eb，个别功能按语义用辅助色，但保持扁平统一。

每枚图标输出内联 <svg viewBox="0 0 48 48">，直接放进 .feat-ico 容器
（该容器不套背景色，由 SVG 自带）。
"""
from __future__ import annotations

_S = 'xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"'
WHITE = "#fff"


def _svg(bg: str, symbol: str, shape: str = "rect") -> str:
    """统一外壳：纯色底形状 + 简约白色符号，扁平无特效。"""
    if shape == "circle":
        base = f'<circle cx="24" cy="24" r="20" fill="{bg}"/>'
    else:
        base = f'<rect x="4" y="4" width="40" height="40" rx="12" fill="{bg}"/>'
    return f'<svg {_S}>{base}{symbol}</svg>'


def _s(strokes: str) -> str:
    """白色描边组（统一线宽/圆角，保持简约一致）。"""
    return (f'<g fill="none" stroke="{WHITE}" stroke-width="2.6" '
            f'stroke-linecap="round" stroke-linejoin="round">{strokes}</g>')


# ---------------- 14 枚功能图标 ----------------

def icon_preview() -> str:
    # 赛事前瞻：蓝底 + 白色向上趋势箭头（预测走向）
    return _svg("#2563eb", _s(
        '<path d="M13 31l7-7 5 4 10-11"/>'
        '<path d="M29 17h6v6"/>'))


def icon_calendar() -> str:
    # 比赛列表：蓝底 + 白色日历
    return _svg("#2563eb", _s(
        '<rect x="13" y="14" width="22" height="21" rx="3"/>'
        '<path d="M13 20h22M19 11v6M29 11v6"/>'))


def icon_archive() -> str:
    # 历史归档：蓝底 + 白色档案盒/抽屉
    return _svg("#2563eb", _s(
        '<rect x="12" y="15" width="24" height="6" rx="2"/>'
        '<path d="M14 21v12h20V21"/>'
        '<path d="M21 26h6"/>'))


def icon_depth() -> str:
    # 深度数据：蓝底 + 白色柱状图
    return _svg("#2563eb", _s(
        '<path d="M14 34V24M21 34V18M28 34V27M35 34V13"/>'))


def icon_odds() -> str:
    # 赔率数据：蓝底 + 白色赔率斜杠与两端点
    return _svg("#2563eb", _s(
        '<path d="M16 32L32 16"/>'
        '<circle cx="17" cy="17" r="4"/>'
        '<circle cx="31" cy="31" r="4"/>'))


def icon_filter() -> str:
    # 指标筛选：蓝底 + 白色漏斗
    return _svg("#2563eb", _s(
        '<path d="M12 14h24l-9 11v8l-6 3v-11Z"/>'))


def icon_search() -> str:
    # 站内搜索：蓝底 + 白色放大镜
    return _svg("#2563eb", _s(
        '<circle cx="21" cy="21" r="8"/>'
        '<path d="M27 27l7 7"/>'))


def icon_resonance() -> str:
    # 趋势共振：蓝底 + 白色双线波动
    return _svg("#2563eb", _s(
        '<path d="M11 20l6-5 6 5 6-5 8 5"/>'
        '<path d="M11 30l6 5 6-5 6 5 8-5"/>'))


def icon_elo() -> str:
    # Elo 评级：蓝底 + 白色盾牌
    return _svg("#2563eb", _s(
        '<path d="M24 11l11 4v9c0 8-5 12-11 14-6-2-11-6-11-14v-9Z"/>'
        '<path d="M19 24l4 4 6-7"/>'))


def icon_leagues() -> str:
    # 联赛横比：蓝底 + 白色奖杯
    return _svg("#2563eb", _s(
        '<path d="M17 14h14v7c0 4-3 6-7 6s-7-2-7-6v-7Z"/>'
        '<path d="M17 16h-4v3c0 3 2 4 4 4M31 16h4v3c0 3-2 4-4 4"/>'
        '<path d="M24 27v5m-5 0h10"/>'))


def icon_niche() -> str:
    # 小众精选：蓝底 + 白色星形
    return _svg("#2563eb", _s(
        '<path d="M24 12l3.2 6.5 7.2 1-5.2 5 1.2 7.2L24 28.6 17.6 31.7l1.2-7.2'
        '-5.2-5 7.2-1Z"/>'))


def icon_strategy() -> str:
    # 策略回测：蓝底 + 白色回溯箭头
    return _svg("#2563eb", _s(
        '<path d="M34 20a11 11 0 1 0-3 9"/>'
        '<path d="M34 13v7h-7"/>'))


def icon_wallet() -> str:
    # 投注助手：蓝底 + 白色钱包
    return _svg("#2563eb", _s(
        '<rect x="12" y="16" width="24" height="17" rx="3"/>'
        '<path d="M12 21h24M30 27h3"/>'))


def icon_article() -> str:
    # 赛事文章：蓝底 + 白色文稿
    return _svg("#2563eb", _s(
        '<path d="M15 12h18v24H15z"/>'
        '<path d="M19 19h10M19 24h10M19 29h6"/>'))


# 与 render_features.items 顺序一一对应（14 项，世界杯已移除）
ICONS = [
    icon_preview, icon_calendar, icon_archive, icon_depth,
    icon_odds, icon_filter, icon_search, icon_resonance, icon_elo,
    icon_leagues, icon_niche, icon_strategy, icon_wallet, icon_article,
]


def icon(index: int) -> str:
    if 0 <= index < len(ICONS):
        return ICONS[index]()
    return icon_preview()
