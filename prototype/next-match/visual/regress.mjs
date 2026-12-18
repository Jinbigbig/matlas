/**
 * 发布前像素回归闸门（Step 5）
 *
 * 对每类页面（首页 / 单场 / 联赛 / 球队 / 积分榜 / 列表 / 功能 / 归档）的固定样本
 * 在 1440x1000 DPR1 下截图，与基线逐像素比对；任一超阈值即 exit 1 阻断发布。
 *
 * 用法:
 *   node visual/regress.mjs --dir ../../.publish/matlas-site             # 校验（CI / 发布前）
 *   node visual/regress.mjs --dir ../../.publish/matlas-site --update    # 重建基线（有意改版后）
 *   node visual/regress.mjs --dir ... --only home,match-facts            # 只跑部分样本
 *   node visual/regress.mjs --dir ... --threshold 1.0                    # 阈值（百分比，默认 1.5）
 *
 * 退出码: 0 全部通过；1 有样本超阈值或缺失基线。
 */
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';
import http from 'http';
import { fileURLToPath } from 'url';
import { PNG } from 'pngjs';
import pixelmatch from 'pixelmatch';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '../../..');
const BASE_DIR = path.join(HERE, 'regress-baseline');
const REPORT = path.join(HERE, 'regress-last.json');

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const flag = (k) => args.includes('--' + k);
const SITE = path.resolve(ROOT, opt('dir', '.publish/matlas-site'));
const THRESHOLD = Number(opt('threshold', '1.5'));
const UPDATE = flag('update');
const ONLY = (opt('only', '') || '').split(',').filter(Boolean);
const PREFIX = '/matlas';

const SAMPLES = [
  // 首页（3：默认 / 关注筛选 / 日历弹层）
  { name: 'home', path: `${PREFIX}/`, wait: '.fm-home' },
  { name: 'home-fav', path: `${PREFIX}/`, wait: '.fm-home', actions: [{ click: '#fm-fav-filter' }] },
  { name: 'home-cal', path: `${PREFIX}/`, wait: '.fm-home', actions: [{ click: '.fm-day' }] },
  // 单场页（3：数据 / 对比 / 情报）
  { name: 'match-facts', path: `${PREFIX}/match/2026-12-14-002/`, wait: '.fmx-tabs' },
  { name: 'match-compare', path: `${PREFIX}/match/2026-12-14-002/compare/`, wait: '.fmx-tabs' },
  { name: 'match-intel', path: `${PREFIX}/match/2026-12-14-002/intel/`, wait: '.fmx-tabs' },
  // 联赛（3）
  { name: 'league-epl', path: `${PREFIX}/league/${encodeURIComponent('英超')}/`, wait: 'body' },
  { name: 'league-seriea', path: `${PREFIX}/league/${encodeURIComponent('意甲')}/`, wait: 'body' },
  { name: 'league-ucl', path: `${PREFIX}/league/${encodeURIComponent('欧冠')}/`, wait: 'body' },
  // 球队（3）
  { name: 'team-juve', path: `${PREFIX}/team/${encodeURIComponent('尤文图斯')}/`, wait: 'body' },
  { name: 'team-ars', path: `${PREFIX}/team/${encodeURIComponent('阿森纳')}/`, wait: 'body' },
  { name: 'team-liv', path: `${PREFIX}/team/${encodeURIComponent('利物浦')}/`, wait: 'body' },
  // 积分榜（3）
  { name: 'standings-epl', path: `${PREFIX}/standings/${encodeURIComponent('英超')}/`, wait: 'body' },
  { name: 'standings-seriea', path: `${PREFIX}/standings/${encodeURIComponent('意甲')}/`, wait: 'body' },
  { name: 'standings-ucl', path: `${PREFIX}/standings/${encodeURIComponent('欧冠')}/`, wait: 'body' },
  // 其他主入口（3）
  { name: 'matches', path: `${PREFIX}/matches/`, wait: 'body' },
  { name: 'features', path: `${PREFIX}/features/`, wait: '.feat-grid' },
  { name: 'preview', path: `${PREFIX}/preview/`, wait: 'body' },
];

const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'application/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.ico': 'image/x-icon', '.txt': 'text/plain' };

function startServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      try {
        let u = decodeURIComponent((req.url || '/').split('?')[0]);
        if (u.startsWith(PREFIX)) u = u.slice(PREFIX.length) || '/';
        let rel = u.replace(/^\/+/, '');
        let fp = path.join(SITE, rel);
        if (!fp.startsWith(SITE)) { res.writeHead(403); res.end(); return; }
        if (fs.existsSync(fp) && fs.statSync(fp).isDirectory()) fp = path.join(fp, 'index.html');
        if (!fs.existsSync(fp)) {
          const alt = path.join(SITE, rel, 'index.html');
          if (fs.existsSync(alt)) fp = alt;
        }
        if (!fs.existsSync(fp)) { res.writeHead(404); res.end('not found'); return; }
        res.writeHead(200, { 'Content-Type': MIME[path.extname(fp).toLowerCase()] || 'application/octet-stream' });
        fs.createReadStream(fp).pipe(res);
      } catch (e) { res.writeHead(500); res.end(String(e)); }
    });
    server.listen(0, '127.0.0.1', () => resolve({ server, port: server.address().port }));
  });
}

function readPng(p) { return PNG.sync.read(fs.readFileSync(p)); }

function diffPair(aP, bP) {
  const a = readPng(aP), b = readPng(bP);
  const w = Math.min(a.width, b.width);
  const h = Math.min(a.height, b.height);
  const A = new PNG({ width: w, height: h }), B = new PNG({ width: w, height: h });
  PNG.bitblt(a, A, 0, 0, w, h, 0, 0);
  PNG.bitblt(b, B, 0, 0, w, h, 0, 0);
  const diff = new PNG({ width: w, height: h });
  const n = pixelmatch(A.data, B.data, diff.data, w, h, { threshold: 0.12, includeAA: false, alpha: 0.25 });
  return {
    diffPixels: n, diffPct: +(n / (w * h) * 100).toFixed(3),
    sizeA: [a.width, a.height], sizeB: [b.width, b.height],
    heightDiff: a.height !== b.height,
  };
}

fs.mkdirSync(BASE_DIR, { recursive: true });
const samples = SAMPLES.filter((s) => !ONLY.length || ONLY.includes(s.name));
const { server, port } = await startServer();
const browser = await chromium.launch({ headless: true, args: ['--no-sandbox', '--disable-dev-shm-usage', '--no-proxy-server'] });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1, locale: 'zh-CN', timezoneId: 'Asia/Shanghai' });
const FREEZE = `*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}`;

const results = [];
for (const s of samples) {
  const page = await ctx.newPage();
  const errs = [];
  page.on('pageerror', (e) => errs.push(String(e).slice(0, 120)));
  try {
    await page.goto(`http://127.0.0.1:${port}${s.path}`, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.addStyleTag({ content: FREEZE }).catch(() => {});
    if (s.wait) await page.waitForSelector(s.wait, { timeout: 20000 }).catch(() => {});
    await page.waitForTimeout(900);
    for (const a of s.actions || []) {
      if (a.click) await page.locator(a.click).first().click({ timeout: 4000 }).catch(() => {});
      await page.waitForTimeout(350);
    }
    const shot = path.join(BASE_DIR, `${s.name}${UPDATE ? '' : '.cur'}.png`);
    await page.screenshot({ path: shot, fullPage: true });
    const base = path.join(BASE_DIR, `${s.name}.png`);
    if (UPDATE) {
      results.push({ name: s.name, updated: true, pageErrors: errs.length });
    } else if (!fs.existsSync(base)) {
      results.push({ name: s.name, missingBaseline: true, pageErrors: errs.length });
    } else {
      const d = diffPair(base, shot);
      fs.unlinkSync(shot);
      results.push({ name: s.name, ...d, pass: d.diffPct <= THRESHOLD && !d.heightDiff, pageErrors: errs.length });
    }
  } catch (e) {
    results.push({ name: s.name, error: String(e).slice(0, 160), pass: false });
  } finally {
    await page.close().catch(() => {});
  }
}

await browser.close();
server.close();

if (UPDATE) {
  console.log(JSON.stringify({ updated: results.length, samples: results.map((r) => r.name) }));
  process.exit(0);
}

let failed = 0;
console.log(`\n像素回归（阈值 ${THRESHOLD}%，样本 ${results.length}）`);
console.log('| 样本 | 差异% | 高度 | 页面错误 | 结果 |');
console.log('|---|---:|---|---:|---|');
for (const r of results) {
  if (r.missingBaseline || r.error) {
    failed++;
    console.log(`| ${r.name} | - | - | ${r.pageErrors ?? '-'} | ${r.missingBaseline ? '缺基线' : '异常'} |`);
    continue;
  }
  if (!r.pass) failed++;
  console.log(`| ${r.name} | ${r.diffPct} | ${r.heightDiff ? '高度变化' : '一致'} | ${r.pageErrors} | ${r.pass ? 'PASS' : 'FAIL'} |`);
}
fs.writeFileSync(REPORT, JSON.stringify({ at: new Date().toISOString(), threshold: THRESHOLD, failed, results }, null, 2));
console.log(`\n${failed ? `✗ ${failed} 个样本未通过` : '✓ 全部通过'}`);
process.exit(failed ? 1 : 0);
