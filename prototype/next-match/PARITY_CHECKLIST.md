# 1:1 复刻逐元素核对清单

## 基准与原则（2026-12-15 用户最终确认）

- **唯一复刻基准 = FotMob 目标站全站**，不是 Matlas 旧站。此前把旧站当基准的比对结论作废。
- **范围 = 全站**，不是单个页面。
- **除用户主动说明的改动外，其余必须与 FotMob 一模一样**：字体、颜色、大小、宽度、间距、交互逐项对齐。
- **数据原则不变**：实时不变、不臆造、无数据显示 —；数据仍用 Matlas 真实数据填充 FotMob 结构。
- 换 Next.js 架构的目的就是为了实现全站 1:1。

## 全站 27 类页面处理方式（用户逐项确认）

| 页面 | 路由 | 页数 | 处理方式 |
|---|---|---|---|
| 首页 | `/` | 1 | FotMob 结构 + 用户前文说过的改动 |
| 比赛详情 | `/match/[id]` | 1290 | FotMob 结构 + 用户前文说过的改动 |
| 联赛页 | `/league/[name]` | 39 | 完全照 FotMob |
| 球队页 | `/team/[name]` | 491 | 完全照 FotMob |
| 我的 | `/me` | 1 | 改成 FotMob 风格 |
| 积分榜 | `/standings` | 1 | 改成 FotMob 风格 |
| 积分榜详情 | `/standings/[league]` | 54 | 改成 FotMob 风格 |
| 世界杯 | `/worldcup` | 1 | 改成 FotMob 风格 |
| 功能入口 | `/features` | 1 | 改成 FotMob 风格 |
| 搜索 | `/search` | 1 | 改成 FotMob 风格 |
| 数据页 | `/data` | 1 | 保留现状只修问题 |
| 深度页 | `/depth` | 1 | 保留现状只修问题 |
| ELO | `/elo` | 1 | 保留现状只修问题 |
| 健康度 | `/health` | 1 | 保留现状只修问题 |
| 小众联赛 | `/niche` | 1 | 保留现状只修问题 |
| 策略 | `/strategy` | 1 | 保留现状只修问题 |
| 趋势 | `/trends` | 1 | 保留现状只修问题 |
| 新闻列表 | `/news` | 1 | 保留现状只修问题 |
| 新闻详情 | `/news/[slug]` | 119 | 保留现状只修问题 |
| 复盘列表 | `/review` | 1 | 保留现状只修问题 |
| 复盘详情 | `/review/[id]` | 1290 | 保留现状只修问题 |
| 联赛列表 | `/leagues` | 1 | 保留现状只修问题 |
| 比赛列表 | `/matches` | 1 | 保留现状只修问题 |
| 赔率 | `/odds` | 1 | 保留现状只修问题 |
| 前瞻列表 | `/preview` | 1 | 保留现状只修问题 |
| 前瞻详情 | `/preview/[date]` | 97 | 保留现状只修问题 |
| 筛选 | `/screen` | 1 | 保留现状只修问题 |

> 以下旧章节基准为 Matlas 旧站，仅作历史记录，不作为 1:1 完成证据。

## 用户点名缺陷（本轮已修，附验证）

| # | 缺陷 | 修复 | 验证 |
|---|---|---|---|
| 1 | 详情 header 左上「‹ 比赛」返回按钮缺失 | `MatchHeader.tsx` 用 emotion `BackButton` 实现，href=/matches | 浏览器实测文字「‹ 比赛」✓ |
| 2 | 进球者行不可点击（Kinský 10'乌龙 / McBurnie 21'） | 改为 `<a href="#event-{min}">`，点击切实况 tab 并滚动到事件 | 实测 2 个可点链接，文字与截图逐字一致 ✓ |
| 3 | 葡超等队徽映射错误 | 根因：crestUrl 读 crest_map.json（仅 8 条）。改为读 pipeline 导出 crest_full.json（786 队，与 logos.crest_url 同源） | 葡超积分榜队徽全部 real.png 且 naturalWidth>0 ✓ |
| 4 | 周一006 情报串场（本菲卡vs布拉迪斯 混入 布拉加 新闻） | 根因：title_relevant 只查"任一队名"，主队命中即放行。改为同时排除 ALIAS 里非本场对手的球队；清理已固化 6 条串场数据 | 7 组用例全通过：串场 False / 本场 True ✓ |
| 5 | 赔率页"当日无盘口数据" | 根因：dates 取自 days，赔率快照在 data/odds。改为读 odds 目录 + public/data 联接 | 实测 12-15 有 1 场 / 54 药丸 / 60 分歧行 ✓ |

## 全站自动比对（compare.mjs，23 页）

### 已确认的"假差异"（无需修）
- 导航搜索面板按钮（全部/球队/联赛/比赛/我的/查看全部搜索结果）在核心页（首页/详情/联赛/球队）不渲染——这些页是 FotMob 风格顶导，非旧站 Matlas 顶导。属两套 header 体系，不是缺失。
- 详情页表格数 0 vs 5：Next 用 tab 化 div 面板，旧站全平铺。内容都在，只是组织形态不同。

### 真实差异（本轮全部修复，浏览器实测）
基准：`.next-release` 生产构建 + Playwright 抓取 DOM，与 `_site` 同页逐字段 JSON 比较。

| 页面 | 原差异 | 修复方式 | 实测证据 |
|---|---|---|---|
| 首页 | 表格 1 vs 5、行 13 vs 65、缺 h1 | 复刻旧站 `fm-st-carousel`：5 radio + 5 积分榜 + 5 圆点 + 动态箭头；数据读 `next/standings.json`，选源/合并/排序/gd 符号逐行对齐 Python；补 `sr-only` h1 | DOM 全字段 MATCH：h1「2026-12-15 赛事量化分析」、5 表 / 65 行 / 5 radio / 0 破图；箭头 hydration 后 `fm-st-5`、`fm-st-2`（与旧站一致）✓ |
| data 页 | 行 1290 vs 72、表 1 vs 3 | 移入 `(legacy)`，按旧站 9 区块重建：走势 SVG、四维卡、信心档表、回报卡、球队查询、联赛准确率表、球队 Top30；数字由 `days/*.json` 已结算字段聚合 | DOM 全字段 MATCH：3 表 / 72 行、14 个标题逐字一致 ✓ |
| 联赛页 | 表格 1 vs 6、行 20 vs 120 | 复刻 6 板块 radio（`lg6-t0..t5`）+ 5 维积分 radio（`lg6-d0..d4`），6 表同在 DOM；数据读 `fotmob_leagues.json`，CSS 逐条复制 layout.py | DOM 全字段 MATCH：6 表 / 120 行 / 11 radio / 0 破图 ✓ |
| 球队页 | 表格 0 vs 1、行 0 vs 10 | 移入 `(legacy)`；用 `next/board.json` 的 metrics/series/recent 重建六维雷达、市场走势图 + 10 行战绩表、近况圆点；搜索图标统一绝对 URL | DOM 全字段 MATCH：1 表 / 10 行、4 个标题一致、0 破图 ✓ |
| review 索引 | 标题与列表结构不同 | 「赛事文章」+ 文章总数卡 + 按日折叠 `rev-day`，链接含编号/队名/`· 复盘` | DOM 全字段 MATCH：96 个 details ✓ |
| preview 索引 | 标题与列表结构不同 | 「每日赛事前瞻」+ 年/月折叠树 `pv-year`/`pv-month`/`pv-day` | DOM 全字段 MATCH：5 个 details ✓ |
| worldcup | 旧站 15 张旗帜破图 | `flagImg()` 检查文件，缺失显示首字占位；复刻 `wc-tabs` 双 tab 与 Group A–L 顺序 | 12 表 / 48 行 / 2 radio / Group A–L 顺序一致；Next 0 破图（刻意不保留旧站破图，符合「无真实数据显示 —」）✓ |

## 说明
- 首页/联赛/球队的结构差异是"tab 化 vs 平铺"的形态差异，用户已在早期确认采用 tab 化（FotMob 版型）。行数差异需确认是数据缺失还是展示维度不同。
- 最终比对：7 页中 6 页 DOM 全字段完全一致；worldcup 唯一差异是旧站 15 张破图、Next 0 破图（刻意以占位替代，符合用户「无真实数据显示 —」原则）。
- 本清单随核对推进持续更新；每一项修复后附浏览器实测证据。
