# Matlas

**Matlas（Match Atlas · 赛图）** —— 足球赛事量化图谱，纯静态发布层。

采集、计算、发布都在本仓库完成：

```
data/（自采 JSON）
  ↓  matlas/engine    V3.4 引擎、Platt 校准、Brier_opt / Kalman → data/pred/
  ↓  import_data      预测 / 赛果 / 积分 / 盘口 → data/days/
  ↓  build             per-match 落地页、留档核验、llms.txt / sitemap / Schema.org
```

## 快速开始

```bash
python -m matlas.engine.run     # 引擎：装配输入 → 计算 → data/pred/{date}.json
python import_data.py           # 预测/赛果/积分/盘口 → data/days/
python -m matlas.fetch_squads   # 抓球员评分 → data/squads/
python -m matlas.enrich_squads  # 把评分注入近 3 天比赛的 squad 字段
python build.py                 # 构建 data/days 下全部交易日 → _site/
python build.py --strict        # 红线命中即以非零码退出
python build.py --slots         # 重新生成 SLOTS.md 并打印槽位接线状态
python update_live.py           # 实时链路：采集（盘口/赛程/比分）→ 快照 → 部署
python update_live.py --only live   # 只采比分直播
python update_live.py --dry-run     # 采集 + 出快照，不部署
```

零依赖、零 CDN、离线可跑。Python 3.10+。

## 分支与发布

| 分支 | 内容 | 本地位置 |
| --- | --- | --- |
| `main` | 源码 + 数据 | 工作区 `<repo>/`（`_site/`、`.publish/` 均被 .gitignore） |
| `gh-pages` | 构建产物 | 工作树 `<repo>/.publish/`（一个提交 = 一次发布） |

```bash
git worktree add .publish gh-pages   # 建产物工作树
./publish.sh                         # 构建（strict）→ 同步到 .publish → 提交 → 推送
./publish.sh --no-push               # 只构建到 _site，不动产物分支
```

**线上地址**：<https://www.matlas.top/>（Cloudflare Pages）与 <https://jinbigbig.github.io/matlas/>（gh-pages）。两份产物由 `publish.sh` 分别构建：CF 用 `_site`，GitHub 用 `_site_gh`（`--base-url https://jinbigbig.github.io/matlas`），canonical 各自指向本域。
域名定义在 `matlas/config.py::DEFAULT_BASE_URL`。

## 功能

| 能力 | 说明 |
| --- | --- |
| **每日赛事前瞻** | 首页卡片列表 + 时间滚动条切换日期 + 类型/赛事筛选（纯 CSS，无 JS 依赖） |
| **per-match 落地页** | 每场独立 URL：`matches/<match_id>.html`，可被搜索引擎与 AI 单独索引 |
| **四宫格结论** | 方向 / 比分 / 进球 / 半全场，各带首选与次选概率与命中标记 |
| **赛前情报与积分** | 赛前情报速览、核心数据对比、积分排名（腾讯五联赛 + 欧战三源） |
| **近期战绩 / 历史交锋** | 赛前视角聚合（时间截断不穿越），含半全场结果列与胜平负圆点 |
| **AI 预测卡** | 右栏：最近 6 个交易日的四维预测首选，时间/赛事筛选 |
| **赔率页** | 竞彩盘口快照浏览（胜平负 / 让球 / 进球数），按日期切换，附赛果对照 |
| **投注记录本** | localStorage 记录 + 内嵌赛果自动结算（赢/输/走水/待开赛）与盈亏统计 |
| **数据统计** | 总场次 / 四维准确率 / 近10天走势 / 球队表现查询 / 联赛与球队 Top 榜 |
| **联赛 / 球队专题页** | `leagues/*.html`、`teams/*.html`，数据随导入自动生长 |
| **历史归档三视图** | 交易日 / 联赛 / 球队，`days/*.html` 逐日留档 |
| **站内搜索** | 按队名、联赛、竞彩编号检索全部历史赛事（前端过滤，无后端） |
| **结论指纹** | 覆盖赛前全部结论字段的 SHA-256 前 12 位，赛后回填不改变该值 |
| **纯 SVG 可视化** | 六维战力雷达 + 0–90 分钟进球威胁度曲线，无第三方 JS |
| **GEO 基建** | `llms.txt` / `robots.txt` / `sitemap.xml` / `dataset.json` / Schema.org |
| **红线自检** | `matlas/rules.py` 构建后自动扫描产物 |

## 数据来源

`import_data.py` 读取站内数据（可重复执行，幂等）：

| 源 | 内容 |
| --- | --- |
| `data/pred/{date}.json` | 预测快照：方向/比分/进球/半全场、λ、冷门、让球、大比分 |
| `data/results_data.json` | 赛果：半场/全场比分，兼算近期战绩与历史交锋 |
| `data/odds_data.json` + `data/odds_full.json` | 竞彩全玩法赔率（存档 + 当日实时） |
| `data/standings/{qq,fox,uefa}.json` + `sporttery_standings.json` | 积分榜四源 |
| `data/{injuries,lineups,hkjc,injuries_extra,intel,hongcai,weather,referee,fixtures}.json` | 赛前环境与赛程 |

队徽库离线自球小策公开队徽库（`assets/logo/teams/`，按编号引用），映射表见 `matlas/logos.py`。

## 数据契约

唯一对外接口，定义在 [matlas/models.py](matlas/models.py)：

```json
{
  "match_id": "2026-10-22-004",
  "code": "周三004",
  "competition": "欧冠",
  "kickoff": "2026-10-22 00:45",
  "home":  { "name": "科莫", "rank": 8, "points": 12, "form": "WWDLW" },
  "away":  { "name": "曼彻斯特联", "rank": 9, "points": 11, "form": "DDLDL" },
  "odds":  { "home": 2.10, "draw": 3.60, "away": 3.30 },
  "forecasts": [
    { "kind": "direction", "label": "主胜", "prob": 0.482, "rank": 1 },
    { "kind": "score",     "label": "2-1",  "prob": 0.148, "rank": 1 }
  ],
  "confidence": "medium",
  "result": { "half_score": "1-0", "full_score": "4-1", "direction_hit": true }
}
```

`forecasts` 的 `kind` 限定 `direction | score | goals | htft`；
`confidence` 限定 `high | medium | low | none`；其余字段全可选。
缺字段自动降级：任何维度缺失，对应区块不出现，不做补白。

## 目录

```
matlas/
├── SLOTS.md          槽位登记表（由 matlas/slots.py 生成）
├── build.py          构建入口
├── import_data.py    站内数据导入（预测/赛果/积分/盘口）
├── publish.sh        发布脚本（strict 构建 → .publish → 推送 gh-pages）
├── matlas/
│   ├── engine/       预测引擎：输入装配 / 计算内核 / 赛果归档 / 运行入口
│   ├── clock.py      比赛时钟：按赛程算采集与出报节奏
│   ├── models.py     数据契约 ← 唯一对外接口
│   ├── rules.py      红线自检
│   ├── logos.py      队名 → 队徽编号映射
│   ├── config.py     站点身份与路径
│   ├── pipeline.py   构建流水线
│   ├── seo.py        llms.txt / robots / sitemap / 数据快照
│   ├── source/       数据源适配层（插件式）
│   └── render/       布局 / 组件 / 页面
├── assets/logo/      队徽与赛事徽章（离线快照）
├── data/days/        每日数据（git 留档）
├── data/pred/        预测快照（git 留档）
├── data/engine/      引擎标定物 + 赛果日归档
└── _site/            构建产物（gitignored）
```

## 文档

- [docs/qiuxiaoce-render-analysis.md](docs/qiuxiaoce-render-analysis.md) —— 球小策页面渲染与结构实测分析
- [docs/2026-12-18-fotmob-replica-record.md](docs/2026-12-18-fotmob-replica-record.md) —— FotMob 版式复刻项目记录：对话记录、项目分析、页面做法、1:1 复刻方法
