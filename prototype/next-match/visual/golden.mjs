/**
 * 像素级金标准采集 + 对比工具（Step 1）
 *
 * 用法:
 *   node visual/golden.mjs --id 2026-12-14-002 --fm 5749784
 *   node visual/golden.mjs --id 2026-12-14-002 --fm 5749784 --ours http://localhost:3000/match/2026-12-14-002/
 *
 * 约定:
 *   - 固定视口 1440x1000 / DPR 1 / zh-CN / Asia/Shanghai / 禁用动画与光标
 *   - 目标站 FotMob 需过 Cloudflare Turnstile：用真实 Edge 持久化配置（headed），
 *     profile 固定在 D:/matlas/.tmp/edge-golden-profile2，首次人工过一次验证后可长期复用。
 *   - 我方站点用 headless Chromium 抓取。
 *   - 产物写入 visual/golden/<id>/：target.* / ours.* / diff.* / metrics.json / REPORT.md
 *
 * 验收口径: 同视口下 viewport 截图 pixel diff < 1%（结构/颜色/字体整体一致），
 *           full 页按较短一方高度对齐对比，差异热点用分带数值定位。
 */
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { PNG } from 'pngjs';
import pixelmatch from 'pixelmatch';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '../..');
const OUT_BASE = path.join(HERE, 'golden');
const EDGE_PROFILE = 'D:/matlas/.tmp/edge-golden-profile2';

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const ID = opt('id', '2026-12-14-002');
const FM = opt('fm', '5749784');
const OURS = opt('ours', `https://www.matlas.top/match/${ID}/`);
const TARGET = opt('target', `https://www.fotmob.com/match/${FM}`);
const SETTLE_OURS = Number(opt('settle-ours', '6000'));
const SETTLE_TARGET = Number(opt('settle-target', '9000'));

const VIEWPORT = { width: 1440, height: 1000 };
const OUT = path.join(OUT_BASE, ID);
fs.mkdirSync(OUT, { recursive: true });

const FREEZE_CSS = `
*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important;scroll-behavior:auto!important}
html{scrollbar-width:none!important}
html::-webkit-scrollbar,body::-webkit-scrollbar{display:none!important;width:0!important;height:0!important}
`;

async function settle(page, ms) {
  await page.addStyleTag({ content: FREEZE_CSS }).catch(() => {});
  // 先滚一遍触发懒加载，再回到顶部
  await page.evaluate(async () => {
    const h = document.documentElement.scrollHeight;
    for (let y = 0; y <= h; y += 700) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); }
    window.scrollTo(0, 0);
  }).catch(() => {});
  await page.waitForTimeout(ms);
  await page.evaluate(() => window.scrollTo(0, 0)).catch(() => {});
  await page.waitForTimeout(600);
}

async function collectMetrics(page, tag) {
  return await page.evaluate((tag) => {
    const cs = (el, props) => {
      if (!el) return null;
      const s = getComputedStyle(el);
      const o = {};
      for (const p of props) o[p] = s.getPropertyValue(p);
      const r = el.getBoundingClientRect();
      return { ...o, box: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) } };
    };
    const props = ['font-family', 'font-size', 'font-weight', 'line-height', 'color', 'background-color', 'letter-spacing'];
    const h1 = document.querySelector('h1');
    const main = document.querySelector('main') || document.body.firstElementChild;
    const grids = [...document.querySelectorAll('div,section,main')].filter(e => {
      const s = getComputedStyle(e); const r = e.getBoundingClientRect();
      const cols = s.gridTemplateColumns.trim().split(/\s+/);
      return s.display === 'grid' && r.width >= 900 && r.width <= 1300 && cols.length === 2;
    }).sort((a, b) => b.getBoundingClientRect().width - a.getBoundingClientRect().width);
    const grid = grids[0] ? (() => { const r = grids[0].getBoundingClientRect(); const s = getComputedStyle(grids[0]); return { box: { x: Math.round(r.x), w: Math.round(r.width) }, columns: s.gridTemplateColumns, gap: s.gap }; })() : null;
    const imgs = [...document.images];
    return {
      tag,
      url: location.href,
      title: document.title,
      viewport: { w: innerWidth, h: innerHeight, dpr: devicePixelRatio },
      doc: { scrollW: document.documentElement.scrollWidth, scrollH: document.documentElement.scrollHeight },
      body: cs(document.body, props),
      h1: h1 ? { text: (h1.innerText || '').trim().slice(0, 120), ...cs(h1, props) } : null,
      main: main ? cs(main, ['width', 'max-width', 'margin-left', 'padding-left']) : null,
      grid,
      images: { total: imgs.length, broken: imgs.filter(i => i.complete && i.naturalWidth === 0).length, brokenSrc: imgs.filter(i => i.complete && i.naturalWidth === 0).map(i => i.currentSrc || i.src).slice(0, 8) },
      tabs: [...document.querySelectorAll('[role=tab], .hc-tab, [data-tab]')].slice(0, 20).map(e => (e.innerText || '').trim()).filter(Boolean),
    };
  }, tag);
}

async function captureTarget() {
  const ctx = await chromium.launchPersistentContext(EDGE_PROFILE, {
    channel: 'msedge', headless: false,
    ignoreDefaultArgs: ['--enable-automation'],
    args: ['--disable-blink-features=AutomationControlled', '--no-proxy-server', '--disable-dev-shm-usage', '--window-size=1460,1100'],
    viewport: VIEWPORT, deviceScaleFactor: 1, locale: 'zh-CN', timezoneId: 'Asia/Shanghai',
  });
  const page = ctx.pages()[0] || await ctx.newPage();
  await page.goto(TARGET, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await settle(page, SETTLE_TARGET);
  const text = await page.evaluate(() => document.body.innerText.slice(0, 120)).catch(() => '');
  const blocked = /确认您是真人|Verify you are human|Just a moment/i.test(text);
  if (blocked) { await ctx.close(); throw new Error('目标站被 Turnstile 拦截：请在 headed Edge 中人工完成验证后重跑（profile: ' + EDGE_PROFILE + '）'); }
  const metrics = await collectMetrics(page, 'target');
  const html = await page.content();
  await page.screenshot({ path: path.join(OUT, 'target.view.png') });
  await page.screenshot({ path: path.join(OUT, 'target.full.png'), fullPage: true });
  await ctx.close();
  fs.writeFileSync(path.join(OUT, 'target.html'), html);
  return metrics;
}

async function captureOurs() {
  const browser = await chromium.launch({ headless: true, args: ['--no-sandbox', '--disable-dev-shm-usage', '--no-proxy-server'] });
  const ctx = await browser.newContext({ viewport: VIEWPORT, deviceScaleFactor: 1, locale: 'zh-CN', timezoneId: 'Asia/Shanghai' });
  const page = await ctx.newPage();
  await page.goto(OURS, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await settle(page, SETTLE_OURS);
  const metrics = await collectMetrics(page, 'ours');
  const html = await page.content();
  await page.screenshot({ path: path.join(OUT, 'ours.view.png') });
  await page.screenshot({ path: path.join(OUT, 'ours.full.png'), fullPage: true });
  await browser.close();
  fs.writeFileSync(path.join(OUT, 'ours.html'), html);
  return metrics;
}

function readPng(p) { return PNG.sync.read(fs.readFileSync(p)); }

function diffPair(aPath, bPath, outPath) {
  const a = readPng(aPath), b = readPng(bPath);
  const w = Math.min(a.width, b.width);
  const h = Math.min(a.height, b.height);
  // 尺寸不同时按左上对齐裁到公共区域，剩余区域单独统计
  const A = new PNG({ width: w, height: h });
  const B = new PNG({ width: w, height: h });
  PNG.bitblt(a, A, 0, 0, w, h, 0, 0);
  PNG.bitblt(b, B, 0, 0, w, h, 0, 0);
  const diff = new PNG({ width: w, height: h });
  const n = pixelmatch(A.data, B.data, diff.data, w, h, { threshold: 0.12, includeAA: false, alpha: 0.25, diffColor: [230, 30, 30], aaColor: [255, 200, 0] });
  fs.writeFileSync(outPath, PNG.sync.write(diff));
  // 分带差异（每 250px）
  const bands = [];
  for (let y0 = 0; y0 < h; y0 += 250) {
    const y1 = Math.min(h, y0 + 250);
    let changed = 0;
    for (let y = y0; y < y1; y++) {
      for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4;
        if (diff.data[i] !== A.data[i] || diff.data[i + 1] !== A.data[i + 1] || diff.data[i + 2] !== A.data[i + 2]) {
          // 仅统计被标红的像素（像素差异超过阈值）
          if (diff.data[i] > 150 && diff.data[i + 1] < 120) changed++;
        }
      }
    }
    bands.push({ y0, y1, pct: +(changed / (w * (y1 - y0)) * 100).toFixed(2) });
  }
  return { width: w, height: h, aSize: [a.width, a.height], bSize: [b.width, b.height], diffPixels: n, diffPct: +(n / (w * h) * 100).toFixed(2), bands };
}

function line(a, b) { return a === b ? `SAME  ${a}` : `DIFF  target=${a}  ours=${b}`; }

function report(t, o, viewDiff, fullDiff, outDir) {
  const rows = [];
  rows.push('# 金标准对比报告 — ' + ID);
  rows.push('');
  rows.push('- 目标站: ' + TARGET);
  rows.push('- 我方站: ' + OURS);
  rows.push('- 视口: 1440x1000 DPR1 zh-CN Asia/Shanghai，动画/光标冻结');
  rows.push('- 采集时间: ' + new Date().toISOString());
  rows.push('');
  rows.push('## 像素差异');
  rows.push('');
  rows.push('| 区域 | 尺寸 | 差异像素 | 差异占比 |');
  rows.push('|---|---|---:|---:|');
  rows.push(`| Viewport (1440x1000) | ${viewDiff.width}x${viewDiff.height} | ${viewDiff.diffPixels} | **${viewDiff.diffPct}%** |`);
  rows.push(`| Full page (公共高度) | ${fullDiff.width}x${fullDiff.height} | ${fullDiff.diffPixels} | **${fullDiff.diffPct}%** |`);
  rows.push('');
  rows.push('- 目标站整页高度: ' + t.doc.scrollH + ' / 我方: ' + o.doc.scrollH + ' （整页截图 ' + t.doc.scrollH + ' vs ' + o.doc.scrollH + '）');
  rows.push('');
  rows.push('## 关键指标');
  rows.push('');
  rows.push('| 指标 | 目标站 | 我方 | 判定 |');
  rows.push('|---|---|---|---|');
  const bf = (x) => x ? `${x['font-family']} / ${x['font-size']} / lh ${x['line-height']} / w ${x['font-weight']}` : '-';
  rows.push(`| body 字体 | ${bf(t.body)} | ${bf(o.body)} | ${bf(t.body) === bf(o.body) ? '✓' : '✗'} |`);
  rows.push(`| body 前景色 | ${t.body?.color} | ${o.body?.color} | ${t.body?.color === o.body?.color ? '✓' : '✗'} |`);
  rows.push(`| body 背景色 | ${t.body?.['background-color']} | ${o.body?.['background-color']} | ${t.body?.['background-color'] === o.body?.['background-color'] ? '✓' : '✗'} |`);
  const h1Hidden = t.h1 && o.h1 && t.h1.box.w <= 2 && o.h1.box.w <= 2;
  rows.push(`| h1 文案 | ${t.h1?.text ?? '-'} | ${o.h1?.text ?? '-'} | — |`);
  rows.push(`| h1 可见性 | ${t.h1 ? `${t.h1.box.w}x${t.h1.box.h}` : '-'} | ${o.h1 ? `${o.h1.box.w}x${o.h1.box.h}` : '-'} | ${h1Hidden ? 'sr-only（均隐藏，不影响像素）' : '✗'} |`);
  rows.push(`| 内容栅格宽度 | ${t.grid?.box.w ?? '-'} | ${o.grid?.box.w ?? '-'} | ${t.grid?.box.w === o.grid?.box.w ? '✓' : '✗'} |`);
  rows.push(`| 栅格列/间距 | ${t.grid ? `${t.grid.columns} / ${t.grid.gap}` : '-'} | ${o.grid ? `${o.grid.columns} / ${o.grid.gap}` : '-'} | ${t.grid && o.grid && t.grid.columns === o.grid.columns && t.grid.gap === o.grid.gap ? '✓' : '✗'} |`);
  rows.push(`| 内容区左边距 | ${t.grid ? t.grid.box.x : '-'}px | ${o.grid ? o.grid.box.x : '-'}px | ${t.grid && o.grid && t.grid.box.x === o.grid.box.x ? '✓' : '✗'} |`);
  rows.push(`| 图片总数 / 破图 | ${t.images.total} / ${t.images.broken} | ${o.images.total} / ${o.images.broken} | — |`);
  rows.push(`| 文档宽 x 高 | ${t.doc.scrollW}x${t.doc.scrollH} | ${o.doc.scrollW}x${o.doc.scrollH} | — |`);
  rows.push('');
  rows.push('## full page 差异分带（每 250px）');
  rows.push('');
  rows.push('| 纵向区间 | 目标/我方差异占比 |');
  rows.push('|---|---|');
  for (const b of fullDiff.bands) rows.push(`| ${b.y0}-${b.y1}px | ${b.pct}% |`);
  rows.push('');
  rows.push('## 产物');
  rows.push('- target.view.png / target.full.png / target.html');
  rows.push('- ours.view.png / ours.full.png / ours.html');
  rows.push('- diff.view.png / diff.full.png（红色=差异像素，黄色=抗锯齿差异）');
  rows.push('');
  const md = rows.join('\n');
  fs.writeFileSync(path.join(outDir, 'REPORT.md'), md);
  return md;
}

const t = await captureTarget();
const o = await captureOurs();
const viewDiff = diffPair(path.join(OUT, 'target.view.png'), path.join(OUT, 'ours.view.png'), path.join(OUT, 'diff.view.png'));
const fullDiff = diffPair(path.join(OUT, 'target.full.png'), path.join(OUT, 'ours.full.png'), path.join(OUT, 'diff.full.png'));
fs.writeFileSync(path.join(OUT, 'metrics.json'), JSON.stringify({ id: ID, targetUrl: TARGET, oursUrl: OURS, viewport: VIEWPORT, target: t, ours: o, viewDiff, fullDiff }, null, 2));
const md = report(t, o, viewDiff, fullDiff, OUT);
console.log(md);
