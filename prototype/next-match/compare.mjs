// 逐元素比对：Next.js 版 vs 旧站版，提取可点元素/按钮/链接文字，输出差异清单。
// 用法：node compare.mjs <next-base-url> <old-base-url-or-file>
import { chromium } from 'playwright';

const NEXT = process.argv[2] || 'http://127.0.0.1:3115';
const OLD = process.argv[3] || 'file:///C:/Users/Jin/matlas/_site';

// 页面对：Next 路由 -> 旧站相对路径
const PAGES = [
  ['/', 'index.html'],
  ['/data', 'data.html'],
  ['/features', 'features.html'],
  ['/screen', 'screen.html'],
  ['/trends', 'trends.html'],
  ['/niche', 'niche.html'],
  ['/strategy', 'strategy.html'],
  ['/elo', 'elo.html'],
  ['/health', 'health.html'],
  ['/leagues', 'leagues/index.html'],
  ['/standings', 'standings/index.html'],
  ['/news', 'news/index.html'],
  ['/review', 'review/index.html'],
  ['/preview', 'preview/index.html'],
  ['/matches', 'matches.html'],
  ['/me', 'me.html'],
  ['/odds', 'odds.html'],
  ['/depth', 'depth/index.html'],
  ['/worldcup', 'worldcup/index.html'],
  ['/match/2026-12-14-001', 'matches/2026-12-14-001.html'],
  ['/match/2026-12-14-006', 'matches/2026-12-14-006.html'],
  ['/league/%E8%8B%B1%E8%B6%85', 'leagues/英超.html'],
  ['/team/%E9%98%BF%E6%A3%AE%E7%BA%B3', 'teams/阿森纳.html'],
];

function snapshot() {
  return {
    title: document.querySelector('h1')?.textContent?.trim() || '',
    headings: [...document.querySelectorAll('h1,h2,h3,h4')].map((e) => e.textContent?.trim()).filter(Boolean).slice(0, 30),
    buttons: [...document.querySelectorAll('button')].map((e) => e.textContent?.trim()).filter(Boolean).slice(0, 20),
    links: [...document.querySelectorAll('a')].map((e) => ({ t: e.textContent?.trim().slice(0, 24), h: e.getAttribute('href') })).filter((x) => x.t).slice(0, 30),
    tables: document.querySelectorAll('table').length,
    rows: document.querySelectorAll('tbody tr').length,
    imgs: document.querySelectorAll('img').length,
    brokenImgs: [...document.querySelectorAll('img')].filter((i) => i.complete && i.naturalWidth === 0).length,
  };
}

const b = await chromium.launch({ executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless: true });
const p = await b.newPage({ viewport: { width: 1400, height: 900 } });
const results = [];
for (const [npath, opath] of PAGES) {
  const row = { page: npath };
  try {
    await p.goto(NEXT + npath, { waitUntil: 'domcontentloaded', timeout: 20000 });
    await p.waitForTimeout(200);
    row.next = await p.evaluate(snapshot);
  } catch (e) { row.next = { error: String(e).slice(0, 80) }; }
  try {
    await p.goto(OLD + '/' + encodeURI(opath), { waitUntil: 'domcontentloaded', timeout: 20000 });
    await p.waitForTimeout(200);
    row.old = await p.evaluate(snapshot);
  } catch (e) { row.old = { error: String(e).slice(0, 80) }; }
  results.push(row);
}
await b.close();

// 输出差异
for (const r of results) {
  const n = r.next || {}, o = r.old || {};
  const diffs = [];
  if (n.title !== o.title) diffs.push(`标题: Next="${n.title}" 旧="${o.title}"`);
  if ((n.tables || 0) !== (o.tables || 0)) diffs.push(`表格数: Next=${n.tables} 旧=${o.tables}`);
  if ((n.rows || 0) !== (o.rows || 0)) diffs.push(`行数: Next=${n.rows} 旧=${o.rows}`);
  if ((n.brokenImgs || 0) > 0) diffs.push(`破图: Next=${n.brokenImgs}`);
  // 按钮差异
  const nb = new Set(n.buttons || []), ob = new Set(o.buttons || []);
  const missB = [...ob].filter((x) => !nb.has(x));
  if (missB.length) diffs.push(`缺按钮: ${missB.slice(0, 6).join('|')}`);
  // 链接文字差异（前 30）
  const nl = new Set((n.links || []).map((x) => x.t)), ol = new Set((o.links || []).map((x) => x.t));
  const missL = [...ol].filter((x) => !nl.has(x));
  if (missL.length) diffs.push(`缺链接文字: ${missL.slice(0, 6).join('|')}`);
  if (diffs.length) {
    console.log(`\n### ${r.page}`);
    diffs.forEach((d) => console.log('  - ' + d));
  }
}
console.log(`\n共比对 ${results.length} 页`);
