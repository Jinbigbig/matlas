/**
 * FotMob matchDetails 批量抓取（Edge 会话通道）：
 * 直连会被 CloudFront 按客户端指纹拦截，改由通过 Turnstile 的 Edge 上下文发起请求，
 * 原始 JSON 落到 .tmp/fm_raw/<fid>.json，随后由 Python 解析入盘。
 *
 * 用法: node prototype/next-match/visual/fotmob_batch_fetch.mjs \
 *         --list .tmp/fm_pending.json --out .tmp/fm_raw [--workers 3]
 */
import { createRequire } from 'module';
import crypto from 'crypto';
import fs from 'fs';
import path from 'path';

const require = createRequire('D:/matlas/prototype/next-match/package.json');
const { chromium } = require('playwright');

const ROOT = 'D:/matlas';
const SECRET = '9e906b50f4831f02b403a1ebbee784b292de97003f2c73fc3d858efe4b4a6a3c';
const FOO = 'production:0c6ea251deb968b0e59ca436c8d17506390adfa6';
const BT = '1797517924831';

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const LIST = path.resolve(ROOT, opt('list', '.tmp/fm_pending.json'));
const OUT = path.resolve(ROOT, opt('out', '.tmp/fm_raw'));
const WORKERS = Number(opt('workers', '3'));
fs.mkdirSync(OUT, { recursive: true });

function xmas(url) {
  const body = { url, code: Date.now() + 60000, foo: FOO, buildTime: BT };
  const sig = crypto.createHash('md5').update(JSON.stringify(body) + SECRET).digest('hex').toUpperCase();
  return Buffer.from(JSON.stringify({ body, signature: sig })).toString('base64');
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const pending = JSON.parse(fs.readFileSync(LIST, 'utf-8'));
const todo = pending.filter((p) => !fs.existsSync(path.join(OUT, p.fid + '.json')));
console.log(`[i] 待抓 ${todo.length}/${pending.length}`);

const PROFILES = [path.join(ROOT, '.tmp', 'edge-golden-profile2'), path.join(ROOT, 'data', '.edge-fotmob-profile')];
const profile = PROFILES.find((p) => fs.existsSync(p)) || PROFILES[1];
const ctx = await chromium.launchPersistentContext(profile, {
  channel: 'msedge', headless: false, ignoreDefaultArgs: ['--enable-automation'],
  args: ['--disable-blink-features=AutomationControlled', '--no-proxy-server', '--disable-dev-shm-usage', '--window-size=1460,1100'],
  viewport: { width: 1440, height: 1000 }, locale: 'zh-CN', timezoneId: 'Asia/Shanghai',
});
const page = ctx.pages()[0] || await ctx.newPage();
await page.goto('https://www.fotmob.com/', { waitUntil: 'domcontentloaded', timeout: 90000 });
for (let i = 0; i < 12; i++) {
  await page.waitForTimeout(2500);
  const t = await page.evaluate(() => document.body.innerText.slice(0, 120)).catch(() => '');
  if (t && !/检查您的浏览器|Verify you are human|确认您是真人|Just a moment|Turnstile/i.test(t)) break;
}

let done = 0, fail = 0, idx = 0;
async function worker(w) {
  while (idx < todo.length) {
    const item = todo[idx++];
    const url = `https://www.fotmob.com/api/data/matchDetails?matchId=${item.fid}`;
    let ok = false;
    for (let attempt = 0; attempt < 3 && !ok; attempt++) {
      try {
        const r = await ctx.request.get(url, {
          headers: { 'x-mas': xmas(url), 'fotmob-client': 'web', 'Accept': 'application/json', 'Referer': 'https://www.fotmob.com/' },
          timeout: 45000,
        });
        if (r.status() === 200) {
          const t = await r.text();
          if (t.startsWith('{')) {
            fs.writeFileSync(path.join(OUT, item.fid + '.json'), t);
            ok = true; done++;
          }
        }
      } catch (e) { /* retry */ }
      if (!ok) await sleep(1200 * (attempt + 1));
    }
    if (!ok) fail++;
    if ((done + fail) % 25 === 0) console.log(`[i] ${done + fail}/${todo.length} ok=${done} fail=${fail}`, w);
    await sleep(120);
  }
}
await Promise.all(Array.from({ length: WORKERS }, (_, i) => worker(i + 1)));
console.log(`[✓] 完成 ok=${done} fail=${fail}`);
await ctx.close().catch(() => {});
process.exit(0);
