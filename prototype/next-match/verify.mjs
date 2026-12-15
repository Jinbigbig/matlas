// 核验原型 DOM/组件是否与目标站代码证据对齐
// 用法: node verify.mjs
import { chromium } from 'playwright';

const URL = process.env.VERIFY_URL || 'http://127.0.0.1:3111/match/5795363';

const browser = await chromium.launch({
  executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  headless: true,
});
const page = await browser.newPage({ viewport: { width: 1200, height: 900 } });
await page.goto(URL, { waitUntil: 'networkidle' });
await page.waitForTimeout(1200);

const result = await page.evaluate(() => {
  const q = (s) => [...document.querySelectorAll(s)];
  return {
    // 1. emotion class 是否 css-<hash>-<Label>
    emotionClasses: q('[class*="css-"]')
      .map((e) => e.className)
      .filter((c) => typeof c === 'string' && /css-[a-z0-9]+-[A-Za-z]/.test(c))
      .slice(0, 12),
    eventWrappers: q('[class*="MatchEventItemWrapper"]').length,
    timeMains: q('[class*="EventTimeMain"]').length,
    containerGrid: (() => {
      const el = q('[class*="EventContainer"]')[0];
      return el ? getComputedStyle(el).gridTemplateColumns : null;
    })(),
    // 2. recharts 真实 SVG
    svg: q('.recharts-surface').length,
    areas: q('.recharts-area').length,
    gradientIds: q('linearGradient').map((g) => g.id),
    areaFill: (() => {
      const a = q('.recharts-area-area')[0];
      return a ? a.getAttribute('fill') : null;
    })(),
    xTicks: q('.recharts-xAxis .recharts-cartesian-axis-tick-value').map((t) => t.textContent),
    // 3. 数据一致性（读页面渲染出的分数与事件）
    scoreText: q('[class*="ScoreLine"]')[0]?.textContent?.trim() || null,
    goalCount: q('[class*="GoalScoreNumber"]').length,
  };
});

// 4. 交互：hover 图表看是否出现十字线 ReferenceLine
const chart = await page.$('.recharts-wrapper');
let hoverCursor = null;
if (chart) {
  const box = await chart.boundingBox();
  if (box) {
    await page.mouse.move(box.x + box.width * 0.5, box.y + box.height * 0.5);
    await page.waitForTimeout(300);
    hoverCursor = await page.evaluate(() => ({
      refLines: document.querySelectorAll('.recharts-reference-line').length,
      refDots: document.querySelectorAll('.recharts-reference-dot').length,
    }));
  }
}

console.log(JSON.stringify({ ...result, hoverCursor }, null, 2));
await browser.close();
