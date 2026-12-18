/**
 * FotMob 会话刷新：用 Edge 过 Turnstile，把 Cookie 写入 data/.fotmob_session.json
 * 供 scripts/collectors/_fetch_fotmob_details.py 使用（接口 403 TURNSTILE_REQUIRED 时调用）。
 *
 * 用法: node prototype/next-match/visual/fotmob_session.mjs
 */
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';

const require = createRequire('D:/matlas/prototype/next-match/package.json');
const { chromium } = require('playwright');

const ROOT = 'D:/matlas';
const OUT = path.join(ROOT, 'data', '.fotmob_session.json');
const PROFILES = [
  path.join(ROOT, '.tmp', 'edge-golden-profile2'),
  path.join(ROOT, 'data', '.edge-fotmob-profile'),
];
const CHALLENGE = /检查您的浏览器|Verify you are human|确认您是真人|Just a moment|Turnstile/i;

async function run(headless) {
  const profile = PROFILES.find((p) => fs.existsSync(p)) || PROFILES[1];
  fs.mkdirSync(profile, { recursive: true });
  const ctx = await chromium.launchPersistentContext(profile, {
    channel: 'msedge', headless,
    ignoreDefaultArgs: ['--enable-automation'],
    args: ['--disable-blink-features=AutomationControlled', '--no-proxy-server', '--disable-dev-shm-usage', '--window-size=1460,1100'],
    viewport: { width: 1440, height: 1000 }, locale: 'zh-CN', timezoneId: 'Asia/Shanghai',
  });
  try {
    const page = ctx.pages()[0] || await ctx.newPage();
    await page.goto('https://www.fotmob.com/', { waitUntil: 'domcontentloaded', timeout: 90000 });
    let passed = false;
    for (let i = 0; i < 12; i++) {
      await page.waitForTimeout(2500);
      const t = await page.evaluate(() => document.body.innerText.slice(0, 120)).catch(() => '');
      if (t && !CHALLENGE.test(t)) { passed = true; break; }
    }
    if (!passed) return false;
    const cookies = await ctx.cookies('https://www.fotmob.com');
    if (!cookies.some((c) => c.name === 'turnstile_verified')) return false;
    const ua = await page.evaluate(() => navigator.userAgent);
    const cookie = cookies.map((c) => `${c.name}=${c.value}`).join('; ');
    fs.writeFileSync(OUT, JSON.stringify({
      cookie, ua, fetched_at: new Date().toISOString(),
    }), 'utf-8');
    return true;
  } finally {
    await ctx.close().catch(() => {});
  }
}

let ok = false;
try { ok = await run(false); } catch (e) { ok = false; }
if (!ok) { try { ok = await run(true); } catch (e) { ok = false; } }
process.stdout.write(ok ? 'ok' : 'fail');
process.exit(ok ? 0 : 1);
