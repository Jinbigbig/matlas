# Matlas → Next.js 全量重写（进行中）

## 状态：本地原型已跑通，生产构建成功（1827 页）

### 已完成
- 首页：三栏 FotMob 布局、灰头白身比赛卡、半场比分在全场下方、真实队徽/联赛徽章、积分榜、日期导航
- 比赛详情页：header + 5 个 tab（实况/阵容/技术统计/分析/情报）
  - 实况：recharts 真实 SVG 势头图（splitColor 渐变/事件标记/hover 十字线）+ 事件面板（emotion class）
  - 分析：模型视角 / 形势分析 / 场地裁判
- 联赛页：39 联赛 × 6 tab（概览/积分榜/赛程/数据/转会/赛季），积分榜 5 维切换
- 球队页：491 队，按真实赛果聚合战绩
- 数据页：全站命中率（读已结算 CSV）+ 1290 场明细
- 搜索页：读 search_index.json
- 功能页

### 用户原则如何被守住
1. **数据实时性不变**：Next.js 只读 Python 采集器产出的 `data/*.json`（`lib/data.ts` 中 `DATA_DIR = ../.. /data`），无中间转换层。Python 侧采集/结算/定时更新逻辑一行不改。
2. **不臆造**：所有字段原样显示；概率量纲按数据源实际值（extras.prob_* 是百分数、forecasts[].prob 是小数）；净胜球用 gf-ga 派生（确定性推导）。
3. **无真实数据显示 —**：`val()` 统一把 null/undefined/空串转 `—`；队徽/队服无映射时显示首字占位，不显示破图。
4. **可结算可更新**：命中率/战绩都从真实赛果字段聚合，不重算预测模型。

### 代码级对齐（这是换 Next.js 的核心收益）
- emotion 运行时生成 `css-<hash>-<Label>` 类名（如 `css-ftsir4-MatchEventItemWrapper`），与 FotMob 同格式，静态站做不到
- recharts 官方组件，`splitColor` 渐变 / 单个 Area / reversed X 轴 / hover 十字线，对照 FotMob JS chunk `13202.e8a96f1d1a1f57e2.js` 实现
- 事件面板 DOM 语义类名与 FotMob 一致

### 生产构建结果
```
✓ Compiled successfully
✓ Generating static pages (1827/1827)
○ /  /data  /features  /search
● /match/[id]     1290 页
● /league/[name]    39 页
● /team/[name]     491 页
```

### 待办（尚未迁移的旧站页面）
- 顶级功能页的复杂分析内容：bets / elo / health / niche / odds / screen / strategy / trends / preview / review / news / standings 等
  - 现状：这些页面在旧 Python 站已完整实现，本原型尚未逐一重写组件
  - 迁移方式：同为数据驱动，按 `data/*.json` + `data/csv/*.csv` 读取，逐个补 React 组件

### 部署说明
- 当前构建是 Next.js SSG（`force-static` + `generateStaticParams`），数据更新需重新 build，与现有 Python 站定时重建的实时性一致
- 部署到静态托管需在 `next.config.mjs` 加 `output: 'export'`（GitHub Pages / CF Pages）
- 或部署到 Vercel / Cloudflare Workers（OpenNext）获得 ISR 增量再生
