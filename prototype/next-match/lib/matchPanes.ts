import fs from 'fs';
import path from 'path';
import { rewriteLegacyFragment } from './legacy';

/**
 * 阶段 2：比赛详情页一级 tabs（数据/实况/阵容/积分榜/技术统计/分析）六个 pane 的数据层。
 *
 * 这些 pane 由 Python 渲染层 pages.py::render_match 的一级 _hc_tabs(top=True) 产出，
 * 每个一级 pane 内部是若干 `<section class="panel">`（或未采集时的 fm-live-note 占位）。
 * 内容业务口径极复杂（二级 tabs、事件流、阵容、技术统计、模型/走势/形势），且用户
 * 要求「用原来方式内容 + 1:1」。因此这里不重算、不臆造：抽取旧站已渲染好的一级 pane，
 * 按顶层 section/div 拆成可交给 React 的片段（与 lib/matchIntel 同一模式），只做与迁移桥
 * 完全一致的 URL 改写。SSR 仍输出旧 DOM，hydration 后由 PaneSlot 逐 pane 接管。
 */

const ROOT = path.resolve(process.cwd(), '../..');
const SITE = path.join(ROOT, '_site');

/** 顶层元素片段：tag = section/div 等真实标签，cls = 原 class，html = 内部 HTML。 */
export type PaneNode = { tag: string; cls: string; html: string };
export type MatchPane = { p: number; nodes: PaneNode[] };

/** 按 div 配对截取从 open 下标开始的完整 <div> 内部 HTML。 */
function innerOfDivAt(html: string, open: number): string | null {
  const gt = html.indexOf('>', open);
  if (gt < 0) return null;
  let depth = 0;
  for (let i = gt + 1; i < html.length;) {
    const nextOpen = html.indexOf('<div', i);
    const nextClose = html.indexOf('</div>', i);
    if (nextClose < 0) return null;
    if (nextOpen >= 0 && nextOpen < nextClose) {
      depth += 1;
      i = nextOpen + 4;
    } else {
      if (depth === 0) return html.slice(gt + 1, nextClose);
      depth -= 1;
      i = nextClose + 6;
    }
  }
  return null;
}

/**
 * 取一级 tabs-top 容器内部，再按「直属 div」切出 7 个 hc-pane 的内部 HTML。
 * 二级/三级 tabs 的 pane 都嵌在直属 pane 内，必须只取直属层，避免串 pane。
 */
function topLevelPaneInners(html: string): Map<number, string> {
  const out = new Map<number, string>();
  const top = html.search(/<div\b[^>]*class="[^"]*\bhc-tabs\b[^"]*\btabs-top\b[^"]*"[^>]*>/i);
  if (top < 0) return out;
  const topInner = innerOfDivAt(html, top);
  if (topInner === null) return out;

  // 扫描 topInner 的直属 <div class="hc-pane pN ...">（depth=0）
  const re = /<div\b([^>]*)>/gi;
  let m: RegExpExecArray | null;
  while ((m = re.exec(topInner)) !== null) {
    const attrs = m[1] || '';
    const cm = /class="([^"]*)"/i.exec(attrs);
    const cls = cm ? cm[1] : '';
    if (!/\bhc-pane\b/.test(cls)) continue;
    const pm = /\bp(\d+)\b/.exec(cls);
    if (!pm) continue;
    // 用配对深度确认这是直属 pane：内部 HTML 完整覆盖到其 </div>
    const inner = innerOfDivAt(topInner, m.index);
    if (inner === null) continue;
    // 直属 pane 的特征：其内部包含的内容不应把外层 topInner 提前闭合；
    // 这里用「该 div 的内部里存在成对的直属 pane 序列之外的闭合」来过滤嵌套 pane。
    // 更稳妥：只保留 p1..p7 且 class 含 hc-pane 的直属元素——通过扫描 topInner 顶层实现。
    out.set(Number(pm[1]), inner);
  }
  return out;
}

/**
 * 真正的「直属 pane」抽取：从 tabs-top 内部按深度栈，只取 depth=0 的 hc-pane。
 * 上面的 topLevelPaneInners 会在嵌套 pane 上也命中同名 pN 而相互覆盖，因此单独实现。
 */
function directPaneInners(html: string): Map<number, string> {
  const out = new Map<number, string>();
  const top = html.search(/<div\b[^>]*class="[^"]*\bhc-tabs\b[^"]*\btabs-top\b[^"]*"[^>]*>/i);
  if (top < 0) return out;
  const topInner = innerOfDivAt(html, top);
  if (topInner === null) return out;

  let depth = 0;
  const re = /<(\/?)div\b([^>]*)>/gi;
  let m: RegExpExecArray | null;
  let captureP: number | null = null;
  let captureStart = -1;
  while ((m = re.exec(topInner)) !== null) {
    const closing = m[1] === '/';
    const attrs = m[2] || '';
    if (!closing) {
      if (depth === 0) {
        const cm = /class="([^"]*)"/i.exec(attrs);
        const cls = cm ? cm[1] : '';
        if (/\bhc-pane\b/.test(cls)) {
          const pm = /\bp(\d+)\b/.exec(cls);
          if (pm) {
            captureP = Number(pm[1]);
            captureStart = m.index + m[0].length;
          }
        }
      }
      depth += 1;
    } else {
      depth -= 1;
      if (depth === 0 && captureP !== null && captureStart >= 0) {
        out.set(captureP, topInner.slice(captureStart, m.index));
        captureP = null;
        captureStart = -1;
      }
    }
  }
  return out;
}

/** 把 pane 内部按顶层 section/div 拆成片段（深度栈，只取 depth=0 元素）。 */
function splitTopNodes(inner: string): PaneNode[] {
  const out: PaneNode[] = [];
  let depth = 0;
  const re = /<(\/?)(section|div)\b([^>]*)>/gi;
  let m: RegExpExecArray | null;
  let cur: { tag: string; cls: string; start: number } | null = null;
  while ((m = re.exec(inner)) !== null) {
    const closing = m[1] === '/';
    const tag = m[2].toLowerCase();
    const attrs = m[3] || '';
    if (!closing) {
      if (depth === 0) {
        const cm = /class="([^"]*)"/i.exec(attrs);
        cur = { tag, cls: cm ? cm[1] : '', start: m.index + m[0].length };
      }
      depth += 1;
    } else {
      depth -= 1;
      if (depth === 0 && cur) {
        out.push({ tag: cur.tag, cls: cur.cls, html: inner.slice(cur.start, m.index) });
        cur = null;
      }
    }
  }
  return out;
}

const cache = new Map<string, MatchPane[]>();

export function getMatchPanes(id: string): MatchPane[] {
  if (cache.has(id)) return cache.get(id)!;
  const p = path.join(SITE, 'matches', `${id}.html`);
  const empty: MatchPane[] = [];
  if (!fs.existsSync(p)) {
    cache.set(id, empty);
    return empty;
  }
  try {
    const html = fs.readFileSync(p, 'utf-8');
    const panes = directPaneInners(html);
    const result: MatchPane[] = [];
    for (let n = 1; n <= 6; n++) {
      const raw = panes.get(n);
      if (raw === undefined) continue;
      // 与迁移桥同口径改写内部链接/资源，保证接管后 DOM 与 SSR 逐字节一致。
      const rewritten = rewriteLegacyFragment(raw);
      const nodes = splitTopNodes(rewritten);
      if (nodes.length) result.push({ p: n, nodes });
    }
    cache.set(id, result);
    return result;
  } catch {
    cache.set(id, empty);
    return empty;
  }
}

// 保留（未使用）以备忘：早期按全文正则抓 pane 会因嵌套串 pane，已由 directPaneInners 取代。
void topLevelPaneInners;
