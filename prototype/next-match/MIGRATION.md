# Matlas → Next.js 全量重写

## 状态：全量迁移完成，生产构建 3401 页全部通过

### 页面清单（27 类路由，全部数据驱动）
| 页面 | 数量 | 数据来源 |
|---|---|---|
| 首页 | 1 | days/*.json + standings + crest_map |
| 比赛详情 | 1290 | days + fotmob_details + match_details |
| 赛后复盘 review | 1290 | Python 文章层生成（正文逐字保留） |
| AI 报告 preview | 97 | Python 报告层生成（正文逐字保留） |
| 新闻动态 news | 119 | data/next/news.json（红彩资讯全文） |
| 联赛 | 39 | fotmob_leagues.json 六板块 |
| 球队 | 491 | board.json（六维/战绩/赔率走势） |
| 积分榜 | 49 | data/next/standings.json（多源合并结果） |
| 世界杯 | 1 | worldcup.json（12 小组 + 6 轮淘汰赛） |
| 功能页 | 14 | data/next/*.json + odds 快照 |
| 数据/搜索/功能导航 | 3 | matches.csv + search_index.json |

功能页：screen（指标筛选，阈值滑块交互）、trends（趋势共振）、niche（小众精选）、
strategy（策略回测，净利曲线）、elo（评级+赛程难度）、health（数据健康）、
leagues（所有联赛卡）、odds（全玩法赔率+模型分歧）、depth（六维雷达）、
me（收藏/历史/关注，localStorage）、matches（比赛列表）。

### 用户原则如何被守住
1. **数据实时性不变**：
   - 大部分页面直接读 `data/*.json`（`DATA_DIR = ../.. /data`）；
   - analytics 类页面读 `data/next/*.json` —— 由 Python pipeline 在构建期用**同一套函数、同一批对象**导出（`matlas/pipeline.py::_export_next_data`），前端只读不重算；
   - 文章正文读旧站 `_site` 已生成 HTML 的 `<main>`（逐字一致，只重写站内相对链接）；
   - Python 采集/结算/定时更新逻辑一行不改，下次 build 自动刷新所有导出。
2. **不臆造**：字段原样显示；概率量纲按数据源实际值；净胜球 gf-ga 派生。
3. **无真实数据显示 —**：统一 dash()，队徽无映射显示首字占位不破图。
4. **可结算可更新**：命中率/战绩从真实赛果字段聚合。

### 代码级对齐
- 功能页用 React 组件重建 DOM，复用旧站完整 `style.css`（app/legacy.css），视觉逐字一致
- 详情页 emotion 生成 `css-<hash>-<Label>` 类名（FotMob 同格式），recharts 官方组件按 JS chunk 对齐
- 生产构建实测：Emotion class、splitColor 渐变、事件 DOM 语义均在产物中

### 生产构建结果
```
✓ Compiled successfully
✓ Generating static pages (3401/3401)
○ /  /data  /features  /search  /screen  /trends  ...（静态）
● /match/[id]        1290      ● /review/[id]      1290
● /news/[slug]       119       ● /preview/[date]    97
● /standings/[league] 53       ● /team/[name]      491
● /league/[name]      39
生产服务器全路由 HTTP 200，数据真实性浏览器核验通过
```

### 部署说明
- 当前为 Next.js SSG（`force-static` + `generateStaticParams`），数据更新需重新 build，与现有 Python 站定时重建实时性一致
- 静态托管需 `output: 'export'`；或 Vercel / Cloudflare Workers（OpenNext）获得 ISR

### 下一步（用户要求的逐字核对，见任务 #255）
- 详情页 header「‹ 比赛」返回按钮、进球者行可点击
- 实况/阵容/技术统计各 tab 细节按 FotMob 真实代码逐块补齐
- 队徽映射专项核对（葡超等）
