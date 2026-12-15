# 前端代码 1:1 对照证据（FotMob → Matlas）

本文件记录"代码级对齐"的**可复现证据**。不是视觉截图比对，而是把目标站（FotMob）
真实前端代码/数据/DOM/CSS 抓下来，与本站源码逐项对照。

## 证据来源（可复现命令）

```bash
# 1. 抓目标站比赛页 SSR（含 __NEXT_DATA__，即组件渲染用的真实数据）
curl -sL -A "Mozilla/5.0" "https://www.fotmob.com/match/5795363" -o .tmp/fm_live.html

# 2. 目标站前端 JS chunk（未混淆，含 momentum 组件的真实源码）
python - <<'PY'
import re,urllib.request,concurrent.futures as cf,pathlib
h=open('.tmp/fm_live.html',encoding='utf-8',errors='ignore').read()
urls=[u for u in re.findall(r'<script[^>]+src="([^"]+\.js)"',h)]
out=pathlib.Path('.tmp/chunks');out.mkdir(exist_ok=True)
def dl(u):
    p=out/u.rsplit('/',1)[-1]
    if not p.exists(): p.write_bytes(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=20).read())
with cf.ThreadPoolExecutor(max_workers=10) as ex: list(ex.map(dl,urls))
PY
# momentum 组件真实源码在 .tmp/chunks/13202.e8a96f1d1a1f57e2.js
```

---

## 一、数据 schema（事件）—— 目标站真实字段 → 本站采集器

目标站 `content.matchFacts.events.events` 的 Goal 事件原始字段（来自 `__NEXT_DATA__`），
本站采集器 `scripts/collectors/_fetch_fotmob_details.py` 现**同名保留**：

| 目标站字段 | 示例值 | 本站保留字段 | 用途 |
|---|---|---|---|
| `newScore` | `[1,0]` | `newScore` / `new_home`,`new_away` | 进球后比分 |
| `assistStr` | `assist by Riccardo Calafiori` | `assistStr` / `assist` | 助攻 |
| `ownGoal` | `null`/true | `ownGoal` / `own_goal` | 乌龙球 |
| `lastName`/`firstName` | `Havertz`/`Kai` | `lastName` / `short` | 短名 |
| `isHome` | `true` | `isHome` / `is_home` | 主客队 |
| `homeScore`/`awayScore` | `0,0` | `homeScore` / `home_score` | 进球前比分 |
| `swap` | `[{name,id}]` | `swapRaw` / `swap` | 换人双人 |

证据：本站 `data/fotmob_details.json` 的 `2026-12-14-002` 三个进球已与目标站一致：
```
35' Nick Woltemade (1-0), assist Weston McKennie
77' Idrissa Touré  (1-1), assist Andrea Carboni
87' Federico Gatti (1-2), ownGoal=true
```

---

## 二、事件面板 DOM / CSS —— 目标站 emotion class → 本站

目标站事件面板的语义 class（从 JS chunk `13202.*.js` 的组件名提取）：
`MatchEventsWrapper / MatchEventItemWrapper / EventContainer / EventTimeWrapper /
EventTimeMain / EventSuffix / GoalContainer / GoalScoreNumber / GoalStringCSS /
SubInOutContainer / SubIn / SubOut / NameAndSubheader / SubText`

本站 `matlas/render/pages.py` 的 `_fm_events_rows()` 现使用**完全相同的 class 名**和 DOM 层级：
```
<li class="MatchEventItemWrapper">
  <span class="EventContainer">           ← grid 1fr auto 1fr
    <span class="EventItemCSS h">…</span>  ← 主队（左）
    <span class="EventTimeWrapper"><span class="EventTimeMain">35</span></span>
    <span class="EventItemCSS a">…</span>  ← 客队（右）
```

CSS 值对照（目标站 emotion 规则 → 本站 `layout.py`）：

| 目标站（emotion 真实值） | 本站 |
|---|---|
| `.EventContainer{grid-template-columns:1fr auto 1fr;gap:16px;padding:0 16px}` | 同值 |
| `.EventTimeMain{width:32px;height:32px;border-radius:20px;background:var(--EventIcons-grey);font-size:12px;font-weight:700}` | 同值（宽屏 40px 同） |
| `.GoalScoreNumber{color:var(--EventIcons-green)}` | `#16a34a` |
| `.SubIn{color:var(--EventIcons-green)}` / `.SubOut{color:var(--EventIcons-red)}` | 绿/红 |
| `.GoalStringCSS{line-height:1.13;letter-spacing:0.24px;white-space:nowrap}` | 同值 |
| `.SubText{font-size:12px;line-height:14px;font-weight:500}` | 同值 |

---

## 三、势头图 —— 目标站 recharts 真实源码 → 本站

目标站 momentum 组件源码（`13202.*.js`，原文要点）：

```js
// 数据前后补点
a=[{minute:0,value:0}, ...data, {minute:90.75,value:r}]
// 渐变 offset
_=e=>{let t=Math.max(...e.map(e=>e.value));return t/(t-Math.min(...e.map(e=>e.value)))}
<linearGradient id="splitColor" x1="0" y1="0" x2="0" y2="1">
  <stop offset={_} stopColor={teamColors.home}/>
  <stop offset={_} stopColor={teamColors.away}/>
</linearGradient>
// 单个 Area
<Area type={et[curveType]} dataKey="value" stroke="url(#splitColor)"
      fill="url(#splitColor)" fillOpacity={0.9} activeDot={false} isAnimationActive={false}/>
// 曲线：Bezier / CatmullRom(alpha .5)
et={Bezier, CatmullRom: alpha(.5)}
// 交互
onMouseMove → setCursorMinute(activeLabel)
<ReferenceLine x={cursorMinute} strokeWidth={1.5}/>
<ReferenceDot x={cursorMinute} y={value} r={4} fillOpacity={.5}/>
// X 轴 reversed，tick HT/FT/45+
```

本站 `matlas/render/layout.py` 的 `_CHART_JS` 按上述**逐项实现**：
- 数据补点 `[{minute:0,value:0}, ..., {minute:90.75,value:0}]` ✓
- `split = max/(max-min)`，`<linearGradient id="splitColor">` 双 stop ✓
- **单个** `<Area dataKey="value" fill="url(#splitColor)" fillOpacity={0.9}>` ✓
- X 轴 `reversed:true`，tick `0'/HT/FT` ✓
- `onMouseMove/onMouseLeave` + 十字线 `<line>` + 圆点 `r=4,fillOpacity=.5` ✓

浏览器验证（`www.matlas.top/matches/2026-12-14-002.html` 实况 tab，本地同源）：
```json
{"gradientIds":["splitColor"], "areaFill":"url(#splitColor)",
 "areas":1, "marks":14, "xTicks":["0'","HT","FT"], "svg":true}
```

---

## 四、架构差异（无法做到逐字节相同，如实说明）

目标站是 **Next.js SSR + emotion CSS-in-JS + 客户端 hydrate**；本站是 **Python 静态生成 + 单个 CSS 文件**。
以下层面**架构不同，不可能逐字节一致**，但渲染结果对齐：

1. class 名：目标站是 `css-<hash>-<语义>`（如 `css-1c3t9g9-EventTimeMain`），
   本站用语义名 `EventTimeMain`。语义部分一致，哈希无关渲染。
2. CSS 注入方式：目标站 `<style data-emotion>` 运行时注入；本站构建期写入 `style.css`。
3. React 加载：目标站 Next.js bundle；本站 vendored UMD（React18 + recharts），SW 缓存。

可验证的"代码一致"范围是上表一至三：数据 schema、DOM 语义结构、组件配置、CSS 值。
