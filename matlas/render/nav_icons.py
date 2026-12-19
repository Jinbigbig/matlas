"""顶栏展开菜单徽章图标：彩色圆形/圆角方形底 + 白色图形（48x48，纯内联 SVG）。

与 prototype/next-match/lib/navIcons.ts 同源；数据统计 + 功能页 12 项，顺序与 render_features 一致。
"""
from __future__ import annotations

_S = 'xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" aria-hidden="true"'

_BADGES = [
    ("data", "数据统计", "data.html", "<defs><linearGradient id=\"nvi-data\" x1=\"0\" y1=\"0\" x2=\"1\" y2=\"1\"><stop offset=\"0\" stop-color=\"#4f9cf9\"/><stop offset=\"1\" stop-color=\"#2563eb\"/></linearGradient></defs><circle cx=\"24\" cy=\"24\" r=\"21\" fill=\"url(#nvi-data)\"/><rect x=\"13.5\" y=\"26\" width=\"5\" height=\"9.5\" rx=\"2\" fill=\"#fff\"/><rect x=\"21.5\" y=\"20\" width=\"5\" height=\"15.5\" rx=\"2\" fill=\"#fff\"/><rect x=\"29.5\" y=\"13.5\" width=\"5\" height=\"22\" rx=\"2\" fill=\"#fff\"/>"),
    ("preview", "赛事前瞻", "preview/", "<defs><linearGradient id=\"nvi-preview\" x1=\"0\" y1=\"0\" x2=\"1\" y2=\"1\"><stop offset=\"0\" stop-color=\"#38bdf8\"/><stop offset=\"1\" stop-color=\"#1e3a8a\"/></linearGradient></defs><circle cx=\"24\" cy=\"24\" r=\"21\" fill=\"url(#nvi-preview)\"/><path d=\"M24 10.5l3.5 10 10 3.5-10 3.5-3.5 10-3.5-10-10-3.5 10-3.5z\" fill=\"#fff\"/><circle cx=\"34.5\" cy=\"13.5\" r=\"1.9\" fill=\"#fff\" opacity=\".85\"/>"),
    ("matches", "比赛列表", "matches.html", "<rect x=\"5\" y=\"5\" width=\"38\" height=\"38\" rx=\"12\" fill=\"#12a150\"/><circle cx=\"16\" cy=\"16\" r=\"2.6\" fill=\"#fff\"/><circle cx=\"24\" cy=\"16\" r=\"2.6\" fill=\"#fff\"/><circle cx=\"32\" cy=\"16\" r=\"2.6\" fill=\"#fff\"/><circle cx=\"16\" cy=\"24\" r=\"2.6\" fill=\"#fff\"/><circle cx=\"24\" cy=\"24\" r=\"2.6\" fill=\"#fff\"/><circle cx=\"32\" cy=\"24\" r=\"2.6\" fill=\"#fff\"/><circle cx=\"16\" cy=\"32\" r=\"2.6\" fill=\"#fff\"/><circle cx=\"24\" cy=\"32\" r=\"2.6\" fill=\"#fff\"/><circle cx=\"32\" cy=\"32\" r=\"2.6\" fill=\"#fff\"/>"),
    ("days", "历史归档", "days/", "<circle cx=\"24\" cy=\"24\" r=\"21\" fill=\"#64748b\"/><rect x=\"12\" y=\"13.5\" width=\"24\" height=\"6.5\" rx=\"2.6\" fill=\"#fff\"/><path d=\"M14.5 21.5h19v10a4.5 4.5 0 0 1-4.5 4.5H19a4.5 4.5 0 0 1-4.5-4.5z\" fill=\"#fff\" opacity=\".92\"/><rect x=\"21\" y=\"26\" width=\"6\" height=\"2.8\" rx=\"1.4\" fill=\"#64748b\"/>"),
    ("depth", "深度数据", "depth/", "<circle cx=\"24\" cy=\"24\" r=\"21\" fill=\"#4f46e5\"/><path d=\"M24 10l13.5 7.2L24 24.4 10.5 17.2z\" fill=\"#fff\"/><path d=\"M10.5 24.5L24 31.7l13.5-7.2\" stroke=\"#c7d2fe\" stroke-width=\"3.2\" fill=\"none\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/><path d=\"M10.5 31L24 38.2 37.5 31\" stroke=\"#a5b4fc\" stroke-width=\"3.2\" fill=\"none\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/>"),
    ("odds", "赔率数据", "odds.html", "<circle cx=\"24\" cy=\"24\" r=\"21\" fill=\"#0d9488\"/><path d=\"M11.5 31.5l8-8 5 4 11.5-12.5\" stroke=\"#fff\" stroke-width=\"4\" fill=\"none\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/><path d=\"M29.5 14.5h7.5V22\" stroke=\"#fff\" stroke-width=\"4\" fill=\"none\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/>"),
    ("screen", "指标筛选", "screen.html", "<circle cx=\"24\" cy=\"24\" r=\"21\" fill=\"#0891b2\"/><path d=\"M12 13.5h24L27 25.5v9.2a2 2 0 0 1-1.1 1.8l-3.2 1.7a1.7 1.7 0 0 1-2.5-1.5V25.5z\" fill=\"#fff\" stroke=\"#fff\" stroke-width=\"1.5\" stroke-linejoin=\"round\"/>"),
    ("trends", "趋势共振", "trends.html", "<circle cx=\"24\" cy=\"24\" r=\"21\" fill=\"#059669\"/><path d=\"M10 18.5c5-6 9.3-6 14 0s9 6 14 0\" stroke=\"#fff\" stroke-width=\"3.8\" fill=\"none\" stroke-linecap=\"round\"/><path d=\"M10 29.5c5 6 9.3 6 14 0s9-6 14 0\" stroke=\"#a7f3d0\" stroke-width=\"3.8\" fill=\"none\" stroke-linecap=\"round\"/>"),
    ("elo", "Elo 评级", "elo.html", "<circle cx=\"24\" cy=\"24\" r=\"21\" fill=\"#1e293b\"/><path d=\"M24 10l11.5 4.2v9.2c0 8-5.3 13.1-11.5 16.1-6.2-3-11.5-8.1-11.5-16.1v-9.2z\" fill=\"#fff\"/><path d=\"M18.6 24.5l4 4L30.2 20\" stroke=\"#0d9488\" stroke-width=\"3.6\" fill=\"none\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/>"),
    ("leagues", "联赛横比", "leagues/", "<circle cx=\"24\" cy=\"24\" r=\"21\" fill=\"#f59e0b\"/><path d=\"M15.5 11h17v10a8.6 8.6 0 0 1-17 0z\" fill=\"#fff\"/><path d=\"M15.5 15.5h-5v2.2a5.5 5.5 0 0 0 5.5 5.5M32.5 15.5h5v2.2a5.5 5.5 0 0 1-5.5 5.5\" stroke=\"#fff\" stroke-width=\"2.8\" fill=\"none\" stroke-linecap=\"round\"/><rect x=\"21.5\" y=\"28.5\" width=\"5\" height=\"5.5\" fill=\"#fff\"/><rect x=\"14\" y=\"33\" width=\"20\" height=\"5.5\" rx=\"2.3\" fill=\"#fff\"/>"),
    ("strategy", "策略回测", "strategy.html", "<circle cx=\"24\" cy=\"24\" r=\"21\" fill=\"#7c3aed\"/><path d=\"M14.5 12v23h21\" stroke=\"#ddd6fe\" stroke-width=\"3.2\" fill=\"none\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/><path d=\"M18 29l6-6 4 3 8-10\" stroke=\"#fff\" stroke-width=\"3.8\" fill=\"none\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/><path d=\"M30.5 16h6v6\" stroke=\"#fff\" stroke-width=\"3.4\" fill=\"none\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/>"),
    ("bets", "投注助手", "bets.html", "<circle cx=\"24\" cy=\"24\" r=\"21\" fill=\"#0ea5e9\"/><rect x=\"10.5\" y=\"15.5\" width=\"27\" height=\"19.5\" rx=\"5\" fill=\"#fff\"/><path d=\"M10.5 21.5h27\" stroke=\"#0ea5e9\" stroke-width=\"2.6\"/><rect x=\"26\" y=\"23.5\" width=\"13.5\" height=\"8\" rx=\"4\" fill=\"#bae6fd\"/><circle cx=\"32.5\" cy=\"27.5\" r=\"1.9\" fill=\"#0369a1\"/>"),
    ("review", "赛事文章", "review/", "<circle cx=\"24\" cy=\"24\" r=\"21\" fill=\"#475569\"/><path d=\"M15.5 10h12.8l7.2 7.2V36a3 3 0 0 1-3 3h-17a3 3 0 0 1-3-3V13a3 3 0 0 1 3-3z\" fill=\"#fff\"/><path d=\"M28.3 10l7.2 7.2h-5.2a2 2 0 0 1-2-2z\" fill=\"#cbd5e1\"/><rect x=\"17\" y=\"25\" width=\"15\" height=\"3\" rx=\"1.5\" fill=\"#475569\"/><rect x=\"17\" y=\"31\" width=\"10\" height=\"3\" rx=\"1.5\" fill=\"#475569\"/>"),
]


def badge(key: str, uid: str = "") -> str:
    """返回徽章 SVG；uid 用于同页多处复用（如顶栏菜单 + 页面标题）时区分渐变 id。"""
    for k, _label, _href, body in _BADGES:
        if k == key:
            if uid:
                body = (body.replace(f'id="nvi-{k}"', f'id="nvi-{k}{uid}"')
                            .replace(f'url(#nvi-{k})', f'url(#nvi-{k}{uid})'))
            return f'<svg {_S}>{body}</svg>'
    return ''


def items() -> list[tuple[str, str, str, str]]:
    """(key, label, legacy href, svg html) — 供 layout._nav_menu_html 使用。

    趋势共振已并入指标筛选、Elo已并入深度数据、前瞻/复盘共用赛事报告入口，
    这三个旧入口不再出现在展开菜单；徽章定义保留给合并后页面的标题图标。
    """
    merged = {"preview", "trends", "elo"}
    out = []
    for k, label, href, _body in _BADGES:
        if k in merged:
            continue
        if k == "review":
            label = "赛事报告"
        out.append((k, label, href, badge(k)))
    return out
