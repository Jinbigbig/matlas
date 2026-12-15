import fs from 'fs';
import path from 'path';

const SITE_DIR = path.resolve(process.cwd(), '../..', '_site');

/**
 * 长文章正文（review 赛后复盘 / preview AI 报告）：正文是 Python 文章层生成的富文本，
 * 这里抽取旧站已生成 HTML 的 <main> 内容作为数据 —— 100% 逐字一致，不重算、不臆造。
 * 数据实时性：_site 由 Python build 同步产出，与旧站同源。
 */
export function getArticleBody(rel: string): string | null {
  const p = path.join(SITE_DIR, rel);
  if (!fs.existsSync(p)) return null;
  try {
    const html = fs.readFileSync(p, 'utf-8');
    const m = html.match(/<main\b[^>]*>([\s\S]*?)<\/main>/);
    if (!m) return null;
    let body = m[1];
    // 旧站相对链接 → Next.js 路由（保持目标数据一致，仅修正 URL）
    const slug = (s: string) => s.replace(/\.html$/, '').replace(/%([0-9A-F]{2})/g, (_, h) => String.fromCharCode(parseInt(h, 16)));
    body = body
      .replace(/href="\.\.\/matches\/([^"?#]+)\.html"/g, (_, id) => `href="/match/${id}"`)
      .replace(/href="\.\.\/teams\/([^"?#]+)\.html"/g, (_, n) => `href="/team/${slug(n)}"`)
      .replace(/href="\.\.\/leagues\/([^"?#]+)\.html"/g, (_, n) => `href="/league/${slug(n)}"`)
      .replace(/href="\.\.\/standings\/([^"?#]+)\.html"/g, (_, n) => `href="/standings/${slug(n)}"`)
      .replace(/href="\.\.\/review\/([^"?#]+)\.html"/g, (_, id) => `href="/review/${id}"`)
      .replace(/href="\.\.\/preview\/([^"?#]+)\.html"/g, (_, d) => `href="/preview/${d}"`)
      .replace(/href="\.\.\/news\//g, 'href="/news/')
      .replace(/href="\.\.\/worldcup\/?"/g, 'href="/worldcup"');
    // review 页正文里的 index.html 指向 review 索引；preview 页的 index.html 指向 preview 索引
    const indexHref = rel.startsWith('review/') ? '/review' : rel.startsWith('preview/') ? '/preview' : '/';
    body = body.replace(/href="index\.html"/g, `href="${indexHref}"`);
    // preview 正文里同目录的 matches/xxx.html（无 ../ 前缀）
    body = body.replace(/href="matches\/([^"?#]+)\.html"/g, (_, id) => `href="/match/${id}"`)
      .replace(/href="teams\/([^"?#]+)\.html"/g, (_, n) => `href="/team/${slug(n)}"`);
    return body;
  } catch {
    return null;
  }
}

/** 文章页标题（从 HTML title 提取） */
export function getArticleTitle(rel: string): string {
  const p = path.join(SITE_DIR, rel);
  if (!fs.existsSync(p)) return '文章';
  try {
    const html = fs.readFileSync(p, 'utf-8');
    const m = html.match(/<title>([^<]*)<\/title>/);
    return m ? m[1].split('｜')[0].split(' - ')[0] : '文章';
  } catch {
    return '文章';
  }
}

/** 列出某目录下所有文章 id（不含 index） */
export function listArticles(dir: string): string[] {
  const d = path.join(SITE_DIR, dir);
  if (!fs.existsSync(d)) return [];
  return fs.readdirSync(d).filter((f) => f.endsWith('.html') && f !== 'index.html').map((f) => f.slice(0, -5));
}
