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
 * 动态列出某类归档页的路由参数，直接读 _site 下已渲染好的 .html 文件名。
 * 与 legacyRoute 同源：凡 Python 构建生成了源页的，这里一定会生成对应静态路由。
 * 这样新增交易日/场次/球队时无需手改硬编码数组，从根上消除「漏一个就 404」的通病。
 *
 * @param dir   _site 下的目录名，如 'days' / 'review' / 'teams'
 * @returns     去掉 .html 后缀的文件名数组（已排除 index）；目录不存在时返回 []
 */
export function legacyParamValues(dir: string): string[] {
  const full = path.join(SITE, dir);
  if (!fs.existsSync(full)) return [];
  try {
    return fs.readdirSync(full)
      .filter((f) => f.endsWith('.html') && f !== 'index.html')
      .map((f) => f.slice(0, -'.html'.length))
      .sort();
  } catch {
    return [];
  }
}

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

/**
 * 阶段 2：给一级 tabs-top 容器里的直属 hc-pane p1..p6 打标记，供 PaneSlot 接管。
 * 必须用深度栈只取直属层——二级 tabs 内也有 p1..p4，简单正则会误伤。
 */
function markTopPanes(body: string): string {
  const top = body.search(/<div\b[^>]*class="[^"]*\bhc-tabs\b[^"]*\btabs-top\b[^"]*"[^>]*>/i);
  if (top < 0) return body;
  const openEnd = body.indexOf('>', top);
  if (openEnd < 0) return body;
  const re = /<(\/?)div\b[^>]*>/gi;
  re.lastIndex = openEnd + 1;
  const inserts: { pos: number; p: number }[] = [];
  let localDepth = 0;
  let m: RegExpExecArray | null;
  while ((m = re.exec(body)) !== null) {
    if (m[1] !== '/') {
      if (localDepth === 0) {
        const cm = /class="([^"]*)"/i.exec(m[0]);
        const cls = cm ? cm[1] : '';
        if (/\bhc-pane\b/.test(cls)) {
          const pm = /\bp(\d+)\b/.exec(cls);
          if (pm) {
            const n = Number(pm[1]);
            // 标记必须作为属性插到开标签的 '>' 之前，不能放到标签之后——
            // 否则会变成可见文本节点泄漏到页面，且 querySelector('[data-pane-slot=N]') 找不到元素。
            if (n >= 1 && n <= 6) inserts.push({ pos: m.index + m[0].length - 1, p: n });
          }
        }
      }
      localDepth += 1;
    } else {
      localDepth -= 1;
      // 从容器开标签之后开始扫描：直属 pane 闭合是 1→0（继续下一个 pane），
      // 容器自身闭合才是 0→-1（停止）。用 <=0 会在第一个 pane 处提前 break。
      if (localDepth < 0) break; // 容器自身闭合
    }
  }
  // 从后往前插入，避免前面的插入改变后面位置
  for (let i = inserts.length - 1; i >= 0; i--) {
    const { pos, p } = inserts[i];
    body = body.slice(0, pos) + ` data-pane-slot="${p}"` + body.slice(pos);
  }
  return body;
}

/** 把源页相对路径（如 preview/index.html、days/2026-12-17.html）解析成所在目录。 */
function pageDirOf(rel: string): string {
  const norm = rel.replace(/\\/g, '/');
  const dir = norm.includes('/') ? norm.slice(0, norm.lastIndexOf('/')) : '';
  return dir.replace(/^\/+|\/+$/g, '');
}

/**
 * 旧站内部 .html 链接 → Next.js 路由路径，保证迁移后站内跳转仍可用。
 * pageDir 为当前源页所在目录：列表页（如 preview/index.html）里的
 * href="2026-12-16.html" 是相对本目录的，必须还原为 /preview/2026-12-16，
 * 否则会被错误解析成站点根 /2026-12-16。
 */
function rewriteLinks(html: string, pageDir = ''): string {
  const dir = pageDir ? pageDir.replace(/^\/+|\/+$/g, '') + '/' : '';
  return html.replace(/(\b(?:href|data-goto)=")([^"]*?)\.html"/g, (_m, pre: string, url: string) => {
    let u = url;
    // 剥掉重复的 BASE 前缀（absUrls 可能已加，data-goto 则没有，统一在此处理）。
    if (BASE && (u === BASE || u.startsWith(BASE + '/'))) u = u.slice(BASE.length) || '/';
    // 先把 ../ / ./ 归一到根相对路径，再做 matches→match 映射。
    // 关键：data-goto 不经 absUrls，值仍是 ../matches/x.html；若先走 ../ 分支会在
    // else-if 链里跳过 matches 映射，产生 /matlas/matches/... 这种 404 链接。
    if (/^\.\.\//.test(u)) u = '/' + u.replace(/^\.\.\//, '');
    else if (/^\.\//.test(u)) u = '/' + u.slice(2);
    else if (!/^\//.test(u)) u = '/' + dir + u;
    if (/^\/matches\//.test(u)) u = '/match/' + u.slice('/matches/'.length);
    else if (/^\/?index$/.test(u)) u = '/'; // 返回赛事首页：index.html -> 站点根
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
    .replace(/href="\.\//g, `href="${BASE}/`)
    .replace(/src="assets\//g, `src="${BASE}/assets/`)
    .replace(/href="assets\//g, `href="${BASE}/assets/`);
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
 * 旧站根相对链接（如 features 页的 href="preview/"、href="days/"）在 Next 子路由下
 * 会解析成 /matlas/features/preview/ → 404。统一补成站点根（含 BASE），
 * 与旧站根目录部署语义一致；跳过已带协议/锚点/根路径及内联脚本拼接串。
 */
function prefixRelativeHref(html: string, pageDir = ''): string {
  const dir = pageDir ? pageDir.replace(/^\/+|\/+$/g, '') + '/' : '';
  return html.replace(/\bhref="([^"]*)"/g, (m, url: string) => {
    if (!url) return m;
    if (/^(\/|#|https?:|mailto:|javascript:|data:)/i.test(url)) return m;
    if (/['"+{}]|^\.\.?\//.test(url)) return m;
    return `href="${BASE}/${dir}${url}"`;
  });
}

/** 按源页所在目录做链接改写（legacyPage 使用；子目录页的相对链接才不会被丢层）。 */
function rewriteLegacyFragmentFor(html: string, pageDir: string): string {
  return prefixHref(prefixRelativeHref(rewriteLinks(absUrls(html), pageDir), pageDir));
}

/**
 * 阶段 2：对从 _site 抽取的 HTML 片段做与迁移桥完全一致的链接/资源改写。
 * 供 MatchIntel 等组件的数据层复用，保证接管后 DOM 与 SSR 逐字节一致。
 */
export function rewriteLegacyFragment(html: string): string {
  return rewriteLegacyFragmentFor(html, '');
}

export function legacyPage(rel: string, options: { markSidebar?: boolean; markHeader?: boolean; markIntel?: boolean; markPanes?: boolean } = {}): LegacyPage | null {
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
    if (/\bsrc\s*=/.test(attrs) || /application\/(?:ld\+)?json\b/.test(attrs)) return mm;
    scripts.push(code);
    return '';
  });

  // 相对资源前缀统一改成站点根绝对路径（见 rewriteLegacyFragment 注释）。
  // 传入源页目录：preview/index.html 等子目录列表页里的相对 .html 链接按本目录解析。
  body = rewriteLegacyFragmentFor(body, pageDirOf(rel));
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
  // 阶段 2：给一级 tabs 的直属 pane p1..p6 打标记；SSR 保留旧 DOM，客户端由 PaneSlot 接管。
  if (options.markPanes) {
    body = markTopPanes(body);
  }

  // 内联脚本里的 ROOT / PREFIX 同样改成站点根：
  // - ROOT 保证 fetch('data/live/...') 命中部署根
  // - PREFIX 保证势头图 vendor 脚本在 Next 子路径路由（/matlas/match/ID/）下能正确加载
  const absScript = (s: string) => s
    // 无论原值是 "" / "../" / "../../"，统一改成站点部署根（GH=/matlas/，CF=/）。
    .replace(/var ROOT = "[^"]*"/g, `var ROOT = "${BASE}/"`)
    // Service Worker 注册路径：旧页 ../sw.js 在 Next 子路由下会落到 /match/sw.js 404，统一改站点根
    .replace(/register\("\.\.\/sw\.js"\)/g, `register("${BASE}/sw.js")`)
    .replace(/var PREFIX = '[^']*'/g, `var PREFIX = '${BASE}/'`)
    // 注入站点部署前缀全局变量，供日期跳转等逻辑无歧义判断 clean URL 口径。
    .replace(
      /function fmJumpToDate\(dateStr, pre, fromChange\) \{/g,
      `window.__SITE_BASE__ = ${JSON.stringify(BASE)};\nfunction fmJumpToDate(dateStr, pre, fromChange) {`,
    );
  return {
    body,
    scripts: scripts.map(absScript),
    title,
    description,
  };
}
