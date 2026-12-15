"""功能页图标：FotMob 风格「彩色圆角方块 + 品牌符号」。

风格对齐用户提供的参考图：每个功能一枚圆角方块，纯色底 + 简洁符号，
配色与含义对应（预测=蓝绿多边形、日历=蓝、归档=灰蓝、数据=柱图、
赔率=升势、筛选=漏斗、搜索=放大镜、共振=双线、Elo=盾、联赛=奖杯、
精选=靶心、回测=折线、投注=钱包、文章=文档）。样式趋同：统一 48x48
圆角方块、符号居中、描边与填充克制，无渐变无阴影，可离线内嵌、零外部依赖。

每枚输出内联 <svg viewBox="0 0 48 48">。顺序与 render_features 的 items 一致。
"""
from __future__ import annotations

_S = 'xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"'


def _svg(bg: str, body: str, stroke: str = "#ffffff") -> str:
    """圆角方块底 + 居中符号（24x24 视图平移到 12,12）。"""
    return (
        f'<svg {_S}><rect x="2" y="2" width="44" height="44" rx="13" fill="{bg}"/>'
        f'<g transform="translate(12 12)" fill="none" stroke="{stroke}" '
        f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        f'{body}</g></svg>')


# 14 枚功能图标：(底色, 符号 body, 描边色)
# 符号用 24x24 坐标系，居中描画，语义贴合每项功能名称。
_ICONS = [
    # 0 赛事前瞻 — 蓝绿渐变感的蓝底 + 向上折线（前瞻/报告）
    ("#2563eb", '<path d="M3 17l6-6 4 4 8-9"/><path d="M17 6h4v4"/>'),
    # 1 比赛列表 — 天蓝底 + 日历网格
    ("#3b82f6", '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>'),
    # 2 历史归档 — 石板蓝底 + 归档盒
    ("#64748b", '<rect x="3" y="4" width="18" height="4" rx="1"/><path d="M5 8v11a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8M10 12h4"/>'),
    # 3 深度数据 — 靛蓝底 + 柱状图
    ("#4f46e5", '<path d="M4 20V4M4 20h17"/><rect x="7" y="12" width="3" height="5"/><rect x="12" y="8" width="3" height="9"/><rect x="17" y="5" width="3" height="12"/>'),
    # 4 赔率数据 — 深蓝底 + 上扬曲线 + 点
    ("#1e40af", '<path d="M3 18l5-5 4 3 9-10"/><circle cx="21" cy="6" r="1.6" fill="#fff" stroke="none"/>'),
    # 5 指标筛选 — 青蓝底 + 漏斗
    ("#0891b2", '<path d="M3 5h18l-7 8v6l-4 2v-8z"/>'),
    # 6 站内搜索 — 蓝底 + 放大镜
    ("#2563eb", '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/>'),
    # 7 趋势共振 — 蓝绿底 + 双向汇合线
    ("#0d9488", '<path d="M3 7c5 0 6 10 9 10s4-10 9-10"/><path d="M3 17c5 0 6-10 9-10s4 10 9 10" opacity=".55"/>'),
    # 8 Elo 评级 — 深蓝底 + 盾牌
    ("#1e293b", '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>'),
    # 9 联赛横比 — 金橙底 + 奖杯
    ("#d97706", '<path d="M8 4h8v5a4 4 0 0 1-8 0z"/><path d="M8 6H5v2a3 3 0 0 0 3 3M16 6h3v2a3 3 0 0 1-3 3M12 13v4M8 20h8M10 17h4"/>'),
    # 10 小众精选 — 祖母绿底 + 靶心
    ("#059669", '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.6" fill="#fff" stroke="none"/>'),
    # 11 策略回测 — 紫蓝底 + 折线与网格
    ("#7c3aed", '<path d="M4 20V4M4 20h17"/><path d="M6 15l4-4 3 2 6-7"/>'),
    # 12 投注助手 — 蓝底 + 钱包
    ("#2563eb", '<rect x="3" y="6" width="18" height="14" rx="2"/><path d="M3 10h18M16 14h2"/>'),
    # 13 赛事文章 — 蓝灰底 + 文档
    ("#475569", '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v5h4M9 12h6M9 16h6"/>'),
]


def icon(index: int) -> str:
    if 0 <= index < len(_ICONS):
        bg, body, *rest = _ICONS[index]
        stroke = rest[0] if rest else "#ffffff"
        return _svg(bg, body, stroke)
    bg, body, *rest = _ICONS[0]
    return _svg(bg, body, rest[0] if rest else "#ffffff")
