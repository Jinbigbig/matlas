/**
 * 首页切日轻量片段：从 Next 预渲染的日页 HTML 中取出 .fm-home 整块，
 * 输出到发布目录 data/dayfrag/<date>.html（保留页面内已改写的绝对资源路径）。
 *
 * 用法: node scripts/make_dayfrag.mjs <server/app/days> <out/data/dayfrag>
 */
import fs from 'fs';
import path from 'path';

const [srcDir, outDir] = process.argv.slice(2);
if (!srcDir || !outDir) {
  console.error('usage: node make_dayfrag.mjs <server/app/days> <out/data/dayfrag>');
  process.exit(2);
}
if (!fs.existsSync(srcDir)) {
  console.error(`missing: ${srcDir}`);
  process.exit(1);
}
fs.mkdirSync(outDir, { recursive: true });
const DIV = /<(\/?)div\b[^>]*>/gi;
const OPEN = /<div\b[^>]*class="(?:[^"]*\s)?fm-home(?:\s[^"]*)?"[^>]*>/i;
let n = 0;
for (const f of fs.readdirSync(srcDir)) {
  if (!/^\d{4}-\d{2}-\d{2}\.html$/.test(f)) continue;
  const html = fs.readFileSync(path.join(srcDir, f), 'utf8');
  const m = OPEN.exec(html);
  if (!m) continue;
  DIV.lastIndex = m.index;
  let depth = 0;
  let frag = '';
  let t;
  while ((t = DIV.exec(html)) !== null) {
    depth += t[1] === '/' ? -1 : 1;
    if (depth === 0) { frag = html.slice(m.index, t.index + t[0].length); break; }
  }
  if (!frag) continue;
  fs.writeFileSync(path.join(outDir, f), frag);
  n++;
}
console.log(`dayfrag: ${n} 个`);
