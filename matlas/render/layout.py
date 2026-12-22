"""页面外壳：CSS + head（含 JSON-LD）+ 页头页脚。"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from ..config import Config, write_text_safe
from ..models import SCHEMA_VERSION  # noqa: F401  （llms.txt 出口仍引用）
from . import components as C

# CSS 版本号：每次构建变化 → style.css 引用带 ?v=，部署后浏览器不再吃旧缓存
# （此前筛选面板的联动修复因 Pages 10 分钟 CSS 缓存迟迟不生效）
_CSS_VER = str(int(time.time()))
# 站点图标版本：黑色 M 图标，带版本参数避开浏览器/SW 旧缓存
_FAV_VER = "20261218b"

_CSS = """
/* 视觉基准：FotMob（fotmob.com）——浅灰底 #fafafa、白色圆角卡（16px）、
   主文字 #222 / 次文字 #717171、主题蓝 #2563eb、负向红 #dd3636，极简扁平。 */
/* 字体：FotMob 自托管 walsheim（400/500/700），中文回退到系统中文字体。
   @font-face 的 url 相对样式表位置（assets/style.css）解析，故 fonts/ 即可。 */
@font-face { font-family: 'walsheim'; font-style: normal; font-weight: 400;
  font-display: swap; src: url('fonts/walsheim-400.woff2') format('woff2'); }
@font-face { font-family: 'walsheim'; font-style: normal; font-weight: 500;
  font-display: swap; src: url('fonts/walsheim-500.woff2') format('woff2'); }
@font-face { font-family: 'walsheim'; font-style: normal; font-weight: 700;
  font-display: swap; src: url('fonts/walsheim-700.woff2') format('woff2'); }
/* 目标站 fallback 与 Inter 字体（与 fotmob_live.css 同口径，本地自托管） */
@font-face { font-family: 'Inter Fallback'; src: local('Arial');
  ascent-override: 90.44%; descent-override: 22.52%; line-gap-override: 0%; size-adjust: 107.12%; }
@font-face { font-family: 'walsheim Fallback'; src: local('Arial');
  ascent-override: 88.73%; descent-override: 24.16%; line-gap-override: 0%; size-adjust: 101.43%; }
@font-face { font-family: 'Inter'; font-style: normal; font-weight: 100 900; font-display: swap;
  src: url('fonts/inter-cyrillic-ext.woff2') format('woff2');
  unicode-range: U+0460-052F,U+1C80-1C8A,U+20B4,U+2DE0-2DFF,U+A640-A69F,U+FE2E-FE2F; }
@font-face { font-family: 'Inter'; font-style: normal; font-weight: 100 900; font-display: swap;
  src: url('fonts/inter-cyrillic.woff2') format('woff2');
  unicode-range: U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116; }
@font-face { font-family: 'Inter'; font-style: normal; font-weight: 100 900; font-display: swap;
  src: url('fonts/inter-symbols.woff2') format('woff2');
  unicode-range: U+1F00-1FFF; }
@font-face { font-family: 'Inter'; font-style: normal; font-weight: 100 900; font-display: swap;
  src: url('fonts/inter-greek.woff2') format('woff2');
  unicode-range: U+0370-0377,U+037A-037F,U+0384-038A,U+038C,U+038E-03A1,U+03A3-03FF; }
@font-face { font-family: 'Inter'; font-style: normal; font-weight: 100 900; font-display: swap;
  src: url('fonts/inter-vietnamese.woff2') format('woff2');
  unicode-range: U+0102-0103,U+0110-0111,U+0128-0129,U+0168-0169,U+01A0-01A1,U+01AF-01B0,U+0300-0301,U+0303-0304,U+0308-0309,U+0323,U+0329,U+1EA0-1EF9,U+20AB; }
@font-face { font-family: 'Inter'; font-style: normal; font-weight: 100 900; font-display: swap;
  src: url('fonts/inter-latin-ext.woff2') format('woff2');
  unicode-range: U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C4,U+2113,U+2C60-2C7F,U+A720-A7FF; }
@font-face { font-family: 'Inter'; font-style: normal; font-weight: 100 900; font-display: swap;
  src: url('fonts/inter-latin.woff2') format('woff2');
  unicode-range: U+00??,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD; }
:root {
  --bg: #fafafa; --bg2: #ffffff; --ink: #222222; --muted: #717171; --rule: #ededed;
  --accent: #2563eb; --accent2: #2563eb; --accent3: #f59e0b;
  --win: #2563eb; --draw: #9f9f9f; --loss: #dd3636;
  --home: #222222; --away: #222222; --text-muted: #717171;
  --gray-50: #fafafa; --gray-100: #f5f5f5; --gray-200: #ededed;
  --gray-500: #9f9f9f; --gray-700: #383838;
  --blue-50: #eff6ff;
  --hc-h: #222222; --hc-a: #9f9f9f;
  --hc-track: #ededed;
  /* ---- FotMob 设计 token（2026-12-17 从 fotmob_live.css 提取，step 2 对齐） ---- */
  --color-main: #fafafa; --color-card: #ffffff; --color-cardHover: #f5f5f5;
  --color-cardBorder: #f0f0f0; --color-border: #f5f5f5;
  --color-fotMobBlack: #222222; --color-quickSilver: #9f9f9f;
  --font-default: 'walsheim', 'walsheim Fallback', sans-serif;
  --font-inter: 'Inter', 'Inter Fallback', sans-serif;
  --radius-card: 16px;
  --space-page: 80px;
}
*,*::before,*::after { box-sizing: border-box; margin: 0; padding: 0; }
html { -webkit-text-size-adjust: 100%; scroll-behavior: smooth; }
body {
  background: var(--bg); color: var(--ink); line-height: 1.7; min-height: 100vh;
  font-family: 'walsheim', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto,
    'Helvetica Neue', Arial, 'PingFang SC', 'Microsoft YaHei', sans-serif; font-size: 16px;
  /* sticky footer：内容不足一屏时页脚贴住视口底部，不在页脚下方留大片背景空白 */
  display: flex; flex-direction: column;
}
a { color: var(--accent2); text-decoration: none; }
a:hover { text-decoration: underline; }
.wrap { max-width: 1360px; margin: 0 auto; padding: 0 1.5rem; }
main.wrap { flex: 1 0 auto; width: 100%; padding-bottom: 2.5rem; }
footer.site { margin-top: auto; }
/* 只给读屏和搜索引擎的文本（视觉标题用 mc-teams 表达） */
.sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
  overflow: hidden; clip: rect(0,0,0,0); white-space: nowrap; border: 0; }

/* ---------- 提示条与筛选条：对齐 qiuxiaoce 首页 ---------- */
.site-disclaimer { background: #fff1f2; border: 1px solid #fecdd3; color: #9f1239;
  padding: 8px 12px; font-size: 12px; line-height: 1.5; border-radius: 8px;
  margin: 1rem 0 10px; }
.v4-filter-bar { display: flex; justify-content: space-between; align-items: center;
  background: #fff; border-radius: 10px; padding: 10px 14px; gap: 0.75rem;
  box-shadow: 0 1px 3px rgba(0,0,0,0.06); margin-bottom: 12px; }
.v4-date { font-weight: 700; color: #111; font-size: 15px; }
/* 展开式筛选面板：对齐 qiuxiaoce 的 #filter-panel（类型/赛事两行） */
.fp-toggle { position: absolute; opacity: 0; width: 0; height: 0; }
.filter-panel { display: none; background: #fff; border: 1px solid var(--rule);
  border-radius: 8px; padding: 12px 14px; margin: 0 0 12px; }
body:has(#fp-toggle:checked) #filter-panel { display: block; }
.v4-filter-btn { display: flex; align-items: center; gap: 4px; background: #fff;
  border: 1px solid #e5e7eb; padding: 6px 12px; border-radius: 20px; font-size: 13px;
  color: #4b5563; white-space: nowrap; cursor: pointer; }
.v4-filter-btn:hover { color: var(--accent); border-color: #bfdbfe; }
.fp-row { display: flex; align-items: flex-start; gap: 10px; }
.fp-row + .fp-row { margin-top: 10px; }
.fp-label { font-size: 13px; color: #6b7280; flex: none; line-height: 28px; }
.fp-options { display: flex; gap: 8px; flex-wrap: wrap; }
.fp-radio { position: fixed; top: 0; left: 0; opacity: 0; width: 1px; height: 1px; }
.fp-opt { font-size: 13px; padding: 4px 14px; border-radius: 6px; border: 1px solid #e5e7eb;
  background: #fff; color: #4b5563; cursor: pointer; transition: all 0.15s;
  display: inline-block; text-decoration: none; }
.fp-opt:hover { border-color: #bfdbfe; color: var(--accent); text-decoration: none; }
a.fp-opt.active { background: var(--accent); color: #fff; border-color: var(--accent); }
/* 行内 SVG 图标与文字对齐（顶导/卡片头/筛选条统一走这条） */
.card-header svg, .v4-date svg, .v4-filter-btn svg, .feat-ico svg, .page-h1 svg,
.me-avatar svg, .fp-label svg { flex: none; }
.card-header svg { vertical-align: -3px; }
.page-h1 svg { vertical-align: -3px; margin-right: 2px; }
.v4-date svg { vertical-align: -2.5px; margin-right: 2px; }
.v4-filter-btn svg { vertical-align: -2.5px; margin-right: 2px; }
.v4-nav-icon svg { width: 20px; height: 20px; }
.fp-radio:checked + .fp-opt { background: var(--accent); color: #fff; border-color: var(--accent); }
.fp-radio:focus-visible + .fp-opt { outline: 2px solid #bfdbfe; outline-offset: 2px; }
/* 时间行/赔率/投注页日期选择：原生日历控件（input[type=date]，点开即日历面板），
   日期数量无上限；无数据的日期由全局 JS 吸附到最近的有数据日期。
   筛选条上另有 ‹ › 箭头做前后翻日。 */
.date-cal { font-size: 13px; color: #111; background: #fff;
  border: 1px solid #e5e7eb; border-radius: 8px; padding: 6px 10px;
  cursor: pointer; max-width: 260px; font-family: inherit; }
.date-cal:hover { border-color: #bfdbfe; }
.date-cal:focus-visible { outline: 2px solid #bfdbfe; outline-offset: 2px; }
.date-cal::-webkit-calendar-picker-indicator { cursor: pointer; opacity: 0.55; }
.v4-date-nav { display: flex; align-items: center; gap: 8px; min-width: 0; }
.v4-day-arrow { display: flex; align-items: center; justify-content: center;
  width: 28px; height: 28px; border-radius: 50%; border: 1px solid #e5e7eb;
  background: #fff; color: #4b5563; line-height: 1; text-decoration: none; flex: none; }
.v4-day-arrow svg { width: 16px; height: 16px; display: block; }
.v4-day-arrow:hover { color: var(--accent); border-color: #bfdbfe; text-decoration: none; }
.v4-day-arrow.off { opacity: 0.35; pointer-events: none; }
.note-line { color: #9ca3af; font-size: 12px; margin: -4px 0 10px; }

/* ---------- 独立页面：数据统计 / 功能 / 我的 ---------- */
.stats-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 16px 0; }
.stats-main { grid-template-columns: repeat(4, 1fr); }
.stat-card { background: #fff; border: 1px solid var(--rule); border-radius: 10px;
  padding: 18px 12px; text-align: center; }
.stat-num { font-size: 1.6rem; font-weight: 800; color: var(--accent); }
.stat-lbl { font-size: 12px; color: #6b7280; margin-top: 4px; }
.plain-list { margin: 10px 0 0 1.2em; }
.plain-list li { margin: 6px 0; }
.feat-list { list-style: none; margin: 14px 0; padding: 0; display: grid; gap: 10px; }
.feat-grid { display: grid; grid-template-columns: repeat(7, 1fr);
  gap: 6px; margin: 18px 0 8px; }
.feat-item { position: relative; display: flex; flex-direction: column; align-items: center;
  justify-content: center; gap: 10px;
  background: transparent;
  border: 0; border-radius: 14px; padding: 18px 6px 16px; text-align: center;
  text-decoration: none; transition: background 0.18s, box-shadow 0.18s; }
a.feat-item:hover { background: #fff;
  box-shadow: 0 2px 10px rgba(15, 23, 42, 0.06); text-decoration: none; }
/* 功能图标：扁平彩色符号（对齐目标站快捷入口的图标风格）。 */
.feat-ico { width: 38px; height: 38px; flex: none;
  display: inline-flex; align-items: center; justify-content: center; }
.feat-ico svg { width: 100%; height: 100%; display: block; }
.feat-name { font-weight: 600; font-size: 13px; color: #3f4650; display: block; }
@media (max-width: 900px) {
  .feat-grid { grid-template-columns: repeat(5, 1fr); }
}
@media (max-width: 640px) {
  .feat-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 2px; }
  .feat-item { gap: 7px; padding: 10px 2px; border-radius: 12px; }
  .feat-ico { width: 34px; height: 34px; }
  .feat-name { font-size: 12px; }
}
.site-sec { margin: 26px 0 10px; padding-top: 16px; border-top: 1px solid var(--rule); }
.site-sec-h { font-size: 13px; font-weight: 600; color: #9ca3af; margin: 0 0 10px;
  letter-spacing: 0.04em; }
.site-lnks { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.site-lnk { display: block; padding: 12px 14px; border-radius: 12px; background: #fff;
  border: 1px solid var(--rule); text-decoration: none; transition: border-color 0.15s, box-shadow 0.15s; }
a.site-lnk:hover { border-color: #dbe6ff; box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05); text-decoration: none; }
.site-lnk-name { display: block; font-size: 13px; font-weight: 600; color: var(--ink); }
.site-lnk-desc { display: block; font-size: 12px; color: var(--muted); margin-top: 2px; }
@media (max-width: 640px) { .site-lnks { grid-template-columns: 1fr; } }
/* 功能页：分组横线折叠列表（灰头分组卡 + 灰线分隔的功能行） */
.feat-sec { position: relative; background: #fff; border-radius: 14px;
  border: 1px solid #dcdcdc; margin-bottom: 10px; overflow: hidden; }
.feat-sec-toggle { position: absolute; opacity: 0; pointer-events: none; }
.feat-sec-head { display: flex; align-items: center; gap: 8px; padding: 13px 16px;
  background: #f2f2f2; border-bottom: 1px solid #ededed; cursor: pointer; }
.feat-sec-head:hover { background: #ededed; }
.feat-sec-name { font-size: 15px; font-weight: 700; color: #222; }
.feat-sec-n { font-size: 12.5px; color: #9f9f9f; }
.feat-sec-arrow { margin-left: auto; color: #9f9f9f; font-size: 13px;
  transition: transform .15s; }
.feat-sec-toggle:not(:checked) ~ .feat-sec-head { border-bottom: none; }
.feat-sec-toggle:not(:checked) ~ .feat-sec-body { display: none; }
.feat-sec-toggle:not(:checked) ~ .feat-sec-head .feat-sec-arrow {
  transform: rotate(-90deg); }
.feat-row { display: flex; align-items: center; gap: 12px; padding: 12px 16px;
  border-bottom: 1px solid #f0f0f0; text-decoration: none; color: #222; }
.feat-row:last-child { border-bottom: none; }
.feat-row:hover { background: #fafafa; text-decoration: none; }
.feat-row .feat-ico { width: 30px; height: 30px; }
.feat-ico-dot { border-radius: 50%; background: #e8e8e8; }
.feat-row-main { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
.feat-row .feat-name { font-size: 14px; font-weight: 600; color: #222; }
.feat-desc { font-size: 12px; color: #9f9f9f; overflow: hidden;
  text-overflow: ellipsis; white-space: nowrap; }
.feat-row-arrow { flex: none; color: #b0b0b0; font-size: 18px; line-height: 1; }
.me-card { background: #fff; border: 1px solid var(--rule); border-radius: 12px;
  padding: 32px 20px; text-align: center; max-width: 480px; margin: 20px auto; }
.me-avatar { width: 68px; height: 68px; margin: 0 auto; border-radius: 50%;
  background: #eff6ff; color: var(--accent); display: flex; align-items: center;
  justify-content: center; }
.me-avatar svg { width: 34px; height: 34px; }
.me-card h2 { margin: 10px 0 6px; }
@media (max-width: 640px) { .stats-grid { grid-template-columns: repeat(2, 1fr); } }

/* ---------- 页头：白底 + 左 logo + 右上功能按钮，同 qiuxiaoce 的 header ---------- */
header.site {
  background: #fff; color: var(--ink); position: relative; z-index: 99;
  padding: 18px 0; margin-bottom: 18px;
  box-shadow: 0 1px 0 rgba(0,0,0,0.04);
}
header.site .wrap { position: relative; z-index: 1;
  display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; }
.brand { font-weight: 800; font-size: 1.32rem; letter-spacing: -0.03em; color: #222;
  display: flex; align-items: center; gap: 8px; text-decoration: none; }
.brand:hover { text-decoration: none; color: #222; }
.brand .brand-mark { width: 30px; height: 30px; border-radius: 8px;
  background: #222; color: #fff;
  display: inline-flex; align-items: center; justify-content: center;
  font-size: 15px; font-weight: 800; letter-spacing: -0.03em; flex: none; }
.brand span:not(.brand-mark) { font-weight: 400; color: #9f9f9f; font-size: 0.72rem; margin-left: 2px; }
/* 顶部栏：Logo + 搜索 + 菜单按钮；导航链接折叠进下拉菜单 */
.nav-tools { margin-left: auto; display: flex; align-items: center; gap: 8px;
  position: relative; }
.nav-menu-toggle { position: absolute; opacity: 0; pointer-events: none; }
.nav-menu-btn { width: 40px; height: 40px; border-radius: 50%; flex: none;
  display: inline-flex; align-items: center; justify-content: center;
  cursor: pointer; color: #222; }
.nav-menu-btn:hover { background: #f5f5f5; }
.nav-menu-btn svg { width: 22px; height: 22px; }
.nav-menu-mask { display: none; position: fixed; inset: 0; z-index: 90; }
.nav-menu-toggle:checked ~ .nav-menu-mask { display: block; }
nav.site { display: block; visibility: hidden; opacity: 0; pointer-events: none; transform: translateY(-10px) scale(.955);
  transform-origin: 88% 0; transition: opacity .15s ease, transform .22s cubic-bezier(.2,.8,.2,1), visibility 0s linear .22s;
  position: absolute; top: calc(100% + 12px); right: 0; z-index: 120;
  background: #fff; border-radius: 20px; overflow: hidden;
  box-shadow: 0 12px 40px rgba(0,0,0,0.16), 0 2px 8px rgba(0,0,0,0.04);
  width: 356px; max-width: calc(100vw - 24px); font-size: 13px; color: #161616; }
.nav-menu-toggle:checked ~ nav.site { visibility: visible; opacity: 1; pointer-events: auto; transform: translateY(0) scale(1);
  transition: opacity .15s ease, transform .24s cubic-bezier(.2,.8,.2,1), visibility 0s; }
.nav-menu-toggle:checked ~ .nav-menu-btn { background: #f3f4f5; transform: scale(.94); }
.nav-menu-btn { transition: background .18s ease, transform .18s ease; }
nav.site .nav-ci { transition: background .16s ease, color .16s ease, transform .2s cubic-bezier(.2,.8,.2,1), opacity .2s ease;
  opacity: 0; transform: translateY(5px) scale(.96); }
.nav-menu-toggle:checked ~ nav.site .nav-ci { opacity: 1; transform: translateY(0) scale(1); }
.nav-menu-toggle:checked ~ nav.site .nav-ci:nth-child(3n+2) { transition-delay: .025s; }
.nav-menu-toggle:checked ~ nav.site .nav-ci:nth-child(3n+3) { transition-delay: .05s; }
nav.site .nav-menu-head { display: flex; align-items: center; gap: 12px;
  padding: 20px 20px 16px; border-bottom: 1px solid #ededed; }
nav.site .nav-menu-greet { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
nav.site .nav-menu-greet strong { font-size: 16px; font-weight: 800; line-height: 1.35;
  color: #111; letter-spacing: -0.01em; }
nav.site .nav-menu-greet span { font-size: 12px; line-height: 1.35; color: #8c8c8c; }
nav.site .nav-menu-all { margin-left: auto; flex: none; height: 38px; padding: 0 20px;
  border-radius: 999px; background: #111; color: #fff; font-size: 14px; font-weight: 700;
  display: inline-flex; align-items: center; justify-content: center; text-decoration: none; }
nav.site .nav-menu-all:hover { background: #000; color: #fff; text-decoration: none; }
nav.site .nav-menu-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 2px 4px; padding: 12px 12px 16px; }
nav.site .nav-ci { display: flex; flex-direction: column; align-items: center; gap: 7px;
  padding: 10px 4px 8px; border-radius: 16px; color: #161616; font-size: 13px;
  font-weight: 600; line-height: 1.25; white-space: nowrap; text-decoration: none; }
nav.site .nav-ci:hover { color: #111; background: #f5f5f5; text-decoration: none; }
nav.site .nav-ci-ico { width: 38px; height: 38px; display: inline-flex; align-items: center;
  justify-content: center; flex: none; }
nav.site .nav-ci-ico svg { display: block; width: 38px; height: 38px; }
nav.site .nav-ci-lbl { line-height: 1.3; }
nav.site .nav-ci:last-child:nth-child(3n+1) { grid-column: 1 / -1; justify-self: center;
  width: calc((100% - 8px) / 3); }
/* 回顶部：滚过一屏后出现，右下角悬浮（对方同款交互） */
.back-top { position: fixed; right: 22px; bottom: 90px; z-index: 90; width: 42px; height: 42px;
  border-radius: 50%; background: #fff; color: #4b5563; border: 1px solid var(--rule);
  box-shadow: 0 2px 8px rgba(0,0,0,0.12); display: none; align-items: center;
  justify-content: center; cursor: pointer; text-decoration: none; }
.back-top.show { display: inline-flex; }
.back-top:hover { color: var(--accent); border-color: #bfdbfe; }
@media (max-width: 768px) { .back-top { right: 14px; bottom: 76px; } }
nav.site label.is-icon:hover { color: var(--accent); background: #eff6ff; }
/* 顶部搜索框：FotMob 药丸样式，常驻导航最右侧（浅灰底 #f0f0f0 / radius 23px） */
.nav-search-form { position: relative; display: flex; align-items: center; margin-left: 0; }
.nav-search-form > svg { position: absolute; left: 13px; width: 16px; height: 16px;
  color: #717171; pointer-events: none; z-index: 1; }
.nav-search-input { width: 240px; height: 40px; border: 0; outline: none;
  background: #f0f0f0; border-radius: 23px; padding: 0 56px 0 40px;
  font-family: inherit; font-size: 14px; color: #222; }
.nav-search-input::placeholder { color: #717171; }
.nav-search-input:focus { background: #eaeaea; box-shadow: 0 0 0 2px #d8ebe1; }
.nav-kbd { position: absolute; right: 13px; font-size: 11px; color: #9f9f9f;
  pointer-events: none; }
/* FotMob 风格搜索下拉：分类标签 + 联想结果列表 */
.nav-search-panel { position: absolute; top: 48px; right: 0; width: 420px; max-width: 92vw;
  background: #fff; border-radius: 16px; box-shadow: 0 8px 32px rgba(0,0,0,0.16);
  padding: 12px; z-index: 200; }
.nav-search-panel[hidden] { display: none; }
.nsp-tabs { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
.nsp-tab { border: 1px solid #ededed; background: #fff; border-radius: 999px;
  padding: 6px 14px; font-size: 13px; font-family: inherit; color: #383838; cursor: pointer; }
.nsp-tab:hover { background: #f5f5f5; }
.nsp-tab.active { background: #222; color: #fff; border-color: #222; }
.nsp-body { max-height: 380px; overflow-y: auto; }
.nsp-group { font-size: 12px; color: #9f9f9f; padding: 8px 6px 4px; font-weight: 600; }
.nsp-item { display: flex !important; align-items: center; gap: 10px; padding: 9px 8px;
  border-radius: 10px; text-decoration: none; color: #222; width: 100%; box-sizing: border-box; }
.nsp-item:hover { background: #f5f5f5; text-decoration: none; }
.nsp-item img { width: 28px; height: 28px; object-fit: contain; flex: none; border-radius: 50%; }
.nsp-item-ph { width: 28px; height: 28px; border-radius: 50%; background: #f0f0f0; flex: none;
  display: inline-flex; align-items: center; justify-content: center; font-size: 13px; color: #9f9f9f; }
.nsp-item .nsp-main { flex: 1; min-width: 0; }
.nsp-item .nsp-main b { display: block; font-size: 14px; font-weight: 500;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.nsp-item .nsp-main small { color: #9f9f9f; font-size: 12px; }
.nsp-score { font-size: 14px; font-weight: 700; color: #222; }
.nsp-empty { padding: 24px 8px; text-align: center; color: #9f9f9f; font-size: 13px; }
.nsp-all { display: block; text-align: center; padding: 12px; margin-top: 6px;
  border-top: 1px solid #f5f5f5; color: #2563eb; font-size: 13px; text-decoration: none; }
.nsp-all:hover { background: #fafafa; text-decoration: none; }
@media (max-width: 900px) { .nav-search-input { width: 180px; }
  .nav-search-panel { width: 360px; } }
@media (max-width: 640px) { .nav-search-form { display: none; } }
/* 「功能」下拉菜单：悬停/键盘聚焦展开，收纳赔率与投注（盘口 / 记录本） */
.nav-drop { position: relative; }
.nav-drop .nav-menu { display: none; position: absolute; top: 100%; right: 0;
  background: #fff; border: 1px solid #eef2f7; border-radius: 10px;
  box-shadow: 0 6px 18px rgba(15,23,42,0.10); padding: 6px; min-width: 128px;
  z-index: 60; }
.nav-drop:hover .nav-menu, .nav-drop:focus-within .nav-menu { display: block; }
.nav-menu a { display: flex; align-items: center; gap: 6px; padding: 8px 12px;
  border-radius: 8px; font-size: 13px; color: #374151; white-space: nowrap; }
.nav-menu a svg { width: 14px; height: 14px; flex: none; color: #94a3b8; }
.nav-menu a:hover { background: #f1f5f9; color: var(--accent); text-decoration: none; }
.nav-menu a:hover svg { color: var(--accent); }
/* 站内搜索页 / 我的页复用的输入框与按钮（顶部栏药丸搜索见 .nav-search-form） */
.search-input { flex: 1; border: 1px solid var(--rule); border-radius: 8px;
  padding: 9px 14px; font-size: 14px; outline: none; font-family: inherit; }
.search-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px #dbeafe; }
.search-btn { border: none; background: var(--accent); color: #fff; border-radius: 8px;
  padding: 0 18px; cursor: pointer; display: inline-flex; align-items: center; font-family: inherit; }
.search-btn:hover { background: #007a4b; }
.search-quick { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; margin-top: 14px; }
.sq-chip { font-size: 13px; color: #374151; background: #fff; border: 1px solid var(--rule);
  border-radius: 999px; padding: 5px 14px; text-decoration: none; }
.sq-chip:hover { border-color: var(--accent); color: var(--accent); }

/* ---------- 标题层级 ---------- */
main .wrap > h1 { font-weight: 700; font-size: 1.5rem; letter-spacing: -0.01em;
  margin: 1.5rem 0 0.75rem; display: flex; align-items: center; gap: 8px; }
main .wrap > h1.page-h1 svg { width: 24px; height: 24px; vertical-align: 0; margin-right: 0; }
h2 { font-weight: 700; font-size: 1.15rem; margin: 1.6rem 0 0.75rem; }
h3 { font-weight: 700; font-size: 1.15rem; margin: 1.5rem 0 0.75rem; }
h4 { font-size: 0.85rem; font-weight: 600; color: var(--muted); text-transform: uppercase;
  letter-spacing: 0.05em; margin: 1rem 0 0.5rem; }
.sub { color: var(--muted); font-size: 0.85rem; margin: 0 0 1.25rem; }
.rank-tag { font-size: 0.55em; color: var(--text-muted); vertical-align: sub;
  margin-left: 2px; opacity: 0.7; }

/* ---------- 卡片 ---------- */
.card { background: var(--bg2); border-radius: 10px; padding: 1.25rem 1.5rem;
  margin-bottom: 1.25rem; box-shadow: 0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04);
  border: 1px solid var(--rule); display: block; color: inherit; }
a.card:hover { border-color: var(--accent2); text-decoration: none; }
/* 单场页顶部整块沿用列表卡片的外观：无内边距，头部/主体各自带边距 */
.card-match { padding: 0; overflow: hidden; border-radius: 12px; margin-top: 1.25rem; }
.card-match .mc-teams { margin: 0.15rem 0 0; }

/* ===== 单场详情：FotMob 两栏版式（内容 1280 = 960 + 16 + 300，2026-12-17 对齐） ===== */
.fm-match-layout { display: grid; grid-template-columns: minmax(0, 1fr) 320px;
  gap: 16px; align-items: start; margin-top: 1.25rem; }
.fm-match-main { min-width: 0; display: flex; flex-direction: column; gap: 16px; }
.fm-match-side { display: flex; flex-direction: column; gap: 16px; }
@media (max-width: 980px) { .fm-match-layout { grid-template-columns: 1fr; }
  .fm-match-side { display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); } }
@media (max-width: 640px) { .fm-match-side { grid-template-columns: 1fr; } }
/* 顶部比赛卡（FotMob 1:1） */
.fm-mh { padding: 0 !important; overflow: hidden; }
.fm-mh-top { position: relative; display: flex; align-items: center; gap: 12px; padding: 14px 18px;
  border-bottom: 1px solid var(--rule); }
.fm-mh-back { display: inline-flex; align-items: center; gap: 4px; font-size: 15px;
  line-height: 1; color: var(--ink); text-decoration: none; font-weight: 600; }
.fm-mh-back:hover { color: var(--accent); text-decoration: none; }
.fm-mh-lg { position: absolute; left: 50%; transform: translateX(-50%);
  display: inline-flex; align-items: center; gap: 8px; font-weight: 700;
  font-size: 15px; color: var(--ink); white-space: nowrap; }
.fm-mh-lg-icon { width: 22px; height: 22px; object-fit: contain; }
.fm-mh-fav { margin-left: auto; background: #222; color: #fff; border-radius: 16px;
  padding: 6px 16px; font-size: 12px; font-weight: 600; }
.fm-mh-info { display: flex; justify-content: center; flex-wrap: wrap; gap: 24px;
  color: var(--muted); font-size: 12px; padding: 14px 12px 4px; }
.fm-mh-meta-cell { display: inline-flex; align-items: center; gap: 6px; }
.fm-mh-score { display: flex; align-items: center; justify-content: center;
  gap: 22px; padding: 20px 18px 10px; }
.fm-mh-team { display: inline-flex; align-items: center; gap: 12px; min-width: 150px; }
.fm-mh-team.home { justify-content: flex-end; }
.fm-mh-team.away { justify-content: flex-start; }
.fm-mh-tname { font-size: 19px; font-weight: 600; color: #111; white-space: nowrap; }
.fm-mh-crest { width: 40px; height: 40px; object-fit: contain; flex: 0 0 40px; }
.fm-mh-crest-fb { display: inline-flex; width: 40px; height: 40px; align-items: center; justify-content: center; }
.fm-mh-crest-fb img { width: 40px; height: 40px; object-fit: contain; }
.fm-mh-score-mid { position: relative; text-align: center; min-width: 90px; }
.fm-mh-score-num { font-size: 32px; font-weight: 800; color: #111; line-height: 1; }
.fm-mh-ft { display: block; font-size: 12px; color: #6b7280; margin-top: 6px; }
.fm-mh-score-mid .fm-redcards { justify-content: center; margin-bottom: 6px; }
.fm-mh-scorers { display: grid; grid-template-columns: 1fr 24px 1fr; align-items: start;
  gap: 8px; padding: 4px 24px 20px; font-size: 12px; color: #4b5563; }
.fm-mh-sc.col.home { text-align: right; }
.fm-mh-sc.col.away { text-align: left; }
.fm-mh-sc-ball { text-align: center; font-size: 12px; opacity: .7; }
@media (max-width: 560px) {
  .fm-mh-lg { position: static; transform: none; font-size: 13px; }
  .fm-mh-team { min-width: 0; gap: 8px; }
  .fm-mh-tname { font-size: 15px; }
  .fm-mh-crest { width: 32px; height: 32px; flex-basis: 32px; }
  .fm-mh-score { gap: 12px; }
  .fm-mh-score-num { font-size: 26px; }
}
/* 一级 tabs（下划线）在两栏里贴在卡片下方 */
.fm-match-main > .hc-tabs.tabs-top { margin: 0; }
/* 右栏卡片 */
.fm-ms { padding: 16px 18px; }
.fm-ms-t { display: flex; align-items: center; gap: 8px; font-size: 13px;
  font-weight: 600; color: var(--ink); }
.fm-ms-t svg { width: 16px; height: 16px; }
.fm-ms-lg { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 14px; }
.fm-ms-lg img { width: 26px; height: 26px; object-fit: contain; }
.fm-ms-more { display: inline-block; margin-top: 10px; color: var(--accent);
  font-size: 12px; text-decoration: none; }
.fm-ms .wx-card, .fm-ms .ref-card { border: 0; padding: 0; margin: 0; }
/* 右栏场馆卡 */
.mvs-name { display: flex; align-items: center; gap: 8px; font-size: 15px;
  font-weight: 700; color: var(--ink); }
.mvs-name svg { width: 17px; height: 17px; color: #9f9f9f; flex: none; }
.mvs-place { font-size: 12px; color: #9f9f9f; margin: 2px 0 10px 25px; }
.mvs-row { display: flex; justify-content: space-between; align-items: center;
  font-size: 12px; color: #666; padding: 7px 0; border-top: 1px solid var(--rule); }
.mvs-row b { color: #222; font-weight: 600; font-variant-numeric: tabular-nums; }
.mvs-wx b { color: #2563eb; }
.mvs-occ { position: relative; height: 8px; border-radius: 5px; background: #eef0f3;
  margin: 8px 0; overflow: hidden; }
.mvs-occ i { display: block; height: 100%; background: linear-gradient(90deg,#f59e0b,#16a34a); }
.mvs-occ span { position: absolute; right: 6px; top: -3px; font-size: 10px; font-weight: 700; color: #16a34a; }
/* 右栏裁判卡 */
.mref-hd { font-size: 12px; color: #9f9f9f; font-weight: 600; margin-bottom: 10px; }
.mref-row { display: flex; align-items: center; gap: 10px; }
.mref-av { width: 38px; height: 38px; border-radius: 50%; flex: none;
  display: flex; align-items: center; justify-content: center;
  background: #e8eefc; color: #2563eb; font-size: 16px; font-weight: 700; }
.mref-nm { display: flex; flex-direction: column; gap: 1px; }
.mref-nm b { font-size: 14px; color: var(--ink); }
.mref-nm small { font-size: 11px; color: #9f9f9f; }
/* 右栏联赛同轮比分卡 */
.mlg-hd { display: flex; align-items: center; gap: 10px; padding-bottom: 10px;
  border-bottom: 1px solid var(--rule); margin-bottom: 4px; }
.mlg-hd img { width: 30px; height: 30px; object-fit: contain; flex: none; }
.mlg-hd span { display: flex; flex-direction: column; }
.mlg-hd b { font-size: 14px; color: var(--ink); }
.mlg-hd small { font-size: 11px; color: #9f9f9f; margin-top: 1px; }
.mlg-empty { padding: 10px 0 2px; border-top: 1px solid #f0f0f0; color: #9f9f9f; font-size: 12px; line-height: 18px; }
.mlg-match { position: relative; display: block; padding: 8px 44px 8px 0;
  border-bottom: 1px solid #fafafa; text-decoration: none; }
.mlg-match:last-of-type { border-bottom: none; }
.mlg-match.cur { background: #f7f8fa; border-radius: 6px; }
.mlg-line { display: flex; align-items: center; justify-content: space-between; gap: 8px;
  padding: 2px 0; font-size: 12px; }
.mlg-team { display: flex; align-items: center; gap: 6px; color: #333; min-width: 0; }
.mlg-team img { width: 18px; height: 18px; object-fit: contain; flex: none; }
.mlg-team span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.mlg-score { font-weight: 700; color: #222; font-variant-numeric: tabular-nums; }
.mlg-ft { position: absolute; right: 0; top: 50%; transform: translateY(-50%);
  font-size: 10px; color: #bbb; }
/* Match review */
.fm-review { padding: 18px; }
.fm-review-h { font-weight: 700; font-size: 14px; margin-bottom: 12px; }
.fm-review-b { display: flex; gap: 12px; align-items: flex-start; }
.fm-review-b img { width: 110px; height: 76px; object-fit: cover; border-radius: 8px; flex: none; }
.fm-review-b b { display: block; font-size: 14px; color: var(--ink); }
.fm-review-b p { margin: 6px 0 0; color: var(--muted); font-size: 12px; line-height: 1.6; }
.fm-live-note { color: var(--muted); }
.card-header { display: flex; align-items: center; justify-content: space-between;
  flex-wrap: wrap; gap: 0.75rem; margin-bottom: 1rem; padding-bottom: 0.75rem;
  border-bottom: 1px solid var(--rule); font-size: 0.8rem; color: var(--muted); }
.card-header .match-id { font-family: 'SFMono-Regular', Consolas, monospace; font-size: 0.78rem;
  color: var(--muted); background: var(--bg); padding: 0.2rem 0.6rem; border-radius: 4px; }
.card-header .match-league { font-size: 0.78rem; font-weight: 600; color: var(--accent);
  text-transform: uppercase; letter-spacing: 0.05em; }
.card-header .match-time { font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 0.82rem; color: var(--muted); }
.match-teams { display: flex; align-items: center; justify-content: center; gap: 1rem;
  margin: 0.75rem 0; font-size: 1.3rem; font-weight: 700; }
.match-teams .vs { font-family: 'SFMono-Regular', Consolas, monospace; font-size: 0.82rem;
  color: var(--muted); background: var(--bg); padding: 0.3rem 0.8rem; border-radius: 20px;
  font-weight: 400; }
/* 队徽：Team.logo 有值才出现，没有就只剩文字，不留占位框 */
.match-teams .tm { display: inline-flex; align-items: center; gap: 0.5rem; min-width: 0;
  overflow-wrap: anywhere; }
.crest { width: 32px; height: 32px; object-fit: contain; flex: none; }
.mc-team .crest { width: 48px; height: 48px; }
/* 无队徽时的同尺寸圆形占位：取队名首字，保证卡片高度整齐 */
.crest-ph { border-radius: 50%; background: #f3f4f6; color: #9ca3af;
  display: flex; align-items: center; justify-content: center;
  font-size: 18px; font-weight: 700; line-height: 1; }
h1.match-teams .crest { width: 40px; height: 40px; }
.match-teams .home { color: var(--home); }
.match-teams .away { color: var(--away); }
h1.match-teams { justify-content: center; gap: 1rem; margin: 0.5rem 0 0.25rem; }
.card-score { font-family: 'SFMono-Regular', Consolas, monospace; font-size: 0.85rem;
  color: var(--ink); text-align: center; }
.card-score .half { color: var(--muted); font-size: 0.92em; }

/* ---------- 面板 / 洞察 ---------- */
.panel { background: var(--bg2); border-radius: 10px; padding: 1.25rem 1.5rem; margin: 1.25rem 0;
  box-shadow: 0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04); border: 1px solid var(--rule); }
.panel > h3:first-child { margin-top: 0; }
.panel-hint { color: var(--muted); font-size: 0.8rem; margin: 0.25rem 0 0.75rem; }
.insight-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 0.75rem; margin: 0.75rem 0; }
.insight-card { background: var(--bg); padding: 0.75rem 1rem; border-radius: 8px;
  border-left: 3px solid var(--accent); }
.insight-card .insight-label { font-size: 0.72rem; color: var(--muted); text-transform: uppercase;
  letter-spacing: 0.04em; margin-bottom: 0.2rem; }
.insight-card .insight-value { font-size: 0.95rem; font-weight: 600; color: var(--ink); }

/* ---------- 赔率 ---------- */
.odds-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.75rem; margin: 0.75rem 0; }
.odds-item { text-align: center; padding: 0.75rem 0.5rem; background: var(--bg); border-radius: 8px; }
.odds-item .label { font-size: 0.75rem; color: var(--muted); margin-bottom: 0.25rem; }
.odds-item .value { font-family: 'SFMono-Regular', Consolas, monospace; font-size: 1.3rem; font-weight: 700; }
.odds-item .value.win { color: var(--win); }
.odds-item .value.draw { color: var(--draw); }
.odds-item .value.loss { color: var(--loss); }
/* 全玩法与赔率时序：小节标题 + 赔率药丸 */
.of-sec { margin: 1rem 0 0.25rem; }
.of-h { font-size: 0.8rem; font-weight: 700; color: var(--gray-700); margin-bottom: 0.5rem; }
.of-sec table { margin-top: 0.5rem; }

/* ---------- 洞察页：战绩 / 异动 / 健康 ---------- */
.ins-sec { margin: 22px 0; }
.ins-sec h2 { font-size: 1.05rem; font-weight: 700; color: #111; margin: 0 0 8px; }
.art-meta { font-size: 0.8rem; color: #9ca3af; margin: 0 0 12px; }
.art-lead { font-size: 1.05rem; font-weight: 700; color: #111; line-height: 1.6;
  border-left: 3px solid #2563eb; padding-left: 12px; margin: 0 0 18px; }
.art-p { font-size: 0.92rem; color: #374151; line-height: 1.9; margin: 0 0 9px; }
.tbl-wrap { overflow-x: auto; border-radius: 8px; border: 1px solid var(--rule); }
.tbl-wrap table { min-width: 560px; }
.ins-sec .sub { font-size: 0.74rem; color: #6b7280; }
.ins-sec span.up, .ins-sec b.up { color: #dc2626; }
.ins-sec span.down { color: #059669; }
.review-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 8px; }
.review-link { display: block; padding: 9px 12px; background: #fff; border: 1px solid var(--rule);
  border-radius: 8px; font-size: 0.82rem; color: #374151; text-decoration: none; }
.review-link:hover { border-color: #bfdbfe; color: var(--accent); text-decoration: none; }
@media (max-width: 640px) { .review-grid { grid-template-columns: 1fr; } }
/* 赛事文章索引：按日折叠，默认只展开最近一天 */
details.rev-day { margin: 12px 0; }
details.rev-day > summary { list-style: none; cursor: pointer;
  display: flex; align-items: center; gap: 8px; padding: 10px 2px;
  font-size: 0.95rem; font-weight: 700; color: var(--ink);
  border-bottom: 1px solid var(--rule); user-select: none; }
details.rev-day > summary::-webkit-details-marker { display: none; }
.rev-cnt { font-size: 0.74rem; font-weight: 500; color: #9ca3af; }
details.rev-day > summary::after { content: ""; flex: none; margin-left: auto;
  width: 7px; height: 7px; border-right: 2px solid #9ca3af;
  border-bottom: 2px solid #9ca3af; transform: rotate(-45deg); transition: transform 0.15s; }
details.rev-day[open] > summary::after { transform: rotate(45deg); }
details.rev-day > summary:hover { color: var(--accent); }
details.rev-day > summary:hover::after { border-color: var(--accent); }
details.rev-day .review-grid { padding-top: 10px; }
/* ---------- 我的：搜索添加关注 + 筛选我的赛事 ---------- */
.me-add-box { position: relative; max-width: 520px; margin: 14px 0 10px; }
.me-add-input { width: 100%; padding: 11px 14px; border: 1px solid var(--rule); border-radius: 10px;
  background: var(--bg2); font-size: 0.92rem; color: var(--ink); outline: none; }
.me-add-input:focus { border-color: #bfdbfe; box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.10); }
.me-add-list { position: absolute; z-index: 30; left: 0; right: 0; top: calc(100% + 6px);
  background: var(--bg2); border: 1px solid var(--rule); border-radius: 10px;
  box-shadow: 0 10px 26px rgba(15, 23, 42, 0.14); overflow: hidden; }
.me-sug { display: flex; align-items: center; justify-content: space-between; width: 100%;
  padding: 10px 14px; border: 0; border-top: 1px solid var(--rule); background: none;
  font-size: 0.88rem; color: var(--ink); cursor: pointer; text-align: left; }
.me-sug:first-child { border-top: 0; }
.me-sug:hover { background: var(--gray-50); }
.me-sug em { font-style: normal; font-size: 0.74rem; color: var(--muted); }
.me-sug.on em { color: var(--accent); }
.me-my { display: flex; flex-wrap: wrap; gap: 8px; margin: 4px 0 8px; min-height: 34px; }
.me-chip { display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px;
  border: 1px solid #bfdbfe; border-radius: 999px; background: #eff6ff;
  color: var(--accent); font-size: 0.82rem; font-weight: 700; cursor: pointer; }
.me-chip.lg { border-color: #fcd34d; background: #fffbeb; color: #b45309; }
.me-chip .me-x { font-style: normal; font-weight: 400; opacity: 0.55; font-size: 0.95rem; }
.me-chip:hover .me-x { opacity: 1; }
.me-h2 { margin: 22px 0 6px; font-size: 1.02rem; color: var(--ink); }
.me-hint { margin: 0 0 12px; font-size: 0.8rem; color: var(--muted); }
.me-day { margin: 14px 0 6px; font-size: 0.78rem; font-weight: 700; color: var(--muted);
  text-transform: uppercase; letter-spacing: 0.04em; }
.me-match { display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 11px 14px; margin-bottom: 6px; background: var(--bg2);
  border: 1px solid var(--rule); border-radius: 10px; text-decoration: none;
  color: var(--ink); font-size: 0.88rem; }
.me-match:hover { border-color: #bfdbfe; text-decoration: none;
  box-shadow: 0 2px 10px rgba(37, 99, 235, 0.07); }
.me-mpair { font-weight: 600; }
.me-mpair em { font-style: normal; color: var(--muted); font-weight: 400; font-size: 0.8em; }
.me-mmeta { color: var(--muted); font-size: 0.78rem; white-space: nowrap; }
.me-mmeta b { color: var(--accent); margin-right: 8px; font-weight: 600; }
.me-empty { padding: 30px; text-align: center; color: var(--muted); background: var(--bg2);
  border: 1px dashed var(--rule); border-radius: 10px; font-size: 0.86rem; }
/* ---------- 我的：摘要卡 / 收藏比赛 / 浏览历史 ---------- */
.me-sum { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 14px 0; }
.me-sum-c { display: flex; flex-direction: column; align-items: center; gap: 2px;
  background: var(--bg2); border: 1px solid var(--rule); border-radius: 10px;
  padding: 12px 4px; text-decoration: none; }
.me-sum-c b { font-size: 1.3rem; font-weight: 800; color: var(--accent);
  font-variant-numeric: tabular-nums; }
.me-sum-c span { font-size: 12px; color: #6b7280; }
a.me-sum-c:hover { border-color: #bfdbfe; text-decoration: none; }
@media (max-width: 640px) { .me-sum { gap: 7px; } .me-sum-c { padding: 10px 2px; } }
.me-h2-row { display: flex; align-items: baseline; justify-content: space-between; }
.me-clear { border: none; background: none; color: #9ca3af; font-size: 12px;
  cursor: pointer; padding: 2px 4px; }
.me-clear:hover { color: #dc2626; }
.me-star-row, .me-hist-row { display: flex; align-items: center; gap: 10px;
  background: var(--bg2); border: 1px solid var(--rule); border-radius: 10px;
  padding: 10px 12px; margin: 0 0 8px; text-decoration: none; color: inherit;
  font-size: 0.88rem; }
a.me-star-row:hover, a.me-hist-row:hover { border-color: #bfdbfe;
  text-decoration: none; box-shadow: 0 2px 10px rgba(37, 99, 235, 0.07); }
.me-sr-code { flex: none; width: 118px; font-size: 12px; color: #6b7280;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.me-sr-pair { flex: 1; min-width: 0; font-weight: 600; color: var(--ink);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.me-sr-pair em { font-style: normal; color: var(--muted); font-weight: 400; padding: 0 3px; }
.me-sr-state { flex: none; display: inline-flex; align-items: center; gap: 8px;
  font-size: 13px; color: #6b7280; white-space: nowrap; }
.me-sr-state .sc { font-size: 16px; font-weight: 800; color: var(--ink);
  font-variant-numeric: tabular-nums; }
.me-sr-state .stl { font-size: 12px; }
.me-sr-state .stl.live { color: #dc2626; font-weight: 700; }
.me-sr-x { flex: none; border: none; background: none; cursor: pointer;
  font-size: 16px; color: #f59e0b; padding: 2px; font-style: normal; line-height: 1; }
.me-sr-x:hover { color: #dc2626; }
.me-sr-day { margin: 14px 0 6px; font-size: 0.78rem; font-weight: 700; color: var(--muted); }
.me-hist-row .me-sr-code { width: 84px; }

/* ---------- 表格 ---------- */
.tw { overflow-x: auto; margin: 0.75rem 0; border-radius: 8px; border: 1px solid var(--rule); }
/* 定宽布局：列宽按列数均分，避免内容挤在左侧、末列吞掉剩余宽度 */
table { width: 100%; border-collapse: collapse; font-size: 0.85rem;
  table-layout: fixed; }
table th, table td { overflow-wrap: break-word; }
thead th { background: var(--bg); font-weight: 600; font-size: 0.78rem; text-transform: uppercase;
  letter-spacing: 0.04em; color: var(--muted); padding: 0.6rem 0.75rem; text-align: left;
  border-bottom: 2px solid var(--rule); }
tbody td { padding: 0.55rem 0.75rem; border-bottom: 1px solid var(--rule); }
tbody tr:last-child td { border-bottom: none; }
tbody tr:hover { background: rgba(0,0,0,0.02); }
td:first-child { color: var(--muted); white-space: nowrap; }
table.duo td:not(:first-child) { font-variant-numeric: tabular-nums; }
.history-table td { padding: 0.4rem 0.6rem; }
.history-table tbody tr:nth-child(even) { background: #f8fafc; }
.history-table tbody tr:hover { background: #e8f0fe; }

/* ---------- 近况圆点：与 jinbet form-dot 同名同色 ---------- */
.form-row { display: flex; gap: 0.35rem; align-items: center; flex-wrap: wrap; }
.form-dot { width: 22px; height: 22px; border-radius: 50%; display: inline-flex;
  align-items: center; justify-content: center; font-size: 0.65rem; font-weight: 700; color: #fff; }
.form-dot.w { background: var(--win); }
.form-dot.d { background: var(--draw); }
.form-dot.l { background: var(--loss); }

/* ---------- 概率与评级 ---------- */
.pct { display: inline-block; font-variant-numeric: tabular-nums; font-size: 0.82rem;
  padding: 0.1rem 0.45rem; border-radius: 4px; font-weight: 600; }
/* 正文里的百分比：保留 pct 口径，但不带胶囊内边距 */
.pct.flat { padding: 0; background: none; font-size: inherit; }
.pct.up, .pct.down { background: none; padding: 0; font-size: inherit; }
.pct.up { color: #dc2626; }
.pct.down { color: #059669; }
.p-hi { background: rgba(37,99,235,0.12); color: var(--win); }
.p-mid { background: rgba(245,158,11,0.14); color: #b45309; }
.p-lo { background: rgba(107,114,128,0.1); color: var(--muted); }
.badge { display: inline-block; font-size: 0.75rem; padding: 0.15rem 0.5rem; border-radius: 4px;
  font-weight: 600; vertical-align: middle; }
.hit { display: inline-block; font-size: 0.75rem; padding: 0.15rem 0.5rem; border-radius: 4px;
  font-weight: 600; margin-left: 0.35rem; vertical-align: middle; }
.hit-y { background: rgba(37,99,235,0.12); color: var(--win); }
.hit-n { background: rgba(220,38,38,0.1); color: var(--loss); }
.tag { display: inline-block; padding: 0.15rem 0.5rem; border-radius: 4px; font-size: 0.75rem;
  font-weight: 600; }
.tag-green { background: rgba(37,99,235,0.12); color: var(--win); }
.tag-red { background: rgba(220,38,38,0.1); color: var(--loss); }
.tag-yellow { background: rgba(245,158,11,0.12); color: var(--draw); }
.tag-blue { background: rgba(37,99,235,0.1); color: var(--home); }
.mini { display: inline-block; font-size: 0.75rem; color: var(--muted); border: 1px solid var(--rule);
  border-radius: 4px; padding: 0.05rem 0.45rem; }

/* ---------- 主推条：对齐对方的浅蓝结论块（#eff6ff + 蓝字） ---------- */
.mainpick { display: flex; align-items: center; gap: 0.9rem; flex-wrap: wrap;
  background: var(--blue-50); color: var(--ink); border: 1px solid #bfdbfe;
  border-radius: 12px; padding: 0.9rem 1.25rem; margin: 1rem 0;
  box-shadow: 0 1px 2px rgba(0,0,0,0.02); }
.mainpick .mp-lab { font-size: 0.7rem; font-weight: 700; letter-spacing: 0.12em;
  text-transform: uppercase; color: var(--accent);
  border-right: 1px solid #bfdbfe; padding-right: 0.9rem; }
.mainpick .mp-txt { font-size: 1rem; font-weight: 600; line-height: 1.5; flex: 1; min-width: 200px; }
.mainpick .mp-tag { display: inline-flex; align-items: center; gap: 0.4rem; }

/* ---------- 风险提示：三档色条 ---------- */
.risk-note { display: flex; align-items: flex-start; gap: 0.75rem; flex-wrap: wrap;
  border-radius: 8px; padding: 0.7rem 1rem; margin: 0.75rem 0; font-size: 0.85rem;
  border-left: 3px solid var(--rule); background: var(--bg); }
.risk-note .risk-lab { font-size: 0.7rem; font-weight: 700; letter-spacing: 0.08em;
  padding: 0.1rem 0.5rem; border-radius: 4px; white-space: nowrap; }
.risk-note .risk-txt { flex: 1; min-width: 180px; }
.risk-note .risk-factors { margin: 0.3rem 0 0; padding-left: 1.1rem; color: var(--muted); }
.risk-note .risk-factors li { line-height: 1.6; }
.r-info { border-left-color: var(--home); }
.r-info .risk-lab { background: rgba(37,99,235,0.12); color: var(--home); }
.r-warn { border-left-color: var(--accent3); background: rgba(245,158,11,0.08); }
.r-warn .risk-lab { background: rgba(245,158,11,0.18); color: #b45309; }
.r-block { border-left-color: var(--accent); background: rgba(220,38,38,0.06); }
.r-block .risk-lab { background: rgba(220,38,38,0.12); color: var(--accent); }

/* ---------- 外部对照表 ---------- */
table.ref-table td:not(:first-child) { font-variant-numeric: tabular-nums; }
table.ref-table td:nth-child(3) { color: var(--muted); }
table.ref-table .hit { margin-left: 0.25rem; }

/* ---------- 结论四宫格 ---------- */
.prediction { background: linear-gradient(135deg, rgba(37,99,235,0.08), rgba(37,99,235,0.02));
  border: 1px solid rgba(37,99,235,0.2); border-radius: 10px; padding: 1rem 1.25rem; margin: 1rem 0; }
.prediction .pred-title { font-size: 0.8rem; font-weight: 600; color: var(--accent2);
  text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.5rem; }
.picks4 { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 0.75rem; }
.pick { background: var(--bg2); border: 1px solid rgba(37,99,235,0.25); border-radius: 8px;
  padding: 0.75rem 0.9rem; }
.pick .lab { font-size: 0.75rem; color: var(--muted); }
.pick .val { font-family: 'SFMono-Regular', Consolas, monospace; font-size: 1.25rem; font-weight: 700;
  color: var(--accent); margin: 0.25rem 0; }

/* ---------- 图表 ---------- */
.legend { display: flex; gap: 1.1rem; flex-wrap: wrap; font-size: 0.8rem; color: var(--muted);
  margin: 0.25rem 0 0.5rem; justify-content: center; }
.legend span { display: inline-flex; align-items: center; gap: 0.35rem; }
.legend i { width: 11px; height: 11px; border-radius: 3px; display: inline-block; }
svg.radar, svg.mom { width: 100%; height: auto; display: block; margin-top: 0.25rem; margin-inline: auto; }
svg.radar { max-width: 460px; }
svg.mom { max-width: 100%; }
svg.trend { width: 100%; height: auto; display: block; margin-top: 0.25rem; max-width: 100%; }
/* 赔率走势交互：悬停竖线 + 浮层；图例点击切换系列显隐 */
.legend span[data-series] { cursor: pointer; user-select: none; }
.legend span.off { opacity: 0.35; }
svg.trend.hide-home .tr-home, svg.trend.hide-draw .tr-draw,
svg.trend.hide-away .tr-away, svg.trend.hide-hcp .tr-hcp { display: none; }
svg.trend circle.tr-dot.tr-on { r: 5.5px; }
svg.trend rect.tr-dot.tr-on { stroke: #374151; stroke-width: 1.5; }
.tr-tip { position: absolute; z-index: 6; pointer-events: none; font-size: 12px;
  background: rgba(17, 24, 39, 0.92); color: #f9fafb; border-radius: 8px;
  padding: 6px 10px; white-space: nowrap; line-height: 1.7;
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.25); }
.tr-tip b { font-weight: 700; margin-right: 8px; }
.tr-tip .tl { display: inline-flex; align-items: center; gap: 4px; margin-right: 9px; }
.tr-tip i { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.chart-narrow { display: none; }
@media (max-width: 768px) { .chart-wide { display: none; } .chart-narrow { display: block; } }

/* ---------- 深度数据：联赛筛选 + 球队六维卡 ---------- */
.depth-tools { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; margin: 0 0 14px; }
.depth-tools select { font: inherit; padding: 6px 10px; border: 1px solid var(--rule); border-radius: 8px;
  background: var(--bg2); color: var(--ink); }
.depth-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 12px; }
.dt-card { display: grid; grid-template-columns: 84px 1fr auto; align-items: center; gap: 12px;
  padding: 12px 14px; border: 1px solid var(--rule); border-radius: 12px; background: var(--bg2);
  color: inherit; text-decoration: none; transition: border-color 0.15s, box-shadow 0.15s; }
.dt-card:hover { border-color: var(--accent); box-shadow: 0 2px 10px rgba(17, 24, 39, 0.06); }
.dt-radar svg { width: 84px; height: 84px; display: block; }
.dt-main { min-width: 0; display: flex; flex-direction: column; gap: 3px; }
.dt-name { font-weight: 600; font-size: 0.95rem; }
.dt-lg { font-size: 0.78rem; color: var(--muted); }
.dt-line { font-size: 0.8rem; color: var(--muted); white-space: nowrap;
  overflow: hidden; text-overflow: ellipsis; }
.dt-power { font-size: 1.15rem; font-weight: 700; color: var(--accent); font-variant-numeric: tabular-nums; }
.dt-power small { display: block; font-size: 0.62rem; font-weight: 400; color: var(--muted); text-align: right; }

/* ---------- 比赛卡片：结构与样式照搬 qiuxiaoce .match-card ---------- */
.match-card {
  display: block; background: #fff; border: 1px solid #e5e7eb; border-radius: 12px;
  overflow: hidden; margin: 0 0 15px; text-decoration: none; color: inherit;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.02); transition: all 0.2s;
}
.match-card:hover { border-color: #2563eb; box-shadow: 0 4px 12px rgba(37,99,235,0.1);
  transform: translateY(-2px); text-decoration: none; }
.mc-header { display: flex; justify-content: space-between; align-items: center;
  padding: 10px 15px; background: #fff; border-bottom: 1px solid #f3f4f6; font-size: 13px; }
.mc-meta { display: flex; gap: 10px; align-items: center; }
.mc-meta .date { font-weight: 700; color: #111; font-size: 14px; }
.mc-meta .league, .mc-meta .num { white-space: nowrap; }
.mc-meta .league { background: #eff6ff; color: #2563eb; padding: 2px 6px; border-radius: 4px;
  font-weight: 700; font-size: 12px; }
.mc-meta .num { color: #4b5563; background: #f3f4f6; padding: 2px 6px; border-radius: 4px;
  font-size: 12px; font-weight: 600; }
.mc-meta .time { font-weight: 700; color: #111; }
/* 比赛卡片：收藏星标（插入右上状态区最前，不遮挡徽章） */
.mc-star { flex: none; width: 24px; height: 24px; margin-right: 3px;
  border: none; background: none; cursor: pointer; font-size: 17px;
  line-height: 1; color: #d1d5db; padding: 0; }
.mc-star.on { color: #f59e0b; }
.mc-star:hover { transform: scale(1.15); }
/* 关注队的比赛：金色左缘提示 */
.match-card.me-hit { box-shadow: inset 3px 0 0 #f59e0b; }
.mc-status { display: flex; gap: 8px; align-items: center; flex-shrink: 0; }
.mc-live { padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 700;
  color: #fff; background: #6b7280; white-space: nowrap; }
.mc-live.live { background: #dc2626; }
.mc-live[hidden] { display: none; }
/* 数据源健康语义色：正常=绿 / 滞后=橙 / 缺失异常=红（不用涨跌色） */
.src-st-ok { color: #059669; font-weight: 600; }
.src-st-warn { color: #d97706; font-weight: 600; }
.src-st-bad { color: #dc2626; font-weight: 600; }
.mc-conf { padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 700;
  color: #fff; background: #6b7280; white-space: nowrap; }
.mc-conf.high { background: #dc2626; }
.mc-conf.medium { background: #f59e0b; }
.mc-conf.low { background: #2563eb; }
.mc-conf.cold { background: #7c3aed; }
.mc-body { padding: 15px; display: flex; flex-direction: column; gap: 12px; }
.mc-teams { display: flex; justify-content: center; align-items: center; gap: 16px; }
.mc-team { width: 100px; text-align: center; display: flex; flex-direction: column;
  align-items: center; gap: 6px; flex-shrink: 0; }
.mc-team img { width: 48px; height: 48px; object-fit: contain; }
.mc-team span { font-size: 14px; font-weight: 600; color: #111; display: -webkit-box;
  -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
  line-height: 1.3; max-width: 100px; }
.mc-score { text-align: center; min-width: 80px; position: relative; }
.mc-score .main { font-size: 28px; font-weight: 800; color: #111; line-height: 1; }
.mc-score .sub { font-size: 13px; color: #6b7280; margin-top: 4px; }
.mc-score .vs { font-size: 20px; font-weight: 700; color: #d1d5db; }
.mc-tags { display: flex; justify-content: center; gap: 8px; margin-top: 4px; flex-wrap: wrap; }
.mc-tag { font-size: 12px; padding: 4px 10px; border-radius: 6px; background: #f3f4f6;
  color: #6b7280; display: inline-flex; align-items: center; gap: 4px; transition: all 0.2s; }
.mc-tag svg { width: 13px; height: 13px; }
.mc-tag .tag-state { display: inline-flex; align-items: center; }
.mc-tag .tag-state svg { width: 12px; height: 12px; }
.mc-tag.miss { background: #f3f4f6; color: #9ca3af; }
.mc-tag.miss .tag-state { color: #ef4444; }
.mc-tag-ph { background: transparent; border: 1px dashed #d1d5db; color: #9ca3af; }
.net-form { display: grid; grid-template-columns: 1fr 1fr; gap: 14px 24px; margin-top: 10px; }
.net-form .nf-block { min-width: 0; }
.net-form h3 { margin: 0 0 6px; }
@media (max-width: 640px) { .net-form { grid-template-columns: 1fr; } }
.panel-empty { font-size: 13px; color: #9ca3af; margin: 4px 0; }
.mood-text { display: grid; gap: 7px; }
.mood-text p { margin: 0; line-height: 1.9; }
.mood-text p.mk { color: #374151; font-size: 0.92em; padding-left: 10px; border-left: 2px solid var(--rule); }
/* 赛前情报：与赛前军情同构的克制排版（细灰边框、单行标题、一句摘要） */
.news-intel { display: grid; gap: 8px; }
.ni-item { padding-left: 10px; border-left: 2px solid var(--rule); }
.ni-item:hover { border-left-color: var(--accent); }
.ni-title { font-size: 0.92em; font-weight: 600; line-height: 1.6; }
.ni-title a { color: var(--ink); text-decoration: none; }
.ni-title a:hover { color: var(--accent); }
.ni-src { font-size: 0.72em; font-weight: 400; color: var(--muted); margin-left: 7px; }
.ni-text { font-size: 0.85em; color: var(--muted); line-height: 1.8; margin-top: 2px; }
/* 新闻动态：红彩资讯流（左标题右缩略图），与直播吧稿同一列表 */
.nd-item { display: flex; gap: 10px; align-items: flex-start; padding: 10px 0;
  border-bottom: 1px solid var(--rule); }
.nd-item:first-child { padding-top: 2px; }
.nd-main { flex: 1 1 auto; min-width: 0; }
.nd-title { margin: 0; font-size: 0.92em; font-weight: 600; line-height: 1.6; color: var(--ink); }
.nd-meta { margin: 6px 0 0; font-size: 0.74em; color: var(--muted); }
.nd-thumb { flex: 0 0 92px; width: 92px; height: 62px; border-radius: 6px; overflow: hidden;
  background: #f1f4f8; }
.nd-thumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
/* 新闻动态详情页：App 资讯页的标题/来源/正文区排版 */
.nd-title a { color: var(--ink); text-decoration: none; }
.nd-title a:hover { color: var(--accent); }
.nd-item:has(.nd-title a:hover) .nd-thumb img { opacity: 0.85; }
.nw-page { max-width: 860px; margin: 0 auto; }
.nw-top { display: flex; justify-content: space-between; align-items: center;
  margin: 0 0 14px; font-size: 0.82rem; color: var(--muted); }
.nw-top a { color: var(--accent); text-decoration: none; }
.nw-art { padding: 0 0 18px; }
.nw-h1 { margin: 0 0 10px; font-size: 1.35rem; line-height: 1.55; color: #111; }
.nw-meta { margin: 0 0 14px; font-size: 0.78rem; color: var(--muted); }
.nw-cover { margin: 0 0 14px; border-radius: 8px; overflow: hidden; background: #f1f4f8; }
.nw-cover img { display: block; width: 100%; height: auto; }
.nw-note { margin: 0 0 14px; padding: 10px 12px; border-radius: 6px;
  background: var(--gray-50); color: var(--muted); font-size: 0.8rem; line-height: 1.7; }
.nw-body { margin: 0 0 14px; font-size: 0.96rem; line-height: 1.95; color: #222; }
.nw-p { margin: 0 0 1.05em; text-align: justify; }
.nw-h2 { margin: 1.35em 0 0.7em; font-size: 1.02rem; font-weight: 700;
  color: #111; border-left: 3px solid var(--accent); padding-left: 10px; }
.nw-src { margin: 0 0 14px; font-size: 0.76rem; color: var(--muted); }
.nw-actions { display: flex; gap: 10px; flex-wrap: wrap; }
.nw-btn { display: inline-block; padding: 0.48rem 1rem; border-radius: 6px;
  background: var(--accent); color: #fff; font-size: 0.82rem; text-decoration: none; }
.nw-btn.ghost { background: #eef2f7; color: #374151; }
.nw-match { display: flex; align-items: center; gap: 12px; padding: 12px;
  border: 1px solid var(--rule); border-radius: 8px; text-decoration: none; color: var(--ink); }
.nw-match:hover { border-color: var(--accent); }
.nw-match-l { display: flex; flex-direction: column; gap: 2px; min-width: 88px;
  font-size: 0.8rem; font-weight: 600; }
.nw-match-l b { font-size: 0.72rem; font-weight: 500; color: var(--accent); }
.nw-match-l i { font-style: normal; font-size: 0.72rem; color: var(--muted); }
.nw-match-r { flex: 1; display: flex; align-items: center; gap: 5px;
  font-size: 0.84rem; font-weight: 600; }
.nw-match-r img { width: 20px; height: 20px; object-fit: contain; }
.nw-match-r em { font-style: normal; color: var(--muted); font-weight: 400; margin: 0 4px; }
.nw-match-go { font-size: 0.78rem; color: var(--accent); white-space: nowrap; }
.nw-inj { margin: 0 0 6px; font-size: 0.83rem; line-height: 1.7; }
.nw-rels { display: flex; flex-direction: column; }
.nw-rel { display: flex; justify-content: space-between; align-items: center; gap: 12px;
  padding: 9px 0; border-bottom: 1px solid var(--rule); text-decoration: none; color: var(--ink); }
.nw-rel:last-child { border-bottom: 0; }
.nw-rel-t { font-size: 0.86rem; line-height: 1.6; }
.nw-rel:hover .nw-rel-t { color: var(--accent); }
.nw-rel-m { flex: none; font-size: 0.74rem; color: var(--muted); }
@media (max-width: 520px) {
  .nw-match { flex-wrap: wrap; }
  .nw-h1 { font-size: 1.18rem; }
}
/* 形势分析：三种结果 × 两队，一张满宽推演表 */
.sit-t th, .sit-t td { text-align: center; }
.sit-t th.rk, .sit-t td.rk { width: 5.2em; text-align: left; }
.sit-t .sth { display: inline-flex; align-items: center; gap: 7px; }
.sit-t .sth .crest { width: 20px; height: 20px; border-radius: 50%; }
.sit-t .sth b { font-weight: 700; color: #111; font-size: 0.86rem; }
.sit-t .sth i { font-style: normal; font-size: 0.74rem; font-weight: 400; color: var(--muted); }
.sit-t tbody td { font-size: 0.84rem; font-variant-numeric: tabular-nums; }
.sit-t tbody td .sv { white-space: nowrap; }
.sit-t tbody td b { font-size: 0.95rem; color: #111; }
.sit-t tbody td i { margin-left: 6px; font-style: normal; font-size: 0.72rem; color: var(--muted); white-space: nowrap; }
.sit-t td.rk { font-weight: 700; }
.sit-t td.rk.w { color: var(--win); }
.sit-t td.rk.d { color: var(--draw); }
.sit-t td.rk.l { color: var(--loss); }
.sit-t tfoot th { background: var(--bg); font-weight: 600; font-size: 0.74rem;
  color: var(--muted); text-align: left; white-space: nowrap; }
.sit-t tfoot td { text-align: left; font-size: 0.76rem; color: #475569; }
@media (max-width: 640px) {
  .sit-t th, .sit-t td { padding: 0.34rem 0.3rem; }
  .sit-t .sth { gap: 4px; }
  .sit-t .sth .crest { width: 16px; height: 16px; }
  .sit-t .sth i { display: none; }
  .sit-t tbody td i { display: block; margin: 2px 0 0; }
}
.pick-ph { color: #9ca3af; }
.pick-ph .lab { color: #9ca3af; }
[data-goto] { cursor: pointer; }
a.lg-link:hover, .lg-link:hover, .team-link:hover span:last-child { color: var(--accent); }
.team-link { display: inline-flex; flex-direction: column; align-items: center; gap: 6px; }
.mc-team .team-link span:last-child { transition: color 0.15s; }

/* ---------- 历史归档三视图：交易日 / 联赛 / 球队（纯 CSS radio 切换） ---------- */
.arch-tabs .fp-opt { margin-bottom: 10px; }
.arch-view { display: none; }
#at-date:checked ~ .av-date, #at-lg:checked ~ .av-lg, #at-tm:checked ~ .av-tm { display: block; }
#at-date:checked + label[for="at-date"], #at-lg:checked + label[for="at-lg"],
#at-tm:checked + label[for="at-tm"] { background: var(--accent); color: #fff; border-color: var(--accent); }
.arch-count > span { display: none; }
.arch-count .ac-date { display: inline; }
body:has(#at-lg:checked) .arch-count .ac-date,
body:has(#at-tm:checked) .arch-count .ac-date { display: none; }
body:has(#at-lg:checked) .arch-count .ac-lg,
body:has(#at-tm:checked) .arch-count .ac-tm { display: inline; }
.arch-months { display: grid; gap: 10px; }
.arch-month { background: #fff; border: 1px solid var(--rule); border-radius: 10px; overflow: hidden; }
.arch-month > summary { list-style: none; display: flex; align-items: center; gap: 10px;
  padding: 12px 14px; cursor: pointer; }
.arch-month > summary::-webkit-details-marker { display: none; }
.arch-month > summary::after { content: "▾"; margin-left: auto; color: var(--muted);
  font-size: 13px; line-height: 1; transition: transform 0.18s; }
.arch-month[open] > summary::after { transform: rotate(180deg); }
.arch-m-title { font-size: 15px; font-weight: 700; color: #111; }
.arch-m-n { font-size: 12px; color: var(--muted); }
.arch-month .arch-days { padding: 0 14px 14px; }
.arch-days { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 8px; }
.arch-day { display: flex; justify-content: space-between; align-items: center; gap: 6px;
  background: #fff; border: 1px solid var(--rule); border-radius: 8px; padding: 10px 12px;
  font-size: 13px; color: #374151; text-decoration: none; }
.arch-day:hover { border-color: #bfdbfe; text-decoration: none; }
.arch-date { font-weight: 600; }
.arch-go { color: var(--accent); font-size: 12px; }
.arch-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 10px; }
.arch-cell { display: grid; grid-template-columns: 1fr auto; gap: 2px 8px; align-items: center;
  background: #fff; border: 1px solid var(--rule); border-radius: 10px; padding: 12px 14px;
  text-decoration: none; }
.arch-cell:hover { border-color: #bfdbfe; text-decoration: none; }
.arch-name { font-weight: 700; font-size: 14px; color: #111; overflow: hidden;
  text-overflow: ellipsis; white-space: nowrap; }
.arch-n { font-size: 12px; color: #6b7280; }
.arch-cell .rank-bar-wrap { grid-column: 1 / -1; }
.arch-cell .rank-acc, .arch-cell .mini { grid-column: 1 / -1; text-align: right; }
.arch-lg-grid { grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); }
.arch-head { display: flex; align-items: center; gap: 8px; min-width: 0; }
.arch-crest { width: 26px; height: 26px; object-fit: contain; flex: none; }
.arch-crest-ph { border-radius: 50%; background: var(--bg); color: var(--muted);
  display: inline-flex; align-items: center; justify-content: center;
  font-size: 12px; font-weight: 700; }
.arch-dims { grid-column: 1 / -1; display: grid; gap: 6px; margin-top: 9px;
  padding-top: 9px; border-top: 1px solid var(--rule);
  grid-template-columns: repeat(4, minmax(0, 1fr)); }
.arch-dim { display: flex; flex-direction: column; align-items: flex-start; gap: 1px;
  min-width: 0; }
.arch-dim i { font-style: normal; font-size: 11px; color: #6b7280; }
.arch-dim b { font-size: 14px; font-weight: 700; color: #111; }
.arch-dim b.na { color: #9ca3af; }
.arch-dim em { font-style: normal; font-size: 10px; color: #9ca3af; }
@media(max-width:520px) {
  .arch-lg-grid { grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); }
  .arch-dims { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px 6px; }
}
.mc-tag.hit { background: #fff1f0; color: #f56c6c; border: 1px solid #ffccc7; font-weight: 600; }
.mc-footer { display: flex; justify-content: space-between; align-items: center; gap: 10px;
  padding: 10px 15px; background: #f9fafb; border-top: 1px solid #f3f4f6;
  margin: 0 -15px -15px; font-size: 12px; color: #6b7280; }
.mc-footer-left { display: flex; align-items: center; gap: 6px; flex: 1; overflow: hidden; }
.mc-highlight-icon { font-size: 14px; }
.mc-highlight-text { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.mc-weather { display: inline-flex; align-items: center; gap: 4px; flex-shrink: 0;
  font-size: 11px; color: #6b7280; white-space: nowrap; }
.mc-wx-ico { font-size: 13px; line-height: 1; }
.mc-wx-temp { color: #374151; font-weight: 600; }
.mc-wx-temp small { font-size: 10px; font-weight: 400; }
.prediction-stamp { display: inline-flex; align-items: center; justify-content: center;
  width: 22px; height: 22px; font-size: 12px; line-height: 20px; border-width: 1px;
  border-radius: 50%; flex-shrink: 0; }
.prediction-stamp[hidden] { display: none; }
.stamp-red { color: #dc2626; border: 1px solid #dc2626; background: #fff1f2; }
.stamp-black { color: #374151; border: 1px solid #374151; background: #f3f4f6; }

/* ---------- 双栏：主列 + 右侧栏（对齐 qiuxiaoce 的 v4 布局） ---------- */
.v4-layout { display: flex; gap: 20px; align-items: flex-start; }
.v4-main-col { flex: 1; min-width: 0; }
.right-sidebar-new { width: 360px; flex: none; display: flex; flex-direction: column; }
/* 右栏垂直节奏与左栏完全一致：间距全部用 margin（bar mb 12 / 卡 mb 15），
   不用 flex gap——gap 会叠加 bar 的 margin-bottom，把 AI 卡推低 16px */
.right-sidebar-new .ranking-card { margin: 0 0 15px; }
@media (max-width: 1000px) {
  .right-sidebar-new { display: none; }
}

/* ---------- Top 卡：榜序号 / 徽章 / 名称 / 绿色进度条 / 命中率 ---------- */
.ranking-card { background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  overflow: hidden; }
.ranking-card .card-header { font-size: 14px; font-weight: 700; color: #111;
  padding: 10px 15px; border-bottom: 1px solid #f1f5f9; }
.ranking-list { padding: 6px 0; }
.ranking-item { display: flex; align-items: center; gap: 8px; padding: 7px 14px;
  color: #374151; font-size: 13px; }
.ranking-item:hover { background: #f8fafc; text-decoration: none; }
.rank-index { width: 18px; flex: none; text-align: center; font-size: 12px;
  font-weight: 700; color: #9ca3af; }
.ranking-item:nth-child(1) .rank-index { color: #dc2626; }
.ranking-item:nth-child(2) .rank-index { color: #ea580c; }
.ranking-item:nth-child(3) .rank-index { color: #ca8a04; }
.rank-logo { width: 22px; height: 22px; flex: none; object-fit: contain;
  border-radius: 50%; background: #f8fafc; }
.rank-logo-ph { display: inline-flex; align-items: center; justify-content: center;
  font-size: 11px; font-weight: 700; color: #64748b; }
.rank-name { flex: none; width: 76px; overflow: hidden; text-overflow: ellipsis;
  white-space: nowrap; }
.rank-bar-wrap { flex: 1; height: 6px; background: #f1f5f9; border-radius: 3px; overflow: hidden; }
.rank-bar { height: 100%; background: linear-gradient(90deg, #6ee7b7, #2563eb); border-radius: 3px; }
.rank-acc { flex: none; width: 44px; text-align: right; font-size: 12px; font-weight: 600;
  color: #2563eb; }
.ranking-empty { padding: 14px 16px; font-size: 12px; color: #9ca3af; }

/* ---------- 右栏 AI 预测卡：复用 .ranking-card 卡壳，筛选芯片与左侧同款 ---------- */
/* 卡内自带时间/赛事两行筛选（fp-opt 同款），日期横向滚动、赛事横向滚动 */
/* AI 预测卡：筛选条完全独立在卡片外（与左侧同款白条），卡内只留标题+面板+列表 */
.ai-date { color: #6b7280; font-weight: 600; font-size: 13px;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
#ai-filter-panel { display: none; background: #fff; border-bottom: 1px solid #f1f5f9;
  padding: 12px 14px; }
#ai-filter-panel .fp-row + .fp-row { margin-top: 8px; }
.ai-body { display: none; max-height: 480px; overflow-y: auto; padding: 8px 10px 12px; }
.ai-m { display: block; padding: 8px 8px 9px; border-radius: 8px; color: inherit;
  text-decoration: none; }
.ai-m:hover { background: #f8fafc; text-decoration: none; }
.ai-m + .ai-m { border-top: 1px solid #f8fafc; }
.ai-m-head { display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 600;
  color: #111; margin-bottom: 5px; }
.ai-m-code { flex: none; font-family: 'SFMono-Regular', Consolas, monospace; font-size: 11px;
  color: #6b7280; background: #f1f5f9; padding: 1px 6px; border-radius: 4px; }
.ai-m-vs { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ai-m-picks { display: flex; flex-wrap: wrap; gap: 5px; }
.ai-chip { display: inline-flex; align-items: center; gap: 3px; font-size: 11px;
  color: #374151; background: #f8fafc; border: 1px solid #eef2f7; border-radius: 6px;
  padding: 2px 6px; }
.ai-chip svg { width: 12px; height: 12px; flex: none; color: #94a3b8; }
.ai-chip .pct { font-size: 11px; }

/* ---------- 数据统计页（结构对齐球小策 /shu-ju-tong-ji/） ---------- */
.stats-note { font-size: 13px; color: #6b7280; margin: 0 0 14px; }
.stats-main .stat-card .stat-num { font-size: 30px; font-weight: 800; color: #111; }
.stats-main .stat-card .stat-lbl { font-size: 13px; color: #6b7280; margin-top: 2px; }
.stats-box { background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  padding: 16px; min-width: 0; margin: 16px 0; }
.stats-box h3 { margin: 0 0 12px; font-size: 14px; font-weight: 700; color: #111; }
.stats-range { margin-left: 8px; font-size: 12px; font-weight: 400; color: #6b7280; }
.stats-box .history-table { margin-top: 8px; }
/* 球队排名表：序号列收窄、球队列放宽，减少球队名左侧留白 */
.rank-team-table th:nth-child(1), .rank-team-table td:nth-child(1) { width: 8%; }
.rank-team-table th:nth-child(2), .rank-team-table td:nth-child(2) { width: 30%; }
.rank-team-table th:nth-child(3), .rank-team-table td:nth-child(3) { width: 28%; text-align: center; }
.rank-team-table th:nth-child(4), .rank-team-table td:nth-child(4) { width: 34%; text-align: center; }
.rank-team-table td:nth-child(2) { padding-left: 0; }
.rank-team-table .rank-name { width: auto; max-width: 100%; }
.lg-rank-table th:nth-child(1), .lg-rank-table td:nth-child(1) { width: 26%; }
.lg-rank-table th:nth-child(n+2), .lg-rank-table td:nth-child(n+2) { width: 12.3%; text-align: center; }
/* 赛事名完整展示：放开 rank-name 的 76px 截断，长名自动换行 */
.lg-rank-table .rank-name { width: auto; max-width: 100%; }
.lg-rank-table .rank-name > span:last-child { white-space: normal; overflow: visible; text-overflow: clip; }
.insight-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
.insight-list li { font-size: 13.5px; color: #374151; background: #f8fafc; border-radius: 8px; padding: 8px 12px; }
.insight-list li b { color: #111; }
/* 洞察总结：线图 + 横条各自横向铺满，chips 整行居中 */
.insight-viz { position: relative; display: flex; flex-direction: column; gap: 18px; }
.insight-block { min-width: 0; }
/* 交互浮层：折线吸附点 / 横条悬停明细共用一个卡片 */
.iv-tip { position: absolute; z-index: 6; pointer-events: none; min-width: 148px;
  max-width: 230px; background: #fff; border: 1px solid #e2e8f0; border-radius: 9px;
  box-shadow: 0 6px 18px rgba(15,23,42,.12); padding: 8px 10px; font-size: 12px;
  color: #334155; line-height: 1.55; }
.iv-tip[hidden] { display: none; }
.iv-tip .iv-t { display: flex; flex-direction: column; gap: 1px; }
.iv-tip .iv-t.horiz { flex-direction: row; flex-wrap: wrap; gap: 2px 10px; max-width: 320px; }
.iv-tip .iv-t.horiz span { white-space: nowrap; }
.iv-tip .iv-t > b { color: #0f172a; font-size: 12.5px; }
.iv-tip .pct { color: #2563eb; }
.itrend-hit { cursor: crosshair; }
.itrend-guide { opacity: 0; pointer-events: none; }
.itrend-guide.on { opacity: 1; }
.itrend-dot.on { stroke: #fff; stroke-width: 2; }
.hbar-row.on { background: rgba(37,99,235,.06); border-radius: 6px; }
.insight-block h4 { margin: 0 0 8px; font-size: 13px; color: var(--muted); text-align: center; font-weight: 600; }
.trend-scroll { overflow-x: auto; overflow-y: hidden; -webkit-overflow-scrolling: touch;
  scrollbar-width: thin; scrollbar-color: rgba(148,163,184,.5) transparent; }
.trend-scroll::-webkit-scrollbar { height: 6px; }
.trend-scroll::-webkit-scrollbar-thumb { background: rgba(148,163,184,.5); border-radius: 3px; }
svg.itrend { display: block; height: auto; max-width: none; }
.itrend-legend { display: flex; gap: 16px; flex-wrap: wrap; justify-content: center;
  margin: 0 0 6px; font-size: 11.5px; color: var(--muted); }
.itrend-legend span { display: inline-flex; align-items: center; gap: 5px; }
.itrend-legend i { width: 12px; height: 8px; border-radius: 2px; display: inline-block; flex: none; }
.itrend-legend .lg-bar { background: rgba(148,163,184,.45); }
.itrend-legend .lg-avg { height: 0; border-top: 2px dashed #2563eb; border-radius: 0; }
.itrend-legend .lg-base { height: 0; border-top: 2px dashed #f59e0b; border-radius: 0; }
.hbar-row { display: flex; align-items: center; gap: 10px; font-size: 13px; margin: 6px 0; }
.hbar-label { width: 76px; flex: none; text-align: right; color: #374151; }
.hbar-track { flex: 1; height: 14px; background: #eef2f7; border-radius: 7px; overflow: hidden; }
.hbar-fill { display: block; height: 100%; background: linear-gradient(90deg, #2563eb, #4bb98a); border-radius: 7px; }
.hbar-num { width: 58px; flex: none; font-weight: 600; color: #111; }
.hbar-n { width: 56px; flex: none; text-align: right; font-size: 12px; color: #9ca3af; }
.rank-name { display: inline-flex; align-items: center; gap: 8px; min-width: 0; }
.rank-name > span:last-child { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.rank-crest { width: 20px; height: 20px; object-fit: contain; flex: none; }
.rank-crest-ph { display: inline-flex; align-items: center; justify-content: center;
  border-radius: 50%; background: #eaf1ff; color: #2563eb; font-size: 11px; font-weight: 700; }
.insight-chips { display: flex; gap: 10px; flex-wrap: wrap; justify-content: center; }
.stats-box > .insight-chips { margin-top: 14px; }
.insight-chip { background: #f8fafc; border: 1px solid #e5e7eb; border-radius: 999px; padding: 6px 14px; font-size: 13px; color: #374151; }
.insight-chip b { color: #111; }
.stats-duo { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; align-items: start;
  margin: 16px 0; }
.stats-duo .stats-box { margin: 0; }
@media (max-width: 1000px) { .stats-duo { grid-template-columns: 1fr; } }
.dim-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
@media (max-width: 640px) { .dim-grid { grid-template-columns: repeat(2, 1fr); } }
.dim-card { background: #f8fafc; border: 1px solid #eef2f7; border-radius: 10px;
  padding: 10px 12px; text-align: center; }
.dim-name { font-size: 12px; color: #6b7280; }
.dim-acc { font-size: 20px; font-weight: 800; color: var(--accent); margin: 3px 0; }
.dim-n { font-size: 11px; color: #9ca3af; }
.trend { display: flex; gap: 8px; align-items: stretch; }
.t-col { flex: 1; min-width: 0; text-align: center; cursor: pointer; border-radius: 6px;
  transition: background 0.15s; }
.t-col:hover { background: rgba(37,99,235,0.06); }
.t-col.on { background: rgba(37,99,235,0.10); }
.t-col.on .t-bar { box-shadow: 0 0 0 2px #2563eb inset; }
.t-col.on .t-lbl { color: #111; font-weight: 700; }
.t-val { font-size: 11px; font-weight: 700; color: #2563eb; }
.t-area { height: 90px; display: flex; align-items: flex-end; margin: 4px 0; }
.t-bar { width: 100%; background: linear-gradient(180deg, #6ee7b7, #2563eb);
  border-radius: 4px 4px 0 0; min-height: 4px; }
.t-lbl { font-size: 10px; color: #6b7280; white-space: nowrap; }
.t-sub { font-size: 10px; color: #9ca3af; }
.team-out { max-height: 340px; overflow-y: auto; }
.team-stat + .team-stat { margin-top: 10px; }
.team-stat .ts-head { display: flex; justify-content: space-between; align-items: baseline;
  gap: 8px; font-size: 13px; margin-bottom: 4px; }
.team-stat .ts-head span { font-size: 12px; color: #6b7280; }
.team-stat .pct { color: #2563eb; font-weight: 700; }

/* ---------- 赔率 / 投注页 ---------- */
/* 日期选择为全站同款日历控件（.date-cal） */
#odds-dates { margin-bottom: 12px; }
.bet-form { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; align-items: end; }
@media (max-width: 800px) { .bet-form { grid-template-columns: repeat(2, 1fr); } }
.bet-form label { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: #6b7280; }
.bet-form select, .bet-form input { padding: 7px 9px; border: 1px solid var(--rule); border-radius: 8px;
  font-size: 13px; background: #fff; }
.bet-form .search-btn { align-self: end; padding: 8px 0; }
.bet-rec { padding: 9px 10px; border-radius: 8px; border: 1px solid #f1f5f9; }
.bet-rec + .bet-rec { margin-top: 8px; }
.bet-rec .br-head { display: flex; align-items: center; gap: 10px; font-size: 13px; }
.bet-rec .br-head b { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.bet-rec .br-del { font-size: 11px; color: #dc2626; text-decoration: none; }
.bet-rec .br-meta { font-size: 12px; color: #6b7280; margin-top: 4px; }
.bet-rec .br-meta b { color: #111; }
.b-win { color: #dc2626; font-weight: 700; font-size: 12px; }
.b-lose { color: #9ca3af; font-weight: 700; font-size: 12px; }
.b-push { color: #2563eb; font-weight: 700; font-size: 12px; }
.b-wait { color: #d97706; font-weight: 700; font-size: 12px; }
.pnl-pos { color: #dc2626; }
.pnl-neg { color: #16a34a; }

/* 盘口页：全玩法面板（对照原工具「赔率管理」：彩色标签 + 数值框） */
.odds-match { background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  padding: 14px 16px; margin-bottom: 14px; }
.odds-m-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
  font-size: 14px; font-weight: 700; color: #111; margin-bottom: 4px; }
.odds-m-head a { color: inherit; text-decoration: none; }
.odds-m-head a:hover { color: var(--accent); }
.odds-code { font-family: 'SFMono-Regular', Consolas, monospace; font-size: 11px; font-weight: 500;
  background: #f1f5f9; padding: 2px 7px; border-radius: 5px; color: #6b7280; }
.odds-time { font-family: 'SFMono-Regular', Consolas, monospace; font-size: 11.5px; font-weight: 700;
  color: #ef4444; background: #fff1f2; padding: 2px 7px; border-radius: 5px; }
.odds-lg { font-size: 11px; font-weight: 600; background: #eff6ff; color: var(--accent);
  padding: 2px 0; border-radius: 5px; width: 64px; text-align: center;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; box-sizing: border-box; }
.odds-vs { min-width: 190px; white-space: nowrap; }
.odds-res { margin-left: auto; font-size: 12px; color: #16a34a; font-weight: 700; }
.odds-sec { margin-top: 10px; }
.odds-sec-t { font-size: 12px; color: #6b7280; font-weight: 600; margin-bottom: 6px; }
.odds-pills { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.odds-pill { display: inline-flex; align-items: stretch; border: 1px solid #eef0f4;
  border-radius: 8px; overflow: hidden; font-size: 12px; background: #fff; }
.odds-pill b { padding: 4px 8px; font-weight: 600; background: #f8f9fc; }
.odds-pill i { font-style: normal; padding: 4px 9px; font-weight: 700; color: #111;
  min-width: 40px; text-align: center; }
.odds-pill b.s-h { color: #dc2626; }
.odds-pill b.s-d { color: #6b7280; }
.odds-pill b.s-a { color: #0d9488; }
.odds-pill.hit { border-color: #bfdbfe; background: #eff6ff; }
.odds-pill.hit i { color: var(--accent); }
/* 场次锚点导航：编号 chips，点击平滑跳到对应场次卡 */
.odds-nav { display: flex; flex-wrap: wrap; gap: 6px; background: #fff;
  border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.06); padding: 10px 12px;
  margin-bottom: 14px; }
.odds-nav a { font-size: 12px; font-weight: 600; color: #374151; background: #f3f4f6;
  border-radius: 6px; padding: 3px 8px; text-decoration: none; white-space: nowrap; }
.odds-nav a:hover { background: #eff6ff; color: var(--accent); }
.odds-match { scroll-margin-top: 70px; }
html { scroll-behavior: smooth; }
.rq-tag { font-size: 11px; color: #6b7280; background: #f1f5f9; border-radius: 6px;
  padding: 4px 8px; }

/* 记录本页：统计卡 / 编辑器 / 主表格（对照原工具「足彩记录」） */
.bets-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 14px 0; }
.bets-stats .stat-num { font-size: 1.4rem; }
@media (max-width: 800px) { .bets-stats { grid-template-columns: repeat(2, 1fr); } }
.bets-card { background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  padding: 14px 16px; margin-bottom: 14px; }
.bets-card h3 { font-size: 14px; margin: 0 0 10px; color: #111; }
.bf-row { margin-bottom: 12px; }
.bf-row > label { display: block; font-size: 12px; color: #6b7280; font-weight: 600; margin-bottom: 6px; }
.bf-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.bf-check, .bf-opt { font-size: 12px; color: #374151; background: #f8f9fc;
  border: 1px solid #eef0f4; border-radius: 6px; padding: 4px 9px; cursor: pointer;
  display: inline-flex; align-items: center; gap: 4px; }
.bf-check:has(input:checked), .bf-opt:has(input:checked) { background: #eff6ff;
  border-color: var(--accent); color: var(--accent); font-weight: 600; }
.bf-persons { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 6px; }
.bf-person { font-size: 12px; background: #f8f9fc; border: 1px solid #eef0f4;
  border-radius: 6px; padding: 3px 8px; display: inline-flex; align-items: center; gap: 4px; }
.bf-person input { width: 52px; border: none; background: transparent; font-size: 12px; }
.bf-pdel { color: #dc2626; text-decoration: none; cursor: pointer; }
.bf-addperson { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
.bf-addperson select, .bf-addperson input { font-size: 12px; padding: 4px 7px;
  border: 1px solid var(--rule); border-radius: 6px; }
.bf-schedule { display: flex; gap: 8px; align-items: center; margin-bottom: 8px; }
.bt-mini, .bf-actions button { font-size: 12px; padding: 6px 12px; border-radius: 8px;
  border: 1px solid #e2e8f0; background: #fff; color: #374151; cursor: pointer; }
.bt-mini:hover { border-color: #bfdbfe; color: var(--accent); }
.bt-gold { background: #fef3c7; border-color: #fcd34d; font-weight: 600; }
.bt-go { background: var(--accent); border-color: var(--accent); color: #fff; font-weight: 600; }
.bf-actions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin: 12px 0; }
.bf-sp { font-size: 12px; color: #6b7280; background: #f8f9fc; border-radius: 16px; padding: 5px 12px; }
.bf-sp b { color: #111; }
.bf-games { display: flex; flex-direction: column; gap: 8px; }
/* 场次行：对照原工具「足彩记录」——联赛彩色徽章 + 编号 + 对阵 + 玩法/选项
   下拉 + ＋添加选项（青色）+ 删除✕，已加选项为可删标签 */
.bf-game { display: flex; flex-wrap: wrap; align-items: center; gap: 8px;
  background: #fff; border: 1px solid #eef0f4; border-radius: 10px; padding: 9px 12px; }
.bf-lg { flex: none; font-size: 11px; font-weight: 700; color: #fff;
  padding: 3px 0; border-radius: 6px; width: 64px; text-align: center;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; box-sizing: border-box; }
.lg-ucl { background: #007a4b; } .lg-uel { background: #ea580c; }
.lg-uecl { background: #059669; } .lg-lib { background: #0d9488; }
.lg-j1 { background: #2563eb; } .lg-epl { background: #7c3aed; }
.lg-c0 { background: #64748b; } .lg-c1 { background: #b45309; }
.lg-c2 { background: #be185d; } .lg-c3 { background: #4d7c0f; } .lg-c4 { background: #0e7490; }
.bf-code { font-family: 'SFMono-Regular', Consolas, monospace; font-size: 11px;
  background: #f1f5f9; padding: 2px 6px; border-radius: 4px; color: #6b7280; }
.bf-vs { font-size: 13px; color: #111; }
.bf-vs b { font-weight: 700; }
.bf-done { font-size: 12px; color: #dc2626; background: #fff1f2;
  padding: 2px 8px; border-radius: 6px; font-weight: 600; }
.bf-mk, .bf-osel { font-size: 12px; padding: 5px 8px; border: 1px solid var(--rule);
  border-radius: 8px; background: #fff; color: #111; cursor: pointer; }
.bf-addopt { font-size: 12px; color: #fff; background: #06b6d4; border: none;
  border-radius: 8px; padding: 6px 10px; cursor: pointer; }
.bf-addopt:hover { background: #0891b2; }
.bf-gdel { color: #dc2626; font-size: 14px; cursor: pointer; text-decoration: none;
  margin-left: auto; }
.bf-picks { flex-basis: 100%; display: flex; flex-wrap: wrap; gap: 6px; }
.bf-pick { font-size: 12px; background: #f8fafc; border: 1px solid #eef2f7;
  border-radius: 8px; padding: 4px 8px; color: #374151; }
.bf-pdel { color: #dc2626; cursor: pointer; margin-left: 2px; }
.bf-addgames { width: 100%; border: 1px dashed #bfdbfe; background: #f8fbff;
  color: var(--accent); border-radius: 10px; padding: 10px; font-size: 13px;
  cursor: pointer; }
.bf-addgames:hover { background: #eff6ff; }
.bf-res { font-family: 'SFMono-Regular', Consolas, monospace; color: #6b7280; }
.hit-y { color: #dc2626; }
.hit-n { color: #9ca3af; }
.bets-actions { display: flex; align-items: center; gap: 10px; margin: 14px 0 10px; }
.bets-actions .sub { margin: 0; line-height: 1.6; }
.bets-actions button { line-height: 1.4; flex: none; }

/* ---------- 投注页：自定义赛果结算 ---------- */
.cr-bar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
.cr-bar .sub { margin: 0; }
.cr-list { display: flex; flex-direction: column; gap: 6px; }
.cr-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
  background: #f8fafc; border-radius: 8px; padding: 6px 10px; }
.cr-vs i { margin: 0; }
.cr-in { font-size: 12px; color: #6b7280; white-space: nowrap; }
.cr-n { width: 40px; text-align: center; font-size: 13px; padding: 4px 2px;
  border: 1px solid var(--rule); border-radius: 6px; }
.cr-site { font-size: 11px; color: #16a34a; background: #eff6ff;
  border-radius: 10px; padding: 2px 8px; }
.cr-site.cr-none { color: #d97706; background: #fffbeb; }

/* ---------- 每日赛事前瞻（独立模块 preview/，列表页 + 报告页备用样式） ---------- */
.pv-lead { font-size: 13.5px; color: #6b7280; margin: 0 0 14px; }
.pv-tree { display: flex; flex-direction: column; gap: 10px; }
.pv-year, .pv-month { background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.06); }
.pv-year summary, .pv-month summary { cursor: pointer; padding: 11px 16px; font-size: 14px;
  font-weight: 700; color: #111; list-style: none; display: flex; align-items: center; gap: 8px; }
.pv-year summary::-webkit-details-marker, .pv-month summary::-webkit-details-marker { display: none; }
.pv-year summary::before, .pv-month summary::before { content: "▸"; color: #94a3b8; font-size: 12px; }
.pv-year[open] > summary::before, .pv-month[open] > summary::before { content: "▾"; }
.pv-year summary i, .pv-month summary i { font-style: normal; font-weight: 400;
  font-size: 12px; color: #9ca3af; }
.pv-month { margin: 0 10px 10px; background: #f8fafc; box-shadow: none; }
.pv-year[open] > summary, .pv-month[open] > summary { border-bottom: 1px solid #f1f5f9; }
.pv-month > .pv-grid { padding: 10px; }
.pv-envs { display: flex; flex-direction: column; gap: 10px; }
.pv-env { background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.06); padding: 10px 14px; }
.pv-env-h { display: flex; align-items: center; gap: 10px; margin-bottom: 6px; }
.pv-env-vs { font-size: 13.5px; color: #111; }
.pv-env-vs b { font-weight: 700; }
.pv-env-vs i { font-style: normal; color: #94a3b8; font-size: 11px; margin: 0 6px; }
.pv-env-row { font-size: 13px; color: #374151; background: #f8fafc; border-radius: 8px;
  padding: 6px 10px; margin-top: 4px; line-height: 1.6; }
.pv-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 12px; }
.pv-day { background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  padding: 14px 16px; display: flex; flex-direction: column; gap: 4px; text-decoration: none;
  color: inherit; transition: transform .12s ease, box-shadow .12s ease; }
.pv-day:hover { transform: translateY(-2px); box-shadow: 0 6px 16px rgba(15,23,42,0.10); }
.pv-d { font-size: 16px; font-weight: 800; color: #111; }
.pv-w { font-size: 12px; color: var(--accent); font-weight: 700; }
.pv-n { font-size: 12.5px; color: #374151; font-weight: 600; }
.pv-lg { font-size: 11.5px; color: #9ca3af; }
.pv-go { font-size: 12px; color: var(--accent); margin-top: 4px; font-weight: 600; }
.pv-back { display: inline-block; font-size: 13px; color: #6b7280; text-decoration: none; margin-bottom: 10px; }
.pv-back:hover { color: var(--accent); }
.pv-head { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; font-size: 13px;
  color: #6b7280; background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  padding: 12px 16px; margin-bottom: 6px; }
.pv-head .pv-w { font-size: 14px; }
.pv-h2 { font-size: 15.5px; margin: 18px 0 10px; color: #111; }
.pv-table td i { font-style: normal; color: #9ca3af; font-size: 11px; margin-left: 3px; }
.pv-lg2 { font-size: 11px; color: #9ca3af; }
.pv-table .pv-lg2 { display: block; font-size: 10.5px; }
.pv-tm { font-family: 'SFMono-Regular', Consolas, monospace; font-weight: 700; color: #ef4444; white-space: nowrap; }
.pv-act { font-weight: 700; color: #111; white-space: nowrap; }
.pv-conf { font-size: 11px; font-weight: 700; border-radius: 10px; padding: 2px 9px; white-space: nowrap; }
.pv-c-high { background: #fee2e2; color: #dc2626; }
.pv-c-medium { background: #fef3c7; color: #d97706; }
.pv-c-low { background: #f1f5f9; color: #64748b; }
.pv-c-none { background: #f1f5f9; color: #9ca3af; }
.pv-hot { background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  padding: 12px 16px; margin-bottom: 10px; }
.pv-hot-h { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.pv-hot-vs { font-size: 14px; color: #111; }
.pv-hot-vs i { font-style: normal; color: #94a3b8; font-size: 11px; margin: 0 4px; }
.pv-more { margin-left: auto; font-size: 12.5px; color: var(--accent); text-decoration: none; white-space: nowrap; }
.pv-pick { font-size: 13.5px; color: #374151; margin: 8px 0 4px; }
.pv-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
.pv-chip { font-size: 12px; color: #374151; background: #f8f9fc; border: 1px solid #eef0f4;
  border-radius: 14px; padding: 4px 10px; }
.pv-chip b { color: #6b7280; font-weight: 600; margin-right: 4px; }
.pv-chip i { font-style: normal; color: #9ca3af; }
/* ---------- AI 报告页（preview/YYYY-MM-DD.html）---------- */
.rp-h2 { font-size: 16px; font-weight: 800; color: #111; margin: 24px 0 12px;
  padding-left: 10px; border-left: 3px solid var(--accent); line-height: 1.3; }
.rp-h3 { font-size: 14px; font-weight: 700; color: #111; margin: 16px 0 8px; }
.rp-h3 i { font-style: normal; font-weight: 400; font-size: 11.5px; color: #9ca3af; margin-left: 6px; }
.rp-sub { font-size: 12px; color: #6b7280; margin: -4px 0 8px; }
.rp-tblwrap { margin-bottom: 8px; }
.rp-tbl { table-layout: auto; }
.rp-tbl td, .rp-tbl th { font-size: 12px; white-space: nowrap; }
.rp-duo td:first-child { text-align: left; color: #6b7280; }
.rp-tbl tr.rp-hl td { background: #fef2f2; font-weight: 700; }
.rp-line { font-size: 12.5px; color: #374151; line-height: 1.7; margin: 6px 0 0; }
.rp-lb { font-weight: 600; color: #374151; }.rp-vs { color: #111; text-decoration: none; }
.rp-vs b { font-weight: 700; }
.rp-vs i { font-style: normal; color: #94a3b8; font-size: 11px; margin: 0 5px; }
.rp-vs:hover b { color: var(--accent); }
/* 一、总览 */
.rp-tbl .pv-lg2 { display: block; font-size: 10.5px; color: #9ca3af; font-weight: 400; }
/* 二、市场信心指数 */
.rp-cfs { display: flex; flex-direction: column; gap: 8px; }
.rp-cf { background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  padding: 10px 14px; }
.rp-cf-h { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 6px; }
.rp-cf-h em { font-style: normal; font-size: 11.5px; font-weight: 700; color: #dc2626; }
.rp-cf-row { display: flex; align-items: center; gap: 10px; margin-top: 4px; }
.rp-k { font-size: 11.5px; color: #6b7280; width: 30px; flex: none; }
.rp-v { font-size: 11.5px; color: #374151; margin-left: auto; white-space: nowrap; }
.rp-bar { display: flex; height: 10px; border-radius: 5px; overflow: hidden;
  background: #f1f5f9; flex: 1 1 auto; min-width: 120px; }
.rp-bar i { display: block; height: 100%; }
.rp-b-h { background: #dc2626; }
.rp-b-d { background: #d97706; }
.rp-b-a { background: #2563eb; }
.rp-legend { display: flex; gap: 14px; font-size: 11.5px; color: #6b7280; margin-bottom: 8px; }
.rp-legend i { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 4px; }
.rp-cf-note { font-size: 12px; color: #374151; margin-top: 6px; }
/* 三、逐场深度 */
.rp-m { background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  padding: 12px 14px; margin-bottom: 10px; }
.rp-m-h { display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
  font-size: 12px; color: #6b7280; }
.rp-m-h em { font-style: normal; font-weight: 700; color: #dc2626; }
.rp-m-tm { font-family: 'SFMono-Regular', Consolas, monospace; color: #ef4444; font-weight: 700; }
.rp-more { margin-left: auto; font-size: 12px; color: var(--accent); text-decoration: none; }
.rp-m-vs { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin: 8px 0 6px; }
.rp-m-vs .rp-vs b { font-size: 15px; }
.rp-quad { display: flex; gap: 6px; flex-wrap: wrap; margin-left: auto; }
.rp-kvs { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 4px; }
.rp-kv { font-size: 11.5px; color: #374151; background: #f8f9fc; border: 1px solid #eef0f4;
  border-radius: 14px; padding: 3px 9px; }
.rp-kv i { font-style: normal; color: #9ca3af; margin-right: 4px; }
.rp-fold { border-top: 1px dashed #eef0f4; margin-top: 8px; }
.rp-fold summary { cursor: pointer; font-size: 12px; color: var(--accent);
  padding: 8px 0 2px; list-style: none; }
.rp-fold summary::-webkit-details-marker { display: none; }
.rp-fold summary::before { content: "▸ "; }
.rp-fold[open] summary::before { content: "▾ "; }
.rp-fold summary i { font-style: normal; color: #9ca3af; font-size: 11px; }
.rp-blks { padding: 6px 0 2px; }
.rp-blk { margin-bottom: 12px; }
.rp-blk h4 { font-size: 12.5px; font-weight: 700; color: #111; margin: 0 0 6px; }
.rp-bh-hint { font-weight: 400; font-size: 11px; color: #9ca3af; margin-left: 6px; }
.rp-seq { display: inline-flex; gap: 2px; }
.rp-seq i { font-style: normal; font-size: 10px; width: 15px; height: 15px; line-height: 15px;
  text-align: center; border-radius: 3px; }
.rp-injs { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 8px; }
.rp-inj { background: #f8fafc; border-radius: 8px; padding: 8px 10px; }
.rp-inj b { font-size: 12px; color: #111; }
.rp-inj-r { font-size: 12px; color: #374151; line-height: 1.7; margin-top: 3px; }
.rp-inj-k { font-size: 11px; color: #9ca3af; margin-right: 5px; }
.rp-intel-item { padding: 6px 0; border-bottom: 1px dashed #eef0f4; }
.rp-intel-item:last-child { border-bottom: none; }
.rp-intel-t { font-size: 12.5px; font-weight: 600; color: #111; line-height: 1.6; }
.rp-intel-t a { color: #111; text-decoration: none; }
.rp-intel-t a:hover { color: var(--accent); }
.rp-intel-s { font-size: 11px; color: #9ca3af; font-weight: 400; }
.rp-intel-p { font-size: 12px; color: #6b7280; line-height: 1.7; margin-top: 2px; }
/* 五、联赛形势 */
.rp-lg { background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  padding: 12px 14px; margin-bottom: 10px; }
.rp-sits { list-style: none; margin: 4px 0 0; padding: 0; }
.rp-sits li { font-size: 12.5px; color: #374151; line-height: 1.9; }
.rp-sits li em { font-style: normal; font-weight: 700; color: #dc2626; margin-right: 6px; }
.rp-sit { color: #6b7280; margin-left: 8px; }
.bk-combos { background: #fafbfc; border: 1px solid #eef0f4; border-radius: 10px;
  padding: 10px 12px; font-size: 12px; color: #374151; max-height: 300px; overflow-y: auto; }
.bk-combos b { display: block; margin-bottom: 6px; color: #111; }
.bk-combo { padding: 3px 0; border-bottom: 1px dashed #eef0f4; }
.bets-filter { display: flex; align-items: center; gap: 8px; margin-bottom: 10px;
  font-size: 13px; color: #374151; }
.bets-filter select { font-size: 13px; padding: 5px 9px; border: 1px solid var(--rule);
  border-radius: 8px; background: #fff; }
.bets-twrap { background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  padding: 6px 12px; overflow-x: auto; }
.bets-table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
.bets-table th, .bets-table td { padding: 8px 9px; text-align: left; border-bottom: 1px solid #f1f5f9;
  vertical-align: top; }
.bets-table th { color: #6b7280; font-weight: 600; font-size: 12px; white-space: nowrap; }
.bt-small { font-size: 12px; }
.bt-chip { font-size: 11px; font-weight: 700; border-radius: 12px; padding: 3px 9px; white-space: nowrap; }
.bt-win { background: #fee2e2; color: #dc2626; }
.bt-lose { background: #f1f5f9; color: #9ca3af; }
.bt-pending { background: #fef3c7; color: #d97706; }
.bt-del { color: #dc2626; font-size: 12px; text-decoration: none; cursor: pointer; }
.bets-foot { font-size: 12px; color: #9ca3af; margin: 10px 2px; }

/* ---------- 投注页：竞彩式选号区（赔率格点选 + 右侧投注篮） ---------- */
.nb-layout { display: flex; align-items: flex-start; gap: 14px; margin: 14px 0 4px; }
.nb-main { flex: 1; min-width: 0; background: #fff; border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.06); padding: 14px 16px; }
.nb-topbar { display: flex; align-items: center; gap: 12px; flex-wrap: wrap;
  padding-bottom: 10px; border-bottom: 1px solid #f1f5f9; }
.nb-day { font-size: 15px; font-weight: 700; color: #111; }
.nb-count { font-size: 12px; color: #6b7280; }
.nb-match { border-bottom: 1px dashed #eef2f7; padding: 12px 0; }
.nb-match:last-child { border-bottom: none; }
.nb-mrow { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.nb-mleft { flex: none; width: 78px; display: flex; flex-direction: column;
  align-items: flex-start; gap: 5px; }
.nb-mleft .nb-more { padding: 0; font-size: 11px; }
.nb-code { font-family: 'SFMono-Regular', Consolas, monospace; font-size: 11px; color: #64748b;
  background: #f1f5f9; border-radius: 4px; padding: 2px 6px; white-space: nowrap; }
.nb-time { font-size: 12px; color: #6b7280; white-space: nowrap; }
.nb-time:empty { display: none; }
/* 主客队占位一致：主队右对齐定宽 → VS 居中 → 客队左对齐，上下 VS 对齐 */
.nb-vs, .cr-vs, .odds-vs { display: inline-flex; align-items: center; min-width: 190px;
  font-size: 13.5px; color: #111; }
.nb-vs b, .cr-vs b, .odds-vs b { font-weight: 700; }
.nb-vs i, .cr-vs i, .odds-vs i { flex: none; width: 40px; text-align: center;
  font-style: normal; color: #94a3b8; font-size: 11px; }
.nb-vs b:first-of-type, .cr-vs b:first-of-type, .odds-vs b:first-of-type {
  flex: none; width: 96px; text-align: right; overflow: hidden;
  text-overflow: ellipsis; white-space: nowrap; }
.nb-vs b:last-of-type, .cr-vs b:last-of-type, .odds-vs b:last-of-type {
  flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; text-align: left; }
.nb-done { font-size: 12px; color: #dc2626; background: #fff1f2; border-radius: 10px; padding: 2px 8px; }
.nb-time { font-size: 12px; color: #6b7280; white-space: nowrap; }
.nb-time:empty { display: none; }
.nb-plays { margin-left: auto; display: flex; flex-direction: column; gap: 6px; align-items: flex-start; }
.nb-blk { display: flex; align-items: center; gap: 6px; }
.nb-blk-t { font-size: 11px; color: #9ca3af; white-space: nowrap; width: 52px; text-align: right; }
.nb-cells { display: flex; gap: 4px; flex-wrap: wrap; }
.nb-cell { min-width: 54px; text-align: center; border: 1px solid #e5e7eb; border-radius: 6px;
  background: #fff; padding: 4px 6px; cursor: pointer; user-select: none; line-height: 1.25; }
.nb-cell b { display: block; font-size: 11px; color: #6b7280; font-weight: 600; }
.nb-cell i { display: block; font-style: normal; font-size: 13px; font-weight: 700; color: #111; }
.nb-cell:hover { border-color: #ef4444; }
.nb-cell.on { background: #ef4444; border-color: #ef4444; }
.nb-cell.on b, .nb-cell.on i { color: #fff; }
.nb-more { font-size: 12px; color: #2563eb; background: none; border: none; cursor: pointer;
  white-space: nowrap; padding: 4px 2px; }
.nb-more:hover { color: #ef4444; }
.nb-ex { display: none; margin-top: 10px; padding: 8px 12px; background: #f8fafc; border-radius: 8px; }
.nb-ex-sec { display: flex; align-items: flex-start; gap: 8px; flex-wrap: wrap; padding: 6px 0; }
.nb-ex-sec + .nb-ex-sec { border-top: 1px dashed #e8edf3; }
.nb-ex-t { flex: none; font-size: 11px; color: #9ca3af; white-space: nowrap;
  width: 52px; text-align: right; padding-top: 5px; box-sizing: border-box; }
.nb-ex-sec .nb-cells { flex: 1; min-width: 0; }
/* 投注篮 */
.nb-basket { flex: none; width: 300px; background: #fff; border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.06); padding: 14px; position: sticky; top: 70px; }
.nb-bk-t { display: flex; justify-content: space-between; align-items: center;
  font-size: 14px; font-weight: 700; color: #111; margin-bottom: 8px; }
.nb-bk-t .sub { margin: 0; font-weight: 400; }
.nb-bk-clear { font-size: 12px; color: #9ca3af; cursor: pointer; font-weight: 400; text-decoration: none; }
.nb-bk-clear:hover { color: #ef4444; }
.nb-bk-list { max-height: 250px; overflow-y: auto; margin-bottom: 10px; }
.nb-bk-item { display: flex; align-items: center; gap: 6px; font-size: 12px; color: #374151;
  padding: 5px 0; border-bottom: 1px dashed #f1f5f9; }
.nb-bk-item .m { color: #6b7280; white-space: nowrap; }
.nb-bk-item .o { color: #ef4444; font-weight: 700; margin-left: auto; white-space: nowrap; }
.nb-bk-item a { color: #dc2626; cursor: pointer; text-decoration: none; }
.nb-bk-empty { font-size: 12px; color: #9ca3af; padding: 14px 0; text-align: center; }
.nb-lab { font-size: 12px; color: #6b7280; font-weight: 600; margin-bottom: 6px; }
.nb-pass { display: flex; flex-wrap: wrap; gap: 5px; margin-bottom: 10px; }
.nb-pass label { font-size: 12px; color: #374151; background: #f8f9fc; border: 1px solid #eef0f4;
  border-radius: 14px; padding: 4px 10px; cursor: pointer; }
.nb-pass label:has(input:checked) { background: #ef4444; border-color: #ef4444; color: #fff; font-weight: 600; }
.nb-pass label.dis { opacity: 0.4; pointer-events: none; }
.nb-pass input { display: none; }
.nb-mult { display: flex; align-items: center; gap: 8px; font-size: 12px; color: #6b7280; margin-bottom: 10px; }
.nb-mult button { width: 26px; height: 26px; border-radius: 6px; border: 1px solid var(--rule);
  background: #f8f9fc; font-size: 14px; cursor: pointer; line-height: 1; padding: 0; }
.nb-mult input { width: 52px; text-align: center; font-size: 13px; padding: 4px;
  border: 1px solid var(--rule); border-radius: 6px; }
.nb-sum { display: flex; justify-content: space-between; font-size: 12.5px; color: #374151; padding: 3px 0; }
.nb-sum b { color: #111; }
.nb-prize { background: #fff7f7; border-radius: 8px; padding: 8px 10px; margin: 8px 0;
  font-size: 12.5px; color: #374151; display: flex; justify-content: space-between; align-items: center; }
.nb-prize b { color: #ef4444; font-size: 14px; }
.nb-pers { margin-bottom: 10px; }
.nb-save { width: 100%; border: none; background: #ef4444; color: #fff; font-size: 14px;
  font-weight: 700; border-radius: 8px; padding: 10px 0; cursor: pointer; }
.nb-save:hover { background: #dc2626; }
.nb-msg { font-size: 12px; color: #16a34a; margin-top: 6px; min-height: 16px; }
@media (max-width: 960px) {
  .nb-layout { flex-direction: column; }
  .nb-basket { width: 100%; position: static; }
}

/* ================= FotMob 风格联赛专题页 =================
   白色头部（徽章+名称+国家/赛季+操作）/ 纯 CSS Tab 导航 / 两栏主体：
   左积分榜表（队徽+名次色条+近况）/ 右统计卡；下方紧凑赛程。 */
.lg-page { display: flex; flex-direction: column; gap: 12px; }
.lg-hero { background: #fff; border-radius: 16px; padding: 18px 20px; }
.lg-hero-top { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
.lg-hero-crest { width: 48px; height: 48px; object-fit: contain; flex: none; }
.lg-hero-ph { width: 48px; height: 48px; border-radius: 12px; background: #f5f5f5;
  display: flex; align-items: center; justify-content: center;
  font-size: 20px; font-weight: 700; color: #9f9f9f; flex: none; }
.lg-hero-title { font-size: 23px; font-weight: 700; color: #222; line-height: 1.25; }
.lg-hero-sub { font-size: 14px; color: #717171; margin-top: 2px; }
.lg-hero-actions { margin-left: auto; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.lg-pill { display: inline-flex; align-items: center; gap: 6px; padding: 7px 12px;
  border: 1px solid #ededed; border-radius: 999px; font-size: 13px; color: #383838;
  background: #fff; white-space: nowrap; text-decoration: none; }
.lg-pill:hover { background: #f5f5f5; text-decoration: none; }
.lg-follow { background: #222; color: #fff; border-color: #222; }
.lg-follow:hover { background: #383838; color: #fff; }
.lg-badge { display: inline-flex; align-items: center; gap: 5px; background: #eff6ff;
  color: #2563eb; border-radius: 999px; padding: 5px 10px; font-size: 12px; font-weight: 600; }

/* Tab 导航：纯 CSS radio，点击不触发滚动（radio fixed 隐藏） */
.lg-tabs { background: #fff; border-radius: 16px; overflow: hidden; }
.lg-tabs > input { position: fixed; top: 0; left: 0; width: 1px; height: 1px; opacity: 0; }
.lg-tabbar { display: flex; gap: 26px; padding: 0 20px; border-bottom: 1px solid #ededed; }
.lg-tabbar label { padding: 14px 0 13px; font-size: 15px; font-weight: 500; color: #717171;
  cursor: pointer; border-bottom: 2px solid transparent; margin-bottom: -1px; white-space: nowrap; }
.lg-tabbar label:hover { color: #222; }
.lg-tabs > input:nth-of-type(1):checked ~ .lg-tabbar label:nth-of-type(1),
.lg-tabs > input:nth-of-type(2):checked ~ .lg-tabbar label:nth-of-type(2),
.lg-tabs > input:nth-of-type(3):checked ~ .lg-tabbar label:nth-of-type(3),
.lg-tabs > input:nth-of-type(4):checked ~ .lg-tabbar label:nth-of-type(4) {
  color: #222; font-weight: 700; border-bottom-color: #222; }
.lg-pane { display: none; padding: 16px 20px 20px; }
.lg-tabs > input:nth-of-type(1):checked ~ .lg-pane.p1,
.lg-tabs > input:nth-of-type(2):checked ~ .lg-pane.p2,
.lg-tabs > input:nth-of-type(3):checked ~ .lg-pane.p3,
.lg-tabs > input:nth-of-type(4):checked ~ .lg-pane.p4 { display: block; }
.lg-focus:focus-visible + label { outline: 2px solid #2563eb; outline-offset: 2px; }

/* 两栏主体 */
.lg-grid { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 16px; align-items: start; }
.lg-card { background: #fff; border-radius: 16px; overflow: hidden; }
.lg-card-hd { font-size: 15px; font-weight: 700; color: #222; padding: 14px 16px; }
.lg-empty { padding: 30px 16px; text-align: center; color: #9f9f9f; font-size: 14px; }

/* 积分榜表：FotMob 紧凑版 */
.lg-tbl { width: 100%; border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; }
.lg-tbl th { font-size: 11px; font-weight: 500; color: #9f9f9f; text-align: center;
  padding: 9px 4px; border-bottom: 1px solid #ededed; white-space: nowrap; }
.lg-tbl td { padding: 9px 4px; text-align: center; border-bottom: 1px solid #f5f5f5; color: #383838; }
.lg-tbl tr:last-child td { border-bottom: none; }
.lg-tbl tbody tr:hover { background: #fafafa; }
.lg-tbl .c-rk { width: 34px; position: relative; color: #717171; font-weight: 600; }
.lg-tbl .c-rk i { position: absolute; left: 0; top: 6px; bottom: 6px; width: 3px; border-radius: 0 2px 2px 0; }
.lg-tbl .c-team { text-align: left; min-width: 150px; }
.lg-tbl .c-team a { display: inline-flex; align-items: center; gap: 8px; color: #222;
  font-weight: 500; text-decoration: none; white-space: nowrap; }
.lg-tbl .c-team a > span:last-child, .lg-tbl .c-team a { white-space: nowrap; }
.lg-tbl .c-team a:hover { text-decoration: none; color: #2563eb; }
.lg-tbl .c-team img { width: 20px; height: 20px; object-fit: contain; flex: none; }
.lg-tbl .c-team .lg-ph { width: 20px; height: 20px; border-radius: 50%; background: #f5f5f5;
  display: inline-flex; align-items: center; justify-content: center; font-size: 10px; color: #9f9f9f; }
.lg-tbl .c-pts { font-weight: 700; color: #222; }
.lg-tbl .c-gd { color: #717171; }
/* 近况 W/D/L 小方块 */
.lg-form { display: inline-flex; gap: 2px; }
.lg-form i { width: 17px; height: 17px; border-radius: 3px; font-style: normal; font-size: 10px;
  font-weight: 700; color: #fff; display: inline-flex; align-items: center; justify-content: center; }
.lg-form i.w { background: #2563eb; } .lg-form i.d { background: #bdbdbd; } .lg-form i.l { background: #dd3636; }
/* 统计小卡 */
.lg-stat-row { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; padding: 0 16px 16px; }
.lg-stat { background: #fafafa; border-radius: 12px; padding: 12px; text-align: center; }
.lg-stat b { font-size: 20px; font-weight: 700; color: #222; display: block; line-height: 1.2; }
.lg-stat span { font-size: 12px; color: #717171; }
.lg-note { padding: 12px 16px; font-size: 12px; color: #9f9f9f; line-height: 1.6; }
@media (max-width: 900px) { .lg-grid { grid-template-columns: 1fr; }
  .lg-tabbar { gap: 18px; overflow-x: auto; } }

/* ===== FotMob 联赛专题页 6 板块（代码级复刻，数据来自 FotMob 官方） ===== */
.lg6-page { display: flex; flex-direction: column; gap: 12px; }
.lg6-hero { background: #fff; border-radius: 16px; padding: 18px 20px;
  display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
.lg6-hero-crest { width: 48px; height: 48px; object-fit: contain; flex: none; }
.lg6-ph { display: flex; align-items: center; justify-content: center; border-radius: 12px;
  background: #f5f5f5; font-size: 20px; font-weight: 700; color: #9f9f9f; }
.lg6-hero-txt { flex: 1 1 auto; min-width: 0; }
.lg6-hero-title { font-size: 23px; font-weight: 700; color: #111; line-height: 1.25; }
.lg6-hero-sub { font-size: 14px; color: #717171; margin-top: 2px; }
.lg6-badge { background: #eff6ff; color: #2563eb; border-radius: 999px;
  padding: 5px 11px; font-size: 12px; font-weight: 600; }
.lg6-badge b { font-size: 13px; }
.lg6-pill { display: inline-flex; align-items: center; padding: 7px 13px;
  border: 1px solid #e6e6e6; border-radius: 999px; font-size: 13px; color: #383838;
  background: #fff; text-decoration: none; white-space: nowrap; }
.lg6-pill:hover { background: #f5f5f5; text-decoration: none; }

.lg6-root { background: #fff; border-radius: 16px; overflow: hidden; }
.lg6-root > input, .lg6-tabs > input { position: fixed; top: 0; left: 0;
  width: 1px; height: 1px; opacity: 0; }
.lg6-focus:focus-visible + label { outline: 2px solid #2563eb; outline-offset: 2px; }
.lg6-tabbar { display: flex; gap: 24px; padding: 0 20px; border-bottom: 1px solid #ededed;
  overflow-x: auto; }
.lg6-tabbar label { padding: 14px 0 13px; font-size: 15px; color: #717171; cursor: pointer;
  border-bottom: 2px solid transparent; margin-bottom: -1px; white-space: nowrap; }
.lg6-tabbar label:hover { color: #222; }
.lg6-panes .lg6-pane-wrap { display: none; padding: 16px 20px 20px; }

.lg6-grid { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 16px; align-items: start; }
@media (max-width: 900px) { .lg6-grid { grid-template-columns: 1fr; } }
.lg6-card { background: #fff; border: 1px solid #f0f0f0; border-radius: 14px; overflow: hidden; }
.lg6-card.lg6-pad { padding: 8px 4px; }
.lg6-maincol, .lg6-sidecol { min-width: 0; }
.lg6-sidecol { display: flex; flex-direction: column; gap: 12px; }

.lg6-tbl { width: 100%; border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; }
.lg6-tbl th { font-size: 11px; font-weight: 500; color: #9f9f9f; text-align: center;
  padding: 9px 4px; border-bottom: 1px solid #ededed; white-space: nowrap; }
.lg6-tbl td { padding: 9px 4px; text-align: center; border-bottom: 1px solid #f5f5f5; color: #383838; }
.lg6-tbl tr:last-child td { border-bottom: none; }
.lg6-tbl tbody tr:hover { background: #fafafa; }
.lg6-tbl .lg6-rk { width: 34px; position: relative; color: #717171; font-weight: 600; }
.lg6-tbl .lg6-rk i { position: absolute; left: 0; top: 6px; bottom: 6px; width: 3px; }
.lg6-tbl .lg6-team { text-align: left; min-width: 140px; white-space: nowrap; }
.lg6-tbl .lg6-team .lg6-crest { width: 20px; height: 20px; object-fit: contain;
  vertical-align: middle; margin-right: 7px; }
.lg6-tbl .lg6-gd { color: #717171; }
.lg6-tbl .lg6-pts { font-weight: 700; color: #111; }
.lg6-form { display: inline-flex; gap: 2px; }
.lg6-form i { width: 17px; height: 17px; border-radius: 3px; font-style: normal; font-size: 10px;
  font-weight: 700; color: #fff; display: inline-flex; align-items: center; justify-content: center; }
.lg6-form i.w { background: #2563eb; } .lg6-form i.d { background: #bdbdbd; }
.lg6-form i.l { background: #dd3636; }
.lg6-none { color: #9f9f9f; font-size: 12px; }

.lg6-tabs .lg6-pane { display: none; }  /* 维度表默认隐藏，由 #lg6-dN:checked 显示对应 pane */
.lg6-dimlabel { display: flex; gap: 22px; padding: 0 16px; border-bottom: 1px solid #ededed; }
.lg6-dimlabel label { padding: 10px 0 9px; font-size: 13px; color: #717171; cursor: pointer;
  border-bottom: 2px solid transparent; margin-bottom: -1px; }
.lg6-dimlabel label:hover { color: #222; }
.lg6-legend { display: flex; gap: 16px; flex-wrap: wrap; padding: 12px 16px 2px; }
.lg6-leg { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; color: #717171; }
.lg6-leg i { width: 10px; height: 10px; border-radius: 2px; }

.lg6-mini { background: #fff; border: 1px solid #f0f0f0; border-radius: 14px; padding: 12px 14px; }
.lg6-mini-h { font-size: 14px; font-weight: 700; color: #111; padding-bottom: 6px; }
.lg6-toprow { display: flex; align-items: center; gap: 8px; padding: 7px 0;
  border-bottom: 1px solid #f5f5f5; }
.lg6-toprow:last-child { border-bottom: none; }
.lg6-rank { width: 16px; color: #9f9f9f; font-size: 12px; font-weight: 600; }
.lg6-head { width: 28px; height: 28px; border-radius: 50%; object-fit: cover; background: #f5f5f5; flex: none; }
.lg6-tn { flex: 1; min-width: 0; display: flex; flex-wrap: wrap; align-items: center; gap: 0 5px; }
.lg6-tn b { font-size: 13px; color: #222; font-weight: 600; }
.lg6-tn small { width: 100%; font-size: 11px; color: #9f9f9f; }
.lg6-dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }
.lg6-tv { font-size: 14px; font-weight: 700; color: #2563eb; }

.lg6-fixrow { display: grid; grid-template-columns: 60px 1fr 70px 1fr; align-items: center;
  gap: 6px; padding: 10px 12px; border-bottom: 1px solid #f5f5f5; font-size: 13px; }
.lg6-fixrow:last-child { border-bottom: none; }
.lg6-fixstatus { font-size: 11px; color: #9f9f9f; }
.lg6-fixteam { display: inline-flex; align-items: center; gap: 6px; color: #222; }
.lg6-fixteam:last-child { justify-content: flex-end; }
.lg6-fixteam .lg6-crest { width: 18px; height: 18px; object-fit: contain; }
.lg6-fixscore { text-align: center; font-weight: 700; color: #111; }

.lg6-sec-h { font-size: 16px; font-weight: 700; color: #111; margin: 4px 0 10px; }
.lg6-statgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  gap: 10px; margin-bottom: 18px; }
.lg6-statcard { background: #fff; border: 1px solid #f0f0f0; border-radius: 12px; padding: 12px; }
.lg6-sc-h { font-size: 12px; color: #717171; margin-bottom: 6px; }
.lg6-sc-top { display: flex; align-items: baseline; justify-content: space-between; gap: 6px; }
.lg6-sc-top b { font-size: 14px; color: #222; }
.lg6-sc-v { font-size: 16px; font-weight: 700; color: #2563eb; }
.lg6-sc-sub { font-size: 11px; color: #9f9f9f; margin-top: 6px; line-height: 1.5; }

.lg6-trrow { display: grid; grid-template-columns: minmax(120px, 1.4fr) 1fr 24px 1fr auto;
  align-items: center; gap: 6px; padding: 10px 12px; border-bottom: 1px solid #f5f5f5; font-size: 13px; }
.lg6-trrow:last-child { border-bottom: none; }
.lg6-trname { color: #222; font-weight: 600; }
.lg6-trname small { color: #9f9f9f; font-weight: 400; }
.lg6-trfrom, .lg6-trto { color: #383838; }
.lg6-trarrow { color: #2563eb; text-align: center; }
.lg6-trfee { font-weight: 600; color: #111; }
.lg6-seasons { display: flex; flex-wrap: wrap; gap: 8px; }
.lg6-season { border: 1px solid #e6e6e6; border-radius: 999px; padding: 6px 12px;
  font-size: 13px; color: #383838; }
.lg6-season small { color: #9f9f9f; margin-left: 4px; }
.lg6-note { font-size: 12px; color: #9f9f9f; line-height: 1.6; padding: 0 4px; }

/* ---------- 联赛 / 球队专题页：头部对齐对方 .lt-header（徽章 + 标题 + 统计） ---------- */
.lt-header { background: #fff; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.06);
  padding: 22px 24px; display: flex; align-items: center; gap: 16px; margin-bottom: 16px; }
.lt-logo { width: 52px; height: 52px; object-fit: contain; flex: none;
  border-radius: 50%; background: #f8fafc; }
.lt-logo-ph { display: flex; align-items: center; justify-content: center; font-size: 22px;
  font-weight: 700; color: #64748b; }
.lt-title { font-size: 20px; font-weight: 800; color: #111; margin: 0 0 4px; }
.lt-meta { font-size: 13px; color: #6b7280; }
.lt-meta b { color: var(--accent); }
/* 卡片/列表里联赛名、球队名的内链：继承原样式，hover 出主题色 */
a.team-link { color: inherit; text-decoration: none; }
a.team-link:hover { color: var(--accent); text-decoration: none; }
a.team-link span, a.team-link img { cursor: pointer; }
a.lg-link { color: inherit; text-decoration: none; }
a.lg-link:hover { color: var(--accent); text-decoration: none; }

/* ================= FotMob 风格首页 =================
   三栏：左「顶级联赛」导航 / 中按联赛分组的紧凑比赛行 / 右新闻图文列表。
   只作用于 .fm-home，不影响其他页面沿用的 .cards / .match-card。 */
/* 左右两栏同宽（用户口径：左栏与右栏宽度对齐） */
.fm-home { display: grid; grid-template-columns: 320px minmax(0,1fr) 320px; gap: 16px;
  align-items: start; margin-top: 4px; }
.fm-col { background: transparent; }
.fm-col.fm-col-news { background: #fff; border-radius: 16px; overflow: hidden; }
/* 中栏：每场独立圆角白卡、彼此分开（对齐 FotMob 截图）；栏本身透明 */
.fm-col.fm-col-main { background: transparent; }
/* 左栏：Top leagues 与 All leagues 各自独立白卡（对齐 FotMob） */
.fm-nav-group { background: #fff; border-radius: 16px; overflow: hidden; }
.fm-nav-group + .fm-nav-group { margin-top: 12px; }
.fm-sec-title { font-size: 16px; font-weight: 700; color: #000; padding: 16px 20px 10px; }
.fm-nav-item { display: flex; align-items: center; gap: 10px; padding: 10px 20px;
  font-size: 15px; font-weight: 400; color: #222; text-decoration: none; }
.fm-nav-item:hover { background: #f5f5f5; text-decoration: none; }
.fm-nav-item img { width: 22px; height: 22px; object-fit: contain; flex: none; border-radius: 50%; }
.fm-nav-all { padding: 16px 20px; position: relative; }
.fm-all-toggle { position: absolute; opacity: 0; width: 0; height: 0; }
.fm-nav-more { font-size: 17px; font-weight: 500; color: #222; text-decoration: none;
  display: flex; align-items: center; justify-content: space-between; cursor: pointer; }
.fm-all-arrow { color: #9f9f9f; font-size: 16px; transition: transform 0.15s; }
.fm-all-toggle:checked ~ .fm-nav-more .fm-all-arrow { transform: rotate(180deg); }
.fm-nav-more:hover { text-decoration: none; color: #2563eb; }
/* All leagues 原位展开面板（默认展开，子国家折叠） */
.fm-all-panel { display: none; margin-top: 12px; }
.fm-all-toggle:checked ~ .fm-all-panel { display: block; }
.fm-all-filter { width: 100%; height: 38px; border: 0; border-radius: 19px;
  background: #f0f0f0; padding: 0 14px; font-family: inherit; font-size: 14px;
  color: #222; outline: none; margin-bottom: 8px; }
.fm-all-filter:focus { background: #eaeaea; box-shadow: 0 0 0 2px #d8ebe1; }
/* 不设内部滚动截断，53 个国家全部可见 */
.fm-all-list { max-height: none; overflow: visible; }
.fm-all-item, .fm-all-lg-item { display: flex; align-items: center; gap: 10px;
  padding: 8px 8px; border-radius: 8px; text-decoration: none; color: #222;
  font-size: 14px; }
.fm-all-item:hover, .fm-all-lg-item:hover { background: #f5f5f5; text-decoration: none; }
.fm-all-lg-item img { width: 18px; height: 18px; object-fit: contain; flex: none; }
.fm-lg-ph { width: 18px; height: 18px; border-radius: 50%; background: #f0f0f0; flex: none;
  display: inline-flex; align-items: center; justify-content: center;
  font-size: 11px; color: #9f9f9f; }
.fm-all-lg-item span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
/* 所有联赛：按国家分组（国旗 + 英文名 + 可展开子联赛） */
.fm-all-country { border-bottom: 1px solid #f5f5f5; }
.fm-all-c-toggle { position: absolute; opacity: 0; pointer-events: none; }
.fm-all-c-head { display: flex; align-items: center; gap: 10px; padding: 9px 8px;
  cursor: pointer; border-radius: 8px; font-size: 14px; color: #222; }
.fm-all-c-head:hover { background: #f5f5f5; }
.fm-all-c-flag { width: 22px; height: 22px; display: inline-flex; align-items: center;
  justify-content: center; font-size: 16px; flex: none; }
.fm-all-c-flag img { width: 22px; height: 15px; object-fit: contain; display: block;
  border-radius: 2px; box-shadow: 0 0 0 1px rgba(0,0,0,.05); }
.fm-all-c-name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.fm-all-c-n { color: #9f9f9f; font-size: 12px; }
.fm-all-c-arrow { color: #b0b0b0; font-size: 15px; transition: transform .15s; flex: none; }
.fm-all-c-toggle:checked ~ .fm-all-c-head .fm-all-c-arrow { transform: rotate(90deg); }
.fm-all-c-body { display: none; padding: 2px 0 6px 22px; }
.fm-all-c-toggle:checked ~ .fm-all-c-body { display: block; }
.fm-all-c-body .fm-all-lg-item { padding: 7px 8px; font-size: 13px; }
.fm-all-empty { padding: 7px 8px; font-size: 13px; color: #b0b0b0; }

/* 中间：日期/筛选条 + 按联赛分组 */
.fm-toolbar { display: flex; align-items: center; gap: 8px; padding: 12px 14px;
  background: #fff; border-radius: 14px; margin-bottom: 10px; }
.fm-day { flex: 1; text-align: center; font-size: 16px; font-weight: 700; color: #222;
  display: flex; align-items: center; justify-content: center; gap: 12px;
  position: relative; cursor: pointer; border-radius: 8px; padding: 4px 0; }
.fm-day:hover { background: #f5f5f5; }
/* FotMob 比赛列表顶部的圆角矩形分组头：＋关注 / 标题 / 折叠箭头 */
.fm-list-head { margin-bottom: 10px; }
.fm-list-fold-toggle { position: absolute; opacity: 0; pointer-events: none; }
.fm-list-head-bar { display: flex; align-items: center; gap: 10px;
  padding: 13px 16px; background: #f2f2f2; border-radius: 14px; }
.fm-list-follow { flex: none; width: 22px; height: 22px; border: 0; padding: 0;
  border-radius: 6px; background: #e4e4e4; color: #6b6b6b; cursor: pointer;
  font-size: 17px; line-height: 22px; font-family: inherit; }
.fm-list-follow:hover { background: #d8d8d8; }
.fm-list-follow.on { background: #fff5d6; color: #b8860b; }
.fm-list-title { flex: 1; font-size: 15px; font-weight: 700; color: #222; cursor: pointer; }
.fm-list-count { font-weight: 400; color: #9f9f9f; font-size: 13px; }
.fm-list-arrow { flex: none; font-size: 14px; color: #9f9f9f; cursor: pointer;
  transition: transform .15s; }
.fm-list-fold-toggle:not(:checked) ~ .fm-list-body { display: none; }
/* 透明日历控件覆盖整个日期条：点日期任意处唤出原生日历，选完吸附跳转 */
.fm-day .date-cal { position: absolute; inset: 0; width: 100%; height: 100%;
  opacity: 0; cursor: pointer; max-width: none; border: 0; padding: 0; }
/* FotMob 风格自定义日历弹窗（替代浏览器原生日历，样式可控） */
.fmcal-mask { position: fixed; inset: 0; z-index: 9999; background: rgba(0,0,0,.42);
  display: none; align-items: flex-start; justify-content: center; padding-top: 9vh; }
.fmcal-mask.open { display: flex; }
.fmcal { width: 320px; max-width: calc(100vw - 32px); background: #fff; border-radius: 18px;
  box-shadow: 0 12px 40px rgba(0,0,0,.22); padding: 16px 18px 18px; font-family: 'walsheim', sans-serif; }
.fmcal-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.fmcal-title { font-size: 16px; font-weight: 700; color: #222; }
.fmcal-nav { width: 30px; height: 30px; border: 0; border-radius: 50%; background: #f2f2f2;
  color: #383838; cursor: pointer; font-size: 16px; line-height: 1; display: inline-flex;
  align-items: center; justify-content: center; }
.fmcal-nav:hover { background: #e8e8e8; }
.fmcal-nav:disabled { opacity: .35; cursor: default; }
.fmcal-dow, .fmcal-grid { display: grid; grid-template-columns: repeat(7, 1fr); }
.fmcal-dow { margin-bottom: 4px; }
.fmcal-dow span { text-align: center; font-size: 11px; font-weight: 600; color: #9f9f9f; padding: 6px 0; }
.fmcal-cell { position: relative; height: 38px; border: 0; background: transparent; cursor: pointer;
  font-size: 14px; color: #222; border-radius: 50%; display: flex; align-items: center;
  justify-content: center; font-family: inherit; }
.fmcal-cell:hover:not(:disabled) { background: #f2f2f2; }
.fmcal-cell.muted { color: #c4c4c4; cursor: default; }
.fmcal-cell.today:not(.sel) { background: #f2f2f2; }
.fmcal-cell.sel { background: #e4e4e4; font-weight: 700; }
.fmcal-cell:disabled { cursor: default; color: #c4c4c4; }
.fmcal-cell .fmcal-dot { position: absolute; bottom: 3px; left: 50%; transform: translateX(-50%);
  width: 4px; height: 4px; border-radius: 50%; background: #2563eb; }
.fmcal-foot { display: flex; justify-content: center; margin-top: 10px; }
.fmcal-today { border: 0; background: transparent; color: #2563eb; font-size: 13px;
  font-weight: 600; cursor: pointer; padding: 6px 12px; border-radius: 8px; font-family: inherit; }
.fmcal-today:hover { background: #eef8f2; }
.fm-day a { color: #9f9f9f; font-size: 15px; text-decoration: none; padding: 4px 8px; }
.fm-day a:hover { color: #222; }
.fm-arrow { width: 30px; height: 30px; border-radius: 50%; background: #f5f5f5;
  display: inline-flex; align-items: center; justify-content: center; color: #383838;
  text-decoration: none; flex: none; }
.fm-arrow:hover { background: #ededed; text-decoration: none; }
.fm-filter { border: 1px solid #ededed; border-radius: 999px; padding: 6px 12px;
  font-size: 12px; color: #717171; display: inline-flex; align-items: center; gap: 4px;
  background: #fff; cursor: pointer; }
.fm-lg-head { display: flex; align-items: center; gap: 8px; padding: 10px 14px;
  background: #f5f5f5; font-size: 13px; font-weight: 700; color: #383838; }
.fm-lg-head img { width: 18px; height: 18px; object-fit: contain; }
.fm-lg-head .fm-lg-cnt { margin-left: auto; color: #9f9f9f; font-weight: 400; }
.fm-row { display: flex; align-items: center; gap: 9px; padding: 15px 14px;
  border-bottom: 1px solid #f5f5f5; text-decoration: none; color: inherit; font-size: 15px; }
.fm-row:last-child { border-bottom: none; }
.fm-row:hover { text-decoration: none; }
.fm-row .fm-code { width: 50px; flex: none; font-size: 12.5px; color: #9f9f9f;
  font-weight: 600; white-space: nowrap; }
.fm-row .fm-state { width: 46px; flex: none; font-size: 12.5px; color: #9f9f9f; font-weight: 600; }
.fm-row .fm-state.live { color: #dd3636; }
/* 实时徽章出现时隐藏静态开赛时间（JS 会显示 data-live=status 的 mc-live） */
.fm-row:has(.mc-live:not([hidden])) .fm-state { display: none; }
.fm-row .mc-live { padding: 2px 6px; font-size: 11px; }
/* 灰头 + 白身圆角卡：灰头显示联赛徽 / 联赛名 / 编号 / 开赛时间，右侧实时或印章 */
.fm-card-head { display: flex; align-items: center; gap: 7px; min-height: 34px;
  padding: 7px 13px; background: #f2f2f2; border-bottom: 1px solid #ededed; }
.fm-card-head .fm-card-lg { width: 17px; height: 17px; object-fit: contain; flex: none; }
.fm-card-head .fm-card-lgname { font-size: 12.5px; font-weight: 700; color: #222;
  font-family: 'Microsoft YaHei', '微软雅黑', sans-serif; }
.fm-card-head .fm-card-code { font-size: 12.5px; color: #4b4b4b; font-weight: 600; }
.fm-card-head .fm-card-right { display: flex; align-items: center; gap: 8px; margin-left: auto; }
.fm-card-head .fm-card-time { font-size: 12.5px; font-weight: 600; color: #9f9f9f; }
.fm-card-head .fm-card-time.live { color: #9f9f9f; }
.fm-card-head .mc-live { padding: 2px 6px; font-size: 11px; }
/* 实时徽章出现时隐藏灰头里的静态开赛时间 */
.fm-card-head:has(.mc-live:not([hidden])) .fm-card-time { display: none; }
.fm-card-head .prediction-stamp { width: 20px; height: 20px; font-size: 12px; }
/* 半场比分在全场比分下方：绝对定位不撑高整行，主比分与队名保持同一水平线；
   卡片默认行高已加高，为下方的半场比分留出位置。 */
.fm-row .fm-score .fm-half { display: block; position: absolute; left: 50%;
  top: 100%; transform: translateX(-50%); margin-top: 1px; white-space: nowrap;
  font-size: 11px; color: #9f9f9f; font-weight: 400; }
.fm-row .fm-side { display: flex; align-items: center; gap: 8px; flex: 1; min-width: 0;
  justify-content: flex-end; }
/* 外侧队名、内侧队徽：客队 DOM「徽→名」，内容靠左紧贴比分（对齐 FotMob） */
.fm-row .fm-side.away { text-align: left; justify-content: flex-start; }
.fm-row .fm-side img { width: 24px; height: 24px; object-fit: contain; flex: none; }
.fm-row .fm-side span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  color: #222; font-weight: 500; }
.fm-row .fm-score { width: 62px; flex: none; text-align: center; font-weight: 700;
  font-size: 16px; color: #222; position: relative; }
.fm-row .fm-score .sub { display: block; font-size: 11px; color: #9f9f9f; font-weight: 400;
  margin-top: 3px; }
/* 当场红牌方块：对齐各自比分数字正上方（主 2-1 客，方块分别压在 2 与 1 上） */
.fm-redcards { position: absolute; inset: 0; pointer-events: none; line-height: 1; }
.fm-rc-side { position: absolute; top: -4px; display: inline-flex; gap: 2px;
  align-items: center; transform: translateX(-50%); }
.fm-rc-side.home { left: 38%; }
.fm-rc-side.away { left: 62%; }
.fm-rc-bar { display: block; width: 6px; height: 10px; border-radius: 1.5px;
  background: #DD3636; box-shadow: none; }
/* 有红牌方块时比分行略下移，避免重叠 */
.fm-row .fm-score:has(.fm-redcards) { padding-top: 5px; }
/* 星标：真实收藏按钮，落在灰头右侧；关注后变金色实心（复用 matlas_star_v1） */
.fm-match { position: relative; background: #fff; border-radius: 14px;
  border: 1px solid #dcdcdc; margin-bottom: 10px; overflow: hidden;
  transition: background .12s, border-color .12s; }
/* 鼠标选中整卡高亮灰（对齐 FotMob hover）：上下一体同一个色，不分层。
   灰头与主客场行/预测行共用同一 hover 背景，矩形框整体变灰、边框加深。 */
.fm-match:hover { background: #ededed; border-color: #bdbdbd; }
.fm-match:hover .fm-card-head { background: #ededed; }
.fm-match:hover .fm-row, .fm-match:hover .fm-pred { background: transparent; }
.fm-match .fm-row { border-bottom: none; padding-right: 14px;
  min-height: 52px; padding-top: 18px; padding-bottom: 20px; }
/* 有半场比分时再留一点底部空间，确保下方小字不贴卡片边缘 */
.fm-match .fm-row:has(.fm-half) { padding-bottom: 24px; }
.fm-match .fm-star { color: #c9c9c9; font-size: 16px; cursor: pointer; line-height: 1;
  flex: none; }
.fm-match .fm-star:hover, .fm-match .fm-star.on { color: #e8a400; }
/* 仅赛程、无分析报告的场次：编号淡灰，开赛时间仍按未开赛红色 */
.fm-row.fm-pending .fm-code { color: #b0b0b0; }
.fm-row.fm-pending .fm-state.live { color: #dd3636; }
/* 非竞彩赛程卡：灰头（联赛徽 + 地区·联赛 + 轮次 + 折叠箭头）+ 可折叠行列表 */
.fm-xcard { position: relative; background: #fff; border-radius: 14px;
  border: 1px solid #dcdcdc; margin-bottom: 10px; overflow: hidden; }
.fm-xg-toggle { position: absolute; opacity: 0; pointer-events: none; }
.fm-xhead { cursor: pointer; min-height: 42px; padding: 10px 14px; }
.fm-xhead:hover { background: #ededed; }
.fm-xarrow { color: #9f9f9f; font-size: 13px; transition: transform .15s; }
.fm-xg-toggle:not(:checked) ~ .fm-xbody { display: none; }
.fm-xg-toggle:not(:checked) ~ .fm-xhead .fm-xarrow { transform: rotate(-90deg); }
.fm-xrow { min-height: 48px; padding: 14px 14px; }
.fm-xrow .fm-xpill { flex: none; width: 42px; text-align: center; font-size: 11.5px;
  color: #717171; background: #f2f2f2; border-radius: 999px; padding: 2px 0;
  line-height: 1.5; white-space: nowrap; }
.fm-xrow .fm-xpill.live { color: #dd3636; background: #fdecec; }
.fm-xrow .fm-score { display: flex; align-items: center; justify-content: center; }
.fm-xwhen { display: flex; flex-direction: column; align-items: center; line-height: 1.15; }
.fm-xwhen small { font-size: 11px; font-weight: 400; color: #9f9f9f; }
.fm-xsep { text-align: center; font-size: 12px; color: #9f9f9f; padding: 9px 0;
  border-bottom: 1px solid #f5f5f5; }
/* FotMob 行内补回旧 days 预测信息：四维标签居中 + 左下重点 + 右下天气 */
.fm-pred { padding: 0 14px 11px; }
.fm-pred .mc-tags { display: flex; justify-content: center; gap: 8px; margin-top: 0;
  flex-wrap: wrap; }
.fm-pred .mc-tag { flex: none; text-align: center;
  font-size: 12.5px; padding: 4px 10px; }
.fm-pred .mc-footer { display: flex; flex-wrap: nowrap; min-width: 0;
  margin: 7px 0 0; padding: 7px 0 0; background: none;
  border-top: 1px dashed #f0f0f0; font-size: 12px; }
.fm-pred .mc-highlight-text { flex: 1; min-width: 0; }
.fm-red-chip { flex-shrink: 0; margin-left: auto; padding-left: 8px;
  font-size: 12px; color: #9f9f9f; white-space: nowrap; }
/* 顶部关注筛选：只看已关注比赛 */
.fm-fav-filter { border: 0; background: #f0f0f0; color: #6b6b6b; border-radius: 16px;
  padding: 6px 13px; font-size: 13px; font-family: inherit; cursor: pointer; flex: none; margin-left: 6px; }
.fm-fav-filter[aria-pressed="true"] { background: #fff5d6; color: #b8860b; font-weight: 600; }
.fm-hint { padding: 16px 14px; color: #9f9f9f; font-size: 13px; text-align: center;
  background: #fff; border-radius: 14px; }
/* 队名与联赛文字：微软雅黑、纯黑（用户口径，覆盖 walsheim 中文字形与默认灰） */
body .fm-row .fm-side span, body .fm-match .fm-side span,
body .fm-nav-item, body .fm-all-lg-item span, body .fm-all-c-name,
body .fm-list-title, body .lg-hero-title, body .mc-team span {
  font-family: 'Microsoft YaHei', '微软雅黑', 'PingFang SC', sans-serif;
  color: #000;
}
.fm-more { display: block; padding: 12px; text-align: center; color: #717171;
  font-size: 13px; text-decoration: none; border-top: 1px solid #f5f5f5; }
.fm-more:hover { color: #222; text-decoration: none; }

/* 右栏：新闻图文列表 */
.fm-news-item { display: flex; gap: 10px; padding: 11px 14px; border-bottom: 1px solid #f5f5f5;
  text-decoration: none; color: inherit; }
.fm-news-item:last-child { border-bottom: none; }
.fm-news-item:hover { background: #fafafa; text-decoration: none; }
.fm-news-item .fm-nt { flex: 1; min-width: 0; }
.fm-news-item .fm-nt b { display: block; font-size: 14px; line-height: 1.45; color: #222;
  font-weight: 600; }
.fm-news-item .fm-nt a { color: #222; text-decoration: none; }
.fm-news-item .fm-nt a:hover { color: #222; text-decoration: none; }
.fm-news-item .fm-nt small { display: block; margin-top: 5px; color: #9f9f9f; font-size: 12px; }
.fm-news-item img { width: 84px; height: 60px; object-fit: cover; border-radius: 8px; flex: none; }
/* 右栏底部：联赛积分榜轮播卡（对齐 FotMob 的分页点 + 左右箭头） */
.fm-st-carousel { border-top: 8px solid #fafafa; padding: 10px 0 0; }
.fm-st-nav { display: flex; align-items: center; justify-content: space-between;
  padding: 0 16px 5px; }
.fm-st-arrow { width: 25px; height: 25px; padding: 0; border: 0; border-radius: 50%;
  background: transparent; display: flex; align-items: center; justify-content: center;
  cursor: pointer; user-select: none; line-height: 0; }
.fm-st-arrow svg { display: block; }
.fm-st-arrow:hover svg circle { fill: #e9e9e9; }
.fm-st-arrow:focus-visible, .fm-st-dot:focus-visible { outline: 2px solid #00985f; outline-offset: 2px; }
.fm-st-dots { display: flex; align-items: center; gap: 9px; }
.fm-st-dot { width: 10px; height: 10px; padding: 0; border: 0; border-radius: 50%;
  background: #222; opacity: .2; cursor: pointer; transition: background .2s ease, opacity .2s ease, transform .2s ease; }
.fm-st-dot.is-active { background: #00985f; opacity: 1; transform: scale(1.1); }
.fm-st-panes { position: relative; }
.fm-st-card { display: none; padding: 0 0 16px; }
.fm-st-card.is-active { display: block; }
.fm-st-head { display: flex; align-items: center; justify-content: space-between;
  height: 80px; padding: 0 16px; border-bottom: 1px solid #f0f0f0; }
.fm-st-head b { display: block; font-size: 16px; line-height: 16px; font-weight: 500; color: #222; }
.fm-st-head small { display: block; color: #717171; font-size: 14px; line-height: 16px; margin-top: 8px; }
.fm-st-logo { width: 48px; height: 48px; border-radius: 50%; border: 1px solid #e8e8e8;
  background: #fff; display: inline-flex; align-items: center; justify-content: center; flex: none; }
.fm-st-logo img { width: 24px; height: 24px; object-fit: contain; display: block; }
.fm-st-tbl { width: 100%; border-collapse: collapse; font-size: 13px; table-layout: auto; }
.fm-st-tbl th { color: #717171; font-weight: 500; font-size: 12px; padding: 8px 4px 6px;
  border-bottom: 0; text-align: right; }
.fm-st-tbl th:nth-child(1) { width: 28px; padding-left: 16px; text-align: left; }
.fm-st-tbl th:nth-child(2) { text-align: left; }
.fm-st-tbl th:last-child { padding-right: 16px; }
.fm-st-tbl td { height: 36px; padding: 0 4px; border-bottom: 0; text-align: right;
  color: #222; font-size: 13px; font-weight: 500; line-height: 18px; }
.fm-st-tbl td.fm-st-rk { text-align: left; width: 28px; padding-left: 16px; color: #222; font-weight: 500;
  position: relative; }
.fm-st-tbl td.fm-st-rk::before { content: ''; position: absolute; display: block;
  left: 0; top: 4px; width: 2px; height: 28px; border-radius: 1px; background: transparent; }
.fm-st-card.p1 tbody tr:nth-child(-n+4) td.fm-st-rk::before,
.fm-st-card.p3 tbody tr:nth-child(-n+4) td.fm-st-rk::before,
.fm-st-card.p4 tbody tr:nth-child(-n+4) td.fm-st-rk::before,
.fm-st-card.p5 tbody tr:nth-child(-n+4) td.fm-st-rk::before { background: #2ad572; }
.fm-st-card.p1 tbody tr:nth-child(5) td.fm-st-rk::before,
.fm-st-card.p3 tbody tr:nth-child(5) td.fm-st-rk::before,
.fm-st-card.p4 tbody tr:nth-child(5) td.fm-st-rk::before,
.fm-st-card.p5 tbody tr:nth-child(5) td.fm-st-rk::before { background: #0046a7; }
.fm-st-card.p1 tbody tr:nth-last-child(-n+3) td.fm-st-rk::before,
.fm-st-card.p3 tbody tr:nth-last-child(-n+3) td.fm-st-rk::before,
.fm-st-card.p4 tbody tr:nth-last-child(-n+3) td.fm-st-rk::before,
.fm-st-card.p5 tbody tr:nth-last-child(-n+3) td.fm-st-rk::before { background: #ff4646; }
.fm-st-card.p2 tbody tr:nth-child(-n+8) td.fm-st-rk::before { background: #2ad572; }
.fm-st-card.p2 tbody tr:nth-child(n+9):nth-child(-n+24) td.fm-st-rk::before { background: #0294f0; }
.fm-st-tbl td.fm-st-tm { text-align: left; white-space: nowrap; }
.fm-st-tbl td.fm-st-tm .fm-st-wrap { display: inline-flex; align-items: center; gap: 6px;
  max-width: 100%; }
.fm-st-tbl td.fm-st-tm img, .fm-st-ph { width: 18px; height: 18px; object-fit: contain; flex: none; }
.fm-st-ph { display: inline-flex; align-items: center; justify-content: center;
  background: #f0f0f0; border-radius: 50%; font-size: 10px; color: #717171; }
.fm-st-tbl td.fm-st-tm span { white-space: nowrap; font-size: 13px; font-weight: 400; color: #222; }
.fm-st-tbl td.fm-st-gd, .fm-st-tbl td.fm-st-p { font-weight: 400; }
.fm-st-tbl td.fm-st-pts { font-weight: 500; padding-right: 16px; color: #222; }
.fm-st-tbl tr.fm-st-moving { position: relative; z-index: 4; background: #fff; will-change: transform; }
.fm-st-more { display: inline-block; margin-top: 10px; font-size: 13px; color: #2563eb;
  text-decoration: none; }
.fm-st-more:hover { text-decoration: none; color: #007a4d; }
@media (max-width: 1100px) { .fm-home { grid-template-columns: 280px minmax(0,1fr); }
  .fm-home .fm-col-news { display: none; } }
@media (max-width: 760px) { .fm-home { grid-template-columns: 1fr; }
  .fm-home .fm-col-nav { display: none; } }

/* ---------- 列表网格：对方是单列垂直列表，主列宽度约等于其 1200 - 侧栏 ---------- */
.cards { display: block; }
.card-picks { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-top: 0.75rem; font-size: 0.8rem;
  color: var(--muted); }

/* ---------- 置信度条 ---------- */
.conf-bar { display: flex; align-items: center; gap: 0.5rem; margin: 0.5rem 0; }
.bar-track { flex: 1; height: 8px; background: var(--bg); border-radius: 4px; overflow: hidden; }
.bar-fill { height: 100%; background: linear-gradient(90deg, var(--accent2), var(--accent3));
  border-radius: 4px; }
.bar-label { font-size: 0.8rem; color: var(--muted); }

/* ---------- 提示与页脚 ---------- */
.warning { background: rgba(245,158,11,0.1); border: 1px solid rgba(245,158,11,0.3);
  border-radius: 8px; padding: 0.75rem 1rem; margin: 0.75rem 0; font-size: 0.85rem; color: #b45309; }
.ledger { background: var(--bg2); border: 1px dashed var(--rule); border-radius: 10px;
  padding: 1rem 1.25rem; margin: 1.25rem 0; font-size: 0.8rem; color: var(--muted); }
.ledger code { font-family: 'SFMono-Regular', Consolas, monospace; background: var(--bg);
  padding: 0.1rem 0.4rem; border-radius: 4px; color: var(--ink); }
/* ---------- 球员情报 ---------- */
.sq-sum { margin-bottom: 10px; }
.sq-chg { margin-left: 3px; font-size: 0.72rem; font-weight: 600; white-space: nowrap; }
.sq-chg.up { color: #0d9488; }
.sq-chg.down { color: #94a3b8; }
.sq-chg.flat { color: #cbd5e1; }
.sq-est { display: inline-block; padding: 0 4px; border-radius: 3px; vertical-align: 1px;
  background: #fef3c7; color: #92400e; font-size: 0.68rem; line-height: 1.5; }
.sq-table td:not(:first-child) { text-align: right; white-space: nowrap; }
/* 表头与单元格必须同向对齐，且两条规则特异性要相同：
   nth-child(2)/(3) 写在后面才覆盖得了「球员」「位置」两列。
   曾因 thead th:not(:first-child) 特异性更高，这两个表头被强制右对齐、
   数据却左对齐，看起来像列名错列。 */
.sq-table th:not(:first-child) { text-align: right; }
.sq-table td:nth-child(2), .sq-table th:nth-child(2) { text-align: left; }
.sq-table td:nth-child(3), .sq-table th:nth-child(3) { text-align: left; }
/* 长球员名既不换行也不裁切：把「位置」列表头与数据整体右移腾出留白。
   641~1099px 列宽不足，锁定 1100px 表格宽交给 .tw 横向滚动，与桌面列宽一致；
   ≤640px 为 auto 布局且隐藏两列，本就不重叠。 */
@media (min-width: 641px) {
  .sq-table th:nth-child(3), .sq-table td:nth-child(3) { padding-left: 90px; }
}
@media (min-width: 641px) and (max-width: 1099px) {
  .sq-table { min-width: 1100px; }
}
@media(max-width:640px) {
  .sq-table { font-size: 0.76rem; }
  .sq-sum th:nth-child(5), .sq-sum td:nth-child(5) { display: none; }
  .sq-table th:nth-child(5), .sq-table td:nth-child(5),
  .sq-table th:nth-child(6), .sq-table td:nth-child(6) { display: none; }
}
.disclaimer { background: var(--bg2); border-left: 3px solid var(--rule); padding: 0.6rem 1rem;
  color: var(--muted); font-size: 0.8rem; margin: 1.5rem 0; }
footer.site { background: var(--bg2); border-top: 1px solid var(--rule); padding: 1.5rem 0;
  margin-top: 2.5rem; text-align: center; font-size: 0.8rem; color: var(--muted); }

/* ---------- 移动端底部导航：桌面隐藏，≤768px 固定贴底 ---------- */
.v4-bottom-nav-global { display: none; }
.v4-nav-item { display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 2px; color: #6b7280; text-decoration: none; flex: 1; padding: 6px 0; }
.v4-nav-item:hover { text-decoration: none; }
.v4-nav-item.active { color: #2563eb; }
.v4-nav-icon { font-size: 20px; line-height: 1; display: flex; align-items: center; }
.v4-nav-icon svg { width: 21px; height: 21px; }
.v4-nav-lbl { font-size: 10px; }

@media (max-width: 768px) {
  .wrap { padding: 0 1rem; }
  main .wrap > h1 { font-size: 1.35rem; }
  .match-teams { font-size: 1.05rem; gap: 0.6rem; }
  .odds-grid { gap: 0.5rem; }
  .cards { grid-template-columns: 1fr; }
  .mainpick { flex-direction: column; align-items: flex-start; gap: 0.5rem; }
  .mainpick .mp-lab { border-right: none; border-bottom: 1px solid #bfdbfe;
    padding: 0 0 0.35rem; }
  /* 以下六条照抄对方 768px 的卡片规则 */
  .match-card { margin: 0 0 12px; }
  .mc-header { padding: 8px 12px; }
  .mc-body { padding: 12px; gap: 10px; }
  .mc-team { width: 88px; }
  .mc-team .crest { width: 40px; height: 40px; }
  .mc-team span { font-size: 12px; max-width: 80px; }
  .crest-ph { font-size: 15px; }
  .mc-score .main { font-size: 24px; }
  .mc-score .vs { font-size: 18px; }
  .mc-tags { gap: 6px; }
  .mc-tag { font-size: 10px; padding: 3px 8px; }
  .mc-footer { padding: 8px 12px; margin: 0 -12px -12px; }
  /* 移动端：不再用底部四项导航；统一走顶部 ☰ 展开菜单（数据统计 + 功能 12 项）。 */
  .v4-bottom-nav-global { display: none; }
}

/* 平板竖屏 / 大屏手机：四宫格降到两列，面板内边距收紧 */
@media (max-width: 640px) {
  .picks4 { grid-template-columns: repeat(2, 1fr); }
  /* 窄屏列少、文字要换行，均分列宽会把日期拆成两行：回到按内容自适应 */
  table { table-layout: auto; }
  /* 屏宽只有 390，单元格左右内边距吃掉近半列宽：收紧一档，表头才不竖排 */
  thead th, tbody td { padding-left: 0.4rem; padding-right: 0.4rem; }
  /* 列多时宁可整表横滑，也不让「比分」「半全场」被压成竖排两个字 */
  thead th { white-space: nowrap; }
  .insight-grid { grid-template-columns: 1fr; }
  .pick .val { font-size: 1.1rem; }
  .card, .panel { padding: 1rem 0.9rem; }
  .odds-item .value { font-size: 1.1rem; }
  .match-teams { font-size: 1rem; }
  .crest { width: 26px; height: 26px; }
  h1.match-teams .crest { width: 34px; height: 34px; }
  svg.radar { max-width: 100%; }
  .mainpick .mp-txt { font-size: 0.92rem; }
  table { font-size: 0.8rem; }
  thead th, tbody td { padding: 0.45rem 0.5rem; }
}

/* 小屏手机：四宫格单列，页头副标题让位给导航 */
@media (max-width: 480px) {
  .wrap { padding: 0 0.75rem; }
  main .wrap > h1 { font-size: 1.15rem; }
  .picks4 { grid-template-columns: 1fr; }
  .odds-grid { gap: 0.35rem; }
  .odds-item { padding: 0.55rem 0.25rem; }
  .odds-item .value { font-size: 1rem; }
  .of-sec table { font-size: 0.75rem; }
  .match-teams { font-size: 0.92rem; gap: 0.4rem; }
  .crest { width: 22px; height: 22px; }
  h1.match-teams .crest { width: 28px; height: 28px; }
  .brand span:not(.brand-mark) { display: none; }
  .card-header { gap: 0.4rem; font-size: 0.75rem; }
  nav.site { gap: 0.7rem; font-size: 0.78rem; }
  .form-dot { width: 18px; height: 18px; font-size: 0.6rem; }
  .risk-note { padding: 0.6rem 0.75rem; }
  .legend { gap: 0.7rem; font-size: 0.72rem; }
}

/* ---------- 红彩数据块：核心数据对比 / 盘路走势 / 进球时段 / 赛前分析 ---------- */
/* 核心数据对比：中轴对称对战条，主队从中间往左长、客队往右长 */
.cmp { display: grid; gap: 3px; }
.cmp-row { display: grid; grid-template-columns: 3.8em 1fr 5.8em 1fr 3.8em;
  align-items: center; gap: 6px; font-size: 0.82rem; line-height: 1.6; }
.cmp-row .ch { text-align: right; font-weight: 700; color: var(--accent);
  font-variant-numeric: tabular-nums; }
.cmp-row .ca { text-align: left; font-weight: 700; color: #64748b;
  font-variant-numeric: tabular-nums; }
.cmp-row .ck { text-align: center; color: var(--muted); font-size: 0.76rem; white-space: nowrap; }
.cm { height: 6px; background: #eef2f6; border-radius: 3px; overflow: hidden; display: flex;
  min-width: 0; }
.cmp-row > * { min-width: 0; }
.cm.h { justify-content: flex-end; }
.cm i { display: block; height: 100%; border-radius: 3px; min-width: 0; }
.cm.h i { background: var(--accent); }
.cm.a i { background: #c3d0e4; }
@media (max-width: 480px) {
  .cmp-row { grid-template-columns: 3em 1fr 4.6em 1fr 3em; gap: 4px; font-size: 0.75rem; }
  .cmp-row .ck { font-size: 0.68rem; }
}

/* 盘路走势：两张队表，列宽均分，末列放胜平负方块序列 */
.dish-t td, .dish-t th { text-align: center; white-space: nowrap; }
.dish-t td:first-child, .dish-t th:first-child { text-align: left; }
.dish-t .dish-hd td { background: #f8fafc; font-weight: 700; color: #111;
  text-align: left; border-top: 1px solid var(--rule); }
.dish-t tbody:first-of-type .dish-hd td { border-top: 0; }
.dish-t .seq-cell { text-align: right; }
.seq { display: inline-flex; gap: 1px; }
.sq { width: 13px; height: 13px; border-radius: 3px; display: inline-flex;
  align-items: center; justify-content: center; font-size: 8px; font-weight: 700; color: #fff; }
.sq.w { background: var(--win); }
.sq.d { background: var(--draw); }
.sq.l { background: var(--loss); }
/* 窄屏：隐藏进/失列、方块收成纯色块，保证 12 场走势不被截断 */
@media (max-width: 640px) {
  .dish-t { font-size: 0.72rem; }
  .dish-t th, .dish-t td { padding: 0.32rem 0.18rem; }
  .dish-t th:nth-child(5), .dish-t td:nth-child(5) { display: none; }
  .sq { width: 9px; height: 9px; font-size: 0; border-radius: 2px; }
}

/* 进球时段分布：两队各一组，进球深色 / 失球浅色 */
.gd-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0 26px; }
.gd-grid h3 { margin: 0 0 6px; }
.gd-row { display: grid; grid-template-columns: 4.2em 1fr 3.2em; align-items: center;
  gap: 7px; font-size: 0.79rem; line-height: 1.9; }
.gd-row .gk { color: #334155; font-variant-numeric: tabular-nums; }
.gd-track { display: grid; gap: 2px; }
.gd-bar { height: 5px; background: #eef2f6; border-radius: 3px; overflow: hidden; }
.gd-bar i { display: block; height: 100%; border-radius: 3px; }
.gd-bar.sc i { background: var(--accent); }
.gd-bar.cd i { background: #cbd5e1; }
.gd-row .gv { color: var(--muted); font-variant-numeric: tabular-nums; text-align: right; }
.gd-key { display: flex; gap: 12px; font-size: 0.72rem; color: var(--muted); margin: 0 0 4px; }
.gd-key span { display: inline-flex; align-items: center; gap: 4px; }
.gd-key i { width: 10px; height: 5px; border-radius: 3px; display: inline-block; }
.gd-key i.sc { background: var(--accent); }
.gd-key i.cd { background: #cbd5e1; }
@media (max-width: 640px) {
  .gd-grid { grid-template-columns: 1fr; gap: 0; }
  .gd-grid > div + div { margin-top: 14px; }
}

/* 赛前分析：两队短句并列 */
/* 情报页：重点关注 / 新闻动态 */
.focus-list { display: grid; gap: 12px; }
.fc-team { background: #f8fafc; border-radius: 10px; overflow: hidden; }
.fc-team h3 { display: flex; align-items: center; gap: 9px; margin: 0;
  padding: 11px 14px; background: #f1f3f6; font-size: 0.92rem; }
.fc-team h3 .crest { width: 24px; height: 24px; object-fit: contain; flex: none; }
.fc-team ul { margin: 0; padding: 11px 14px 11px 30px; }
.fc-team li { font-size: 0.86rem; line-height: 1.9; color: #374151; }
.fc-team li + li { margin-top: 2px; }
.hl-num { color: #e0392f; font-weight: 600; padding: 0; font-size: inherit; background: none; }
.news-intel .ni-title a { font-weight: 600; }

.ana-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0 26px; }
.ana-grid h3 { margin: 0 0 6px; }
.ana-grid ul { margin: 0; padding-left: 1.05em; }
.ana-grid li { font-size: 0.84rem; line-height: 1.85; color: #374151; }
.ana-grid li + li { margin-top: 2px; }
@media (max-width: 640px) {
  .ana-grid { grid-template-columns: 1fr; gap: 0; }
  .ana-grid > div + div { margin-top: 14px; }
}

/* ================= 数据对比版式（橙=主队 / 蓝=客队） ================= */
/* 单行对比：数值—条—标签—条—数值，两条各自从中轴向两侧生长 */
.hc-cmp { display: grid; gap: 11px; }
.hc-cmp + .hc-cmp { margin-top: 14px; }
.hc-row { display: grid; grid-template-columns: 4.2em 1fr 6.4em 1fr 4.2em;
  align-items: center; gap: 9px; }
.hc-row > b { font-size: 0.8rem; font-weight: 700; font-variant-numeric: tabular-nums; }
.hc-row .hv { text-align: right; color: var(--hc-h); }
.hc-row .av { text-align: left; color: var(--hc-a); }
.hc-row .hl { text-align: center; font-size: 0.76rem; color: #59616e; white-space: nowrap; }
.hc-track { height: 9px; border-radius: 5px; background: var(--hc-track);
  display: flex; overflow: hidden; }
.hc-track.h { justify-content: flex-start; }
.hc-track.a { justify-content: flex-end; }
.hc-track i { display: block; height: 100%; border-radius: 5px; min-width: 2px; }
.hc-track.h i { background: linear-gradient(90deg, var(--hc-h), #93b4f8); }
.hc-track.a i { background: linear-gradient(90deg, #f9c877, var(--hc-a)); }

/* 队名行（对比面板顶部） */
.hc-teams { display: flex; align-items: center; justify-content: space-between;
  gap: 12px; margin: 0 0 14px; font-size: 0.9rem; font-weight: 700; color: #111; }
.hc-teams .tm { display: inline-flex; align-items: center; gap: 7px; min-width: 0; }
.hc-teams .tm.a { flex-direction: row-reverse; }
.hc-teams img { width: 26px; height: 26px; object-fit: contain; flex: none; }
.hc-teams .crest { width: 26px; height: 26px; }
.hc-teams .crest-ph { width: 26px; height: 26px; font-size: 0.78rem; }
.hc-teams span.n { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* 面板内的二级小标题（同一面板里分段） */
.blk-h { margin: 20px 0 3px; font-size: 0.9rem; font-weight: 700; color: #111;
  padding-top: 16px; border-top: 1px solid var(--rule); }
.panel-hint { margin: 0 0 12px; font-size: 0.72rem; color: var(--muted); }
.panel-hint .lg { width: 8px; height: 8px; border-radius: 50%; display: inline-block;
  margin: 0 5px 0 14px; vertical-align: middle; }
.panel-hint .lg:first-child { margin-left: 0; }
.panel-hint .lg.h { background: var(--hc-h); }
.panel-hint .lg.a { background: var(--hc-a); }
.radar-wrap { text-align: center; padding-bottom: 6px; }
.radar-wrap .legend { justify-content: center; margin: 0 0 10px; font-size: 0.74rem; }
.radar-wrap svg { width: 100%; max-width: 460px; height: auto; display: inline-block; }
.hc-times { margin: 0 0 14px; }

/* 纯 CSS 标签页（radio + label，无脚本） */
.hc-tabs { display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 14px;
  position: relative; }
.hc-tabs input { position: fixed; top: 0; left: 0; width: 1px; height: 1px; opacity: 0;
  pointer-events: none; }
.hc-tabs label { padding: 0.32rem 0.88rem; border-radius: 999px; background: #f1f4f8;
  color: #4b5563; font-size: 0.78rem; cursor: pointer; border: 1px solid transparent;
  transition: background 0.15s, color 0.15s; user-select: none; }
.hc-tabs label:hover { background: #e6ebf2; }
.hc-tabs input:checked + label { background: var(--accent); color: #fff; font-weight: 600; }
.hc-tabs input:focus-visible + label { outline: 2px solid var(--hc-a); outline-offset: 2px; }
.hc-pane { display: none; width: 100%; }
.hc-tabs input:nth-of-type(1):checked ~ .hc-pane.p1,
.hc-tabs input:nth-of-type(2):checked ~ .hc-pane.p2,
.hc-tabs input:nth-of-type(3):checked ~ .hc-pane.p3,
.hc-tabs input:nth-of-type(4):checked ~ .hc-pane.p4,
.hc-tabs input:nth-of-type(5):checked ~ .hc-pane.p5,
.hc-tabs input:nth-of-type(6):checked ~ .hc-pane.p6,
.hc-tabs input:nth-of-type(7):checked ~ .hc-pane.p7,
.hc-tabs input:nth-of-type(8):checked ~ .hc-pane.p8 { display: block; }
/* 单场页二级胶囊（对比 / 详情）：收小一档，与上方一级 tab 的下划线留出空隙 */
.hc-tabs.tabs-top .hc-tabs { margin: 12px 0 12px; }
.hc-tabs.tabs-top .hc-tabs > label { padding: 0.2rem 0.62rem; font-size: 0.72rem; }

/* 一级入口（数据 / 情报）：整行下划线 tab；二级（对比 / 详情）仍是胶囊。
   子选择器限定，避免顶层规则命中内层 label。 */
.hc-tabs.tabs-top { gap: 0; margin: 0 0 16px; border-bottom: 1px solid #e5e9f0; }
.hc-tabs.tabs-top > label { flex: 1 1 0; text-align: center; padding: 0.62rem 0;
  font-size: 0.95rem; font-weight: 600; background: none; border-radius: 0;
  border: 0; border-bottom: 2px solid transparent; margin-bottom: -1px; color: #4b5563; }
.hc-tabs.tabs-top > label:hover { background: none; color: var(--accent); }
.hc-tabs.tabs-top > input:checked + label { background: none; color: var(--accent);
  border-bottom-color: var(--accent); font-weight: 700; }
/* 赛中 / 赛后才呈现的标签：未开赛隐藏其 label（默认选中「数据」，用户点不到这些标签，
   其面板自然不会显示）；比赛开始后由前端给主区加 .stage-started 放开。 */
.hc-tabs.tabs-top > label.fm-live-tab { display: none; }
.fm-match-main.stage-started .hc-tabs.tabs-top > label.fm-live-tab { display: block; }

/* 单场页情报区：伤停按球队分组，各块共用「情报」一个大标题 */
.mt-group { margin: 18px 0 0; }
.mt-group-h { font-size: 1.05rem; font-weight: 700; margin: 0 0 10px; color: #111; }
.mt-team { margin: 0 0 16px; }
.mt-team:last-child { margin-bottom: 0; }
.mt-team-h { display: flex; align-items: center; gap: 8px; margin: 0 0 8px;
  font-size: 0.88rem; font-weight: 600; color: #111; }
.mt-team-h img { width: 22px; height: 22px; object-fit: contain; flex: none; }
.mt-hist { margin-top: 10px; }
.mt-hist summary { cursor: pointer; font-size: 0.78rem; color: var(--muted); }
.mt-hist summary:hover { color: var(--accent); }

/* 详情视图四块（指数分析 / 积分排名 / 交锋战绩 / 近期战绩）：红彩 App 口径
   —— 赢盘与胜场标红、输盘与负场标绿、走盘与平局标蓝，对手队名恒灰。 */
.panel-ix > h3 { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.rv-tools { margin-left: auto; display: inline-flex; align-items: center; gap: 12px;
  font-size: 0.78rem; font-weight: 500; }
.rv-tools a { color: var(--accent); }
.rv-bet { border: 1px solid #fecaca; background: #fff1f2; color: #dc2626 !important;
  padding: 1px 9px; border-radius: 20px; }
.rv-ix { width: 100%; border-collapse: collapse; font-size: 0.8rem;
  font-variant-numeric: tabular-nums; }
.rv-ix th { font-weight: 500; color: var(--muted); font-size: 0.74rem;
  padding: 6px 4px; background: var(--gray-50); }
.rv-ix td { padding: 7px 4px; text-align: center; border-bottom: 1px solid var(--rule); }
.rv-ix .rv-play { color: var(--muted); font-size: 0.75rem; line-height: 1.5;
  border-right: 1px solid var(--rule); background: var(--gray-50); }
.rv-ix .rv-play b { display: block; color: #111; font-size: 0.82rem; }
.rv-ix td.up { color: #dc2626; }
.rv-ix td.down { color: #2563eb; }
.rv-ix .rv-hh td { text-align: left; color: #374151; font-weight: 600;
  background: var(--gray-50); padding-top: 9px; }
.rv-ix tr.rv-hh + tr .rv-tm { padding-left: 12px; }
.rv-h4 { margin: 16px 0 8px; font-size: 0.86rem; font-weight: 700; color: #111;
  text-transform: none; letter-spacing: 0; }
.rv-h4:first-child { margin-top: 0; }
/* 近期战绩 / 未来赛事：两队并排两列，窄屏收成一列 */
.rv-two { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 26px;
  align-items: start; }
.rv-two > .rv-col { min-width: 0; }
.rv-two > .rv-col.mt-team { margin-bottom: 0; }
.rv-two > .rv-col > .rv-h4 { margin-top: 0; }
@media (max-width: 860px) {
  .rv-two { grid-template-columns: 1fr; gap: 16px; }
  .rv-two > .rv-col + .rv-col { padding-top: 4px; }
}
/* 队名与「全部 / 主场」同一行：标题占位靠左，胶囊靠右 */
.hc-tabs.rv-tabs { align-items: center; margin: 0 0 8px; gap: 6px; }
.hc-tabs.rv-tabs > .rv-h4 { order: -1; flex: 1 1 auto; margin: 0; min-width: 0; }
.hc-tabs.rv-tabs > label { padding: 0.2rem 0.62rem; font-size: 0.72rem; }
/* 交锋战绩「全部 / 主场」：移动端留胶囊，网页端拆成左右两列同时显示 */
.rv-tag { display: none; margin-right: 7px; padding: 1px 7px; border-radius: 4px;
  background: #eef2f7; color: #4b5563; font-size: 0.72rem; font-weight: 600;
  vertical-align: 1px; }
@media (min-width: 861px) {
  .hc-tabs.rv-split { display: grid; grid-template-columns: 1fr 1fr; gap: 0 30px;
    align-items: start; }
  .hc-tabs.rv-split > label { display: none; }
  .hc-tabs.rv-split > .hc-pane { display: block !important; }
  .hc-tabs.rv-split .rv-tag { display: inline-block; }
  .hc-tabs.rv-split > .hc-pane + .hc-pane .rv-vs { margin-top: 0; }
}
/* 一级入口（数据 / 情报）：网页端不给每个 tab 分半屏，按内容宽排成一条 */
@media (min-width: 861px) {
  .hc-tabs.tabs-top > label { flex: 0 0 auto; padding: 0.58rem 1.05rem;
    border-radius: 8px 8px 0 0; }
  .hc-tabs.tabs-top > label:hover { background: #f2f6fb; color: var(--accent); }
}
.rv-sum { display: flex; flex-wrap: wrap; font-size: 0.78rem; color: var(--muted);
  margin: 0 0 8px; }
.rv-sum span { padding: 0 9px; border-left: 1px solid var(--rule); }
.rv-sum span:first-child { padding-left: 0; border-left: 0; }
.rv-sum .pct { background: none; padding: 0; font-size: inherit; }
.rv-sum .pct.red { color: #dc2626; }
.rv-vs { margin: 2px 0 6px; font-size: 0.86rem; font-weight: 700; color: #111; }
.rv-t th, .rv-t td { text-align: center; }
.rv-t th:first-child, .rv-t td:first-child { text-align: left; }
.rv-t td { font-size: 0.8rem; }
.rv-dc, .rv-sc { display: flex; flex-direction: column; line-height: 1.35; }
.rv-dc b { font-weight: 500; color: #374151; }
.rv-dc i, .rv-sc i { font-style: normal; font-size: 0.7rem; color: var(--muted); }
.rv-sc b { font-weight: 700; }
.rv-tm { color: var(--muted); white-space: nowrap; }
.rv-vsx { color: var(--muted); font-size: 0.74rem; }
.lu-form { color: var(--muted); font-weight: 400; font-size: 0.78rem; }
.lu-sub-h { margin: 8px 0 4px; font-size: 0.78rem; color: var(--muted); }
.lu-bench { margin: 0; font-size: 0.78rem; line-height: 1.7; color: #4b5563; }
.rv-streak td { white-space: nowrap; }
.rv-bar { display: inline-block; width: 40px; height: 6px; margin-right: 6px;
  background: #eef1f6; border-radius: 3px; vertical-align: middle; overflow: hidden; }
.rv-bar i { display: block; height: 6px; border-radius: 3px; }
.rv-bar i.w { background: #dc2626; }
.rv-bar i.l { background: #2563eb; }
.rv-cnt { font-weight: 500; color: #374151; }
.rv-streak th:first-child, .rv-streak td:first-child { width: 4.2em; }
.rv-w { color: #dc2626; }
.rv-l { color: #2563eb; }
.rv-d { color: #2563eb; }
.rv-o { color: var(--muted); }
.rv-rank th, .rv-rank td { text-align: center; }
.rv-rank th:first-child, .rv-rank td:first-child { text-align: left; }
.rv-rank td:first-child { color: var(--muted); }
@media (max-width: 640px) {
  .rv-ix, .rv-t { font-size: 0.74rem; }
  .rv-ix th, .rv-ix td, .rv-t th, .rv-t td { padding: 6px 2px; }
  .rv-dc i, .rv-sc i { font-size: 0.66rem; }
}

/* 胜负方块序列（比表格里的 13px 大一档，单独成行） */
.hc-seq { display: flex; gap: 4px; justify-content: center; flex-wrap: wrap; }
.hc-seq span { width: 24px; height: 24px; border-radius: 5px; display: inline-flex;
  align-items: center; justify-content: center; font-size: 0.72rem; font-weight: 700;
  color: #fff; }
.hc-seq .w { background: var(--win); }
.hc-seq .d { background: #9aa3af; }
.hc-seq .l { background: var(--loss); }

/* 近期战绩：两队并排小卡 + 方块 */
.hc-form2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 0 0 16px; }
.hc-form2 .fc { background: #f8fafc; border: 1px solid var(--rule); border-radius: 10px;
  padding: 12px 10px 10px; text-align: center; }
.hc-form2 .fc h4 { margin: 0 0 10px; font-size: 0.8rem; font-weight: 600; color: #334155; }
.hc-form2 .fc .fc-sum { margin: 10px 0 0; font-size: 0.74rem; color: var(--muted);
  display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; }

/* 历史交锋的三个大数字 */
.hc-wdl { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px;
  margin: 2px 0 16px; text-align: center; }
.hc-wdl b { display: block; font-size: 1.9rem; font-weight: 700; line-height: 1.15;
  font-variant-numeric: tabular-nums; }
.hc-wdl span { font-size: 0.74rem; color: var(--muted); }
.hc-wdl .w b { color: var(--hc-h); }
.hc-wdl .d b { color: #374151; }
.hc-wdl .l b { color: var(--hc-a); }

/* 双柱状图（进球 / 丢球时段分布） */
.hc-bars { display: grid; grid-auto-flow: column; grid-auto-columns: 1fr; gap: 4px;
  max-width: 620px; margin: 0 auto; }
.hc-bars .bg { display: flex; gap: 4px; align-items: flex-end; justify-content: center;
  height: 118px; }
.hc-bars .bh { position: relative; flex: 1; max-width: 40px; height: 100%; }
.hc-bars .bh i { position: absolute; bottom: 0; left: 0; right: 0; border-radius: 3px 3px 0 0;
  display: block; min-height: 2px; }
.hc-bars .bh b { position: absolute; left: 50%; transform: translateX(-50%);
  bottom: calc(var(--h) + 4px); font-size: 0.62rem; font-weight: 600; color: #64748b;
  white-space: nowrap; font-variant-numeric: tabular-nums; }
.hc-bars .bh.h i { background: var(--hc-h); }
.hc-bars .bh.a i { background: var(--hc-a); }
/* 进球/丢球时段图：柱色与折线保持一致（主队绿实线 / 客队橙虚线） */
.hc-bars.hc-dist .bh.h i { background: #2563eb; }
.hc-bars.hc-dist .bh.a i { background: #f59e0b; }
.panel-hint.hc-dist-lg .lg.h { background: #2563eb; }
.panel-hint.hc-dist-lg .lg.a { background: #f59e0b; }
.hc-axis { display: grid; grid-auto-flow: column; grid-auto-columns: 1fr; gap: 4px;
  margin: 6px auto 0; max-width: 620px; font-size: 0.68rem; color: var(--muted);
  text-align: center; }

/* 模型视角：预期进球 / 三方向比分 / 模型与市场 / 冷门刻度 */
.mv-block + .mv-block { margin-top: 16px; padding-top: 14px; border-top: 1px dashed var(--rule); }
.mv-block h4 { margin: 0 0 9px; font-size: 0.82rem; font-weight: 600; color: #374151; }
.mv-goal { display: flex; align-items: baseline; gap: 10px; }
.mv-goal-n { font-size: 1.72rem; font-weight: 700; line-height: 1;
  font-variant-numeric: tabular-nums; color: #111; }
.mv-goal-n em { font-size: 0.78rem; font-weight: 500; font-style: normal;
  color: var(--muted); margin-left: 3px; }
.mv-goal-l { font-size: 0.8rem; color: var(--muted); }
.mv-stack { display: flex; height: 10px; border-radius: 5px; overflow: hidden;
  margin: 11px 0 7px; background: var(--bg); }
.mv-stack i { display: block; height: 100%; }
.mv-stack i.h { background: linear-gradient(90deg, var(--hc-h), #93b4f8); }
.mv-stack i.a { background: linear-gradient(90deg, #f9c877, var(--hc-a)); }
.mv-legend { display: flex; justify-content: space-between; gap: 12px;
  font-size: 0.78rem; color: #4b5563; }
.mv-legend b { color: #111; font-weight: 600; }
.mv-bands { display: grid; gap: 7px; margin-top: 13px; }
.mv-band { display: grid; grid-template-columns: 4.8em minmax(0, 1fr) 3.8em;
  align-items: center; gap: 9px; font-size: 0.78rem; }
.mv-band-l { color: #4b5563; white-space: nowrap; }
.mv-band b { text-align: right; font-variant-numeric: tabular-nums; }
.mv-band .bar-track > i { display: block; height: 100%; border-radius: 4px; }
.mv-band .b0 { background: linear-gradient(90deg, #34d399, #2563eb); }
.mv-band .b1 { background: linear-gradient(90deg, #4bb98a, #2563eb); }
.mv-band .b2 { background: linear-gradient(90deg, #fbbf24, #f59e0b); }
.mv-quad { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 9px; }
.mv-q { border: 1px solid var(--rule); border-radius: 10px; padding: 10px 8px;
  text-align: center; background: #fbfcfe; }
.mv-q-lab { display: block; font-size: 0.72rem; color: var(--muted); }
.mv-q-score { display: block; font-size: 1.16rem; font-weight: 700; margin: 3px 0 2px;
  font-variant-numeric: tabular-nums; color: #111; }
.mv-q-p { display: block; font-size: 0.95rem; font-weight: 700; }
.mv-q-d { display: block; margin-top: 5px; font-size: 0.7rem; color: var(--muted); }
.mv-mkt3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 9px; }
.mv-mk-c { border: 1px solid var(--rule); border-radius: 10px; padding: 9px 11px;
  background: #fbfcfe; text-align: center; }
.mv-mk-l { display: block; margin-bottom: 5px; font-size: 0.72rem; color: var(--muted); }
.mv-mk-v { display: flex; align-items: baseline; justify-content: center; gap: 7px; }
.mv-mk-v em { font-style: normal; font-size: 0.68rem; color: var(--muted); }
.mv-mk-v.m .pct { color: var(--muted); font-weight: 500; }
.mv-up-h { display: flex; align-items: baseline; gap: 9px; font-size: 0.82rem; }
.mv-up-h .mv-t { color: var(--muted); }
.mv-up-h b { font-size: 1.02rem; font-weight: 700; }
.mv-scale { position: relative; display: flex; height: 9px; border-radius: 5px;
  overflow: hidden; margin: 10px 0 5px; }
.mv-scale i { display: block; height: 100%; }
.mv-scale .s1 { width: 50%; background: rgba(16,163,74,0.28); }
.mv-scale .s2 { width: 15%; background: rgba(234,150,10,0.32); }
.mv-scale .s3 { width: 35%; background: rgba(220,70,80,0.28); }
.mv-scale em { position: absolute; top: -3px; bottom: -3px; background: #111;
  border-radius: 1px; }
.mv-scale-l { display: flex; justify-content: space-between; font-size: 0.72rem;
  color: var(--muted); }

/* 比赛列表：一行一场，日期锚点条 + 分组平铺 */
.ml-jump { display: flex; gap: 0; overflow-x: auto; padding: 8px 4px 10px;
  background: #f7f9ff; border-bottom: 2px solid var(--accent);
  border-radius: 10px 10px 0 0; scrollbar-width: thin; }
.ml-jump-a { flex: 1 0 66px; min-width: 66px; display: flex; flex-direction: column;
  align-items: center; justify-content: center; gap: 5px; padding: 9px 4px 10px;
  border: 1px solid transparent; border-radius: 10px; text-decoration: none;
  color: var(--ink); background: transparent; cursor: pointer; }
.ml-jump-a .dow { font-size: 0.7rem; color: var(--muted); line-height: 1.2; }
.ml-jump-a .dm { font-size: 0.88rem; font-weight: 700; line-height: 1.2;
  font-variant-numeric: tabular-nums; }
.ml-jump-a:hover { background: rgba(37, 99, 235, 0.06); }
.ml-legend { display: flex; align-items: center; gap: 14px; margin: 0 0 10px;
  font-size: 0.72rem; color: var(--muted); }
.ml-legend span, .ml-legend b { display: inline-flex; align-items: center; gap: 4px;
  font-weight: 400; }
.ml-day { margin: 24px 0 10px; font-size: 0.95rem; font-weight: 700; scroll-margin-top: 70px;
  display: flex; align-items: center; gap: 9px; }
.mlines { border: 1px solid var(--rule); border-radius: 12px; overflow: hidden; background: #fff; }
.mline { display: grid; grid-template-columns: 60px 64px minmax(0, 1fr) 132px 104px;
  align-items: center; gap: 10px; padding: 0.56rem 14px; border-bottom: 1px solid var(--rule);
  text-decoration: none; color: var(--ink); font-size: 0.84rem; }
.mline:last-of-type, .mlines > .mline:last-child { border-bottom: none; }
a.mline:hover { background: rgba(0, 0, 0, 0.025); }
.ml-t { display: flex; flex-direction: column; gap: 1px; line-height: 1.25;
  font-variant-numeric: tabular-nums; color: #374151; }
.ml-code { font-style: normal; font-size: 0.64rem; font-weight: 600;
  color: var(--accent); white-space: nowrap; }
.ml-crest { width: 20px; height: 20px; object-fit: contain; flex: 0 0 auto; }
.ml-crest-ph { display: block; border-radius: 50%; background: #f1f3f6; }
.ml-lg { font-size: 0.74rem; color: var(--muted); white-space: nowrap;
  overflow: hidden; text-overflow: ellipsis; }
.ml-teams { display: grid; grid-template-columns: minmax(0, 1fr) 30px minmax(0, 1fr);
  align-items: center; gap: 10px; min-width: 0; }
.ml-h, .ml-a { display: flex; align-items: center; gap: 6px; min-width: 0; font-weight: 600; }
.ml-h { justify-content: flex-end; }
.ml-a { justify-content: flex-start; }
.ml-nm { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ml-v { text-align: center; font-size: 0.7rem; color: var(--muted); }
.mlf { flex: 0 0 auto; display: inline-flex; gap: 3px; }
.mlf i, .ml-legend i { display: block; width: 6px; height: 6px; border-radius: 50%;
  background: #d1d5db; }
.mlf i.w, .ml-legend i.w { background: #0f7a43; }
.mlf i.d, .ml-legend i.d { background: #9ca3af; }
.mlf i.l, .ml-legend i.l { background: #cf6679; }
.ml-pick { display: flex; gap: 6px; justify-content: flex-end; font-size: 0.74rem; }
.ml-pick em { font-style: normal; padding: 1px 7px; border-radius: 6px; background: var(--bg);
  color: #4b5563; white-space: nowrap; }
.ml-st { text-align: right; font-size: 0.78rem; font-variant-numeric: tabular-nums;
  color: var(--muted); white-space: nowrap; }
.ml-st.ml-cta { display: inline-block; background: #eff6ff; color: var(--accent);
  border-radius: 6px; padding: 3px 10px; font-size: 12px; font-weight: 700; }
.mline:hover { background: #f8fafc; }
.ml-st.win { color: #0f7a43; font-weight: 600; }
.ml-st.lose { color: #a3252f; }
.mline.off { color: #9ca3af; background: #fcfdfe; }
.mline.off .ml-h, .mline.off .ml-a { font-weight: 500; }
.mline.off .mlf i { opacity: 0.55; }
@media(max-width:640px) {
  .mline { grid-template-columns: auto auto minmax(0, 1fr);
    grid-template-areas: "t lg st" "tms tms tms"; row-gap: 3px; column-gap: 8px;
    padding: 0.5rem 12px; font-size: 0.82rem; }
  .ml-t { grid-area: t; }
  .ml-lg { grid-area: lg; text-align: left; }
  .ml-st { grid-area: st; font-size: 0.76rem; }
  .ml-teams { grid-area: tms;
    grid-template-columns: minmax(0, 1fr) 26px minmax(0, 1fr); gap: 8px; }
  .mline .mlf { display: none; }
  .ml-t { flex-direction: row; align-items: baseline; gap: 6px; }
  .ml-code { font-size: 0.62rem; }
  .ml-crest { width: 18px; height: 18px; }
  .ml-h { justify-content: flex-end; }
  .ml-pick { display: none; }
  .ml-day { margin: 18px 0 8px; }
  .ml-jump { padding: 7px 2px 9px; }
  .ml-jump-a { flex-basis: 60px; min-width: 60px; gap: 4px; }
  .ml-jump-a .dm { font-size: 0.8rem; }
}

/* 比赛列表：竞彩 / 全部赛程切换（纯 CSS radio） */
/* 队徽占宽后，中等屏幕让近 5 场点退位，优先保住队名完整 */
@media(min-width:641px) and (max-width:900px) {
  .mline .mlf { display: none; }
}
@media(max-width:360px) {
  .ml-crest { width: 16px; height: 16px; }
  .ml-h, .ml-a { gap: 4px; }
  .ml-teams { gap: 5px; }
}
.ml-tabs .fp-opt { margin-bottom: 10px; cursor: pointer; }
.ml-panel .n-all, .ml-panel .n-jc, .ml-panel .n-njc { display: none; }
#ml-all:checked ~ .ml-panel .n-all { display: inline; }
#ml-jc:checked ~ .ml-panel .n-jc { display: inline; }
#ml-njc:checked ~ .ml-panel .n-njc { display: inline; }
#ml-jc:checked ~ .ml-panel .mline[data-jc="0"] { display: none; }
#ml-njc:checked ~ .ml-panel .mline[data-jc="1"] { display: none; }
#ml-jc:checked ~ .ml-panel .ml-sec.empty-jc .mlines,
#ml-jc:checked ~ .ml-panel .ml-sec.empty-jc .ml-day { display: none; }
#ml-njc:checked ~ .ml-panel .ml-sec.empty-njc .mlines,
#ml-njc:checked ~ .ml-panel .ml-sec.empty-njc .ml-day { display: none; }
.ml-sec { scroll-margin-top: 70px; }
.ml-sec.empty-jc, .ml-sec.empty-njc { margin-top: 8px; }
#ml-all:checked ~ .ml-panel .ml-more { display: none; }
#ml-jc:checked ~ .ml-panel .ml-more { display: none; }
.ml-more { display: block; margin: 10px 0 6px; padding: 10px 14px; text-align: center;
  border: 1px dashed var(--rule); border-radius: 10px; background: #fff;
  font-size: 0.8rem; color: var(--accent); cursor: pointer; }
.ml-more:hover { border-color: var(--accent2); }
.ml-day .n-jc, .ml-day .n-all { font-weight: 600; }
/* 比赛列表：按联赛分组（FotMob 版式） */
.ml-league { margin: 0 0 16px; }
.ml-league-h { display: flex; align-items: center; gap: 8px; padding: 0 2px 8px;
  font-size: 14px; font-weight: 700; color: #111; }
.ml-league-c { margin-left: auto; font-size: 12px; font-weight: 500; color: #9f9f9f; }
.ml-league .mlines { border-color: #f0f0f0; border-radius: 14px; }
.ml-league .mline { grid-template-columns: 58px minmax(0, 1fr) 132px 104px; }
.ml-league .ml-lg { display: none; }
.ml-st.ml-score { color: #111; font-weight: 700; font-size: 0.84rem; }
#ml-jc:checked ~ .ml-panel .ml-league:not(:has(.mline[data-jc="1"])) { display: none; }
#ml-njc:checked ~ .ml-panel .ml-league:not(:has(.mline[data-jc="0"])) { display: none; }
@media(max-width:640px) {
  .ml-league .mline { grid-template-columns: auto minmax(0, 1fr);
    grid-template-areas: "t st" "tms tms"; }
  .ml-league .mline .ml-st { grid-area: st; }
}

/* 比赛天气卡片 */
.wx-card { display: grid; gap: 10px; background: #f8fafc; border: 1px solid var(--rule);
  border-radius: 12px; padding: 15px 18px; }
.wx-row { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
.wx-data { flex: 1 1 0; min-width: 0; }
.wx-row .wx-tag { margin-left: auto; }
.wx-icon { font-size: 2.6rem; line-height: 1; }
.wx-top { display: flex; align-items: baseline; gap: 14px; flex-wrap: wrap; }
.wx-temp { font-size: 1.9rem; font-weight: 700; color: #111; line-height: 1.05;
  font-variant-numeric: tabular-nums; }
.wx-temp small { font-size: 0.95rem; font-weight: 500; color: #6b7280; margin-left: 1px; }
.wx-meta { display: flex; flex-wrap: wrap; column-gap: 10px; row-gap: 2px;
  font-size: 0.78rem; color: #4b5563; }
.wx-meta span { white-space: nowrap; }
.wx-name { font-size: 0.8rem; color: #374151; margin-top: 2px; }
.wx-teams { display: grid; gap: 3px; font-size: 0.78rem;
  color: #4b5563; border-top: 1px dashed var(--rule); padding-top: 9px; margin-top: 1px; }
.wx-teams span b { color: #111; font-weight: 600; }
.wx-verdict { display: flex; align-items: baseline; gap: 14px; flex-wrap: wrap;
  text-align: left; font-size: 0.84rem; color: #374151; line-height: 1.6;
  border-top: 1px dashed var(--rule); padding-top: 9px; margin-top: 1px; }
.wx-say { flex: 1 1 auto; min-width: 0; }
.wx-verdict + .wx-teams { border-top: none; padding-top: 0; }
.wx-tag { flex: 0 0 auto; font-size: 0.72rem; font-weight: 600; padding: 2px 9px;
  border-radius: 999px; white-space: nowrap; }
.wx-tag.ok { color: #0f7a43; background: rgba(16,163,74,0.12); }
.wx-tag.warn { color: #8a5a00; background: rgba(234,150,10,0.15); }
.wx-tag.bad { color: #a3252f; background: rgba(220,70,80,0.13); }
.wx-fit { flex: 0 0 auto; margin-left: auto; text-align: right; font-weight: 600; color: #111; }

/* 裁判执法：姓名卡 + 场均表 */
.ref-card { background: #f8fafc; border: 1px solid var(--rule); border-radius: 10px;
  padding: 12px 16px; margin-bottom: 14px; }
.ref-card b { font-size: 0.98rem; color: #111; font-weight: 700; }
.ref-card span { display: block; font-size: 0.74rem; color: var(--muted); margin-top: 3px; }
.ref-t th, .ref-t td { text-align: center; }
.ref-t td:first-child, .ref-t th:first-child { text-align: left; color: #334155;
  font-weight: 600; white-space: nowrap; }
.ref-t td { font-variant-numeric: tabular-nums; }

/* 明细折叠 */
.fold { margin-top: 14px; border-top: 1px dashed var(--rule); padding-top: 10px; }
.fold summary { cursor: pointer; font-size: 0.78rem; color: var(--muted); font-weight: 600; }
.fold summary:hover { color: var(--accent); }
.fold[open] summary { margin-bottom: 8px; }

@media (max-width: 640px) {
  .hc-row { grid-template-columns: 2.9em 1fr 4.4em 1fr 2.9em; gap: 5px; }
  .hc-row > b { font-size: 0.72rem; }
  .hc-row .hl { font-size: 0.68rem; }
  .hc-track { height: 8px; }
  .hc-form2 { grid-template-columns: 1fr; }
  .hc-bars .bg { height: 96px; }
  .hc-bars .bh b { font-size: 0.56rem; }
  .hc-axis { font-size: 0.62rem; }
  .hc-teams { font-size: 0.84rem; }
  .hc-teams img, .hc-teams .crest-ph { width: 22px; height: 22px; }
  .wx-card { padding: 13px 14px; gap: 8px; }
  .wx-row { gap: 11px; }
  .wx-row { align-items: flex-start; }
  .wx-verdict { display: block; }
  .wx-fit { display: block; margin: 4px 0 0; text-align: left; }
  .wx-icon { font-size: 2.1rem; }
  .wx-temp { font-size: 1.6rem; }
  .ref-t th, .ref-t td { padding: 0.4rem 0.3rem; font-size: 0.74rem; }
}

/* 所有联赛聚合页：FotMob 风格白色圆角卡 + 联赛网格 */
/* 世界杯专题卡：作为联赛之一置顶，取代功能页独立入口 */
.lgx-wc { display: flex; align-items: center; gap: 14px; margin-top: 14px; padding: 16px 18px;
  background: linear-gradient(100deg, #0b6e4f 0%, #12845e 60%, #1a9a70 100%);
  border-radius: 16px; text-decoration: none; color: #fff; transition: transform 0.12s; }
.lgx-wc:hover { text-decoration: none; transform: translateY(-2px); color: #fff; }
.lgx-wc-ico { font-size: 30px; flex: none; }
.lgx-wc-txt { display: flex; flex-direction: column; gap: 3px; flex: 1; }
.lgx-wc-txt b { font-size: 17px; font-weight: 800; }
.lgx-wc-txt small { font-size: 12px; opacity: 0.88; }
.lgx-wc-arrow { font-size: 20px; opacity: 0.9; }
.lgx-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  gap: 12px; margin-top: 14px; }
.lgx-card { display: flex; flex-direction: column; gap: 6px; background: #fff;
  border-radius: 16px; padding: 16px; text-decoration: none; color: #222;
  transition: transform 0.12s, box-shadow 0.12s; }
.lgx-card:hover { text-decoration: none; transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(0,0,0,0.08); }
.lgx-top { display: flex; align-items: center; gap: 10px; }
.lgx-top img { width: 32px; height: 32px; object-fit: contain; flex: none; border-radius: 50%; }
.lgx-ph { width: 32px; height: 32px; border-radius: 50%; background: #f0f0f0; flex: none;
  display: inline-flex; align-items: center; justify-content: center; color: #9f9f9f; font-size: 15px; }
.lgx-top b { font-size: 15px; font-weight: 700; color: #222;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.lgx-sub { font-size: 12px; color: #717171; }
.lgx-foot { font-size: 12px; color: #9f9f9f; margin-top: 4px;
  padding-top: 8px; border-top: 1px solid #f5f5f5; }

/* ---------- 完整联赛榜 ---------- */
.st-jump { margin-top: 12px; text-align: right; font-size: 0.82rem; }
.st-jump a { color: var(--accent); }
.st-chips { display: flex; flex-wrap: wrap; gap: 7px; margin: 12px 0 18px; }
.st-chip { padding: 5px 12px; border: 1px solid #e5e7eb; border-radius: 16px;
  font-size: 0.82rem; color: #374151; background: #fff; }
.st-chip:hover { border-color: var(--accent); color: var(--accent); text-decoration: none; }
.st-cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(130px, 1fr)); gap: 10px; }
.st-card { display: flex; flex-direction: column; gap: 4px; padding: 14px;
  background: #fff; border: 1px solid #eef0f3; border-radius: 10px; }
.st-card b { color: #111; font-size: 0.94rem; }
.st-card span { color: #9ca3af; font-size: 0.76rem; }
.st-card:hover { border-color: var(--accent); text-decoration: none; }
.st-title { font-size: 1.15rem; margin: 8px 0 4px; }
.st-title span { font-size: 0.8rem; font-weight: 400; color: #9ca3af; }
.st-back { margin-bottom: 12px; font-size: 0.82rem; }
.st-back a { color: var(--accent); }
.st-group { font-size: 0.98rem; margin: 16px 0 8px; padding-left: 8px; border-left: 3px solid var(--accent); }
.st-tbl td.c-rk { color: #9ca3af; width: 44px; }
.st-tbl td.c-pts { font-weight: 700; color: #111; }

/* ---------- 分析页：指标筛选 / 趋势共振 / 策略回测 / Elo / 联赛横比 ---------- */
.an-tbl th { white-space: nowrap; }
.an-tbl td { text-align: center; }
.an-tbl .pct, .scr-tbl .pct { padding: 0; font-size: inherit; }
.an-tbl td.c-t, .an-tbl td.c-l { text-align: left; }
.an-tbl td.c-t a { color: #111; font-weight: 600; }
.an-tbl td.c-t a:hover { color: var(--accent); text-decoration: none; }
.c-vs { color: #9ca3af; font-weight: 400; font-size: 0.78rem; }
.c-d { color: #6b7280; font-size: 0.78rem; white-space: nowrap; }
.c-c { color: #6b7280; font-size: 0.76rem; white-space: nowrap; }
.c-l { color: #4b5563; font-size: 0.78rem; white-space: nowrap; }
.c-elo { font-weight: 700; color: #111; }
.c-q { white-space: nowrap; }
.an-empty { color: #9ca3af; font-size: 0.84rem; margin: 14px 0; }

/* 指标筛选器 */
.scr-panel { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px 20px; background: #fff; border: 1px solid var(--rule); border-radius: 10px;
  padding: 14px 16px; margin-bottom: 12px; }
.scr-f { display: flex; flex-direction: column; gap: 3px; }
.scr-fl { font-size: 0.76rem; color: #6b7280; }
.scr-r { width: 100%; accent-color: var(--accent); height: 16px; cursor: pointer; }
.scr-v { font-size: 0.82rem; font-weight: 700; color: #111; }
.scr-sum { font-size: 0.82rem; color: #6b7280; margin: 0 0 10px;
  display: flex; align-items: center; gap: 12px; }
.dl-btn { margin-left: auto; font-size: 0.78rem; padding: 3px 12px; border-radius: 6px;
  border: 1px solid var(--rule); background: #fff; color: #4b5563; }
.dl-btn:hover { color: var(--accent); border-color: #bfdbfe; text-decoration: none; }
.scr-tbl td, .scr-tbl th { padding: 0.4rem 0.5rem; font-size: 0.79rem; }

/* 近况序列方块 */
.sq { display: inline-block; width: 15px; height: 15px; line-height: 15px;
  border-radius: 3px; font-size: 9px; font-weight: 700; color: #fff;
  text-align: center; margin-right: 2px; }
.sq-w { background: var(--win); }
.sq-d { background: var(--draw); }
.sq-l { background: var(--loss); }

/* 判定标签 */
.tg { display: inline-block; padding: 1px 9px; border-radius: 20px;
  font-size: 0.71rem; font-weight: 600; white-space: nowrap; }
.tg-up { background: #eff6ff; color: #047857; }
.tg-down { background: #fef2f2; color: #b91c1c; }
.tg-split { background: #eff6ff; color: #007a4b; }
.tg-flat { background: #f3f4f6; color: #6b7280; }

/* 回测卡 */
.trk-wrap { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
  gap: 12px; margin-bottom: 10px; }
.trk-card { background: #fff; border: 1px solid var(--rule); border-radius: 10px;
  padding: 14px 16px; }
.trk-h { display: flex; flex-direction: column; gap: 2px; margin-bottom: 10px; }
.trk-n { font-size: 0.96rem; font-weight: 700; color: #111; }
.trk-r { font-size: 0.74rem; color: #6b7280; }
.trk-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; text-align: center; }
.trk-grid b { display: block; font-size: 0.93rem; color: #111; font-weight: 700; }
.trk-grid span { font-size: 0.68rem; color: #9ca3af; }
.spark { margin-top: 10px; display: block; width: 100%; }

/* Elo 强度条 */
.c-bar { width: 92px; }
.ebar { display: block; height: 6px; border-radius: 3px; min-width: 3px;
  background: linear-gradient(90deg, #bfdbfe, #2563eb); }

@media (max-width: 640px) {
  .trk-grid { grid-template-columns: repeat(3, 1fr); }
  .scr-panel { grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); }
  .an-tbl.scr-tbl { min-width: 940px; }
}

/* ---------------- 世界杯专题（ESPN 真实赛果，赛后可更新） ---------------- */
.wc-page { display: flex; flex-direction: column; gap: 14px; }
.wc-hero { position: relative; overflow: hidden; border-radius: 18px; padding: 22px 26px;
  background: linear-gradient(120deg, #eef4ff 0%, #f6f2ff 55%, #eefafc 100%); }
.wc-hero-glow { position: absolute; right: -40px; top: -80px; width: 320px; height: 260px;
  background: radial-gradient(circle, rgba(37,99,235,.16), transparent 70%); pointer-events: none; }
.wc-hero-inner { position: relative; display: flex; align-items: center; gap: 16px; flex-wrap: wrap; }
.wc-crest { width: 62px; height: 62px; flex: none; }
.wc-crest img { width: 100%; height: 100%; object-fit: contain; }
.wc-title { font-size: 30px; font-weight: 800; color: #1f2937; line-height: 1.1; letter-spacing: -.5px; }
.wc-sub { font-size: 15px; color: #6b7280; margin-top: 3px; }
.wc-champ { margin-left: auto; display: flex; align-items: center; gap: 10px;
  background: #fff; border: 1px solid var(--rule); border-radius: 14px; padding: 10px 16px; }
.wc-champ-trophy { font-size: 26px; }
.wc-champ-lab { display: block; font-size: 12px; color: #9f9f9f; }
.wc-champ-name { display: block; font-size: 18px; font-weight: 800; color: #2563eb; }
.wc-champ-run { font-size: 12px; color: #717171; border-left: 1px solid var(--rule); padding-left: 12px; }

.wc-tabs { background: #fff; border: 1px solid var(--rule); border-radius: 16px; overflow: hidden; }
.wc-tabs > input { display: none; }
.wc-tabbar { display: flex; gap: 26px; padding: 0 22px; border-bottom: 1px solid var(--rule); }
.wc-tabbar label { padding: 14px 2px; font-size: 15px; font-weight: 600; color: #717171;
  cursor: pointer; border-bottom: 3px solid transparent; }
.wc-tabs > input:checked + label { color: var(--ink); }
.wc-pane { display: none; padding: 18px 22px 22px; }
.wc-tabs > input:nth-of-type(1):checked ~ .wc-pane.p1,
.wc-tabs > input:nth-of-type(2):checked ~ .wc-pane.p2 { display: block; }
.wc-tabs > input:nth-of-type(1):checked ~ .wc-tabbar label:nth-of-type(1),
.wc-tabs > input:nth-of-type(2):checked ~ .wc-tabbar label:nth-of-type(2) {
  color: #2563eb; border-bottom-color: #2563eb; }
.wc-section-h { font-size: 16px; font-weight: 700; color: #222; margin-bottom: 16px; }

.wc-bracket { display: flex; gap: 14px; overflow-x: auto; padding-bottom: 8px; }
.wc-bracket-col { flex: 0 0 190px; }
.wc-bracket-label { font-size: 13px; font-weight: 700; color: #717171; text-align: center;
  margin-bottom: 8px; }
.wc-bracket-games { display: flex; flex-direction: column; justify-content: space-around; gap: 8px; min-height: 100%; }
.wc-bracket-match { background: #fff; border: 1px solid var(--rule); border-radius: 10px;
  padding: 6px 9px; box-shadow: 0 1px 3px rgba(0,0,0,.04); }
.wc-bm-team { display: flex; align-items: center; gap: 6px; font-size: 12.5px; color: #717171;
  padding: 3px 0; }
.wc-bm-team.win { color: #222; font-weight: 700; }
.wc-bm-team b { margin-left: auto; font-size: 13px; }
.wc-flag { width: 20px; height: 14px; object-fit: cover; border-radius: 2px; flex: none; }
.wc-flag-ph { width: 20px; height: 14px; flex: none; font-size: 11px; }
@media (max-width: 900px) { .wc-bracket-col { flex-basis: 160px; } .wc-champ { margin-left: 0; } }

.wc-groups { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
.wc-group { background: #fff; border: 1px solid var(--rule); border-radius: 14px; padding: 12px 14px; overflow: hidden; }
.wc-group-h { font-size: 15px; font-weight: 700; color: #222; margin: 0 0 8px; }
.wc-table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
.wc-table th { color: #9f9f9f; font-weight: 600; text-align: center; padding: 6px 3px; border-bottom: 1px solid var(--rule); }
.wc-table td { text-align: center; padding: 7px 3px; border-bottom: 1px solid #f5f5f5; color: #333; }
.wc-table tr:last-child td { border-bottom: none; }
.wc-table .wc-tm { text-align: left; }
.wc-table .wc-tm span { vertical-align: middle; }
.wc-table .wc-rk { color: #9f9f9f; }
.wc-table .wc-pts { font-weight: 800; color: #222; }
@media (max-width: 900px) { .wc-groups { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 640px) { .wc-groups { grid-template-columns: 1fr; } }
.wc-note { font-size: 12px; color: #9f9f9f; margin: 0; padding: 0 4px; }

/* ---------------- 单场赛后详情：实况时间线 / 阵容 / 技术统计 ---------------- */
.md-timeline { list-style: none; margin: 0; padding: 0; }
.md-ev { display: flex; align-items: flex-start; gap: 10px; padding: 9px 4px;
  border-bottom: 1px solid #f5f5f5; font-size: 13px; }
.md-ev:last-child { border-bottom: none; }
.md-ev-min { flex: 0 0 42px; font-weight: 700; color: #2563eb; font-variant-numeric: tabular-nums; }
.md-ev-badge { flex: none; font-size: 11px; padding: 2px 6px; border-radius: 5px;
  background: #f0f0f0; color: #717171; white-space: nowrap; }
.md-ev-badge.md-ev-goal { background: #eff6ff; color: #2563eb; }
.md-ev-badge.md-ev-card { background: #fef2f2; color: #dc2626; }
.md-ev-badge.md-ev-sub { background: #f5f3ff; color: #7c3aed; }
.md-ev-text { color: #444; line-height: 1.45; }
/* FotMob 实况页 1:1（目标图2）：顶部一整张卡(左右两栏+卡底通栏)，事件另起一卡 */
.md-live-card, .md-events-card { border: 1px solid var(--rule); border-radius: 12px;
  padding: 14px 18px; background: #fff; }
/* 与目标 FotMob 一致：两块平级独立卡片，无统一外层标题框；
   pane 内首块贴顶、块间 16px，避免多包一层造成整体显小/比例失真。 */
.hc-pane.p2 > .md-live-card:first-child { margin-top: 1.25rem; }
.md-live-card { margin-bottom: 16px; padding-bottom: 0; }
.md-events-card { margin-bottom: 1.25rem; }
.md-live-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 0; }
.md-live-col { padding: 0 18px 12px; }
.md-live-col + .md-live-col { border-left: 1px solid var(--rule); }
@media (max-width: 720px) {
  .md-live-cols { grid-template-columns: 1fr; }
  .md-live-col + .md-live-col { border-left: none; border-top: 1px solid var(--rule); padding-top: 12px; }
}
.md-live-col .md-sub-hd { margin: 0 0 12px; font-size: 14px; color: #222; font-weight: 700; text-align: center; }
/* 比赛势头：连续波浪面积图，深蓝向下/橙向上，45' 竖虚线，图上事件图标 */
/* 高度对齐 FotMob 截图比例（实测 FotMob 偏方/略高，~290 最贴近；勿压太扁） */
.mm-chart { height: 272px; width: 100%; }
.mm-title { font-size: 16px !important; font-weight: 700 !important; color: #1a1a1a !important; margin: 0 0 8px !important; }
.mm-chart .recharts-surface { display: block; }
.md-live-col { position: relative; }
.mm-event-tip { position: absolute; display: none; align-items: center; gap: 8px; padding: 6px 10px;
  background: #fff; border: 1px solid #e5e7eb; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,.13);
  z-index: 5; font-size: 12px; color: #222; line-height: 1.35; white-space: nowrap; }
.mm-event-tip img { width: 38px; height: 38px; border-radius: 50%; object-fit: cover; background: #f2f2f2; }
.mm-event-tip b { font-size: 12px; font-weight: 700; }
.mm-area { height: 132px; }
.mm-area svg { width: 100%; height: 100%; display: block; overflow: visible; }
.mm-base { stroke: #dfe3e8; stroke-width: 1; }
.mm-halfline { stroke: #c9ced6; stroke-width: 1.5; stroke-dasharray: 5 6; }
.mm-area-h { fill: rgba(30,58,109,.92); stroke: #1e3a6d; stroke-width: 1.5; }
.mm-area-a { fill: rgba(245,158,11,.92); stroke: #f59e0b; stroke-width: 1.5; }
.mm-ev-ico.goal { fill: #1e3a6d; stroke: #fff; stroke-width: 2; }
.mm-ev-ico.yellow { fill: #f5c518; stroke: #fff; stroke-width: 2; }
.mm-ev-ico.red { fill: #dc2626; stroke: #fff; stroke-width: 2; }
.mm-axis { display: flex; justify-content: space-between; font-size: 11px; color: #999; margin-top: 6px; }
.mm-legend { display: flex; gap: 16px; font-size: 11px; color: #888; margin-top: 8px; }
.mm-legend .h::before { content: ''; display: inline-block; width: 8px; height: 8px; background: #1e3a6d; border-radius: 2px; margin-right: 4px; }
.mm-legend .a::before { content: ''; display: inline-block; width: 8px; height: 8px; background: #f59e0b; border-radius: 2px; margin-right: 4px; }
.mm-tip { background: #fff; border: 1px solid #e5e7eb; border-radius: 6px; padding: 5px 9px;
  font-size: 11px; color: #374151; box-shadow: 0 2px 8px rgba(0,0,0,.08); white-space: nowrap; }
.mm-tip b { color: #111; }
.mm-marks { pointer-events: none; }
/* 重点数据：控球率标签 + 大对比条 + 三行数值胶囊 */
.kposs-lab { text-align: center; color: #777; font-size: 12px; margin-bottom: 8px; }
.kposs { margin-bottom: 10px; }
.kposs-bar { display: flex; height: 26px; border-radius: 7px; overflow: hidden; }
.kposs-seg { display: flex; align-items: center; font-size: 12px; font-weight: 700;
  color: #fff; font-variant-numeric: tabular-nums; }
.kposs-seg.away { justify-content: flex-start; padding-left: 10px; background: #f59e0b; }
.kposs-seg.home { justify-content: flex-end; padding-right: 10px; background: #1e3a6d; }
.kstat-row { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 8px;
  padding: 7px 0; border-bottom: 1px solid #f4f4f4; font-size: 13px; }
.kstat-row:last-of-type { border-bottom: none; }
.kr-v { font-variant-numeric: tabular-nums; color: #333; font-size: 13px; }
.kr-v.h { text-align: left; }
.kr-v.a { text-align: right; }
.kr-v.a b { display: inline-block; min-width: 34px; text-align: center; background: #1e3a6d;
  color: #fff; border-radius: 12px; padding: 3px 8px; font-size: 12px; font-weight: 600; }
.kr-lab { color: #777; font-size: 12px; text-align: center; white-space: nowrap; }
.kstat-all { display: block; text-align: center; color: #2563eb; font-size: 13px;
  text-decoration: none; padding: 12px 0; border-top: 1px solid var(--rule); font-weight: 600; }
/* 事件卡：分钟胶囊在左 / 球员名+类型在中间 / 图标在右（目标图2） */
.md-events-hd { font-size: 15px; color: #222; font-weight: 700; padding: 2px 2px 10px; text-align: center; }
.md-timeline2 { list-style: none; margin: 0; padding: 0; }
.md-ev2 { display: grid; grid-template-columns: 1fr 44px; align-items: center; gap: 10px;
  padding: 9px 2px; border-bottom: 1px solid #f4f4f4; font-size: 13px; }
.md-ev2:last-child { border-bottom: none; }
.md-ev2-min { grid-column: 2; grid-row: 1; text-align: center; background: #f1f2f4; color: #6b7280;
  font-size: 12px; font-weight: 700; padding: 6px 0; border-radius: 12px;
  font-variant-numeric: tabular-nums; }
.md-ev2-mid { grid-column: 1; grid-row: 1; display: flex; flex-direction: column; align-items: flex-end;
  gap: 1px; min-width: 0; }
.md-ev2-name { color: #333; text-align: right; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 500; }
.md-ev2-score { color: #888; font-size: 11px; }
.md-ev-ico { width: 14px; height: 14px; border-radius: 3px; display: inline-block; }
.md-ev-ico.goal { background: #1e3a6d; border-radius: 50%; }
.md-ev-ico.yellow { background: #f5c518; }
.md-ev-ico.red { background: #dc2626; }
.md-ev-ico.sub { background: #22a06b; border-radius: 50%; }
.md-ev2-type { font-size: 11px; color: #999; white-space: nowrap; text-align: right; }
.md-ev2-name-line { display: inline-flex; align-items: center; justify-content: flex-end; gap: 4px; max-width: 100%; }
.md-ev2-name-line .md-ev-ico { flex: 0 0 14px; }
.md-ev2-name { color: #333; text-align: right; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 500; }
.md-ev2-sub-in, .md-ev2-sub-out, .md-ev2-sub-arrow { white-space: nowrap; }
.md-ev-split { text-align: right; padding: 10px 44px 4px 0; font-size: 12px; color: #999; }
.md-ev-extra { color: #888; }
.md-ev-half { color: #555; font-weight: 600; position: relative; margin-top: 4px; }
.md-ev-half::before, .md-ev-half::after { content: ''; position: absolute; top: 50%; width: 28%;
  border-top: 1px solid var(--rule); }
.md-ev-half::before { left: 0; }
.md-ev-half::after { right: 0; }
/* ===== FotMob 事件面板：语义 class 与 CSS 值均取自目标站前端 =====
   EventContainer = grid 1fr auto 1fr；EventTimeMain 32px 灰底胶囊；
   进球比分绿(--EventIcons-green) / 换人上绿下红 / 助攻 12px 次文本。 */
.md-timeline2 .MatchEventItemWrapper { display: block; padding: 8px 0; min-height: 56px; }
.md-timeline2 .EventContainer { display: grid; grid-template-columns: 1fr auto 1fr;
  gap: 16px; align-items: center; padding: 0 16px; }
.md-timeline2 .EventContainer > .EventItemCSS.h,
.md-timeline2 .EventContainer > ul:first-of-type { text-align: end; }
.md-timeline2 .EventItemCSS { display: flex; flex-direction: column; min-width: 0; }
.md-timeline2 .EventItemCSS.h { align-items: flex-end; text-align: end; }
.md-timeline2 .EventItemCSS.a { align-items: flex-start; text-align: start; }
.md-timeline2 .EventItemCSS.ph { visibility: hidden; }
.md-timeline2 .GoalIconWrapper, .md-timeline2 .EventItemCSS > svg { display: inline-flex; }
.md-timeline2 .NameAndSubheader { display: flex; flex-direction: column; gap: 2px; }
.md-timeline2 .NameAndSubheader > span { display: flex; align-items: center;
  line-height: 1.15; text-align: start; font-size: 13px; color: #2b2b2b; }
.md-timeline2 .NameAndSubheader > span:first-child { justify-content: inherit; }
.md-timeline2 .GoalStringCSS { line-height: 1.13; letter-spacing: .24px; white-space: nowrap; color: #6b7280; }
.md-timeline2 .GoalScoreNumber { color: #16a34a; font-weight: 500; }
.md-timeline2 .SecondaryText, .md-timeline2 .SubText { font-size: 12px; line-height: 14px;
  font-weight: 500; color: #9aa0a8; }
.md-timeline2 .SubInOutContainer { display: flex; flex-direction: column; align-items: flex-start; }
.md-timeline2 .EventItemCSS.h .SubInOutContainer { align-items: flex-end; }
.md-timeline2 .SubIn { color: #16a34a; font-weight: 500; }
.md-timeline2 .SubOut { color: #dc2626; display: inline-flex; align-items: center; gap: 4px;
  font-size: 13px; }
.md-timeline2 .SubOut svg { width: 12px; height: 12px; }
.md-timeline2 .CardIcon { display: inline-flex; margin-top: 2px; }
.md-timeline2 .card-pill { display: inline-block; width: 11px; height: 15px; border-radius: 2px; }
.md-timeline2 .card-pill.yellow { background: #facc15; }
.md-timeline2 .card-pill.red { background: #dc2626; }
.md-timeline2 .EventTimeWrapper { position: relative; }
.md-timeline2 .EventTimeMain { display: flex; align-items: center; justify-content: center;
  border-radius: 20px; color: #fff; background: #9ca3af; font-size: 12px; font-weight: 700;
  width: 32px; height: 32px; }
.md-timeline2 .md-ev-split { text-align: center; padding: 12px 0 6px; }
@media (min-width: 840px) { .md-timeline2 .EventTimeMain { font-size: 14px; width: 40px; height: 40px; } }
@media (max-width: 640px) {
  .md-timeline2 .EventContainer { grid-template-columns: 1fr auto 1fr; gap: 8px; padding: 0 8px; }
  .md-timeline2 .NameAndSubheader > span { font-size: 12px; }
}
.md-lineups { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
.md-team-hd { display: flex; align-items: center; justify-content: space-between;
  font-weight: 700; font-size: 15px; color: #222; padding-bottom: 8px;
  border-bottom: 2px solid var(--rule); }
.md-form { font-size: 12px; color: #2563eb; background: #eff6ff;
  padding: 2px 8px; border-radius: 6px; }
.md-sub-hd { font-size: 12px; color: #9f9f9f; margin: 12px 0 6px; font-weight: 600; }
.md-lineup { list-style: none; margin: 0; padding: 0; }
.md-lineup li { display: flex; align-items: center; gap: 9px; padding: 5px 2px;
  border-bottom: 1px solid #f7f7f7; font-size: 13px; }
.md-lineup.md-subs li { color: #717171; }
.md-shirt { flex: 0 0 24px; height: 24px; display: inline-flex; align-items: center;
  justify-content: center; background: #f0f4ff; color: #2563eb; border-radius: 6px;
  font-size: 11px; font-weight: 700; }
.md-pname { flex: 1; color: #333; }
.md-pos { color: #9f9f9f; font-size: 11px; }
/* FotMob 阵容页 1:1（目标图3）：顶部横条 + 筛选行 + 一整块横向球场 + 替补双列 */
.mf-top { display: flex; align-items: center; justify-content: space-between;
  background: #018054; color: #fff; margin: -14px -18px 0; padding: 10px 16px; }
.mf-side { display: flex; align-items: center; gap: 8px; }
.mf-side img { width: 22px; height: 22px; object-fit: contain; filter: drop-shadow(0 1px 1px rgba(0,0,0,.3)); }
.mf-side b { font-size: 14px; font-weight: 700; }
.mf-form { font-size: 12px; font-weight: 600; background: rgba(255,255,255,.16);
  padding: 2px 8px; border-radius: 6px; }
.mf-filters { display: flex; gap: 8px; flex-wrap: wrap;
  background: #01935c; margin: 0 -18px; padding: 0 16px 12px; }
.mf-filters span { font-size: 12px; color: #d8f3e6; padding: 5px 12px;
  border-radius: 16px; background: rgba(255,255,255,.12); }
.mf-filters span.on { background: #fff; color: #018054; font-weight: 700; }
.mf-field { position: relative; width: 100%; aspect-ratio: 1.6 / 1;
  margin: 14px 0 18px; background-color: #01935c; border-radius: 8px; overflow: hidden;
  background-image: url("data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='0%200%20200%20125'%20preserveAspectRatio='none'%3E%3Cg%20fill='none'%20stroke='%230d9f68'%20stroke-width='0.9'%3E%3Crect%20x='0.6'%20y='0.6'%20width='198.8'%20height='123.8'/%3E%3Cline%20x1='100'%20y1='0.6'%20x2='100'%20y2='124.4'/%3E%3Ccircle%20cx='100'%20cy='62.5'%20r='17'/%3E%3Ccircle%20cx='100'%20cy='62.5'%20r='0.9'%20fill='%230d9f68'/%3E%3Crect%20x='0.6'%20y='27'%20width='26'%20height='71'/%3E%3Crect%20x='0.6'%20y='43'%20width='9'%20height='39'/%3E%3Crect%20x='173.4'%20y='27'%20width='26'%20height='71'/%3E%3Crect%20x='190.4'%20y='43'%20width='9'%20height='39'/%3E%3Ccircle%20cx='21'%20cy='62.5'%20r='0.9'%20fill='%230d9f68'/%3E%3Ccircle%20cx='179'%20cy='62.5'%20r='0.9'%20fill='%230d9f68'/%3E%3C/g%3E%3C/svg%3E");
  background-size: 100% 100%; background-repeat: no-repeat; }
.mf-field::before { content: none; }
.mf-midline, .mf-circle { display: none; }
.md-node { position: absolute; transform: translate(-50%, -50%);
  display: flex; flex-direction: column; align-items: center; gap: 2px; z-index: 2; width: 58px; }
.md-avatar { position: relative; width: 42px; height: 42px; border-radius: 50%;
  background: #fff; box-shadow: 0 1px 4px rgba(0,0,0,.3); overflow: visible; }
.md-avatar img { width: 100%; height: 100%; border-radius: 50%; object-fit: cover;
  object-position: top center; background: #fff; display: block; }
.md-ph { width: 100%; height: 100%; border-radius: 50%; display: flex;
  align-items: center; justify-content: center; background: #fff; color: #0a8358;
  font-size: 12px; font-weight: 800; }
.md-num { position: absolute; top: -6px; right: -7px; min-width: 18px; height: 18px;
  padding: 0 3px; display: inline-flex; align-items: center; justify-content: center;
  background: #f59e0b; color: #fff; border-radius: 10px; font-size: 10px; font-weight: 800;
  border: 1.5px solid rgba(255,255,255,.85); }
.md-sub { position: absolute; bottom: -3px; left: -4px; width: 14px; height: 14px;
  display: inline-flex; align-items: center; justify-content: center; border-radius: 50%;
  font-size: 9px; font-style: normal; font-weight: 800; color: #fff; }
.md-sub.in { background: #16a34a; }
.md-sub.out { background: #dc2626; }
.md-sub-min { position: absolute; top: -7px; left: -9px; font-size: 9px; font-style: normal;
  font-weight: 800; color: #fff; background: #dc2626; border-radius: 8px; padding: 0 4px; }
.md-nm { font-size: 11px; color: #fff; text-shadow: 0 1px 2px rgba(0,0,0,.6);
  max-width: 58px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
/* 替补球员双列 */
.mf-bench { display: grid; grid-template-columns: 1fr 1fr; gap: 0 24px; }
.mf-bench-row { display: flex; align-items: center; gap: 7px; padding: 5px 0;
  border-bottom: 1px solid #f4f4f4; font-size: 12px; }
.mf-bench-av { width: 24px; height: 24px; flex: none; }
.mf-bench-av img, .mf-bench-av .md-ph { width: 24px; height: 24px; border-radius: 50%; object-fit: cover; }
.mf-bench-no { color: #9f9f9f; min-width: 16px; font-variant-numeric: tabular-nums; }
.mf-bench-nm { flex: 1; display: flex; flex-direction: column; min-width: 0; }
.mf-bench-nm b { font-weight: 600; color: #222; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.mf-bench-nm small { color: #9f9f9f; font-size: 10px; }
.mf-bench-min { color: #16a34a; font-size: 11px; font-weight: 700; }
.mf-coach { display: flex; align-items: center; justify-content: space-between;
  border-top: 1px solid var(--rule); margin-top: 14px; padding-top: 12px;
  font-size: 13px; color: #555; font-weight: 600; }
.mf-coach-side { color: #999; }
@media (max-width: 720px) { .mf-field { aspect-ratio: 3 / 4; } .mf-bench { grid-template-columns: 1fr; } }
/* 与目标 FotMob 一致：阵容/统计区不套「标题栏 + 灰色 hint」的外层框架。
   panel-bare 去掉内边距与标题，保留边框圆角；原 mf-top/mf-filters 的 -18px 负
   margin 是针对旧 panel 24px padding 的贴边写法，这里归零让其自然贴合卡片。 */
.panel-bare { padding: 0 !important; overflow: hidden; }
.panel-bare > h3, .panel-bare > .panel-hint { display: none; }
.mf-bare .mf-top { margin: 0; border-radius: 10px 10px 0 0; background: #018054; }
.mf-bare .mf-filters { margin: 0; }
.mf-bare .mf-wrap > .mf-field { margin-left: 14px; margin-right: 14px; }
.ts-bare { padding: 14px 18px 4px !important; }
/* 球员详情弹窗（目标图4）：评分头像 + 位置/国家/年龄 + 亮点 + 热图/重点数据 */
.mf-player, .mf-bench-row { cursor: pointer; }
.pdl-mask { display: none; position: fixed; inset: 0; background: rgba(255,255,255,.55);
  backdrop-filter: blur(2px); z-index: 2000; align-items: center; justify-content: center; padding: 20px; }
.pdl-mask.open { display: flex; }
.pdl-box { width: min(600px, 96vw); max-height: 92vh; overflow-y: auto; background: #fff;
  border-radius: 18px; box-shadow: 0 18px 60px rgba(0,0,0,.25); padding: 18px 22px 0; }
.pdl-top { display: flex; align-items: flex-start; justify-content: center; gap: 20px; }
.pdl-nav { border: none; background: #f2f3f5; color: #333; width: 30px; height: 30px;
  border-radius: 50%; font-size: 20px; line-height: 1; cursor: pointer; margin-top: 24px; }
.pdl-avatar { width: 66px; height: 66px; border-radius: 50%; overflow: hidden;
  background: #eef1f4; display: inline-flex; align-items: center; justify-content: center; }
.pdl-avatar img { width: 100%; height: 100%; object-fit: cover; }
.pdl-name { text-align: center; font-size: 17px; font-weight: 700; color: #222; margin: 8px 0 12px; }
.pdl-meta { display: grid; grid-template-columns: repeat(3, 1fr); text-align: center;
  padding-bottom: 14px; border-bottom: 1px solid var(--rule); }
.pdl-meta div { display: flex; flex-direction: column; gap: 2px; }
.pdl-meta b { font-size: 14px; color: #222; }
.pdl-meta small { font-size: 11px; color: #999; }
.pdl-hl { background: #e8f7ee; color: #1a7f4b; border-radius: 10px; padding: 10px 14px;
  font-size: 13px; font-weight: 700; margin: 14px 0; }
.pdl-hl span { font-size: 11px; font-weight: 400; color: #5a9c78; }
.pdl-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
@media (max-width: 560px) { .pdl-grid { grid-template-columns: 1fr; } }
.pdl-card { border: 1px solid var(--rule); border-radius: 10px; padding: 10px 12px; }
.pdl-card-h { text-align: center; font-size: 13px; font-weight: 700; color: #333; margin-bottom: 8px; }
.pdl-heat { height: 150px; display: flex; align-items: center; justify-content: center;
  background: #fafbfc; color: #bbb; font-size: 12px; border-radius: 6px; }
.pdl-foot { text-align: center; font-size: 11px; color: #888; padding-top: 8px; }
.pdl-row { display: flex; justify-content: space-between; padding: 5px 0;
  font-size: 12px; border-bottom: 1px solid #f6f6f6; }
.pdl-row span { color: #777; }
.pdl-row b { color: #222; font-variant-numeric: tabular-nums; }
.pdl-subhd { font-size: 12px; font-weight: 700; color: #333; padding: 10px 0 4px; }
.pdl-bottom { display: flex; align-items: center; justify-content: space-between;
  border-top: 1px solid var(--rule); margin-top: 14px; padding: 12px 0; font-size: 13px; color: #555; }
.pdl-close { border: none; background: none; color: #2563eb; font-size: 14px;
  font-weight: 700; cursor: pointer; }
.md-teams-name { display: flex; justify-content: space-between; font-size: 13px;
  font-weight: 700; color: #333; margin-bottom: 12px; }
/* 技术统计页 1:1（目标图7）：筛选 + 射门地图/重点数据 + 体能/xG + 所有统计 */
.ts-filters { display: flex; gap: 8px; margin-bottom: 14px; }
.ts-filters span { font-size: 12px; padding: 6px 14px; border: 1px solid var(--rule);
  border-radius: 18px; color: #666; cursor: default; }
.ts-filters span.on { background: #1e3a6d; border-color: #1e3a6d; color: #fff; font-weight: 600; }
.ts-top { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
@media (max-width: 720px) { .ts-top { grid-template-columns: 1fr; } }
.ts-card { border: 1px solid var(--rule); border-radius: 10px; padding: 12px 16px; }
.ts-card-h { text-align: center; font-size: 13px; font-weight: 700; color: #333; margin-bottom: 10px; }
.ts-shot-empty { font-size: 10px; color: #aaa; text-align: center; margin-bottom: 8px; }
.ts-pitch { position: relative; width: 100%; aspect-ratio: 16 / 10; max-height: 210px;
  background: #fafbfc; border: 1px solid #e6e9ee; border-radius: 6px; overflow: hidden; }
.ts-pitch::before { content: ""; position: absolute; left: 50%; top: 0; bottom: 0;
  border-left: 1px solid #e6e9ee; }
.ts-pitch-box { position: absolute; left: 6px; top: 25%; width: 16%; height: 50%;
  border: 1px solid #e6e9ee; }
.ts-shot { stroke: #fff; stroke-width: 1.5; }
.ts-shot.h { fill: #f59e0b; }
.ts-shot.a { fill: #1e3a6d; }
.ts-keys .ts-card-h { margin-bottom: 6px; }
.ts-poss { margin-bottom: 8px; }
.ts-poss-bar { display: flex; height: 24px; border-radius: 6px; overflow: hidden; }
.ts-poss-bar span { display: flex; align-items: center; font-size: 12px; font-weight: 700;
  color: #fff; padding: 0 8px; font-variant-numeric: tabular-nums; }
.ts-poss-bar .away { justify-content: flex-start; background: #f59e0b; }
.ts-poss-bar .home { justify-content: flex-end; background: #1e3a6d; }
.ts-key-row { display: grid; grid-template-columns: 46px 1fr 46px; align-items: center;
  gap: 8px; padding: 6px 0; border-bottom: 1px solid #f4f4f4; font-size: 12px; }
.ts-key-row:last-child { border-bottom: none; }
.ts-kv { font-weight: 700; font-variant-numeric: tabular-nums; color: #333; }
.ts-kv.h { text-align: left; color: #c2410c; }
.ts-kv.a { text-align: right; color: #1e3a6d; }
.ts-kl { text-align: center; color: #777; }
.ts-extra-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin: 14px 0; }
@media (max-width: 720px) { .ts-extra-grid { grid-template-columns: 1fr; } }
.ts-extra-row { display: grid; grid-template-columns: 1fr 60px 60px; align-items: center;
  padding: 6px 0; font-size: 12px; border-bottom: 1px solid #f4f4f4; }
.ts-extra-row:last-child { border-bottom: none; }
.ts-extra-row span { color: #777; }
.ts-extra-row b { text-align: right; font-variant-numeric: tabular-nums; color: #333; }
.ts-all-hd { font-size: 14px; font-weight: 700; color: #333; margin: 18px 0 10px;
  padding-top: 14px; border-top: 1px solid var(--rule); }
.md-stat-grp { margin-bottom: 16px; }
.md-stat-grp h4 { margin: 0 0 8px; font-size: 12px; font-weight: 700; color: #9f9f9f;
  letter-spacing: .5px; padding-bottom: 6px; border-bottom: 1px solid #f0f0f0; }
.md-stat { display: grid; grid-template-columns: 46px 1fr 46px; gap: 8px;
  align-items: center; padding: 7px 0; }
.md-stat-v { font-size: 13px; font-weight: 700; font-variant-numeric: tabular-nums; }
.md-stat-v.h { text-align: right; color: #2563eb; }
.md-stat-v.a { text-align: left; color: #ea580c; }
.md-stat-lab { text-align: center; color: #717171; font-size: 12px; }
.md-stat-bar { grid-column: 1 / -1; display: flex; height: 6px; border-radius: 3px;
  overflow: hidden; background: #eee; }
.md-stat-bar i.h { background: #2563eb; }
.md-stat-bar i.a { background: #f59e0b; }
@media (max-width: 640px) { .md-lineups { grid-template-columns: 1fr; } }

/* ---------- FotMob 1:1 补强：筛选按钮 / 球员徽章 / 换人双人 / 右栏解析 ---------- */
.mf-filters button, .ts-filters button { font: inherit; cursor: pointer; border: 0; }
.mf-filters button { font-size: 12px; color: #d8f3e6; padding: 5px 12px;
  border-radius: 16px; background: rgba(255,255,255,.12); }
.mf-filters button.on { background: #fff; color: #018054; font-weight: 700; }
.ts-filters button { font-size: 12px; padding: 6px 14px; border: 1px solid var(--rule);
  border-radius: 18px; color: #666; background: #fff; }
.ts-filters button.on { background: #1e3a6d; border-color: #1e3a6d; color: #fff; font-weight: 600; }
.md-fvs { position: absolute; top: -6px; right: -7px; min-width: 18px; height: 18px;
  padding: 0 3px; display: inline-flex; align-items: center; justify-content: center;
  background: var(--badge, #1e3a6d); color: #fff; border-radius: 10px; font-size: 10px;
  font-weight: 800; border: 1.5px solid rgba(255,255,255,.85); box-shadow: 0 1px 2px rgba(0,0,0,.25); }
.md-fv { font-style: normal; white-space: nowrap; }
.md-ev2-sub-in { font-weight: 600; }
.md-ev2-sub-out { color: #dc2626; }
.md-ev2-sub-arrow { color: #9ca3af; margin: 0 4px; }
.md-ev2-side { display: inline-block; width: 3px; height: 18px; border-radius: 2px; margin-right: 2px; }
.mref-av img { width: 100%; height: 100%; object-fit: contain; }
.mref-stats { display: flex; flex-wrap: wrap; gap: 4px 8px; margin-top: 4px; }
.mref-stat { font-size: 10px; color: #555; background: #f2f4f7; padding: 1px 6px; border-radius: 8px; }
.mins .mins-row { display: flex; gap: 8px; align-items: flex-start; padding: 7px 0;
  border-bottom: 1px solid #f4f4f4; font-size: 12px; color: #444; line-height: 1.45; }
.mins .mins-row:last-child { border-bottom: 0; }
.mins-dot { flex: none; width: 8px; height: 8px; border-radius: 50%; margin-top: 4px; }
.mins-bar { flex: none; width: 3px; align-self: stretch; min-height: 26px; border-radius: 2px; }
.mins-en { line-height: 1.5; }
.ts-shot.goal { stroke: #111; stroke-width: 2; }

/* ---------- 移动端适配（2026-12-18：首页/日页/积分榜/宽表；桌面版式不变） ---------- */
@media (max-width: 760px) {
  /* 首页/日页：单列网格不被工具栏的 min-content 撑宽，工具栏保持一行但紧凑一档 */
  .fm-home { grid-template-columns: minmax(0, 1fr); }
  .fm-home .fm-col-main { min-width: 0; width: 100%; }
  .fm-home .fm-toolbar { gap: 4px; padding: 10px 8px; }
  .fm-home .fm-arrow { width: 28px; height: 28px; }
  .fm-home .fm-day { font-size: 15px; gap: 6px; min-width: 0; }
  .fm-home .fm-fav-filter { padding: 6px 9px; font-size: 12px; margin-left: 0; }
  /* 宽表：沿用原有滚动容器横滑，单元格不再被压到逐字折行 */
  .tbl-wrap table th, .tbl-wrap table td,
  .bets-twrap table th, .bets-twrap table td,
  .tw table th, .tw table td { white-space: nowrap; }
  .tbl-wrap, .bets-twrap, .tw { -webkit-overflow-scrolling: touch; }
}
@media (max-width: 480px) {
  /* 积分榜：同一张表收紧字号/内边距，390 宽内完整显示 10 列 */
  .lg-page .lg-card table.lg-tbl:not(.lg-tbl-ov):not(.lg-gtbl) { font-size: 12px; }
  .lg-page .lg-card table.lg-tbl:not(.lg-tbl-ov):not(.lg-gtbl) th,
  .lg-page .lg-card table.lg-tbl:not(.lg-tbl-ov):not(.lg-gtbl) td { padding-left: 2px; padding-right: 2px; }
  .lg-page .lg-card table.lg-tbl:not(.lg-tbl-ov):not(.lg-gtbl) .c-team { min-width: 108px; }
  .lg-page .lg-card table.lg-tbl:not(.lg-tbl-ov):not(.lg-gtbl) .c-team a { gap: 4px; }
  .lg-page .lg-card table.lg-tbl:not(.lg-tbl-ov):not(.lg-gtbl) .c-team img { width: 18px; height: 18px; }
}

/* ---------- 比赛列表 · 时间选择框（FotMob 风格；按钮=全部/竞彩/其他） ---------- */
.ml-timebox { position: relative; max-width: 760px; margin: 2px 0 12px; background: #fff;
  border: 1px solid #ededed; border-radius: 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.03); }
.ml-timehead { display: flex; align-items: center; gap: 8px; padding: 14px 18px;
  border-bottom: 1px solid #f0f0f0; min-height: 66px; }
.ml-timenav { width: 34px; height: 34px; border-radius: 50%; background: #f3f3f3; color: #222;
  display: inline-flex; align-items: center; justify-content: center; flex: none; cursor: pointer; }
.ml-timenav:hover { background: #e9e9e9; }
.ml-timenav.disabled { opacity: .35; pointer-events: none; }
.ml-timenav svg { width: 18px; height: 18px; display: block; }
.ml-timepick { position: relative; flex: 1; text-align: center; min-width: 0; }
.ml-timelabel { list-style: none; display: inline-flex; align-items: center; gap: 8px;
  cursor: pointer; padding: 5px 12px; border-radius: 10px; font-size: 18px; font-weight: 700;
  color: #111; line-height: 1.4; user-select: none; }
.ml-timelabel::-webkit-details-marker { display: none; }
.ml-timelabel:hover { background: #f7f7f7; }
.ml-time-caret { font-size: 16px; line-height: 1; color: #222; transition: transform .15s; }
.ml-timepick[open] .ml-time-caret { transform: rotate(180deg); }
.ml-timemenu { position: absolute; left: 50%; top: calc(100% + 12px); transform: translateX(-50%);
  z-index: 140; width: 360px; max-width: calc(100vw - 44px); padding: 10px; background: #fff;
  border-radius: 16px; box-shadow: 0 12px 36px rgba(0,0,0,0.18), 0 0 0 1px rgba(0,0,0,0.03);
  display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 4px; text-align: center; }
.ml-timedate { display: flex; flex-direction: column; align-items: center; gap: 2px;
  padding: 8px 4px; border-radius: 10px; cursor: pointer; color: #222; font-size: 12px;
  line-height: 1.3; user-select: none; }
.ml-timedate b { font-size: 13px; font-variant-numeric: tabular-nums; }
.ml-timedate:hover { background: #f5f5f5; }
.ml-timeopts { display: flex; align-items: center; flex-wrap: wrap; gap: 10px; padding: 12px 18px 14px; }
.ml-timeopts .fp-opt { margin: 0; display: inline-flex; align-items: center; justify-content: center;
  gap: 7px; min-height: 38px; padding: 0 20px; border: 1px solid #ededed; border-radius: 999px;
  background: #fff; color: #222; font-size: 15px; font-weight: 600; white-space: nowrap;
  line-height: 1; cursor: pointer; }
.ml-timeopts .fp-opt:hover { background: #f7f7f7; border-color: #e3e3e3; color: #222; }
#ml-all:checked ~ .ml-timebox label[for="ml-all"],
#ml-jc:checked ~ .ml-timebox label[for="ml-jc"],
#ml-njc:checked ~ .ml-timebox label[for="ml-njc"] { background: #f5f5f5; border-color: #e6e6e6; }
#ml-all:checked ~ .ml-timebox label[for="ml-all"]::before,
#ml-jc:checked ~ .ml-timebox label[for="ml-jc"]::before,
#ml-njc:checked ~ .ml-timebox label[for="ml-njc"]::before { content: ""; width: 8px; height: 8px;
  border-radius: 50%; background: #8f8f8f; flex: none; }
@media (max-width: 640px) {
  .ml-timebox { max-width: none; margin: 2px 0 10px; border-radius: 16px; }
  .ml-timehead { padding: 12px 14px; min-height: 60px; }
  .ml-timenav { width: 32px; height: 32px; }
  .ml-timelabel { font-size: 17px; }
  .ml-timeopts { padding: 10px 14px 12px; gap: 8px; }
  .ml-timeopts .fp-opt { min-height: 36px; padding: 0 16px; font-size: 14px; }
}
/* 首页/归档首页：复用 .ml-timebox；中间日期沿用 .fm-day + .date-cal（自定义日历、dayfrag 切日 JS 不动） */
.ml-timebox .fm-day.ml-timelabel { flex: 0 1 auto; min-width: 0; padding: 5px 12px; gap: 8px;
  font-size: 18px; font-weight: 700; color: #111; background: transparent; }
.ml-timebox .fm-day.ml-timelabel:hover { background: #f7f7f7; }
.ml-timebox .ml-timenav.fm-arrow { width: 34px; height: 34px; }
.ml-timebox .ml-timenav.fm-arrow.disabled { opacity: .35; }
.fm-home .ml-timebox .fm-day.ml-timelabel { font-size: 18px; gap: 8px; }
#ml-jc:checked ~ .fm-list-body > .fm-xcard { display: none; }
#ml-njc:checked ~ .fm-list-body > .fm-match { display: none; }
@media (max-width: 640px) {
  .ml-timebox .ml-timenav.fm-arrow { width: 32px; height: 32px; }
  .fm-home .ml-timebox .fm-day.ml-timelabel { font-size: 17px; gap: 8px; }
}

/* 非竞彩分组行：时间/分钟/全场统一放右上角（对齐竞彩灰头），中间未开赛显示 VS、开赛/完赛显示比分 */
.fm-xrow { position: relative; display: grid; grid-template-columns: minmax(0, 1fr) 62px minmax(0, 1fr);
  align-items: center; gap: 9px; min-height: 0; padding: 28px 14px 12px; }
.fm-xrow .fm-side { min-width: 0; }
.fm-xrow .fm-xpill { position: absolute; top: 6px; right: 14px; width: auto; min-width: 0;
  padding: 2px 8px; font-size: 11px; line-height: 1.4; white-space: nowrap; }
.fm-xrow .fm-xpill.time { display: inline-flex; align-items: baseline; gap: 4px; padding: 0;
  border-radius: 0; background: transparent; color: #9f9f9f; font-size: 12.5px; font-weight: 600; }
.fm-xrow .fm-xpill.time small { font-size: 10.5px; font-weight: 500; color: #9f9f9f; }
.fm-xrow .fm-xpill.live { color: #fff; background: #dc2626; border-radius: 4px; font-size: 11px;
  font-weight: 700; padding: 2px 7px; }
.fm-xrow .fm-score { width: 62px; display: flex; align-items: center; justify-content: center; }
/* 非竞彩比分格式为「主 - 客」：红牌组中心须正对左右比分数字。按实测数字墨迹中心，
   主队约在 62px 比分框的 19.8px 处（32%），客队约在 42.8px 处（69%）。 */
.fm-xrow .fm-rc-side.home { left: 32%; }
.fm-xrow .fm-rc-side.away { left: 69%; }

/* 功能页统一标题（数据统计 / 赔率数据 / 指标筛选 / 趋势共振 / Elo 评级 / 联赛横比 / 策略回测等） */
main.wrap > h1.page-h1.page-h1-badge,
main .wrap > h1.page-h1.page-h1-badge { display: flex; align-items: center; font-weight: 800; font-size: 20px; letter-spacing: -0.015em;
  line-height: 1.3; gap: 10px; margin: 1.25rem 0 0.85rem; }
main.wrap > h1.page-h1:not(.page-h1-badge),
main .wrap > h1.page-h1:not(.page-h1-badge) { display: flex; align-items: center; gap: 8px; }
h1.page-h1.page-h1-badge .ph-text { display: inline-flex; align-items: center; line-height: 1; }
h1.page-h1.page-h1-badge .ph-badge { width: 32px; height: 32px; display: inline-flex;
  align-items: center; justify-content: center; flex: none; }
h1.page-h1.page-h1-badge .ph-badge svg { display: block; width: 32px; height: 32px;
  margin: 0; vertical-align: 0; }
@media (max-width: 480px) {
  main.wrap > h1.page-h1.page-h1-badge,
  main .wrap > h1.page-h1.page-h1-badge { font-size: 19px; gap: 9px; }
  h1.page-h1.page-h1-badge .ph-badge,
  h1.page-h1.page-h1-badge .ph-badge svg { width: 30px; height: 30px; }
}
/* 移动端首页日期框：透明 input[type=date] 只做数据载体，禁止接收指针/唤起系统日历，只保留自定义 fmcal 弹窗 */
.fm-day .date-cal { pointer-events: none; }
/* 竞彩灰头/非竞彩行统一开赛时间口径：次日场次在 HH:MM 前标 +1天 */
.fm-card-head .fm-card-time .fm-next-day { font-size: 10.5px; font-weight: 500; color: inherit; margin-right: 3px; }
"""


# 顶导图标：单色线性 SVG（stroke 随 currentColor），与搜索放大镜同风格。
# 刻意不用对方那套彩色 emoji——视觉更统一，也算"灵活替代"。
_ICON_ATTRS = (
    'viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"'
)
def _nav_menu_html(pre: str) -> str:
    # 展开菜单：头部问候 + 全部功能胶囊，下方 3 列徽章宫格（数据统计 + 功能页 12 项）。
    from . import nav_icons as NI
    head = (
        '<div class="nav-menu-head">'
        '<div class="nav-menu-greet"><strong>你的 Matlas</strong>'
        '<span>足球赛事量化图谱</span></div>'
        '</div>'
    )
    cells = []
    for _key, label, url, svg in NI.items():
        cells.append(
            f'<a class="nav-ci" href="{pre}{url}">'
            f'<span class="nav-ci-ico" aria-hidden="true">{svg}</span>'
            f'<span class="nav-ci-lbl">{C.esc(label)}</span></a>'
        )
    return head + '<div class="nav-menu-grid">' + "".join(cells) + "</div>"


def page_title(key: str, label: str) -> str:
    """功能页统一标题：与顶栏展开菜单同款彩色徽章图标 + 目标站式粗体标题。"""
    from . import nav_icons as NI
    return ('<h1 class="page-h1 page-h1-badge">'
            f'<span class="ph-badge" aria-hidden="true">{NI.badge(key, "-title")}</span>'
            f'<span class="ph-text">{C.esc(label)}</span></h1>')


ICON_SEARCH = (
    f'<svg {_ICON_ATTRS}>'
    '<circle cx="11" cy="11" r="7"></circle><line x1="21" y1="21" x2="16.2" y2="16.2"></line></svg>'
)
ICON_MENU = (
    '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" aria-hidden="true">'
    '<path d="M4 7h16M4 12h16M4 17h16"></path></svg>'
)
ICON_SPORTS = (  # 赛事：足球
    f'<svg {_ICON_ATTRS}><circle cx="12" cy="12" r="9"></circle>'
    '<path d="M12 7.2l4.6 3.3-1.8 5.4H9.2L7.4 10.5z"></path>'
    '<path d="M12 3v4.2M3.6 9.4l3.8 1.1M20.4 9.4l-3.8 1.1M8 20l1.2-4.1M16 20l-1.2-4.1"></path></svg>'
)
ICON_DATA = (  # 数据：柱状图
    f'<svg {_ICON_ATTRS}><path d="M5 20v-6M12 20V7M19 20v-9"></path>'
    '<path d="M3 20h18"></path></svg>'
)
ICON_FUNCT = (  # 功能：四宫格
    f'<svg {_ICON_ATTRS}><rect x="3" y="3" width="7.5" height="7.5" rx="1.5"></rect>'
    '<rect x="13.5" y="3" width="7.5" height="7.5" rx="1.5"></rect>'
    '<rect x="3" y="13.5" width="7.5" height="7.5" rx="1.5"></rect>'
    '<rect x="13.5" y="13.5" width="7.5" height="7.5" rx="1.5"></rect></svg>'
)
ICON_USER = (  # 我的：人形
    f'<svg {_ICON_ATTRS}><circle cx="12" cy="8" r="4"></circle>'
    '<path d="M4.5 21c0-3.9 3.4-6.2 7.5-6.2s7.5 2.3 7.5 6.2"></path></svg>'
)
ICON_TOP = (  # 回顶部：向上箭头
    f'<svg {_ICON_ATTRS}><path d="M12 19V5"></path><path d="M6 11l6-6 6 6"></path></svg>'
)
ICON_CALENDAR = (  # 日期
    f'<svg {_ICON_ATTRS}><rect x="3" y="4.5" width="18" height="17" rx="2"></rect>'
    '<path d="M8 2.5v4M16 2.5v4M3 10.5h18"></path></svg>'
)
ICON_FILTER = (  # 筛选：漏斗
    f'<svg {_ICON_ATTRS}><path d="M3 5h18l-7 8.5V19l-4 2.5v-8z"></path></svg>'
)
ICON_CHEV_L = (  # 前一天
    f'<svg {_ICON_ATTRS}><path d="M15 19l-7-7 7-7"></path></svg>'
)
ICON_CHEV_R = (  # 后一天
    f'<svg {_ICON_ATTRS}><path d="M9 5l7 7-7 7"></path></svg>'
)
ICON_TROPHY = (  # 赛事Top：奖杯
    f'<svg {_ICON_ATTRS}><path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"></path>'
    '<path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"></path><path d="M4 22h16"></path>'
    '<path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"></path>'
    '<path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"></path>'
    '<path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"></path></svg>'
)
ICON_SHIELD = (  # 球队Top：盾徽
    f'<svg {_ICON_ATTRS}><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>'
)
ICON_HOME = (  # 今日：房子
    f'<svg {_ICON_ATTRS}><path d="M3 9.5 12 3l9 6.5V20a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 20z"></path>'
    '<path d="M9.5 21.5v-8h5v8"></path></svg>'
)
ICON_STADIUM = (  # 场馆：体育场轮廓（对齐 FotMob 场馆卡图标）
    f'<svg {_ICON_ATTRS}><path d="M18 3H6a2 2 0 0 0-2 2v6a4 4 0 0 0 3 3.87V20a1 1 0 0 0 1 1h10a1 1 0 0 0 1-1v-5.13A4 4 0 0 0 20 11V5a2 2 0 0 0-2-2z"></path>'
    '<path d="M8 21v-5M16 21v-5M8 8h.01M12 8h.01M16 8h.01"></path></svg>'
)
ICON_ARCHIVE = (  # 归档：盒盖箱
    f'<svg {_ICON_ATTRS}><path d="M21 8v12a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V8"></path>'
    '<rect x="1.5" y="3" width="21" height="5" rx="1"></rect><path d="M10 12h4"></path></svg>'
)
ICON_DOC = (  # 索引：文件
    f'<svg {_ICON_ATTRS}><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>'
    '<path d="M14 2v6h6M9 13h6M9 17h6"></path></svg>'
)
ICON_CPU = (  # 机器可读：芯片
    f'<svg {_ICON_ATTRS}><rect x="4.5" y="4.5" width="15" height="15" rx="2"></rect>'
    '<rect x="9.5" y="9.5" width="5" height="5"></rect>'
    '<path d="M9.5 2v2.5M14.5 2v2.5M9.5 19.5V22M14.5 19.5V22M2 9.5h2.5M2 14.5h2.5M19.5 9.5H22M19.5 14.5H22"></path></svg>'
)
ICON_ACTIVITY = (  # 深度数据：心电折线
    f'<svg {_ICON_ATTRS}><path d="M22 12h-4l-3 9L9 3l-3 9H2"></path></svg>'
)
ICON_TARGET = (  # 方向：靶心
    f'<svg {_ICON_ATTRS}><circle cx="12" cy="12" r="9"></circle>'
    '<circle cx="12" cy="12" r="5"></circle><circle cx="12" cy="12" r="1.2"></circle></svg>'
)
ICON_HASH = (  # 比分：井号
    f'<svg {_ICON_ATTRS}><path d="M5 9h14M5 15h14M10 3 8 21M16 3l-2 18"></path></svg>'
)
ICON_TREND = (  # 半全场：趋势
    f'<svg {_ICON_ATTRS}><path d="M3 17l6-6 4 4 8-8"></path><path d="M15 7h6v6"></path></svg>'
)
ICON_CHECK = (  # 命中：对勾
    f'<svg {_ICON_ATTRS}><path d="M20 6 9 17l-5-5"></path></svg>'
)
ICON_CROSS = (  # 未中：叉
    f'<svg {_ICON_ATTRS}><path d="M18 6 6 18M6 6l12 12"></path></svg>'
)
ICON_RESONANCE = (  # 趋势共振：两条走势线交汇
    f'<svg {_ICON_ATTRS}><path d="M3 6l5 5 4-2 4 2 5-4"></path>'
    '<path d="M3 18l5-5 4 2 4-2 5 4"></path></svg>'
)
ICON_CALC = (  # 策略回测：计算器
    f'<svg {_ICON_ATTRS}><rect x="5" y="2.5" width="14" height="19" rx="2"></rect>'
    '<path d="M8.5 6.5h7"></path>'
    '<path d="M8.5 11.5h.01M12 11.5h.01M15.5 11.5h.01M8.5 15h.01M12 15h.01M15.5 15h.01M8.5 18.5h.01M12 18.5h.01M15.5 18.5h.01"></path></svg>'
)
ICON_WALLET = (  # 投注助手：钱包
    f'<svg {_ICON_ATTRS}><path d="M20 7H5a2 2 0 0 1-2-2 2 2 0 0 1 2-2h13v4"></path>'
    '<path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1V8a1 1 0 0 0-1-1"></path>'
    '<circle cx="16.5" cy="13.5" r="1.3"></circle></svg>'
)


def _write_style(cfg: Config) -> None:
    s = cfg.out_dir / "assets"
    s.mkdir(parents=True, exist_ok=True)
    write_text_safe(s / "style.css", _CSS.strip() + "\n")
    # Service Worker：球员头像/球衣图/队徽等图片走 cache-first，首次加载后
    # 后续刷新直接读浏览器缓存，不再每次重新请求（用户反馈「每次刷新都重新
    # 加载图标」）。HTML 走 network-first 保证赛果/数据更新能即时呈现。
    # 缓存版本随 CSS 版本号变化 → 部署后自动清理旧缓存。
    sw = """const VER = 'matlas-%s';
self.addEventListener('install', e => { self.skipWaiting(); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(
    keys.filter(k => k.startsWith('matlas-') && k !== VER).map(k => caches.delete(k))
  )).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  // 图片（本站队徽 + ESPN 外链球员图）：cache-first，命中直接返回，不再联网。
  const isImg = req.destination === 'image' ||
    /\\.(png|jpe?g|gif|webp|svg|woff2?)(\\?|$)/i.test(url.pathname) ||
    /stitcher\\.espn\\.com|a\\.espncdn\\.com/i.test(url.hostname);
  if (isImg) {
    e.respondWith(caches.open(VER).then(cache =>
      cache.match(req).then(hit => hit || fetch(req).then(res => {
        if (res && (res.ok || res.type === 'opaque')) cache.put(req, res.clone());
        return res;
      }).catch(() => hit))));
    return;
  }
  // HTML：network-first，离线回退缓存，保证内容更新与可用性兼顾。
  if (req.mode === 'navigate' || url.pathname.endsWith('.html')) {
    e.respondWith(fetch(req).then(res => {
      if (res && res.ok) caches.open(VER).then(c => c.put(req, res.clone()));
      return res;
    }).catch(() => caches.match(req)));
  }
});
""" % _CSS_VER
    write_text_safe(cfg.out_dir / "sw.js", sw)
    # PWA manifest：让站点可作为应用安装，图片缓存策略随 SW 生效。
    manifest = {
        "name": cfg.site_name,
        "short_name": cfg.site_name,
        "start_url": cfg.base_url.rstrip("/") + "/",
        "display": "standalone",
        "background_color": "#fafafa",
        "theme_color": "#2563eb",
        "icons": [{"src": f"assets/favicon.png?v={_FAV_VER}", "sizes": "any", "type": "image/png"}],
    }
    write_text_safe(cfg.out_dir / "manifest.webmanifest",
                    json.dumps(manifest, ensure_ascii=False))
    # 单文件站点版本清单：新页面/脚本发现远端版本变化后自动清缓存并带版本参数重载。
    write_text_safe(cfg.out_dir / "version.json",
                    json.dumps({"version": _CSS_VER, "built": int(time.time())}, separators=(",", ":")))


def _jsonld(blocks: list[dict[str, Any]]) -> str:
    if not blocks:
        return ""
    body = "\n".join(
        '<script type="application/ld+json">'
        + json.dumps(b, ensure_ascii=False, indent=None, separators=(",", ":"))
        + "</script>"
        for b in blocks
    )
    return body


# 实时数据接入：两个站点（CF Pages / GitHub Pages）共用同一套取数逻辑。
# 数据源三类，按 updated 取较新的一份：
#   ① 同域 data/live/<date>.json       两站各自构建产物的静态快照
#   ② CF /api/live                     边缘函数，KV 与快照取新，最实时
#   ③ GitHub Pages 静态（跨域）         ① ② 都拿不到时的兜底
# 页面资源全部走相对路径，因此同一份产物可直接挂在域名根或 /matlas/ 子路径。
# fetch 失败时静默保留静态内容，离线或接口挂掉不影响页面。
_LIVE_JS = """
// ===== 实时数据：多源择新 =====
window.LIVE_MODE = "remote";
(function () {
  // 隐藏 radio 换 tab 时浏览器会把焦点元素滚进视口（全局 smooth 更放大成"自动下滑"）。
  // 双保险：① input 固定钉在视口左上角，聚焦永不触发滚动；② mousedown 阻止聚焦。
  document.addEventListener("mousedown", function (e) {
    if (e.target.closest && e.target.closest(".hc-tabs label, .fp-opt")) e.preventDefault();
  }, true);
  if (window.LIVE_MODE === "off") return;
  var HOST = location.hostname;
  var LOCAL = HOST === "127.0.0.1" || HOST === "localhost";
  var ROOT = "__SITE_ROOT__";                                  // 站点根相对前缀，构建期注入
  var CF = LOCAL ? "" : "https://www.matlas.top";
  var GH = "https://jinbigbig.github.io/matlas";
  var ON_GH = HOST === "jinbigbig.github.io";
  function stamp() { return Date.now(); }
  // 源①：同域静态快照
  function staticUrl(date, light) {
    return ROOT + "data/live/" + (light ? "light-" : "") + date + ".json?v=" + stamp();
  }
  // 源②：CF 边缘接口（KV 优先，KV 落后时内部回落 CF 静态快照）
  function apiUrl(date, light) {
    return CF + "/api/live?date=" + date + (light ? "&light=1" : "") + "&v=" + stamp();
  }
  // 源③：GitHub Pages 静态（跨域，仅两源皆空时用）
  function ghUrl(date, light) {
    return GH + "/data/live/" + (light ? "light-" : "") + date + ".json?v=" + stamp();
  }
  // 实时请求：20 秒超时 + 全局并发上限 9（三源×多天）+ 页面隐藏时静默跳过。
  // 2026-11-29 实测 CF /api/live 在慢链路上要 13 秒才返回，原 8 秒会把有效数据全部取消。
  var _pending = 0, _PMAX = 9, _fail = 0;
  function getJson(u) {
    if (document.hidden || _pending >= _PMAX) return Promise.resolve(null);
    _pending++;
    var ctl = window.AbortController ? new AbortController() : null;
    var opt = { cache: "no-store" };
    if (ctl) opt.signal = ctl.signal;
    var timer = ctl ? setTimeout(function () { try { ctl.abort(); } catch (e) {} }, 20000) : null;
    function done() {
      if (timer) clearTimeout(timer);
      timer = null;
      _pending = Math.max(0, _pending - 1);
    }
    return fetch(u, opt)
      .then(function (r) { if (r.ok) { _fail = 0; } else { _fail++; } return r.ok ? r.json() : null; })
      .then(function (v) { done(); return v; }, function () { _fail++; done(); return null; });
  }
  // 多源择新：并发取同域静态与 CF 接口，按 updated 取较晚的一份。
  function pickNewest(list) {
    var best = null;
    for (var i = 0; i < list.length; i++) {
      var v = list[i];
      if (!v || !v.matches) continue;
      if (!best || String(v.updated || "") > String(best.updated || "")) best = v;
    }
    return best;
  }
  // 同一页面会话内记住已拿到的最新一份。CF 接口偶发超时时，
  // 不让落后的同域静态快照把页面上的新分钟覆盖回去。
  var _lastGood = {};
  function fetchLive(date, light) {
    var key = date + (light ? "|l" : "|f");
    var urls = [staticUrl(date, light)];
    if (!LOCAL) {
      urls.push(apiUrl(date, light));
      // CF 站把 GH 静态纳入并发择新：KV 挂掉时仍能读到唯一那份快照。
      // GH 站的 staticUrl 本身就是同域 GH 静态，无需重复跨域请求。
      if (!ON_GH) urls.push(ghUrl(date, light));
    }
    return Promise.all(urls.map(getJson)).then(function (list) {
      var best = pickNewest(list);
      var prev = _lastGood[key];
      if (best) {
        if (prev && String(best.updated || "") < String(prev.updated || "")) best = prev;
        else _lastGood[key] = best;
        _fail = 0;
        return best;
      }
      if (prev) return prev;
      return null;
    });
  }
  // 暴露给「我的」页等模块复用同一套多源择新取数
  window.liveGet = fetchLive;
  // 轮询节拍：首次延迟 1.5s 让首屏资源先加载；正常 60s 一次，连续失败 3 次后降到 5 分钟。
  function loop(fn) {
    function tick() {
      fn();
      setTimeout(tick, _fail >= 3 ? 300000 : 60000);
    }
    setTimeout(tick, 1500);
  }
  function nameHit(a, b) {
    a = (a || "").trim(); b = (b || "").trim();
    return a.length >= 2 && b.length >= 2 && (a.indexOf(b) >= 0 || b.indexOf(a) >= 0);
  }

  // 赔率页 / 投注页：全玩法赔率实时替换（页面暴露 window.updateOddsFull）
  if (typeof window.updateOddsFull === "function") {
    var ofDates = {}, ofCal = document.querySelector("#odds-dates, .nb-topbar .date-cal");
    var ofDate = (ofCal && ofCal.value) || "";
    if (ofDate) ofDates[ofDate] = 1;
    // 同时拉明天（在售盘口跨日），保证日历切换后也有数据
    var ofTomorrow = new Date(ofDate + "T00:00:00");
    if (!isNaN(ofTomorrow.getTime())) {
      ofTomorrow.setDate(ofTomorrow.getDate() + 1);
      var tStr = ofTomorrow.toISOString().slice(0, 10);
      if (tStr !== ofDate) ofDates[tStr] = 1;
    }
    function pollOddsFull() {
      var pending = Object.keys(ofDates).length;
      if (!pending) return;
      Object.keys(ofDates).forEach(function (d) {
        fetchLive(d, true).then(function (res) {
          pending--;
          if (!res || !res.matches) return;
          var map = {};
          res.matches.forEach(function (m) {
            if (m.odds_full) map[m.match_id] = m.odds_full;
          });
          if (Object.keys(map).length) window.updateOddsFull(map);
        });
      });
    }
    loop(pollOddsFull);
    return;
  }

  // 单场详情：比分 + 赔率曲线
  var card = document.querySelector("[data-live-match]");
  if (card) {
    var mid = card.getAttribute("data-live-match");
    var date = mid.slice(0, 10);
    function pollSingle() {
      fetchLive(date, false).then(function (d) {
        if (!d) return;
        var m = null, ms = d.matches || [];
        if (d.match && d.match.match_id === mid) m = d.match;
        else for (var i = 0; i < ms.length; i++) if (ms[i].match_id === mid) { m = ms[i]; break; }
        if (!m) return;
        var sc = card.querySelector("[data-live='score']");
        if (sc && m.score) {
          // 单场 hero 比分号：只更新文本，保留 .fm-mh-score-num 大字号与外层结构；
          // 同时把「未开赛/VS」换成真实赛果，并在有半场比分时补一行小字。
          if (sc.classList.contains("fm-mh-score-num")) {
            // React 单场页（.fmx-hero）比分是「1 - 2」带空格格式，实时快照是「1-2」：
            // 格式不一致会在水合前改写文本，触发 React #425 并重渲染、吞掉首次点击。
            // 这里按目标格式回写，旧站（.fm-h card）仍保持「1-2」原样。
            var isReactHero = !!sc.closest(".fmx-hero");
            sc.textContent = isReactHero ? String(m.score).replace(/\\s*-\\s*/g, " - ") : m.score;
            // 注意：不要用变量名 mid——外层 IIFE 已用 mid 存比赛 ID，var 提升会将其覆盖，
            // 导致 for 循环里 ms[i].match_id === mid 永远为假、实时数据被丢弃。
            var scoreMid = sc.parentNode;
            var ftEl = scoreMid && scoreMid.querySelector(".fm-mh-ft");
            if (ftEl && m.half) ftEl.textContent = "(" + m.half + ")";
          } else {
            var rcHtml = "";
            var rcEl = sc.querySelector(".fm-redcards");
            if (rcEl) rcHtml = rcEl.outerHTML;
            // 列表卡：一行比分 + 半场小字。
            sc.innerHTML = rcHtml + m.score + (m.half ? '<small class="fm-half">' + m.half + '</small>' : '');
          }
        }
        // 比赛结束逻辑：终场 / 进行中同步状态文案，并把实时状态交给 React 单场页切换标签。
        var stEl = card.querySelector(".fmx-score-status");
        if (stEl && m.status) {
          stEl.textContent = m.status === "已结束" ? "全场"
            : (m.status === "未开赛" ? "未开始"
              : (m.status === "进行中" && m.minute ? m.minute + " 进行中" : m.status));
        }
        try {
          var liveDetail = {
            matchId: mid, status: m.status || "", score: m.score || "",
            half: m.half || "", minute: m.minute || "", goals: m.goals || null,
            red_cards: m.red_cards || null, red_events: m.red_events || null
          };
          window.__fmLastLive = liveDetail;
          window.dispatchEvent(new CustomEvent("matlas:fm-live", { detail: liveDetail }));
        } catch (e) {}
        var tr = card.querySelector("[data-live='trend']");
        if (tr && m.trend_html) tr.outerHTML = m.trend_html;
        // 比赛开始（进行中 / 已结束）后放开「实况/阵容/技术统计」等赛中标签。
        var main = document.querySelector(".fm-match-main");
        if (main && main.getAttribute("data-stage") !== "done"
            && (m.status === "进行中" || m.status === "已结束")) {
          main.classList.add("stage-started");
          main.setAttribute("data-stage", "done");
        }
      });
    }
    // React 接管 header 后可能擦掉首次注入的比分：暴露给 HeaderSlot 在接管完成后
    // 立即重跑一次单场更新，避免要等下一个 60s 轮询才恢复实时比分/赛中标签。
    window.__livePollSingle = pollSingle;
    loop(pollSingle);
    return;
  }

  // 首页/归档/联赛/球队卡片：比分实时替换（data-live-card = match_id）
  if (document.querySelector("[data-live-card]") || document.querySelector("[data-fx-live]")) {
    function applyCard(c, m) {
      var sc = c.querySelector("[data-live='score']");
      if (sc && m.score) {
        // 保留比分上方的当场红牌方块（ESPN 赛后数据），实时替换只换比分数字。
        // 列表卡比分与队名同一行；半场比分收成同行小字，不再用 .sub 撑高整行。
        var rcHtml = "";
        var rcEl = sc.querySelector(".fm-redcards");
        var red = m.red_cards || {};
        var rh = Math.min(Math.max(Number(red.home) || 0, 0), 5);
        var ra = Math.min(Math.max(Number(red.away) || 0, 0), 5);
        if (rh || ra) {
          var bars = function (n) {
            var s = "";
            for (var k = 0; k < n; k++) s += '<i class="fm-rc-bar"></i>';
            return s;
          };
          rcHtml = '<span class="fm-redcards" title="当场红牌 主 ' + rh + ' · 客 ' + ra + '">'
            + '<span class="fm-rc-side home">' + bars(rh) + '</span>'
            + '<span class="fm-rc-side away">' + bars(ra) + '</span></span>';
        } else if (rcEl) rcHtml = rcEl.outerHTML;
        if (sc.classList.contains("mc-score")) {
          // 旧式 match-card：保留大号 .main 与下方 .sub 半场结构，不能拍平成一行。
          sc.innerHTML = rcHtml + '<div class="main">' + String(m.score).replace(/\\s*-\\s*/g, "-") + '</div>'
            + (m.half ? '<div class="sub">' + m.half + '</div>' : '');
        } else {
          sc.innerHTML = rcHtml + m.score
            + (m.half ? '<small class="fm-half">' + m.half + '</small>' : '');
        }
      }
      // 命中印章：终场才盖（与静态页同一份口径）；接口给的 result 优先，
      // 缺失时按比分现算。进行中比赛纵有比分也不盖，避免误导。
      var stampShown = false;
      var R = (m.status === "已结束") ? (m.result || null) : null;
      var st = c.querySelector("[data-live='stamp']");
      if (st && R && typeof R.direction_hit === "boolean") {
        st.className = "prediction-stamp " + (R.direction_hit ? "stamp-red" : "stamp-black");
        st.textContent = R.direction_hit ? "✔" : "✘";
        st.hidden = false;
        stampShown = true;
      } else if (st && m.status === "已结束" && m.score) {
        var want = { "主胜": "H", "平": "D", "客胜": "A" }[st.getAttribute("data-pick")];
        var g = String(m.score).match(/(\\d+)\\s*[-:：]\\s*(\\d+)/);
        if (want && g) {
          var gf = Number(g[1]) > Number(g[2]) ? "H" : (Number(g[1]) < Number(g[2]) ? "A" : "D");
          var hit = want === gf;
          st.className = "prediction-stamp " + (hit ? "stamp-red" : "stamp-black");
          st.textContent = hit ? "✔" : "✘";
          st.hidden = false;
          stampShown = true;
        }
      }
      // 状态徽章：进行中显示分钟数；已结束不再标「已结束」——右上角 ✔/✘ 印章已经说明结果，
      // 只有算不出印章（无预测/无比分）时才退回显示状态兜底。
      // 未开赛不显示徽章：直接露出静态开赛时间（fm-state），对齐 FotMob 与用户口径。
      var badge = c.querySelector("[data-live='status']");
      if (badge && m.status) {
        var live = m.status === "进行中";
        var pending = ["未开赛", "待开赛", "未开始", ""].indexOf(m.status) >= 0;
        if (live) {
          badge.textContent = m.minute ? m.minute + "'" : "进行中";
          badge.className = "mc-live live";
          badge.hidden = false;
        } else if (m.status === "已结束") {
          // 已结束不显示任何状态字样：比分即结果，印章说明命中。
          badge.hidden = true;
        } else {
          // 未开赛/未知状态：隐藏徽章，静态开赛时间照常显示
          badge.hidden = true;
        }
      }
      // 右上角开赛时间：已结束/进行中不再显示静态开赛时间；未开赛恢复显示。
      var timeEl = c.querySelector("[data-fm-state]");
      if (timeEl) {
        var hideKick = m.status === "进行中" || m.status === "已结束";
        timeEl.hidden = hideKick;
      }
      // 逐项标记：接口给了该维度的判定就直接用，未给才按实际赛果现算。
      if (m.status === "已结束" && m.score) {
        var g = String(m.score).match(/(\\d+)\\s*[-:：]\\s*(\\d+)/);
        if (g) {
          var gh = Number(g[1]), ga = Number(g[2]);
          var side = function (a, b) { return a > b ? "主" : (a < b ? "客" : "平"); };
          var fullSide = side(gh, ga);
          var hgm = String(m.half || "").match(/(\\d+)\\s*[-:：]\\s*(\\d+)/);
          var kinds = ["方向", "比分", "进球", "半全场"];
          var rkMap = { "方向": "direction_hit", "比分": "score_hit", "进球": "goals_hit", "半全场": "htft_hit" };
          [].slice.call(c.querySelectorAll(".mc-tags .mc-tag")).forEach(function (t) {
            var kind = t.getAttribute("title") || "";
            if (kinds.indexOf(kind) < 0) return;
            var label = "";
            [].slice.call(t.childNodes).forEach(function (n) {
              if (n.nodeType === 3) label += n.nodeValue;
            });
            label = label.trim();
            if (!label) return;
            var ok = null;
            var rk = rkMap[kind];
            if (R && rk && typeof R[rk] === "boolean") ok = R[rk];
            else if (kind === "方向") {
              ok = ({ "主胜": "主", "平": "平", "客胜": "客" })[label] === fullSide;
            } else if (kind === "比分") {
              ok = label.replace(/\\s/g, "").replace(/:/g, "-") === gh + "-" + ga;
            } else if (kind === "进球") {
              ok = label.replace(/\\s/g, "") === (gh + ga) + "球";
            } else if (hgm) {
              var w = label.split("/");
              ok = w.length === 2 && w[0].trim() === side(Number(hgm[1]), Number(hgm[2])) && w[1].trim() === fullSide;
            }
            if (ok === null) return;
            t.className = "mc-tag " + (ok ? "hit" : "miss");
            var old = t.querySelector(".tag-state");
            if (old) t.removeChild(old);
            var sp = document.createElement("span");
            sp.className = "tag-state";
            sp.innerHTML = ok ? __ICON_CHECK__ : __ICON_CROSS__;
            t.appendChild(sp);
          });
        }
      }
    }
    function applyXRow(row, m) {
      var pill = row.querySelector("[data-fx='pill']");
      var sc = row.querySelector("[data-fx='score']");
      var kick = row.getAttribute("data-fx-kick") || "";
      var nextDay = row.getAttribute("data-fx-next") === "1";
      if (pill && m.status) {
        if (m.status === "进行中") {
          pill.textContent = m.minute || "进行中";
          pill.className = "fm-xpill live";
        } else if (m.status === "已结束") {
          pill.textContent = "全场";
          pill.className = "fm-xpill";
        } else if (m.status === "已取消" || m.status === "已延期") {
          pill.textContent = "延期";
          pill.className = "fm-xpill";
        } else {
          // 与竞彩一致：未开赛时右上角显示开赛时间（跨日保留 +1天 小字）。
          pill.innerHTML = (nextDay ? "<small>+1天</small>" : "") + (m.time || kick);
          pill.className = "fm-xpill time";
        }
      }
      if (sc) {
        var rcElX = sc.querySelector(".fm-redcards");
        var redX = m.red_cards || null;
        var rcHtmlX = "";
        if (redX) {
          var rhX = Math.min(Math.max(Number(redX.home) || 0, 0), 5);
          var raX = Math.min(Math.max(Number(redX.away) || 0, 0), 5);
          if (rhX || raX) {
            var barsX = function (n) {
              var s = "";
              for (var k = 0; k < n; k++) s += '<i class="fm-rc-bar"></i>';
              return s;
            };
            rcHtmlX = '<span class="fm-redcards" title="当场红牌 主 ' + rhX + ' · 客 ' + raX + '">'
              + '<span class="fm-rc-side home">' + barsX(rhX) + '</span>'
              + '<span class="fm-rc-side away">' + barsX(raX) + '</span></span>';
          }
        } else if (rcElX) {
          rcHtmlX = rcElX.outerHTML;
        }
        if (m.score && (m.status === "进行中" || m.status === "已结束")) {
          sc.innerHTML = rcHtmlX + String(m.score).replace(/\\s*-\\s*/g, " - ");
        } else if (m.status && m.status !== "进行中" && m.status !== "已结束") {
          sc.innerHTML = rcHtmlX + "VS";
        }
      }
    }
    function pollCards() {
      // 每次轮询重新收集卡片：首页原地切日后 .fm-home 整块被替换，旧引用已失效。
      var cardDates = {}, fxDates = {};
      [].slice.call(document.querySelectorAll("[data-live-card]")).forEach(function (c) {
        var mid = c.getAttribute("data-live-card") || "";
        var d = mid.slice(0, 10);
        if (d.length === 10) (cardDates[d] = cardDates[d] || []).push(c);
      });
      [].slice.call(document.querySelectorAll("[data-fx-live]")).forEach(function (r) {
        var d = r.getAttribute("data-fx-date") || "";
        if (d.length === 10) (fxDates[d] = fxDates[d] || []).push(r);
      });
      var allDates = {};
      Object.keys(cardDates).forEach(function (d) { allDates[d] = 1; });
      Object.keys(fxDates).forEach(function (d) { allDates[d] = 1; });
      Object.keys(allDates).forEach(function (d) {
        fetchLive(d, true).then(function (res) {
          if (!res || !res.matches) return;
          var map = {};
          res.matches.forEach(function (m) { map[m.match_id] = m; });
          (cardDates[d] || []).forEach(function (c) {
            var m = map[c.getAttribute("data-live-card")];
            if (m) applyCard(c, m);
          });
          (fxDates[d] || []).forEach(function (r) {
            var m = map[r.getAttribute("data-fx-live")];
            if (m) applyXRow(r, m);
          });
        });
      });
    }
    window.__livePollCards = pollCards;
    loop(pollCards);
    return;
  }

  // 比赛列表：按日期聚合，比分 / 状态替换；已结算行不动。
  var rows = [].slice.call(document.querySelectorAll("[data-live-row]"));
  if (!rows.length) return;
  var byDate = {};
  rows.forEach(function (row) {
    var st = row.querySelector(".ml-st");
    if (st && (st.classList.contains("win") || st.classList.contains("lose"))) return;
    var d = row.getAttribute("data-live-date");
    if (d) (byDate[d] = byDate[d] || []).push(row);
  });
  function findMatch(list, row) {
    var key = row.getAttribute("data-live-row") || "";
    for (var i = 0; i < list.length; i++) if (list[i].match_id === key) return list[i];
    var h = row.getAttribute("data-live-home");
    var a = row.getAttribute("data-live-away");
    if (h && a) for (var j = 0; j < list.length; j++)
      if (nameHit(list[j].home, h) && nameHit(list[j].away, a)) return list[j];
    return null;
  }
  function pollDate(date, group) {
    fetchLive(date, true).then(function (d) {
      if (!d || !d.matches) return;
      group.forEach(function (row) {
        var m = findMatch(d.matches, row);
        if (!m) return;
        var v = row.querySelector(".ml-v");
        if (v && m.score) v.textContent = m.score;
        var st = row.querySelector(".ml-st");
        // 进行中优先显示比赛分钟（比「进行中」更短，不会撑破状态列）
        if (st && m.status) st.textContent = m.minute ? m.minute + "'" : m.status;
      });
    });
  }
  function visibleDay() {
    var secs = document.querySelectorAll(".ml-sec[data-day]");
    for (var i = 0; i < secs.length; i++) {
      if (secs[i].offsetParent !== null) return secs[i].getAttribute("data-day");
    }
    return "";
  }
  function pollList() {
    // 当前显示的日期优先刷新（原来按 DOM 顺序轮转，今天排第 7 要等 6 分钟才轮到）
    var d = visibleDay();
    if (d && byDate[d]) { pollDate(d, byDate[d]); return; }
    var ds = Object.keys(byDate);
    if (!ds.length) return;
    pollDate(ds[0], byDate[ds[0]]);
  }
  // 切换日期立即拉该日期，不等下一轮
  [].slice.call(document.querySelectorAll('input[name="mlday"]')).forEach(function (inp) {
    inp.addEventListener("change", function () {
      if (!inp.checked) return;
      var d = inp.id.slice(4);
      if (byDate[d]) pollDate(d, byDate[d]);
    });
  });
    loop(pollList);
})();
"""

# 顶部栏实时联想搜索：异步加载 search_index.json（站点根），分类联想，Ctrl+K 聚焦。
# 保留 search.html 作为完整检索兜底。
_SEARCH_JS = """
(function () {
  var ROOT = "__SITE_ROOT__";
  var inp = document.getElementById("nav-q");
  var panel = document.getElementById("nav-search-panel");
  if (!inp || !panel) return;
  var body = document.getElementById("nsp-body");
  var idx = null, cat = "all", loading = false;

  function load(cb) {
    if (idx) { cb(); return; }
    if (loading) return;
    loading = true;
    var u = ROOT + "search_index.json?v=" + Date.now();
    fetch(u).then(function (r) { return r.json(); })
      .then(function (d) { idx = d || {teams:[],leagues:[],matches:[]}; loading = false; cb(); })
      .catch(function () { idx = {teams:[],leagues:[],matches:[]}; loading = false; cb(); });
  }
  function row(item, sub, score) {
    var ic = item.ic
      ? '<img src="' + ROOT + item.ic + '" alt="" loading="lazy">'
      : '<span class="nsp-item-ph">' + (item.n || "?").slice(0, 1) + "</span>";
    return '<a class="nsp-item" href="' + ROOT + item.u + '">' + ic
      + '<span class="nsp-main"><b>' + item.n + "</b>"
      + (sub ? "<small>" + sub + "</small>" : "") + "</span>"
      + (score ? '<span class="nsp-score">' + score + "</span>" : "") + "</a>";
  }
  function render() {
    if (!idx) return;
    var q = (inp.value || "").trim().toLowerCase();
    var groups = [];
    var groupsDef = [
      ["teams", "球队", idx.teams || []],
      ["leagues", "联赛", idx.leagues || []],
      ["matches", "比赛", idx.matches || []]
    ];
    if (!q) {
      // 无输入：显示最近比赛（前 6）
      var recent = (idx.matches || []).slice(0, 6);
      if (recent.length) {
        groups.push('<div class="nsp-group">最近比赛</div>'
          + recent.map(function (m) {
              return row({n: m.h + " vs " + m.a, u: m.u, ic: ""}, m.d + " · " + m.lg);
            }).join(""));
      }
    } else {
      groupsDef.forEach(function (g) {
        if (cat !== "all" && cat !== g[0]) return;
        var key = g[0] === "matches" ? null : "n";
        var hit = (g[2] || []).filter(function (x) {
          if (g[0] === "matches") {
            return (x.h + " " + x.a + " " + x.lg).toLowerCase().indexOf(q) !== -1;
          }
          if ((x.n || "").toLowerCase().indexOf(q) !== -1) return true;
          return g[0] === "teams" && Array.isArray(x.aliases)
            && x.aliases.some(function (al) {{ return String(al).toLowerCase().indexOf(q) !== -1; }});
        }).slice(0, 8);
        if (!hit.length) return;
        var rows = hit.map(function (x) {
          if (g[0] === "matches") {
            return row({n: x.h + " vs " + x.a, u: x.u, ic: ""}, x.d + " · " + x.lg);
          }
          return row(x, "");
        });
        groups.push('<div class="nsp-group">' + g[1] + "</div>" + rows.join(""));
      });
    }
    body.innerHTML = groups.join("") || '<div class="nsp-empty">没有匹配结果</div>';
  }
  function open() { load(render); panel.hidden = false; }
  function close() { panel.hidden = true; }

  inp.addEventListener("focus", open);
  inp.addEventListener("input", function () { load(render); });
  inp.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { close(); inp.blur(); }
    if (e.key === "Enter") {
      e.preventDefault();
      var first = body.querySelector(".nsp-item");
      if (first) location.href = first.href;
      else location.href = ROOT + "search.html?q=" + encodeURIComponent(inp.value);
    }
  });
  document.querySelectorAll(".nsp-tab").forEach(function (b) {
    b.addEventListener("mousedown", function (e) { e.preventDefault(); });
    b.addEventListener("click", function () {
      document.querySelectorAll(".nsp-tab").forEach(function (x) { x.classList.remove("active"); });
      b.classList.add("active");
      cat = b.getAttribute("data-cat");
      render();
    });
  });
  document.addEventListener("click", function (e) {
    if (!e.target.closest(".nav-search-form")) close();
  });
  document.addEventListener("keydown", function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault(); inp.focus(); inp.select(); open();
    }
  });

  // All leagues 原位展开面板：输入筛选联赛
  var flt = document.getElementById("fm-all-filter");
  if (flt) {
    flt.addEventListener("input", function () {
      var q = (flt.value || "").trim().toLowerCase();
      document.querySelectorAll(".fm-all-country").forEach(function (c) {
        var country = c.getAttribute("data-country") || "";
        var zh = c.getAttribute("data-zh") || "";
        var countryHit = !q || country.indexOf(q) >= 0 || zh.indexOf(q) >= 0;
        var anyLg = false;
        c.querySelectorAll(".fm-all-lg-item").forEach(function (a) {
          var name = a.getAttribute("data-lg-name") || "";
          var hit = countryHit || (!q || name.indexOf(q) >= 0);
          a.style.display = hit ? "" : "none";
          if (hit) anyLg = true;
        });
        var empty = c.querySelector(".fm-all-empty");
        if (empty) empty.style.display = (!q || countryHit) ? "" : "none";
        c.style.display = (anyLg || (empty && (!q || countryHit))) ? "" : "none";
        // 有筛选词且命中时自动展开该国家
        if (q && anyLg) {
          var t = c.querySelector(".fm-all-c-toggle");
          if (t) t.checked = true;
        }
      });
    });
  }

  // 日期条：点任意处打开 FotMob 风格自定义日历（样式全可控，替代浏览器原生日历）。
  // 透明 input[type=date] 仍保留作为数据载体与无障碍回退。
  // 用事件委托（而非逐节点绑定）：日期原地 AJAX 切页后 .fm-day 会被替换，委托仍生效。
  document.addEventListener("click", function (e) {
    var bar = e.target.closest(".fm-day");
    if (!bar) return;
    var inp = bar.querySelector("input.date-cal");
    if (!inp) return;
    e.preventDefault();
    fmcalOpen(inp);
  });
  // 其它页面的普通 .date-cal（赔率/bets 等）也统一用自定义日历。
  document.addEventListener("click", function (e) {
    var c = e.target.closest("input.date-cal");
    if (!c || c.closest(".fm-day")) return;
    e.preventDefault();
    fmcalOpen(c);
  });
})();

/* ---------- FotMob 风格自定义日历 ---------- */
var _fmcalMask = null, _fmcalInput = null, _fmcalView = null, _fmcalDates = [];
var FMCAL_MON = ["1月","2月","3月","4月","5月","6月",
  "7月","8月","9月","10月","11月","12月"];
var FMCAL_DOW = ["日","一","二","三","四","五","六"];
function fmcalEnsure() {
  if (_fmcalMask) return _fmcalMask;
  var mask = document.createElement("div");
  mask.className = "fmcal-mask";
  mask.innerHTML = '<div class="fmcal" role="dialog" aria-label="选择日期">'
    + '<div class="fmcal-head">'
      + '<button type="button" class="fmcal-nav" data-step="-1" aria-label="上个月">‹</button>'
      + '<div class="fmcal-title"></div>'
      + '<button type="button" class="fmcal-nav" data-step="1" aria-label="下个月">›</button>'
    + '</div>'
    + '<div class="fmcal-dow">' + FMCAL_DOW.map(function(d){return '<span>'+d+'</span>';}).join('') + '</div>'
    + '<div class="fmcal-grid"></div>'
    + '<div class="fmcal-foot"><button type="button" class="fmcal-today">今天</button></div>'
  + '</div>';
  document.body.appendChild(mask);
  _fmcalMask = mask;
  mask.addEventListener("click", function (e) {
    if (e.target === mask) { mask.classList.remove("open"); return; }
    var nav = e.target.closest(".fmcal-nav");
    if (nav && !nav.disabled) {
      _fmcalView.setMonth(_fmcalView.getMonth() + parseInt(nav.getAttribute("data-step"), 10));
      fmcalPaint();
      return;
    }
    if (e.target.closest(".fmcal-today")) {
      var d = new Date();
      var t = d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");
      fmcalPick(t);
      return;
    }
    var cell = e.target.closest(".fmcal-cell");
    if (cell && !cell.disabled && !cell.classList.contains("muted")) {
      fmcalPick(cell.getAttribute("data-date"));
    }
  });
  // ESC 关闭日历弹窗（只绑定一次；日历全生命周期复用同一个 mask）
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && mask.classList.contains("open")) {
      mask.classList.remove("open");
      e.preventDefault();
    }
  });
  return mask;
}
function fmcalTodayStr() { var d=new Date(); return d.getFullYear()+-+String(d.getMonth()+1).padStart(2,0)+-+String(d.getDate()).padStart(2,0); }
function fmcalOpen(inp) {
  _fmcalInput = inp;
  var dattr = inp.getAttribute("data-dates");
  _fmcalDates = dattr ? JSON.parse(dattr) : [];
  var v = inp.value || fmcalTodayStr();
  var p = v.split("-");
  _fmcalView = new Date(parseInt(p[0]), parseInt(p[1])-1, 1);
  fmcalEnsure();
  fmcalPaint();
  _fmcalMask.classList.add("open");
}
function fmcalPick(dateStr) {
  if (!_fmcalInput) return;
  _fmcalInput.value = dateStr;
  _fmcalInput.dispatchEvent(new Event("change", { bubbles: true }));
  if (_fmcalMask) _fmcalMask.classList.remove("open");
}
function fmcalPaint() {
  var y = _fmcalView.getFullYear(), m = _fmcalView.getMonth();
  _fmcalMask.querySelector(".fmcal-title").textContent = y + "年" + FMCAL_MON[m];
  var lo = _fmcalInput && _fmcalInput.min ? _fmcalInput.min : null;
  var hi = _fmcalInput && _fmcalInput.max ? _fmcalInput.max : null;
  var sel = _fmcalInput ? _fmcalInput.value : "";
  var today = fmcalTodayStr();
  var first = new Date(y, m, 1).getDay();
  var days = new Date(y, m+1, 0).getDate();
  var html = "";
  for (var i = 0; i < first; i++) html += '<button type="button" class="fmcal-cell muted" disabled></button>';
  for (var d = 1; d <= days; d++) {
    var ds = y+"-"+String(m+1).padStart(2,"0")+"-"+String(d).padStart(2,"0");
    var disabled = (lo && ds < lo) || (hi && ds > hi);
    var cls = "fmcal-cell";
    if (ds === sel) cls += " sel";
    else if (ds === today) cls += " today";
    var dot = _fmcalDates.indexOf(ds) >= 0 ? '<span class="fmcal-dot"></span>' : "";
    html += '<button type="button" class="'+cls+'" data-date="'+ds+'"'
      + (disabled ? ' disabled' : '') + '>'+d+dot+'</button>';
  }
  _fmcalMask.querySelector(".fmcal-grid").innerHTML = html;
}
"""

# 比赛势头图：按需加载本地 recharts，在浏览器渲染出与目标站一致的 DOM
# （g.recharts-layer.recharts-area / path.recharts-curve.recharts-area-area ...）。
# __PREFIX__ 由 page() 替换为相对路径前缀；vendor 由 SW 缓存，不重复加载。
_CHART_JS = r"""
(function () {
  var PREFIX = '__PREFIX__';
  var V = PREFIX + 'assets/vendor/';
  var files = ['react.production.min.js', 'prop-types.min.js',
               'react-dom.production.min.js', 'Recharts.js'];
  var loading = false, pending = [];
  function loadScript(src, done) {
    var s = document.createElement('script');
    s.src = src; s.async = false;
    s.onload = done; s.onerror = done;
    document.head.appendChild(s);
  }
  function loadAll(i, cb) {
    if (i >= files.length) { cb(); return; }
    loadScript(V + files[i], function () { loadAll(i + 1, cb); });
  }
  function withVendor(cb) {
    if (window.React && window.ReactDOM && window.Recharts) { cb(); return; }
    pending.push(cb);
    if (!loading) {
      loading = true;
      loadAll(0, function () {
        var q = pending.slice(); pending = [];
        q.forEach(function (f) { f(); });
      });
    }
  }
  // 幂等渲染入口：Next.js 迁移桥 hydration 后再次调用，渲染 React 接管后重新注入的容器。
  window.__renderMomentumCharts = function () {
    withVendor(function () {
      var hosts = [].slice.call(document.querySelectorAll('.mm-chart'));
      if (!hosts.length) return;
      var React = window.React, R = window.Recharts, el = React.createElement;
      hosts.forEach(function (host) {
        if (host.getAttribute('data-mm-rendered') === '1') return;
        // 容器在隐藏 tab 内时宽度为 0，ResponsiveContainer 无法计算宽高会画出空图。
        // 此时不渲染也不打标记，留待用户切到实况 tab（容器可见）后重试。
        if (host.getBoundingClientRect().width <= 0) return;
        var raw;
      try { raw = JSON.parse(host.getAttribute('data-mm') || '{}'); }
      catch (e) { return; }
      // 目标站真实算法（chunk 13202 权威源码）：a=[{minute:0,value:0}, ...data, {minute:90.75,value:r}]
      // 曲线 type=et[curveType]，默认 curveType=Bezier（= d3 curveBasis → recharts type="basis"）。
      // 关键：FotMob 不做滑动平均，平滑完全来自 basis 样条本身；之前加 W=5 平均反而偏离 1:1。
      var rawData = (raw.data || []).map(function (p) {
        return { minute: Number(p[0]) || 0, value: Number(p[1]) || 0 };
      });
      // 统一以 (0,0) 起、(90.75,0) 收，且分钟严格单调（原始末点可能 90.8>90.75，
      // 直接追加会 backward → 右侧出现竖直截断线）。仅取中段点，两端补零收敛。
      var data = [{ minute: 0, value: 0 }]
        .concat(rawData.filter(function (d) { return d.minute > 0 && d.minute < 90.75; }))
        .concat([{ minute: 90.75, value: 0 }]);
      var marks = raw.marks || [];
      var hName = raw.home || '主队', aName = raw.away || '客队';
      // 目标站队色（取自球队真实 color 字段，随 payload 传入；回退深蓝/橙）
      var HC = raw.hc || '#1e3a6d', AC = raw.ac || '#f59e0b';
      // 渐变 offset：max / (max - min) —— 目标站 splitColor 算法
      var vals = data.map(function (d) { return d.value; }).filter(function (v) { return typeof v === 'number'; });
      var mx = Math.max.apply(null, vals), mn = Math.min.apply(null, vals);
      var split = (mx - mn) ? mx / (mx - mn) : 0.5;
      // 目标站 X 轴刻度（对照 FotMob chunk 13202 z()/U()）：[0, 45.5|45, 90.75]
      // 文案用中文「半场」「全场」（目标站 t("halftime_short")/t("fulltime_short")），
      // 轴从左到右为 0' → 半场 → 全场，不再反转。
      var hasHalftimePlus = data.some(function (d) { return d.minute === 45.5; });
      var breakMinutes = [0, hasHalftimePlus ? 45.5 : 45, 90.75];
      var axisTick = function (v) {
        if (v === 45 || v === 45.5) return '\u534a\u573a';       // 半场
        if (v === 90 || v === 90.75) return '\u5168\u573a';      // 全场
        return v % 1 !== 0 ? Math.floor(v) + "+" + "'" : v + "'";
      };
      // 事件图标：目标站只标进球（含乌龙球），固定在绘图区顶部。
      // 两个都是足球图标：乌龙球用红色足球，普通进球用黑色足球。
      // 分钟/类型/比分/球员/头像全部来自真实事件 marks，不做硬编码。
      var MarkerGlyph = function (props) {
        var xa = props.xAxisMap, ya = props.yAxisMap;
        if (!xa || !ya) return null;
        var xk = Object.keys(xa)[0], yk = Object.keys(ya)[0];
        if (!xk || !yk) return null;
        var xs = xa[xk].scale;
        return el('g', { className: 'mm-marks' }, marks.filter(function (mk) {
          return mk && (mk.kind === 'goal' || mk.kind === 'own');
        }).map(function (mk) {
          var px = xs(mk.m);
          if (typeof px !== 'number') return null;
          var own = mk.kind === 'own';
          var col = own ? '#e03131' : '#2b2b2b';
          var py = 16;
          return el('g', { key: 'mk' + mk.m + mk.kind, transform: 'translate(' + px + ',' + py + ')' },
            el('circle', { r: 8, fill: '#fff', stroke: col, strokeWidth: 2 }),
            el('path', { d: 'M0-3.1l2.2 1.6-.8 2.6h-2.8l-.8-2.6z', fill: col }));
        }));
      };
      // 目标站交互：onMouseMove 记录 cursorMinute，ReferenceLine + 圆点十字线
      var cursor = { minute: null, redraw: null };
      var Crosshair = function (props) {
        var cm = cursor.minute;
        if (cm == null) return null;
        var xa = props.xAxisMap, ya = props.yAxisMap;
        if (!xa || !ya) return null;
        var xs = xa[Object.keys(xa)[0]].scale, ys = ya[Object.keys(ya)[0]].scale;
        var pt = data.filter(function (d) { return d.minute === cm; })[0];
        var py = pt && typeof pt.value === 'number' ? ys(pt.value) : ys(0);
        return el('g', { className: 'mm-crosshair' },
          el('line', { x1: xs(cm), x2: xs(cm), y1: 0, y2: props.height || 160,
            stroke: '#9aa0a8', strokeWidth: 1.5 }),
          el('circle', { cx: xs(cm), cy: py, r: 4,
            fill: (pt && pt.value >= 0) ? HC : AC, fillOpacity: .5, stroke: '#fff', strokeWidth: 1 }));
      };
      // Interactive 把 ResponsiveContainer 注入的宽高透传给 AreaChart
      var Interactive = function (p) {
        var tick = window.React.useState(0);
        cursor.redraw = function () { tick[1](tick[0] ? 0 : 1); };
        // 目标站交互：悬停时在 X 轴追加当前分钟刻度（如 59'），与十字线对齐。
        var xticks = breakMinutes.slice();
        if (cursor.minute != null) {
          var cm = Math.round(cursor.minute);
          if (!xticks.some(function (v) { return Math.abs(v - cm) < 0.6; })) xticks.push(cm);
        }
        return el(R.AreaChart, {
          width: p.width, height: p.height, data: data,
          // 对齐 FotMob 宽扁比例：收窄上下留白、压缩左右边距让绘图区更宽
          margin: { top: 16, right: 6, bottom: 14, left: 6 }, tabIndex: -1,
          onMouseMove: function (e) {
            cursor.minute = (e && e.activeLabel != null) ? Number(e.activeLabel) : null;
            cursor.redraw();
          },
          onMouseLeave: function () {
            cursor.minute = null;
            cursor.redraw();
          }
        },
          el('defs', { key: 'defs' },
            el('linearGradient', { id: 'splitColor', x1: '0', y1: '0', x2: '0', y2: '1' },
              el('stop', { offset: split, stopColor: HC, stopOpacity: 1 }),
              el('stop', { offset: split, stopColor: AC, stopOpacity: 1 }))),
          // 目标站（FotMob）势头图几乎无水平网格线，去掉 CartesianGrid 以贴合其干净观感
          // 半场竖线：目标站是极淡的点状虚线，弱化（原粗灰虚线为差异点）
          el(R.ReferenceLine, { key: 'brk-ht', x: breakMinutes[1], stroke: '#d3d8de',
            strokeWidth: 1, strokeDasharray: '2 5', ifOverflow: 'extendDomain' }),
          el(R.XAxis, { key: 'x', dataKey: 'minute', type: 'number', domain: [0, 90.75],
            ticks: xticks, tickFormatter: axisTick, interval: 0,
            tickLine: false, axisLine: false, tick: { fontSize: 12, fill: '#5f6368' }, height: 22 }),
          el(R.YAxis, { key: 'y', hide: true, domain: [-100, 100] }),
          el(R.Tooltip, { key: 'tip', content: function () { return null; },
            cursor: { stroke: 'transparent' }, wrapperStyle: { outline: 'none', pointerEvents: 'none' },
            isAnimationActive: false }),
          el(R.ReferenceLine, { key: 'r0', y: 0, stroke: '#e3e3e3', strokeWidth: 1 }),
          // 与目标站一致：curveType=Bezier → recharts type="basis"（原始数据直接喂，不平滑）
          el(R.Area, { key: 'm', type: 'basis', dataKey: 'value', stroke: 'url(#splitColor)',
            fill: 'url(#splitColor)', fillOpacity: 0.9, activeDot: false,
            isAnimationActive: false, dot: false }),
          // 目标站进球/乌龙球图标固定在绘图区顶部
          el(R.Customized, { key: 'marks', component: MarkerGlyph }),
          el(R.Customized, { key: 'cross', component: Crosshair })
        );
      };
      var chart = el(R.ResponsiveContainer, { width: '100%', height: '100%' }, el(Interactive));
      try {
        window.ReactDOM.createRoot(host).render(chart);
        host.setAttribute('data-mm-rendered', '1');
        // 事件 tooltip：悬停到进球图标所在分钟，显示类型/比分/球员/头像。
        var parent = host.parentNode;
        var tip = parent.querySelector('.mm-event-tip');
        if (!tip) { tip = document.createElement('div'); tip.className = 'mm-event-tip'; parent.appendChild(tip); }
        var hideTip = function () { tip.style.display = 'none'; };
        host.addEventListener('mouseleave', hideTip);
        host.addEventListener('mousemove', function (ev) {
          var rect = host.getBoundingClientRect();
          if (!rect.width) return;
          var rel = ev.clientX - rect.left;
          var minute = Math.round(Math.max(0, Math.min(90.75, (rel - 15) / (rect.width - 30) * 90.75)));
          var hit = null;
          for (var i = 0; i < marks.length; i++) {
            if (marks[i] && Math.abs(Number(marks[i].m) - minute) < 0.8) { hit = marks[i]; break; }
          }
          if (!hit) { hideTip(); return; }
          tip.textContent = '';
          if (hit.img) {
            var im = document.createElement('img');
            im.src = hit.img; im.alt = '';
            im.onerror = function () { this.style.display = 'none'; };
            tip.appendChild(im);
          }
          var box = document.createElement('div');
          var b = document.createElement('b'); b.textContent = hit.title || '';
          var nm = document.createElement('span'); nm.textContent = hit.player || '';
          box.appendChild(b); box.appendChild(document.createElement('br')); box.appendChild(nm);
          tip.appendChild(box);
          var px = 15 + (rect.width - 30) * Number(hit.m) / 90.75;
          tip.style.left = Math.max(4, Math.min(rect.width - 210, px - 90)) + 'px';
          tip.style.top = '18px';
          tip.style.display = 'flex';
        });
      } catch (e) {}
    });
    });
  };
  // 一级 tab 是纯 CSS radio 切换：切到实况 pane 时容器由隐藏变可见，
  // 主动重试渲染（此时 getBoundingClientRect().width > 0，图表才会真正画出）。
  document.addEventListener('change', function (e) {
    var t = e.target;
    if (t && t.tagName === 'INPUT' && t.type === 'radio') window.__renderMomentumCharts();
  });
  window.__renderMomentumCharts();
})();
"""


def page(
    cfg: Config,
    *,
    title: str,
    description: str,
    body: str,
    canonical: str,
    jsonld: list[dict[str, Any]] | None = None,
    depth: int = 0,
    head: str | None = None,
) -> str:
    """页面外壳。

    `depth` 用于算相对前缀：站点可能挂在域名子路径下（/matlas/），
    用相对路径比绝对 URL 更稳 —— 本地 file:// 预览同样能加载样式。
    canonical / og 仍输出绝对 URL 供搜索引擎识别。
    """
    _write_style(cfg)
    base = cfg.base_url.rstrip("/")
    pre = "../" * depth
    home = pre or "./"
    head_title = head or (
        title if title.endswith(cfg.site_name) else f"{title} - {cfg.site_name}"
    )
    return f"""<!DOCTYPE html>
<html lang="{cfg.language}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{C.esc(head_title)}</title>
<meta name="description" content="{C.esc(description)}">
<link rel="icon" type="image/png" href="{pre}assets/favicon.png?v={_FAV_VER}">
<link rel="apple-touch-icon" href="{pre}assets/favicon.png?v={_FAV_VER}">
<link rel="canonical" href="{C.esc(canonical)}">
<link rel="stylesheet" href="{pre}assets/style.css?v={_CSS_VER}">
<link rel="manifest" href="{pre}manifest.webmanifest">
<meta property="og:type" content="article">
<meta property="og:title" content="{C.esc(head_title)}">
<meta property="og:description" content="{C.esc(description)}">
<meta name="robots" content="index,follow">
{_jsonld(jsonld or [])}
</head>
<body>
<header class="site"><div class="wrap">
  <a class="brand" href="{home}"><span class="brand-mark">M</span>{C.esc(cfg.site_name)}</a>
  <div class="nav-tools">
    <div class="nav-search-form" role="search">
      {ICON_SEARCH}
      <input class="nav-search-input" id="nav-q" type="text" placeholder="Search"
             aria-label="搜索" autocomplete="off" spellcheck="false">
      <span class="nav-kbd" aria-hidden="true">Ctrl K</span>
      <div class="nav-search-panel" id="nav-search-panel" hidden>
        <div class="nsp-tabs">
          <button type="button" class="nsp-tab active" data-cat="all">全部</button>
          <button type="button" class="nsp-tab" data-cat="teams">球队</button>
          <button type="button" class="nsp-tab" data-cat="leagues">联赛</button>
          <button type="button" class="nsp-tab" data-cat="matches">比赛</button>
        </div>
        <div class="nsp-body" id="nsp-body"></div>
        <a class="nsp-all" href="{pre}search.html">查看全部搜索结果 →</a>
      </div>
    </div>
    <input type="checkbox" id="nav-menu-toggle" class="nav-menu-toggle" aria-label="菜单">
    <label for="nav-menu-toggle" class="nav-menu-btn" aria-label="菜单" title="菜单">{ICON_MENU}</label>
    <label for="nav-menu-toggle" class="nav-menu-mask" aria-hidden="true"></label>
    <nav class="site">{_nav_menu_html(pre)}</nav>
  </div>
</div></header>
<main class="wrap">
{body}
</main>
<footer class="site"><div class="wrap">
  <p>{C.esc(cfg.site_name)} · {C.esc(cfg.site_tagline)}</p>
</div></footer>
<a class="back-top" id="back-top" href="#" aria-label="回顶部">{ICON_TOP}</a>
<script>
// 注册 Service Worker：球员头像/队徽等图片 cache-first，刷新不再重复请求；
// 失败不影响站点（本地 file:// 或不支持时静默跳过）。
if ("serviceWorker" in navigator && location.protocol.indexOf("http") === 0) {{
  window.addEventListener("load", function () {{
    navigator.serviceWorker.register("{pre}sw.js").catch(function () {{}});
  }});
}}
// 历史错误域名/旧路径兜底：此前部分标签页被保存成 jimbigbig.github.io，
// 且旧版跳转拼出 /days/matches/<id>.html（正确为 /matches/<id>.html）。
// 页面一旦加载就自动纠正，避免点开收藏链接落到 GitHub Pages 404。
(function () {{
  try {{
    var host = location.hostname.toLowerCase();
    var path = location.pathname;
    var fixed = false;
    if (host === "jimbigbig.github.io") {{ host = "jinbigbig.github.io"; fixed = true; }}
    var m = path.match(/^(.*?\\/)?days\\/matches\\/([^/]+\\.html)$/);
    if (m) {{ path = (m[1] || "/") + "matches/" + m[2]; fixed = true; }}
    if (fixed) {{
      location.replace(location.protocol + "//" + host + path + location.search + location.hash);
      return;
    }}
    // 已加载的正常页面里若仍有旧链接，统一修正（含浏览器缓存的旧 HTML）。
    document.addEventListener("click", function (e) {{
      var a = e.target.closest("a[href]");
      if (!a) return;
      var href = a.getAttribute("href") || "";
      if (href.indexOf("jimbigbig.github.io") >= 0) {{
        a.setAttribute("href", href.replace(/jimbigbig\\.github\\.io/g, "jinbigbig.github.io"));
      }}
      var mm = href.match(/^(.*?\\/)?days\\/matches\\/([^/]+\\.html)$/);
      if (mm) {{
        a.setAttribute("href", (mm[1] || "/") + "matches/" + mm[2]);
      }}
    }}, true);
  }} catch (e) {{}}
}})();
(function () {{
  var btn = document.getElementById("back-top");
  if (!btn) return;
  var sync = function () {{
    btn.classList.toggle("show", window.scrollY > 480);
  }};
  window.addEventListener("scroll", sync, {{ passive: true }});
  btn.addEventListener("click", function (e) {{
    e.preventDefault();
    window.scrollTo({{ top: 0, behavior: "smooth" }});
  }});
  sync();
}})();
// data-goto 事件委托：联赛/球队内链在整卡 <a> 内部（HTML 不允许嵌套 a），
// 点击时阻止整卡默认跳转，改跳联赛/球队专题页。
document.addEventListener("click", function (e) {{
  var t = e.target.closest("[data-goto]");
  if (!t) return;
  e.preventDefault();
  e.stopPropagation();
  window.location.href = t.getAttribute("data-goto");
}});
// 阵容筛选按钮：切换球员徽章显示值（评分/转会价值/年龄/国家/Fantasy数据）
document.addEventListener("click", function (e) {{
  var b = e.target.closest(".mf-filters button[data-mf-filter]");
  if (!b) return;
  var wrap = b.closest(".mf-wrap"); if (!wrap) return;
  var key = b.getAttribute("data-mf-filter");
  b.parentNode.querySelectorAll("button[data-mf-filter]").forEach(function (x) {{
    x.classList.toggle("on", x === b);
  }});
  wrap.querySelectorAll(".md-fv").forEach(function (el) {{
    el.style.display = el.getAttribute("data-fv") === key ? "inline-flex" : "none";
  }});
}});
// 技术统计半场筛选：隐藏/显示带 data-period 的射门点
document.addEventListener("click", function (e) {{
  var b = e.target.closest(".ts-filters button[data-ts]");
  if (!b) return;
  var card = b.closest(".md-stats-wrap") || b.closest(".panel") || document;
  var per = b.getAttribute("data-ts");
  b.parentNode.querySelectorAll("button[data-ts]").forEach(function (x) {{
    x.classList.toggle("on", x === b);
  }});
  card.querySelectorAll(".ts-shot[data-period]").forEach(function (c) {{
    c.style.display = (per === "all" || c.getAttribute("data-period") === per) ? "" : "none";
  }});
}});
// 球员详情弹窗（FotMob 1:1）：点阵容球员/替补打开浮层，左右箭头切换。
// 评分/年龄/国家/逐球员统计来自 FotMob 数据源（data-p JSON），无源显示「—」。
(function () {{
  var players = [], cur = 0;
  function P(v) {{ return v === undefined || v === null || v === "" ? "—" : String(v); }}
  function money(v) {{
    var n = Number(v); if (!n) return "—";
    if (n >= 1e6) return "€" + (n/1e6).toFixed(1) + "M";
    if (n >= 1e3) return "€" + Math.round(n/1e3) + "K";
    return "€" + Math.round(n);
  }}
  function fill(p) {{
    var box = document.querySelector(".pdl-box"); if (!box) return;
    var set = function (id, val) {{ var el = box.querySelector("#" + id); if (el) el.textContent = P(val); }};
    set("pdl-name", p.name); set("pdl-pos", p.rating != null ? P(p.rating) : "—");
    set("pdl-country", p.country); set("pdl-age", p.age);
    var img = box.querySelector("#pdl-img");
    if (img) {{ if (p.img) img.src = p.img; else img.removeAttribute("src"); }}
    var hl = box.querySelector("#pdl-hl");
    if (hl) hl.textContent = p.mv ? ("身价 " + money(p.mv) + " · 逐项数据来自 FotMob") : "逐项数据来自 FotMob";
    var box2 = box.querySelector("#pdl-stats");
    if (box2) {{
      var g = p.stats || [];
      if (!g.length) {{
        box2.innerHTML = '<div class="pdl-row"><span>暂无该项数据</span><b>—</b></div>';
      }} else {{
        box2.innerHTML = g.map(function (grp) {{
          var rows = Object.keys(grp.rows || {{}}).map(function (k) {{
            var v = grp.rows[k];
            var val = (v && typeof v === "object" && "v" in v) ? v.v : v;
            if (v && v.total) val = val + "/" + v.total;
            return '<div class="pdl-row"><span>' + k + '</span><b>' + val + '</b></div>';
          }}).join("");
          return '<div class="pdl-subhd">' + grp.title + '</div>' + rows;
        }}).join("");
      }}
    }}
  }}
  function show(idx) {{
    var mask = document.getElementById("pdl-mask");
    if (!mask || !players.length) return;
    cur = (idx + players.length) % players.length;
    fill(players[cur]);
    mask.classList.add("open");
  }}
  function hide() {{
    var mask = document.getElementById("pdl-mask");
    if (mask) mask.classList.remove("open");
  }}
  document.addEventListener("click", function (e) {{
    var pl = e.target.closest(".mf-player, .mf-bench-row");
    if (pl) {{
      var nodes = Array.prototype.slice.call(document.querySelectorAll(".mf-player, .mf-bench-row"));
      players = nodes.map(function (n) {{
        var raw = n.getAttribute("data-p");
        if (raw) {{ try {{ return JSON.parse(raw); }} catch (err) {{}} }}
        return {{ name: (n.querySelector(".md-nm, .mf-bench-nm b") || {{}}).textContent || "—", img: "" }};
      }});
      var idx = nodes.indexOf(pl);
      e.preventDefault(); e.stopPropagation();
      show(idx >= 0 ? idx : 0);
      return;
    }}
    var nav = e.target.closest(".pdl-nav");
    if (nav) {{ e.stopPropagation(); show(cur + parseInt(nav.getAttribute("data-d") || "0", 10)); return; }}
    if (e.target.closest(".pdl-close") || e.target.id === "pdl-mask") {{ hide(); }}
  }});
  document.addEventListener("keydown", function (e) {{ if (e.key === "Escape") hide(); }});
}})();
// 日历日期选择（input[type=date]）：无数据的日期自动吸附到最近的有数据日期
function snapDate(arr, v) {{
  if (arr.indexOf(v) >= 0) return v;
  var prev = null, next = null;
  arr.forEach(function (d) {{
    if (d < v && (prev === null || d > prev)) prev = d;
    if (d > v && (next === null || d < next)) next = d;
  }});
  return prev || next || v;
}}
// 日期原地切换：不整页跳转、不改标签标题。始终留在首页（根路径），
// 取目标日期的 .fm-home 整块替换当前页同名容器，地址栏只保留首页 + ?date=YYYY-MM-DD。
// 归档页仍沿用原来的 /days/<date>/ 地址；只有首页用根路径 query 记录当前所选日期。
// 日期页缓存：优先拉轻量片段 data/dayfrag/<date>.html（仅 .fm-home 整块，约 8KB gzip），
// 片段缺失时回退整页 HTML。同一日期只发一次请求；预取并发 3、只取消排队不中断在途请求，
// 当前日期前后各两天预取完成后，翻日/选日期直接命中缓存。
var fmDayCache = {{}};
var fmDayPending = {{}};
var fmPrefetchQ = [];
var fmPrefetchBusy = 0;
var fmPrefetchTimer = null;
var fmJumpSeq = 0;
function fmDateFromHref(href) {{
  var m = (href || "").match(/days\\/(\\d{{4}}-\\d{{2}}-\\d{{2}})/);
  return m ? m[1] : "";
}}
function fmHomeUrl(dateStr) {{
  var nb = window.__SITE_BASE__;
  if (typeof nb === "string") return nb.replace(/\\/$/, "") + "/?date=" + dateStr;
  var p = location.pathname;
  var di = p.indexOf("/days/");
  p = di >= 0 ? p.slice(0, di + 1) : p.replace(/[^/]*$/, "");
  return p + "?date=" + dateStr;
}}
function fmDayUrls(dateStr, pre) {{
  var nb = window.__SITE_BASE__;
  if (typeof nb === "string") {{
    return {{ frag: nb + "/data/dayfrag/" + dateStr + ".html?v={_CSS_VER}",
             full: nb + "/days/" + dateStr + "/" }};
  }}
  return {{ frag: (pre || "") + "data/dayfrag/" + dateStr + ".html?v={_CSS_VER}",
           full: (pre || "") + "days/" + dateStr + ".html" }};
}}
function fmFetchDay(dateStr, pre) {{
  if (fmDayCache[dateStr]) return Promise.resolve(fmDayCache[dateStr]);
  if (fmDayPending[dateStr]) return fmDayPending[dateStr];
  var u = fmDayUrls(dateStr, pre);
  var p = fetch(u.frag, {{ cache: "no-cache" }}).then(function (r) {{
    if (r.ok) return r.text();
    return fetch(u.full, {{ cache: "no-cache" }}).then(function (r2) {{
      return r2.ok ? r2.text() : null;
    }});
  }}).then(function (t) {{
    delete fmDayPending[dateStr];
    if (t) fmDayCache[dateStr] = t;
    return t;
  }}, function (err) {{
    delete fmDayPending[dateStr];
    throw err;
  }});
  fmDayPending[dateStr] = p;
  return p;
}}
function fmCancelQueued() {{
  fmPrefetchQ = [];
  if (fmPrefetchTimer) {{ clearTimeout(fmPrefetchTimer); fmPrefetchTimer = null; }}
}}
function fmScheduleNext(ms) {{
  if (!fmPrefetchTimer && fmPrefetchQ.length) fmPrefetchTimer = setTimeout(fmPrefetchRun, ms);
}}
function fmPrefetchRun() {{
  fmPrefetchTimer = null;
  while (fmPrefetchBusy < 3 && fmPrefetchQ.length) {{
    var job = fmPrefetchQ.shift();
    if (fmDayCache[job.d] || fmDayPending[job.d]) continue;
    fmPrefetchBusy++;
    (function (d, pre) {{
      fmFetchDay(d, pre).then(function () {{
        fmPrefetchBusy = Math.max(0, fmPrefetchBusy - 1);
        fmScheduleNext(40);
      }}, function () {{
        fmPrefetchBusy = Math.max(0, fmPrefetchBusy - 1);
        fmScheduleNext(200);
      }});
    }})(job.d, job.pre);
  }}
}}
function fmPrefetchAround(dateStr, pre) {{
  fmCancelQueued();
  var dates = null;
  var cal = document.querySelector(".date-cal");
  try {{ dates = cal ? JSON.parse(cal.getAttribute("data-dates") || "null") : null; }} catch (e) {{}}
  var list = [];
  if (dates && dates.length && dateStr) {{
    var i = dates.indexOf(dateStr);
    if (i >= 0) {{
      [1, -1, 2, -2].forEach(function (k) {{
        var d = dates[i + k];
        if (d) list.push(d);
      }});
    }}
  }}
  if (!list.length) {{
    [].slice.call(document.querySelectorAll(".fm-arrow[href], .v4-day-arrow[href]")).forEach(function (a) {{
      var d = fmDateFromHref(a.getAttribute("href"));
      if (d && d !== dateStr) list.push(d);
    }});
  }}
  list.forEach(function (d) {{
    if (fmDayCache[d] || fmDayPending[d]) return;
    for (var k = 0; k < fmPrefetchQ.length; k++) if (fmPrefetchQ[k].d === d) return;
    fmPrefetchQ.push({{ d: d, pre: pre || "" }});
  }});
  fmScheduleNext(300);
}}
function fmPrefetchCurrent() {{
  var cal = document.querySelector(".date-cal");
  var cur = cal ? cal.value : "";
  var a0 = document.querySelector(".fm-arrow[href], .v4-day-arrow[href]");
  var pre = "";
  if (a0 && (a0.getAttribute("href") || "").indexOf("../") === 0) pre = "../";
  if (cur) fmPrefetchAround(cur, pre);
}}
if (document.readyState === "complete") setTimeout(fmPrefetchCurrent, 500);
else window.addEventListener("load", function () {{ setTimeout(fmPrefetchCurrent, 500); }});
function fmBuildNextNode(html) {{
  var next = null;
  var s = (html || "").replace(/^\\s+/, "");
  if (s.indexOf("<div") === 0) {{
    var tpl = document.createElement("template");
    tpl.innerHTML = s;
    next = tpl.content.querySelector(".fm-home");
    if (next) return next;
  }}
  var doc = new DOMParser().parseFromString(html, "text/html");
  return doc.querySelector(".fm-home");
}}
function fmJumpToDate(dateStr, pre, fromChange) {{  
  // 用 location.pathname 判断站点形态（此 script 块内没有 ROOT 变量）：
  // GH Pages 挂在 /matlas/ 子路径下，页面是 clean URL（无 .html），归档页形如
  // /matlas/days/<date>/；Python 源站 / CF 站则是 /days/<date>.html。
  // 两种形态分别拼 URL，同一份脚本在两站都能原地切日，不再落到 404。
  var url = fmDayUrls(dateStr, pre).full;
  var onHome = !/\\/days\\//.test(location.pathname);
  var targetUrl = onHome ? fmHomeUrl(dateStr) : url;
  var cur = document.querySelector(".fm-home");
  if (!cur) {{ window.location.href = targetUrl; return; }}
  var seq = ++fmJumpSeq;
  var finished = false;
  // 选中后立刻反馈：标题/日历先切到目标日，旧赛程淡出并锁定，避免慢网络时仍像“今天”。
  var titleEl = cur.querySelector(".ml-time-title");
  if (titleEl) {{
    try {{
      var dp = dateStr.split("-");
      var dd = new Date(Date.UTC(Number(dp[0]), Number(dp[1]) - 1, Number(dp[2]), 12));
      var wd = ["周日", "周一", "周二", "周三", "周四", "周五", "周六"][dd.getUTCDay()];
      titleEl.textContent = wd + " " + dp[1] + "-" + dp[2];
    }} catch (e) {{}}
  }}
  var cals = cur.querySelectorAll(".date-cal");
  for (var ci = 0; ci < cals.length; ci++) cals[ci].value = dateStr;
  cur.setAttribute("aria-busy", "true");
  cur.style.transition = "opacity .12s ease";
  cur.style.opacity = "0.42";
  cur.style.pointerEvents = "none";
  try {{
    var early = window.history.state;
    var ens = (early && typeof early === "object") ? Object.assign({{}}, early) : {{}};
    ens.__NA = true;
    history.replaceState(ens, "", targetUrl);
  }} catch (e) {{}}
  // 慢网兜底：3.2秒仍未拿到片段就直接整页进入该日归档，绝不停在旧日数据上。
  var jumpTimer = setTimeout(function () {{
    if (!finished && seq === fmJumpSeq) {{ finished = true; window.location.href = url; }}
  }}, 3200);
  var oldFav = document.getElementById("fm-fav-filter");
  var favOn = !!(oldFav && oldFav.getAttribute("aria-pressed") === "true");
  // 只取消排队中的预取，在途请求继续完成并落缓存（下次切到该日直接命中）
  fmCancelQueued();
  fmFetchDay(dateStr, pre).then(function (html) {{
      if (finished || seq !== fmJumpSeq) return;
      if (!html) {{ finished = true; clearTimeout(jumpTimer); window.location.href = url; return; }}
      finished = true; clearTimeout(jumpTimer);
      var cur2 = document.querySelector(".fm-home");
      if (!cur2) {{ window.location.href = url; return; }}
      var next = fmBuildNextNode(html);
      if (!next) {{ window.location.href = url; return; }}
      cur2.replaceWith(document.importNode(next, true));
      // 首页地址栏只更新根路径的同页 query（不进入 /days/ 归档页），document.title 保持不变。
      // 保留原 state 并标记 __NA：跳过 Next 路由补丁的整树重渲染。
      try {{
        var st = window.history.state;
        var ns = (st && typeof st === "object") ? Object.assign({{}}, st) : {{}};
        ns.__NA = true;
        history.replaceState(ns, "", targetUrl);
      }} catch (e) {{}}
      // 重跑替换后需要的初始化（均为幂等或事件委托）。
      var newFav = document.getElementById("fm-fav-filter");
      if (newFav) newFav.setAttribute("aria-pressed", favOn ? "true" : "false");
      if (window.initFmStars) window.initFmStars();
      if (window.applyFavFilter) window.applyFavFilter();
      if (window.injectStars) window.injectStars();
      if (window.syncFmListFollow) window.syncFmListFollow();
      window.dispatchEvent(new Event("matlas-star"));
      if (window.__livePollCards) {{ try {{ window.__livePollCards(); }} catch (e) {{}} }}
      window.scrollTo({{ top: 0, behavior: "auto" }});
      // 新的一天继续预取它的相邻日（稍等片刻，让首屏图片先加载）
      setTimeout(function () {{ if (seq === fmJumpSeq) fmPrefetchAround(dateStr, pre); }}, 300);
    }})
    .catch(function () {{
      if (!finished && seq === fmJumpSeq) {{ finished = true; clearTimeout(jumpTimer); window.location.href = url; }}
    }});
}}
// 前后翻日箭头：拦截为原地切换（首页 .fm-arrow / 归档页 .v4-day-arrow 都是 <a href=days/...>）。
document.addEventListener("click", function (e) {{
  var a = e.target.closest(".fm-arrow, .v4-day-arrow");
  if (!a || !a.getAttribute("href")) return;
  var m = a.getAttribute("href").match(/days\\/(\\d{{4}}-\\d{{2}}-\\d{{2}})(?:\\.html)?/);
  if (!m) return;
  e.preventDefault();
  var pre = a.getAttribute("href").indexOf("../") === 0 ? "../" : "";
  fmJumpToDate(m[1], pre, false);
}});
document.addEventListener("change", function (e) {{
  var c = e.target.closest(".date-cal");
  if (!c || !c.value) return;
  var dattr = c.getAttribute("data-dates");
  if (!dattr) return;
  var dates = JSON.parse(dattr);
  var t = snapDate(dates, c.value);
  c.value = t;
  var mode = c.getAttribute("data-mode");
  if (mode === "jump") {{
    fmJumpToDate(t, c.getAttribute("data-pre") || "", true);
  }} else if (mode === "ai") {{
    var r = document.getElementById("aid-" + dates.indexOf(t));
    if (r) r.checked = true;
    aiSyncArrows();
  }} else if (mode === "odds") {{
    if (window.renderOddsDay) window.renderOddsDay(t);
  }}
  // mode === "bets"：仅存值，点「加载比赛」时读取
}});
// 首页根路径的 ?date= 可直接回到所选的首页日期（仍由首页容器原地切日，不渲染 /days/ 页面）。
(function fmInitDateFromQuery() {{
  if (/\\/days\\//.test(location.pathname)) return;
  var m = (location.search || "").match(/[?&]date=(\\d{{4}}-\\d{{2}}-\\d{{2}})/);
  if (!m) return;
  var cal = document.querySelector(".fm-home .date-cal");
  if (!cal || cal.value === m[1]) return;
  var dates = null;
  try {{ dates = JSON.parse(cal.getAttribute("data-dates") || "null"); }} catch (e) {{}}
  if (dates && dates.indexOf(m[1]) < 0) return;
  setTimeout(function () {{ fmJumpToDate(m[1], cal.getAttribute("data-pre") || "", true); }}, 30);
}})();
// AI 预测卡 ‹› 箭头：基于隐藏 radio 序号步进，内容显隐仍走纯 CSS 规则
function aiSyncArrows() {{
  var radios = document.querySelectorAll('#ai-pred-card input[name="aid"]');
  if (!radios.length) return;
  var cur = -1;
  radios.forEach(function (r, i) {{ if (r.checked) cur = i; }});
  document.querySelectorAll("[data-aid-step]").forEach(function (a) {{
    var i = cur + parseInt(a.getAttribute("data-aid-step"), 10);
    a.classList.toggle("off", i < 0 || i >= radios.length);
  }});
}}
document.addEventListener("click", function (e) {{
  var a = e.target.closest("[data-aid-step]");
  if (!a) return;
  e.preventDefault();
  var radios = document.querySelectorAll('#ai-pred-card input[name="aid"]');
  var cur = -1;
  radios.forEach(function (r, i) {{ if (r.checked) cur = i; }});
  var i = cur + parseInt(a.getAttribute("data-aid-step"), 10);
  if (i >= 0 && i < radios.length) radios[i].checked = true;
  aiSyncArrows();
}});
document.addEventListener("change", function (e) {{
  if (e.target && e.target.name === "aid") aiSyncArrows();
}});
aiSyncArrows();
// 赔率走势图交互：悬停出竖线与数值浮层；图例点击切换系列显隐。
// 事件委托到 document，实时接口整块替换面板后无需重绑。
var trLast = null;
function trCleanup(svg) {{
  if (!svg || !svg._tr) return;
  svg._tr.line.style.display = "none";
  svg._tr.tip.hidden = true;
  svg.querySelectorAll(".tr-dot.tr-on").forEach(function (el) {{ el.classList.remove("tr-on"); }});
}}
function trInit(svg) {{
  var pts;
  try {{ pts = JSON.parse(svg.getAttribute("data-pts")); }} catch (e) {{ pts = null; }}
  if (!pts || !pts.length) return null;
  var NS = "http://www.w3.org/2000/svg";
  var vb = svg.viewBox.baseVal;
  var padL = 48, padR = 46, padT = 18, padB = 30;
  var st = {{
    pts: pts, padL: padL, iw: vb.width - padL - padR, w: vb.width, h: vb.height
  }};
  var line = document.createElementNS(NS, "line");
  line.setAttribute("y1", padT);
  line.setAttribute("y2", vb.height - padB);
  line.setAttribute("stroke", "#94a3b8");
  line.setAttribute("stroke-width", "1");
  line.setAttribute("stroke-dasharray", "3 3");
  line.style.display = "none";
  svg.appendChild(line);
  var tip = document.createElement("div");
  tip.className = "tr-tip";
  tip.hidden = true;
  var wrap = svg.parentElement;
  if (getComputedStyle(wrap).position === "static") wrap.style.position = "relative";
  wrap.appendChild(tip);
  st.line = line;
  st.tip = tip;
  svg._tr = st;
  return st;
}}
document.addEventListener("mousemove", function (e) {{
  var svg = e.target.closest ? e.target.closest("svg.trend[data-pts]") : null;
  if (trLast && trLast !== svg) {{ trCleanup(trLast); trLast = null; }}
  if (!svg) return;
  trLast = svg;
  var st = svg._tr || trInit(svg);
  if (!st) return;
  var r = svg.getBoundingClientRect();
  if (!r.width) return;
  var n = st.pts.length;
  var rx = (e.clientX - r.left) / r.width * st.w;
  var t = n > 1 ? (rx - st.padL) / st.iw * (n - 1) : 0;
  var i = Math.max(0, Math.min(n - 1, Math.round(t)));
  var px = st.padL + (n > 1 ? st.iw * i / (n - 1) : st.iw / 2);
  st.line.setAttribute("x1", px);
  st.line.setAttribute("x2", px);
  st.line.style.display = "";
  svg.querySelectorAll(".tr-dot").forEach(function (el) {{
    el.classList.toggle("tr-on", el.getAttribute("data-i") === String(i));
  }});
  var p = st.pts[i];
  var rows = ["<b>" + p.label + "</b>"];
  [["home", "主胜", "#2563eb"], ["draw", "平", "#f59e0b"], ["away", "客胜", "#dc2626"], ["hcp", "让球", "#9ca3af"]].forEach(function (it) {{
    var v = p[it[0]];
    if (v === null || v === undefined) return;
    var txt = it[0] === "hcp" ? (v > 0 ? "+" + v : String(v)) : v.toFixed(2);
    rows.push("<span class='tl'><i style='background:" + it[2] + "'></i>" + it[1] + " " + txt + "</span>");
  }});
  var tip = st.tip;
  tip.innerHTML = rows.join("");
  tip.hidden = false;
  var wr = svg.parentElement.getBoundingClientRect();
  var lx = px / st.w * wr.width;
  var left = lx + 12;
  if (left + tip.offsetWidth > wr.width - 4) left = lx - tip.offsetWidth - 12;
  tip.style.left = Math.max(4, left) + "px";
  tip.style.top = "6px";
}});
document.addEventListener("mouseout", function (e) {{
  if (!trLast) return;
  var svg = e.target.closest ? e.target.closest("svg.trend[data-pts]") : null;
  if (svg === trLast && (!e.relatedTarget || !svg.contains(e.relatedTarget))) {{
    trCleanup(trLast);
    trLast = null;
  }}
}});
document.addEventListener("click", function (e) {{
  var s = e.target.closest(".legend span[data-series]");
  if (!s) return;
  e.preventDefault();
  var off = s.classList.toggle("off");
  var box = s.closest(".legend").parentElement;
  box.querySelectorAll("svg.trend[data-pts]").forEach(function (svg) {{
    svg.classList.toggle("hide-" + s.getAttribute("data-series"), off);
  }});
}});
// ===== 本地个人数据：收藏比赛 / 关注队高亮 / 浏览历史 =====
var STAR_KEY = "matlas_star_v1";
function starGet() {{
  try {{ return JSON.parse(localStorage.getItem(STAR_KEY) || "[]") || []; }} catch (e) {{ return []; }}
}}
function starSet(a) {{
  try {{ localStorage.setItem(STAR_KEY, JSON.stringify(a.slice(0, 120))); }} catch (e) {{}}
}}
window.starGet = starGet;
window.starSet = starSet;
function starHas(mid) {{
  return starGet().some(function (x) {{ return x.id === mid; }});
}}
// 比赛卡片注入 ★（放在右上状态区最前，不遮挡徽章与置信度）
function injectStars() {{
  document.querySelectorAll(".match-card[data-live-match]").forEach(function (card) {{
    if (card._star) return;
    var st = card.querySelector(".mc-status");
    if (!st) return;
    var mid = card.getAttribute("data-live-match");
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "mc-star" + (starHas(mid) ? " on" : "");
    btn.textContent = "★";
    btn.setAttribute("aria-label", "收藏比赛");
    btn.title = "收藏比赛（在「我的」页跟踪比分与赛果）";
    btn.addEventListener("click", function (e) {{
      e.preventDefault();
      e.stopPropagation();
      var list = starGet();
      if (starHas(mid)) {{
        list = list.filter(function (x) {{ return x.id !== mid; }});
        btn.classList.remove("on");
      }} else {{
        var home = "", away = "";
        var ts = card.querySelectorAll(".mc-team span");
        if (ts[0]) home = ts[0].textContent.trim();
        if (ts[1]) away = ts[1].textContent.trim();
        var lg = card.querySelector(".mc-meta .league");
        var nm = card.querySelector(".mc-meta .num");
        var tm = card.querySelector(".mc-meta .time");
        list.push({{
          id: mid,
          home: home, away: away,
          comp: lg ? lg.textContent.trim() : "",
          code: nm ? nm.textContent.trim() : "",
          time: tm ? tm.textContent.trim() : "",
          ts: Date.now()
        }});
        btn.classList.add("on");
      }}
      starSet(list);
      window.dispatchEvent(new Event("matlas-star"));
    }});
    st.insertBefore(btn, st.firstChild);
    card._star = btn;
  }});
  markFollow();
}}
function markFollow() {{
  var f;
  try {{ f = JSON.parse(localStorage.getItem("matlas_follow_v1") || "{{}}") || {{}}; }} catch (e) {{ f = {{}}; }}
  var teams = f.teams || [];
  document.querySelectorAll(".match-card:not(.me-done)").forEach(function (card) {{
    card.classList.add("me-done");
    if (!teams.length) return;
    var ts = card.querySelectorAll(".mc-team span");
    if (ts.length < 2) return;
    var hn = ts[0].textContent.trim(), an = ts[1].textContent.trim();
    if (teams.indexOf(hn) >= 0 || teams.indexOf(an) >= 0) card.classList.add("me-hit");
  }});
}}
window.markFollow = markFollow;
injectStars();
window.addEventListener("storage", injectStars);
// ===== FotMob 比赛行：星标改为真实收藏 + 顶部「只看关注」筛选 =====
function initFmStars() {{
  var stars = [].slice.call(document.querySelectorAll(".fm-match .fm-star"));
  function syncOne(btn) {{
    var mid = btn.getAttribute("data-star-mid") || "";
    var on = starGet().some(function (x) {{ return x.id === mid; }});
    btn.classList.toggle("on", on);
    btn.textContent = on ? "★" : "☆";
  }}
  stars.forEach(function (btn) {{
    if (btn._fmStarInit) {{ syncOne(btn); return; }}
    btn._fmStarInit = true;
    syncOne(btn);
    function act(e) {{
      e.preventDefault();
      e.stopPropagation();
      var mid = btn.getAttribute("data-star-mid") || "";
      var list = starGet();
      if (list.some(function (x) {{ return x.id === mid; }})) {{
        list = list.filter(function (x) {{ return x.id !== mid; }});
      }} else {{
        list.push({{
          id: mid,
          home: btn.getAttribute("data-home") || "",
          away: btn.getAttribute("data-away") || "",
          comp: btn.getAttribute("data-comp") || "",
          code: btn.getAttribute("data-code") || "",
          time: btn.getAttribute("data-time") || "",
          ts: Date.now()
        }});
      }}
      starSet(list);
      stars.forEach(syncOne);
      window.dispatchEvent(new Event("matlas-star"));
      applyFavFilter();
    }}
    btn.addEventListener("click", act);
    btn.addEventListener("keydown", function (e) {{
      if (e.key === "Enter" || e.key === " ") act(e);
    }});
  }});
}}
function applyFavFilter() {{
  var btn = document.getElementById("fm-fav-filter");
  if (!btn) return;
  var on = btn.getAttribute("aria-pressed") === "true";
  if (!on) {{
    [].slice.call(document.querySelectorAll(".fm-match, .fm-row.fm-pending"))
      .forEach(function (el) {{ el.style.display = ""; }});
    return;
  }}
  var starred = {{}}, teams = [], leagues = [];
  starGet().forEach(function (x) {{ starred[x.id] = 1; }});
  try {{
    var f = JSON.parse(localStorage.getItem("matlas_follow_v1") || "{{}}") || {{}};
    teams = f.teams || [];
    leagues = f.leagues || [];
  }} catch (e) {{}}
  [].slice.call(document.querySelectorAll(".fm-match")).forEach(function (el) {{
    var mid = el.getAttribute("data-live-card") || "";
    var h = el.getAttribute("data-home") || "", a = el.getAttribute("data-away") || "";
    var lg = el.getAttribute("data-comp") || "";
    var hit = !!starred[mid] || teams.indexOf(h) >= 0 || teams.indexOf(a) >= 0 ||
              leagues.indexOf(lg) >= 0;
    el.style.display = hit ? "" : "none";
  }});
  // 无单场页的赛程行（如周一001）无法收藏，筛选态下隐藏
  [].slice.call(document.querySelectorAll(".fm-row.fm-pending"))
    .forEach(function (el) {{ el.style.display = "none"; }});
}}
// 收藏/关注按钮用事件委托：切日替换 .fm-home 后新按钮无需重新绑定
document.addEventListener("click", function (e) {{
  var fb = e.target.closest ? e.target.closest("#fm-fav-filter") : null;
  if (!fb) return;
  var on = fb.getAttribute("aria-pressed") !== "true";
  fb.setAttribute("aria-pressed", on ? "true" : "false");
  applyFavFilter();
}});
window.addEventListener("matlas-star", function () {{ initFmStars(); applyFavFilter(); }});
window.addEventListener("storage", function () {{ initFmStars(); applyFavFilter(); }});
initFmStars();
applyFavFilter();
// 列表头「＋关注」：一键收藏 / 取消收藏下方全部比赛（复用 matlas_star_v1）
function syncFmListFollow() {{
  var btn = document.querySelector(".fm-list-follow");
  if (!btn) return;
  var rows = [].slice.call(document.querySelectorAll(".fm-list-body .fm-star"));
  var all = rows.map(function (b) {{ return b.getAttribute("data-star-mid") || ""; }}).filter(Boolean);
  var have = starGet().map(function (x) {{ return x.id; }});
  var allOn = all.length > 0 && all.every(function (id) {{ return have.indexOf(id) >= 0; }});
  btn.classList.toggle("on", allOn);
  btn.textContent = allOn ? "✓" : "＋";
  btn.title = allOn ? "取消关注当日全部赛事" : "关注当日全部赛事";
}}
window.syncFmListFollow = syncFmListFollow;
document.addEventListener("click", function (e) {{
  var btn = e.target.closest ? e.target.closest(".fm-list-follow") : null;
  if (!btn) return;
  e.preventDefault();
  var rows = [].slice.call(document.querySelectorAll(".fm-list-body .fm-star"));
  var all = rows.map(function (b) {{ return b.getAttribute("data-star-mid") || ""; }}).filter(Boolean);
  var have = starGet();
  var on = all.length > 0 && all.every(function (id) {{ return have.some(function (x) {{ return x.id === id; }}); }});
  if (on) {{
    have = have.filter(function (x) {{ return all.indexOf(x.id) < 0; }});
  }} else {{
    rows.forEach(function (b) {{
      var mid = b.getAttribute("data-star-mid") || "";
      if (!mid || have.some(function (x) {{ return x.id === mid; }})) return;
      have.push({{
        id: mid,
        home: b.getAttribute("data-home") || "", away: b.getAttribute("data-away") || "",
        comp: b.getAttribute("data-comp") || "", code: b.getAttribute("data-code") || "",
        time: b.getAttribute("data-time") || "", ts: Date.now()
      }});
    }});
  }}
  starSet(have);
  window.dispatchEvent(new Event("matlas-star"));
  syncFmListFollow();
}});
syncFmListFollow();
window.addEventListener("storage", syncFmListFollow);
// 积分榜轮播：真实 button + 事件委托，切换联赛时同队名按名次变化做 FLIP 位移动画。
(function () {{
  function stCurrent(box) {{
    var a = box.querySelector(".fm-st-card.is-active");
    return a ? parseInt(a.getAttribute("data-st-card") || "1", 10) - 1 : 0;
  }}
  function stTeam(row) {{
    var s = row.querySelector(".fm-st-tm .fm-st-wrap > span:last-child");
    return s ? (s.textContent || "").trim() : "";
  }}
  function stMove(box, next, animate) {{
    var cards = [].slice.call(box.querySelectorAll(".fm-st-card"));
    var dots = [].slice.call(box.querySelectorAll(".fm-st-dot"));
    var n = cards.length;
    if (n < 2) return;
    next = ((next % n) + n) % n;
    var old = stCurrent(box);
    if (next === old) return;
    var oldCard = cards[old], newCard = cards[next];
    var before = {{}};
    if (animate) {{
      [].slice.call(oldCard.querySelectorAll("tbody tr")).forEach(function (row) {{
        var nm = stTeam(row);
        if (nm) before[nm] = row.getBoundingClientRect().top;
      }});
    }}
    oldCard.classList.remove("is-active");
    newCard.classList.add("is-active");
    dots.forEach(function (dot, i) {{
      dot.classList.toggle("is-active", i === next);
      dot.setAttribute("aria-pressed", i === next ? "true" : "false");
    }});
    if (!animate || !window.matchMedia || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    var rows = [].slice.call(newCard.querySelectorAll("tbody tr"));
    rows.forEach(function (row, i) {{
      var nm = stTeam(row), oldTop = before[nm];
      var rect = row.getBoundingClientRect();
      var anim = null;
      if (oldTop !== undefined) {{
        var dy = oldTop - rect.top;
        if (Math.abs(dy) < 1) return;
        row.classList.add("fm-st-moving");
        try {{
          anim = row.animate(
            [{{ transform: "translateY(" + dy + "px)", opacity: 0.92 }}, {{ transform: "translateY(0)", opacity: 1 }}],
            {{ duration: 430, easing: "cubic-bezier(.22,.75,.25,1)", fill: "both" }}
          );
        }} catch (e) {{ row.classList.remove("fm-st-moving"); }}
        setTimeout(function () {{
          try {{ if (anim) anim.cancel(); }} catch (e) {{}}
          row.classList.remove("fm-st-moving");
        }}, 450);
      }} else if (nm) {{
        var delay = Math.min(i, 9) * 14;
        var dur = 330;
        try {{
          anim = row.animate(
            [{{ transform: "translateY(9px)", opacity: 0 }}, {{ transform: "translateY(0)", opacity: 1 }}],
            {{ duration: dur, delay: delay, easing: "ease-out", fill: "both" }}
          );
        }} catch (e) {{}}
        setTimeout(function () {{
          try {{ if (anim) anim.cancel(); }} catch (e) {{}}
        }}, delay + dur + 30);
      }}
    }});
  }}
  document.addEventListener("click", function (e) {{
    var arrow = e.target.closest ? e.target.closest(".fm-st-arrow") : null;
    if (arrow) {{
      var box = arrow.closest(".fm-st-carousel");
      if (!box) return;
      e.preventDefault();
      var step = arrow.classList.contains("fm-st-next") ? 1 : -1;
      stMove(box, stCurrent(box) + step, true);
      return;
    }}
    var dot = e.target.closest ? e.target.closest(".fm-st-dot") : null;
    if (dot) {{
      var box2 = dot.closest(".fm-st-carousel");
      if (!box2) return;
      e.preventDefault();
      stMove(box2, parseInt(dot.getAttribute("data-st-index") || "1", 10) - 1, true);
    }}
  }});
  window.__fmStMove = stMove;
}})();
// 浏览历史：单场页自动记录（仅存本机）
try {{
  if (location.pathname.indexOf("/matches/") >= 0) {{
    var hs = [];
    try {{ hs = JSON.parse(localStorage.getItem("matlas_hist_v1") || "[]") || []; }} catch (e) {{ hs = []; }}
    var _mcard = document.querySelector("[data-live-match]");
    var _mid = _mcard ? _mcard.getAttribute("data-live-match") : "";
    var _fn = location.pathname.split("/").pop() || (_mid ? _mid + ".html" : "");
    if (_mid && _fn) {{
      hs = hs.filter(function (x) {{ return x.id !== _mid; }});
      hs.unshift({{
        id: _mid, t: (document.title.split("|")[0] || "").trim(), fn: _fn, ts: Date.now()
      }});
      localStorage.setItem("matlas_hist_v1", JSON.stringify(hs.slice(0, 60)));
    }}
  }}
}} catch (e) {{}}
</script>
<script>
{_LIVE_JS.replace("__SITE_ROOT__", pre).replace("__ICON_CHECK__", json.dumps(ICON_CHECK)).replace("__ICON_CROSS__", json.dumps(ICON_CROSS))}</script>
<script>
{_SEARCH_JS.replace("__SITE_ROOT__", pre)}</script>
<script>
{_CHART_JS.replace("__PREFIX__", pre)}</script>
</body>
</html>
"""


def write(cfg: Config, rel: str, content: str) -> Path:
    p = cfg.out_dir / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    write_text_safe(p, content)
    return p
