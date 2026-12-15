# 1:1 复刻逐元素核对清单

## 迁移阶段 1 完成记录（2026-12-15 21:00）

**已完成：全站在 Next.js 上 1:1 承载旧站 DOM，GH 站验证通过。**

机制（关键，后续逐块 React 化必须遵守）：
- `lib/legacy.ts` 迁移桥：构建期读取 `_site/*.html`，原样取出 `<body>` DOM + 内联脚本；
  class/DOM/文案全部来自旧站 render，因此天然 1:1。首页 `app/page.tsx`、详情 `app/match/[id]`
  及其余 28 个路由（`gen_legacy_routes.py` 生成）都走这个桥。
- **样式**：`app/layout.tsx` 引入完整 `assets/style.css`（207KB），不另起设计。
- **实时数据方式完全不变**：内联脚本（实时轮询 data/live + CF /api/live、轮播、收藏、跳转）
  用真实 `<script dangerouslySetInnerHTML>` 输出并执行（innerHTML 注入的 script 不会执行）。
- 原跑偏的 React 组件版备份在 `app/page.react.backup.tsx`、`app/match/[id]/page.react.backup.tsx`、
  `.tmp/legacy_routes_backup_*`，逐块替换时参考。

**发布流程（改动后必按此顺序，否则线上不变）：**
1. `cd prototype/next-match && NEXT_DIST_DIR=.next-live-final [NEXT_BASE=matlas] npm run build`
   - GH 站必须带 `NEXT_BASE=matlas`（basePath，GH 部署在 /matlas/ 子路径）；CF 站不带（根路径）。
   - 注意 Git Bash 会把 `/matlas` 转成 Windows 路径，故传 `matlas`（无斜杠），配置里补。
2. `powershell -ExecutionPolicy Bypass -File sync_next.ps1`
   - 组装到 `.publish/matlas-site`（3536 页）。脚本每次先删 `_next/static` 再 robocopy，
     否则残留旧 chunk 导致 webpack 404 → 破图 + 实时失效（已踩坑）。
3. `python deploy_gh.py sync`
   - 组装到 gh-pages 工作树 `.publish`，**保护 data/live 唯一实时快照**（移出→覆盖→移回）。
4. `cd .publish && git add -A && commit && push origin gh-pages`，等 GH Pages 部署约 1 分钟。
5. 验证：浏览器 `waitUntil:networkidle` 后截图（太早检查图片会误判破图）；
   确认实时比分（周二001 = 0-1）、队徽、三栏布局。

**下一步（阶段 2）**：按下方"已改造功能清单"逐条把迁移桥里的旧 DOM 块替换成 React 组件，
每替换一块都与目标站 FotMob 对齐并截图验证；CF 站待 GH 全部验收后再用不带 NEXT_BASE 的构建发布。

## 阶段 2 进度（2026-12-15 22:00）

### 第 1 块：单场详情右侧常驻栏已 React 化
- 新增 `components/MatchSidebar.tsx`：按 `matlas/render/pages.py::_fm_match_side` 逐项复刻
  场馆 / 裁判 / 同轮比分 / 解析四张卡，class、文案、图片、链接均由真实 `data/*.json` 驱动。
- 新增 `lib/matchSidebar.ts`：只读数据层，计算口径与 Python 渲染层一致；无真实数据不渲染对应卡。
- 新增 `components/SidebarSlot.tsx`：SSR 仍输出旧站 aside（保证首屏与无 JS 环境 1:1），
  hydration 后清空该 aside 并用 React 组件接管同构 DOM；不触碰实时脚本与布局位置。
- `lib/legacy.ts` 给右栏 aside 打 `data-sidebar-slot="1"` 标记；顺手修掉迁移桥把
  `../matches/ID.html` 改写成 `/matlas/matches/ID` 的路由错误，现统一为 `/matlas/match/ID`。

**验证证据：**
- 生产构建通过：3538 页全部生成，`/match/[id]` 单页 JS 8.33 kB。
- 浏览器（Playwright）比对 SSR 与 React 接管后的右栏：
  - `2026-09-05-004`（含联赛同轮比分卡）DOM 完全一致，11 张队徽、6 条比赛链接正确；
  - `2026-12-15-001`（未赛、右栏应为空）DOM 完全一致，无多余空卡；
  - `2026-12-14-002`（已赛）结构一致，唯一内容差异是当前数据新增「点球 3」裁判统计，
    属于数据源刷新（Python 同逻辑同样会输出），非组件回归。
- 截图：`.tmp/phase2-match-page.png`（1440×1000，右栏三卡完整显示）。
- 全量页面检查：构建产物中 `data-sidebar-slot="1"` 每页 1 处，`/matlas/matches/` 双重错误路径 0 处。

**发布与线上验收（2026-12-15 22:12）：**
- GH 站已发布：`.publish` 提交 `465a4fc`（后续实时数据提交已叠在其上），远端 `gh-pages` 已同步。
- 顺手修了 `deploy_gh.py` 会把自身暂存目录 `matlas-site` 一起移进 trash 的发布脚本 bug。
- 线上浏览器复查（带 no-cache）：
  - `2026-12-14-002` 右栏 3 卡、0 报错；
  - `2026-09-05-004` 同轮比分 5 条链接全部为 `/matlas/match/...`，不再是 `/matlas/matches/...`；
  - `2026-12-15-001` 未赛页右栏为空，符合预期。
- CDN 目录路径有旧缓存，验证时需带 `Cache-Control: no-cache` 或新查询参数；资源本身已正确。

### 第 2 块：顶部比赛卡（header）与「返回赛事」已 React 化（2026-12-15 22:35）
- 新增 `components/MatchHero.tsx`：按 `pages.py::_fm_match_hero` + `_fm_goal_scorers` 逐项复刻
  返回赛事按钮 / 联赛徽标+赛事名 / 日期时间+场馆 / 外侧队名内侧队徽 / 大比分+红牌方块 / 进球球员行。
  class、文案、SVG、图片、链接与旧站逐字节一致。
- 新增 `lib/matchHeader.ts`：只读数据层，口径与 Python 渲染层同源（`_FM_LEAGUE_ID`、队徽映射、
  日期格式化、乌龙球按真实阵容推断）；无真实源不渲染对应片段，不臆造。
- 新增 `components/HeaderSlot.tsx`：SSR 保留旧站 `<div class="fm-mh card" data-live-match>`（首屏 1:1），
  hydration 后清空其子节点用 React 接管；接管后移除内部标记使最终 DOM 与旧站完全一致。
  外层容器与 `data-live-match` 不动，实时脚本、收藏/跳转等委托事件不受影响。
- `lib/legacy.ts` 给 fm-mh 容器打 `data-header-slot="1"`（用独立 class token 匹配，避免误伤 fm-mh-top）。
- 「返回赛事」按钮：`href` 由旧站 `../matches.html` 统一为 Next 路由 `/matlas/matches`（CF 为 `/matches`），
  文案仍为「比赛」、aria-label「返回比赛列表」，与旧站一致。

**验证证据：**
- 生产构建通过：3538 页，`/match/[id]` 单页 JS 9.15 kB（较右栏版 +0.82 kB 为 header 组件）。
- 浏览器（Playwright）比对 React 接管后 vs 旧站 vs SSR 三方 header DOM：
  - `2026-12-15-001`（未赛，VS）：三方逐字节一致（lens 1390）；
  - `2026-12-14-002`（已赛，含 Woltemade/Touré/Gatti 乌龙）：三方一致（lens 1840）；
  - `2026-09-05-004`（已赛 2-2）：三方一致（lens 1116）。
  - 归一化后 LIVE==OLD==SSR 全 true；返回链接 `/matlas/matches`、无双重路径、无残留标记、0 页面错误。
- 截图：`.tmp/phase2-header-played.png`、`.tmp/phase2-header-upcoming.png`。

**发布与线上验收（2026-12-15 22:38）：**
- GH 站已发布：`.publish` 提交 `2d82c706`，远端 `gh-pages` 已同步，实时快照 7 个文件未改动。
- 线上浏览器复查（no-cache）：三场 header 均 200，比分/联赛/进球球员正确，返回链接 `/matlas/matches`，
  header 标记已清除、0 页面错误；`/matlas/matches/` 返回 200；
  实时数据 `data/live/2026-12-15.json` 正常（周二001 = 0-1 已结束）。

### 第 3 块：情报 tab 已 React 化（2026-12-15 22:55）
- 情报块由 Python `pages.py::_intel_section` 生成五子面板（伤停/重点关注/新闻动态/首发阵容/
  核心球员评分），含跨源去重、队名别名防串场、模板套话裁剪、裸百分比转全角等大量业务口径；
  用户要求「情报用原来方式内容」且 1:1 最高优先。
- 新增 `lib/matchIntel.ts`：从 `_site/matches/<id>.html` 顶层 tabs-top 容器内抽取情报 pane（p7），
  按顶层 `<section>` 拆分交给 React，URL 改写复用 `legacy.ts::rewriteLegacyFragment`（与迁移桥同口径）。
  与 `lib/article.ts` 同一模式：直接承载 Python 已渲染好的内容，不重算、不臆造；数据仍来自同一份 data。
- 新增 `components/MatchIntel.tsx`：用真实 `<section class="panel">` 元素 + dangerouslySetInnerHTML
  逐块承载旧站 DOM；新增 `components/IntelSlot.tsx`：SSR 保留旧 DOM，hydration 后清空该 pane 用 React 接管并移除标记。
- `lib/legacy.ts`：抽出共享 URL 改写 `rewriteLegacyFragment` 供各数据层复用；给情报 pane 打 `data-intel-slot="1"`。
- 顺手加 `public/404.html`：旧版 `/matches/ID`（复数）自动重定向到新版 `/match/ID`；
  `sync_next.ps1` 每版都把 404.html 带入发布产物（GH Pages 自定义 404 需在根）。

**验证证据：**
- 生产构建通过：3538 页，`/match/[id]` 单页 JS 9.23 kB（较 header 版 +0.08 kB 为 intel 组件）。
- 浏览器（Playwright）比对 React 接管后 vs 旧站 vs SSR 三方情报 pane DOM：
  - `2026-12-14-002`（含 4 面板 + 新闻缩略图 + 懂球帝稿）LIVE==SSR 逐字节一致；LIVE==OLD 唯一差异是
    本站把 `/news/xxx.html` 写成 Next 路由 `/news/xxx`（去 .html，与 header/sidebar 同口径），
    归一化 .html 后三方完全一致（lens 7980）；
  - `2026-12-15-001`（含伤停表）三方逐字节一致（lens 6287）；
  - `2026-09-05-004`（无情报数据，仅"暂无伤停记录"）三方一致（lens 111）。
  - 残留标记 0、0 页面错误；一级 tab 点击「情报」后 pane display:block、4 个 section 全部可见。
- 截图：`.tmp/phase2-intel-tab-open.png`（情报 tab 展开，四面板完整）。
- 全量产物检查：三样例 intel/header/side 标记每页各 1 处，`/matlas/matches/` 双重路径 0 处。

**发布与线上验收（2026-12-15 22:58）：**
- GH 站已发布：`.publish` 提交 `dc2d98bfa0`（变基到最新实时数据提交之上），远端 `gh-pages` 已同步，
  实时快照 7 个文件未改动。
- 线上浏览器复查（no-cache）：三场均 200，情报 section 数 4/4/1、链接/图片数正确、标记已清除、0 报错；
  旧路径 `/matlas/matches/2026-12-15-001` 自动跳转到 `/matlas/match/2026-12-15-001/`（404 重定向生效）；
  `data/live/2026-12-15.json` 正常（周二001 = 0-1 已结束），`/matlas/matches/` 返回 200。

### 第 4 块：一级 tabs 六 pane（数据/实况/阵容/积分榜/技术统计/分析）+ 进球可点已 React 化（2026-12-15 23:40）
- 一级 tabs-top 共 7 个直属 pane：p1 数据 / p2 实况 / p3 阵容 / p4 积分榜 / p5 技术统计 / p6 分析 / p7 情报。
  p7 情报已于第 3 块接管；本块把剩余 p1–p6 全部 React 化。
- 新增 `lib/matchPanes.ts`：用深度栈只取 tabs-top **直属** pane（二级 tabs 内也有 p1–p4，简单正则会串 pane），
  按顶层 section/div 拆成片段，URL 改写复用 `rewriteLegacyFragment`，与迁移桥同口径；不重算、不臆造。
- 新增 `components/MatchPanes.tsx`（真实 section/div + dangerouslySetInnerHTML 承载，与 MatchIntel 同构）
  与 `components/PaneSlot.tsx`（SSR 保留旧 DOM，hydration 后按 `data-pane-slot="N"` 逐 pane 清空并接管，移除标记）。
- `lib/legacy.ts`：新增 `markTopPanes`，用深度栈精确给直属 p1–p6 打 `data-pane-slot="N"`，不误伤嵌套 pane；
  修复早先 `<=0` 提前 break 只标到 p1 的 bug（改为 `<0` 等容器自身闭合）。
- **进球可点**（用户点名缺陷，阶段2重写 header 时曾回退成纯文本，本块恢复）：`matchHeader.ts::buildScorers`
  保留每球分钟数；`MatchHero.tsx` 进球行渲染成 `<a class="fm-goal-link" href="#event-{min}" data-goal-min="{min}">`，
  文案与 `pages.py::_fm_goal_scorers` 逐字一致；`HeaderSlot.tsx` 加点击委托：阻止默认锚点 → 选中一级「实况」radio
  （tab-{id}-2）→ 按分钟定位 `.MatchEventItemWrapper .EventTimeMain` 滚动。SSR 仍是旧站纯文本（1:1），仅接管后变可点。
- 顺手修 `SidebarSlot.tsx` 遗漏的 `removeAttribute('data-sidebar-slot')`（与 HeaderSlot/IntelSlot 对齐，最终 DOM 无残留标记）。

**验证证据（Playwright，三样例 × 六 pane）：**
- 采用「禁 JS 的纯 SSR DOM vs 正常 hydrate 的 LIVE DOM」双页面比对（两者均为浏览器序列化，可直接逐字节比）：
  - `2026-11-15-008`（已赛含进球/实况/阵容/技术统计）、`2026-12-15-001`（未赛占位）、`2026-09-05-004`（历史无明细）
  - p1–p6 共 18 组全部 `LIVE==SSR` 逐字节一致（如 11-15-008 p3 = 113526 字节、p5 = 12746 字节完全一致）。
  - 四类标记（pane/header/sidebar/intel）全部 0 残留；0 页面错误。
- 进球可点：11-15-008 实测 9 条 `.fm-goal-link`，首条 `Svanbäck 8'` / `href="#event-8"`，点击后实况 radio checkedIndex=1。
- 一级 tab 切换：点「阵容」→ p3 display:block（radio index 2）；点「技术统计」→ p5 display:block（index 4）。
- 生产构建通过：3536 页；`/match/[id]` 单页 JS 正常。

**发布与线上验收（2026-12-15 23:45）：**
- GH 站源码提交 `9` 文件（含本块+进球可点）；gh-pages 发布提交 `bbc219b9d9`，远端已同步，实时快照 7 个文件未动。
- 线上浏览器复查（no-cache）：chunk 为新版 `page-ce50507b7ddcab0c.js`；11-15-008 进球可点 9 条、
  四类标记全 0、7 个 pane、0 报错；`data/live/2026-12-15.json` 正常（周二001 = 0-1）。
- 发布流程踩坑：`sync_next.ps1` 的 robocopy 步骤偶发未执行导致 `_next/static` 为空 → hydration 失效、标记不清除；
  已通过单独复制 static 修复并重验。发布后务必核对发布目录 static 文件数（48）与 HTML 引用的 chunk 名一致。

### 第 5 块：用户点名问题批修（2026-12-16 00:45）
- **pane 标记文本泄漏**（上一块隐藏 bug）：`legacy.ts::markTopPanes` 把 `data-pane-slot="N"` 插到 `<div>` 的 `>` 之后成了可见文本节点 → querySelector 找不到、p1–p6 实际从未被 React 接管；且页面可见该文本。修为插到 `>` 前作属性。双页面（禁 JS SSR vs hydrate LIVE）验证已赛/未赛/历史三场 p1–p6 DOM 逐字节一致、标记全清、无泄漏文本。
- **返回按钮改回赛事首页**：`pages.py::_fm_match_hero` href `matches.html→index.html`、aria `返回比赛列表→返回赛事首页`（可见文案仍"比赛"）；`matchHeader.ts` backHref `${BASE}/matches→${BASE}/`；`legacy.ts` 加 `index→/` 改写；MatchHero aria 同步。实测 href=/matlas/。
- **"技术统计"改"统计"**：`pages.py` 一级 tab 标签 + live_labels + 面板标题三处；实测 7 标签为 数据/实况/阵容/积分榜/统计/分析/情报。
- **移动端 features 超屏**：根因 `.feat-item` 的 `aspect-ratio:1/1` 让 4 列被内容撑到 427px>375。`layout.py`+`_site/style.css` 移动端改 `minmax(0,1fr)`、`aspect-ratio:auto`、图标 max 56px。实测 sw=vw=375、over=0。
- **页脚不居中**：根因 `globals.css` 的 `.site .wrap{display:flex;height:56px}` 误伤 `footer.site .wrap`（footer 也有 class site）。改为 `header.site .wrap`。实测 1440→center720、375→center188。
- **旧比赛路径静默跳转**：`public/404.html` 去掉"该地址为旧版…返回首页"描述文字与空页，改纯静默 `location.replace` + 非 matches 的 404 兜底回首页。线上实测 `/matches/ID`→`/match/ID/`、无描述页。
- **实时赛果未显示（周二001）**：多个叠加根因——①  header 比分号无 `data-live="score"`，实时脚本找不到容器；② `layout.py` 脚本更新分支里 `var mid=sc.parentNode` 因 var 提升覆盖了外层比赛 ID（致 `if(!m)return`）→改名 `scoreMid`；③ React hydration 的 `replaceChildren` 擦掉脚本首次注入 → HeaderSlot 接管后在 hydration 窗口多次（0/600/1800/3500ms）重跑 `__livePollSingle`。`pages.py`+`MatchHero` 比分号加 data-live=score。线上连续采样 VS,VS,VS,0-1,0-1,0-1,0-1,0-1（hydration 后稳定，无回退闪烁）。
- 发布：gh-pages `e4f11bcca1`→`a42fba48a6`（稳定版）；main `12772cb`→`51975024a6`；两分支 0 分歧。
- **未修（诚实记录）**：① 联赛/球队队徽映射——`logos.py::LEAGUE_CREST`（qiuxiaoce 老 ID）与 `_FM_LEAGUE_ID`（FotMob 官方 ID）两套冲突，且部分本地 png 内容与 FotMob 官方 CDN 不符（如本地 61=法甲、官方 61=葡超）；需以 FotMob 官方逐图核对重建。② 周一002"比赛势头"——fotmob_details 有逐分钟 momentum（93 点），但渲染层 `Match.momentum` 用本站自算近 8 场进球走势（依赖历史样本），样本不足则空；需把 FotMob 真实 momentum 转成 home/away 两列（不能直接臆造换算）。③ 右侧栏完整性——需逐项对照 FotMob 补齐。

## 目标与执行策略（2026-12-15 19:16 用户最终确认，最高优先级）

- **目标是就地改造现有站点**，不是另起炉灶建平行站。分两步：
  1. 把现有 Python 站（`matlas/` + `_site/`）逐页迁移到 Next.js，数据方式不变（Python 采集/结算/定时任务照常跑，Next.js 只读）。
  2. 在迁移后的 Next.js 基础上，以现有站点**已按 FotMob 改造好的功能**为起点，继续 1:1 复刻目标站，并优化现有不足。
- **已改造功能清单（继承并深化，不限于此）**：单场详情右侧常驻栏 1:1；情报用原方式原内容；实况/阵容赛中赛后才出现、未开赛不显示；实况用对方数据页内容；阵容/技术统计对齐目标站；净胜球；模型视角/进球威胁度走势/形势分析放最下方；"对决"改"分析"；左上角返回赛事；下方进球可点。
- **硬约束**：实时数据、定时任务等现有能力改造后必须照常工作，数据方式不变。
- **执行策略：代码一起改（一次改造、两站同源），发布先 GH 后 CF**：
  - 源码改造一次，两站共用同一套产物；数据同一份。
  - 先发布 GH 站验证（纯静态、回滚简单），确认页面与实时轮询正常。
  - GH 通过后同一套产物发布 CF 站，额外验证其特有的 Cloudflare KV + Functions `/api/live`（KV 挂时回退读 GH 静态）。
  - 两站最终同一份代码、同一份数据，只各自保留实时投递机制。
- **注意**：此前 WorkBuddy 上的 Next.js 原型是跑偏的产物（与旧站功能/数据机制都不同），不是旧站的升级版。本文件下方旧的"基准=FotMob 全站从零重画"表述仅作历史参考，以上述就地改造策略为准。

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

## 队徽映射修正（2026-12-16 完成）
- **根因**：`matlas/render/pages.py::_FM_LEAGUE_ID` 已是 FotMob 官方 leagueId，但 `matlas/logos.py::LEAGUE_CREST`、`data/league_crest_map.json` 和 `data/next/crest_full.json` 仍混用球小策旧编号；官方 61=葡超、本地旧 61=法甲，导致法乙/法甲/葡超等成片错配。
- **联赛徽章**：按 `data/fotmob_leagues.json` 的官方 leagueId 重建 `data/league_crest_map.json`（45 项），并同步 `logos.LEAGUE_CREST`；官方图片未落盘的赛事保留旧图，不写空 ID。法乙 110、法甲 53、葡超 61、英超 47、西甲 87、德甲 54、意甲 55 已全部对齐。
- **球队队徽**：新增 `scripts/collectors/_build_fotmob_crest_map.py`，只使用仓库已落盘的真实 FotMob 数据（积分榜官方 teamId、单场中英对齐、既有研究稿 ID）+ 明确的人工校正，生成 `data/fotmob_team_ids.json`：486 个中文队名拿到官方 teamId，其中 466 个官方图片已在库。Python `logos.crest_url()`、Next `lib/data.ts` / `matchHeader.ts` / `matchSidebar.ts` 全部改为「官方 teamId 优先、旧映射仅回退」。
- **验证**：`python build.py --strict` 红线 0 违规；Next.js 3543 页生产构建通过；法乙页本地/线上均为 `leagues/110.png` × 3、`leagues/62.png` × 0、`fmteams/9853.png`（圣埃蒂安）× 12。法甲/葡超/英超/西甲同样无旧 ID 残留。
- **发布**：GH `6fceec283d`（gh-pages 已同步，Last-Modified 已越过提交时间，线上已生效）；CF Pages `matlas` 项目已用无 basePath 的 Next.js 产物重新部署，`/_next/static` 存在、`/api/live` 返回 200，法乙页官方徽章生效。
- **已知非阻断问题**：WorkBuddy 分享链接通道上传产物返回 413（文件数过多），本次未通过那条通道发布；站点本身已通过 Cloudflare Pages 原生通道上线，不影响 `www.matlas.top`。

## 说明
- 首页/联赛/球队的结构差异是"tab 化 vs 平铺"的形态差异，用户已在早期确认采用 tab 化（FotMob 版型）。行数差异需确认是数据缺失还是展示维度不同。
- 最终比对：7 页中 6 页 DOM 全字段完全一致；worldcup 唯一差异是旧站 15 张破图、Next 0 破图（刻意以占位替代，符合用户「无真实数据显示 —」原则）。
- 本清单随核对推进持续更新；每一项修复后附浏览器实测证据。
