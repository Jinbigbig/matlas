import fs from 'fs';
import path from 'path';

/**
 * 就地迁移桥：在构建期读取现有 Python 站已渲染好的静态 HTML，
 * 原样取出 <body> 内容与内联脚本，交由 Next.js 页面输出。
 *
 * 这样保证迁移第一步做到：
 *  - DOM 结构与旧站逐字节一致（同一份 render 输出）
 *  - 视觉与旧站完全一致（同一份 assets/style.css）
 *  - 数据方式完全不变（前端仍轮询 data/live + /api/live）
 *  - 运行时脚本（实时/轮播/收藏/跳转）原样保留并执行
 *
 * 后续步骤再把各区块逐步替换成真正的 React 组件。
 */
const ROOT = path.resolve(process.cwd(), '../..');
const SITE = path.join(ROOT, '_site');

/**
 * 站点部署前缀：GH Pages 在 /matlas/ 子路径下，CF 站在根路径。
 * 迁移桥写出的资源/接口绝对路径必须带此前缀，配合 next.config 的 basePath。
 */
const BASE = process.env.NEXT_BASE ? '/' + process.env.NEXT_BASE.replace(/^\/+|\/+$/g, '') : '';

export type LegacyPage = { body: string; scripts: string[]; title: string; description: string };

/** 阶段 2：给顶部比赛卡打标记，供 HeaderSlot 客户端接管；SSR 保留旧 DOM。 */
const HEADER_OPEN_RE = /<div\b([^>]*class="(?:[^"]*\s)?fm-mh(?:\s[^"]*)?"[^>]*)>/i;

/** 阶段 2：给情报 pane（顶层 hc-pane p7）打标记，供 IntelSlot 客户端接管。 */
const INTEL_OPEN_RE = /<div\b([^>]*class="[^"]*\bhc-pane\b[^"]*\bp7\b[^"]*"[^>]*)>/i;

/** 旧站内部 .html 链接 → Next.js 路由路径，保证迁移后站内跳转仍可用 */
function rewriteLinks(html: string): string {
  return html.replace(/(\b(?:href|data-goto)=")([^"]*?)\.html"/g, (_m, pre: string, url: string) => {
    let u = url;
    // abs() 已把 ../ 写成 BASE/ 前缀；先剥掉再统一映射，避免 /matlas/matches/... 漏改。
    if (BASE && (u === BASE || u.startsWith(BASE + '/'))) u = u.slice(BASE.length) || '/';
    if (/^matches\//.test(u)) u = '/match/' + u.slice('matches/'.length);
    else if (/^\/matches\//.test(u)) u = '/match/' + u.slice('/matches/'.length);
    else if (/^\.\.\//.test(u)) u = '/' + u.replace(/^\.\.\//, '');
    else if (/^\.\//.test(u)) u = u.slice(1);
    else if (!/^\//.test(u)) u = '/' + u;
    return pre + BASE + u + '"';
  });
}

/** 阶段 2：给右栏 aside 打标记，供 React 组件在客户端接管；SSR 仍保留旧 DOM。 */
const SIDEBAR_OPEN_RE = /<aside\b([^>]*class="[^"]*\bfm-match-side\b[^"]*"[^>]*)>/i;

/**
 * 按 Next.js 路由段定位旧站 HTML：
 *   ['data']            -> _site/data.html
 *   ['standings','英超'] -> _site/standings/英超.html
 *   ['leagues']         -> _site/leagues/index.html
 *   ['depth']           -> _site/depth/index.html
 */
export function legacyRoute(segments: string[]): LegacyPage | null {
  const seg = segments.map((s) => {
    try { return decodeURIComponent(s); } catch { return s; }
  });
  const candidates: string[] = [];
  if (seg.length === 0) {
    candidates.push('index.html');
  } else {
    // 先试文件（a/b.html），再试目录索引（a/b/index.html）
    candidates.push(seg.join('/') + '.html');
    candidates.push(seg.join('/') + '/index.html');
  }
  for (const rel of candidates) {
    const p = path.join(SITE, rel);
    if (fs.existsSync(p)) return legacyPage(rel);
  }
  return null;
}

/** 相对资源/链接统一改成站点根绝对路径（阶段 2 各数据层复用，保证与迁移桥同口径）。 */
function absUrls(s: string): string {
  return s
    .replace(/src="\.\.\//g, `src="${BASE}/`)
    .replace(/href="\.\.\//g, `href="${BASE}/`)
    .replace(/src="\.\//g, `src="${BASE}/`)
    .replace(/href="\.\//g, `href="${BASE}/`);
}

/** href 绝对路径统一补部署前缀；已带前缀的不重复添加。 */
function prefixHref(html: string): string {
  return html.replace(/\bhref="\/([^"]*)"/g, (_m, rest: string) => {
    const bare = BASE.replace(/^\//, '');
    if (BASE && (rest === bare || rest.startsWith(bare + '/'))) return `href="/${rest}"`;
    return `href="${BASE}/${rest}"`;
  });
}

/**
 * 阶段 2：对从 _site 抽取的 HTML 片段做与迁移桥完全一致的链接/资源改写。
 * 供 MatchIntel 等组件的数据层复用，保证接管后 DOM 与 SSR 逐字节一致。
 */
export function rewriteLegacyFragment(html: string): string {
  return prefixHref(rewriteLinks(absUrls(html)));
}

export function legacyPage(rel: string, options: { markSidebar?: boolean; markHeader?: boolean; markIntel?: boolean } = {}): LegacyPage | null {
  const p = path.join(SITE, rel);
  if (!fs.existsSync(p)) return null;
  const html = fs.readFileSync(p, 'utf-8');

  const titleM = html.match(/<title>([^<]*)<\/title>/);
  const descM = html.match(/<meta name="description" content="([^"]*)"/);
  const title = titleM ? titleM[1] : 'Matlas · 足球赛事量化图谱';
  const description = descM ? descM[1] : '';

  const bodyOpen = html.indexOf('<body');
  let body = html.slice(html.indexOf('>', bodyOpen) + 1, html.lastIndexOf('</body>'));

  // 内联脚本单独抽出，用真正的 <script> 输出（dangerouslySetInnerHTML 注入的 script 不会执行）。
  // 外链脚本与 JSON-LD 留在 body 里（后者不执行也无害；外链后续单独处理）。
  const scripts: string[] = [];
  body = body.replace(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi, (mm, attrs: string, code: string) => {
    if (/\bsrc\s*=/.test(attrs) || /application\/ld\+json/.test(attrs)) return mm;
    scripts.push(code);
    return '';
  });

  // 相对资源前缀统一改成站点根绝对路径（见 rewriteLegacyFragment 注释）。
  body = rewriteLegacyFragment(body);
  // 阶段 2：给右栏 aside 打标记；保留 SSR 旧 DOM，客户端由 React 组件接管。
  if (options.markSidebar) {
    body = body.replace(SIDEBAR_OPEN_RE, (_m, attrs: string) => `<aside${attrs} data-sidebar-slot="1">`);
  }
  // 阶段 2：给顶部比赛卡打标记；外层容器与 data-live-match 保留，React 仅接管子节点。
  if (options.markHeader) {
    body = body.replace(HEADER_OPEN_RE, (_m, attrs: string) => `<div${attrs} data-header-slot="1">`);
  }
  // 阶段 2：给情报 pane（顶层 hc-pane p7）打标记；SSR 保留旧 DOM，客户端由 React 接管。
  if (options.markIntel) {
    body = body.replace(INTEL_OPEN_RE, (_m, attrs: string) => `<div${attrs} data-intel-slot="1">`);
  }

  // 内联脚本里的 ROOT 同样改成站点根，保证脚本内 fetch('data/live/...') 命中部署根
  const absScript = (s: string) => s.replace(/var ROOT = "\.\.\/"/g, `var ROOT = "${BASE}/"`);
  return {
    body,
    scripts: scripts.map(absScript),
    title,
    description,
  };
}
