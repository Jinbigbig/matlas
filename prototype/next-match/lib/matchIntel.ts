import fs from 'fs';
import path from 'path';
import { rewriteLegacyFragment } from './legacy';

/**
 * 阶段 2：比赛详情页「情报」tab 数据层。
 *
 * 情报块由 Python 渲染层 pages.py::_intel_section 生成，内含伤停状态 / 重点关注 /
 * 新闻动态 / 首发阵容 / 核心球员评分五个子面板，并带跨源去重、队名别名防串场、
 * 模板套话裁剪、裸百分比转全角等大量业务口径。
 *
 * 用户对本块的要求是「情报用原来方式内容」，且全局以 1:1 为最高优先级。
 * 因此这里不重算、不臆造：抽取旧站已渲染好的情报 pane，按顶层 <section> 拆成
 * 可直接交给 React 渲染的片段（与 lib/article.ts 同一模式），只做与迁移桥完全
 * 一致的 URL 改写。数据实时性：_site 由 Python build 从同一份 data/*.json 产出，
 * 与旧站同源。
 */

const ROOT = path.resolve(process.cwd(), '../..');
const SITE = path.join(ROOT, '_site');

/** 从一段 HTML 中按 div 配对截取从 open 下标开始的完整 <div> 块，返回其内部 HTML。 */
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
 * 取出顶层 tabs-top 容器里第 7 个 pane（情报）的内部 HTML。
 * 二级 tabs 也有 p1..p4，不能按全文第一个 p7 取错；先用 tabs-top 容器限定范围，
 * 再在该容器内按 class 找到直属的 .hc-pane.p7。
 */
function extractIntelInner(html: string): string | null {
  const top = html.search(/<div\b[^>]*class="[^"]*\bhc-tabs\b[^"]*\btabs-top\b[^"]*"[^>]*>/i);
  if (top < 0) return null;
  const topInner = innerOfDivAt(html, top);
  if (topInner === null) return null;

  const re = /<div\b[^>]*class="([^"]*)"[^>]*>/gi;
  let m: RegExpExecArray | null;
  while ((m = re.exec(topInner)) !== null) {
    const cls = m[1] || '';
    if (/\bhc-pane\b/.test(cls) && /\bp7\b/.test(cls)) {
      return innerOfDivAt(topInner, m.index);
    }
  }
  return null;
}

/** 把 pane 内部按顶层 <section> 切分；返回每个 section 的 class 与内部 HTML。 */
function splitSections(inner: string): { cls: string; html: string }[] {
  const out: { cls: string; html: string }[] = [];
  const re = /<section\b([^>]*)>/gi;
  let m: RegExpExecArray | null;
  while ((m = re.exec(inner)) !== null) {
    const attrs = m[1] || '';
    const cm = /class="([^"]*)"/i.exec(attrs);
    const cls = cm ? cm[1] : '';
    // 从开标签 '>' 之后按深度配对找到 </section>，避免把自身开标签算成嵌套。
    const gt = inner.indexOf('>', m.index);
    let depth = 0;
    let end = -1;
    for (let i = gt + 1; i < inner.length;) {
      const no = inner.indexOf('<section', i);
      const nc = inner.indexOf('</section>', i);
      if (nc < 0) break;
      if (no >= 0 && no < nc) {
        depth += 1;
        i = no + 8;
      } else {
        if (depth === 0) { end = nc; break; }
        depth -= 1;
        i = nc + 10;
      }
    }
    if (end >= 0) {
      out.push({ cls, html: inner.slice(gt + 1, end) });
    }
  }
  return out;
}

export type IntelSection = { cls: string; html: string };
export type IntelData = { sections: IntelSection[] };

export function getMatchIntel(id: string): IntelData {
  const p = path.join(SITE, 'matches', `${id}.html`);
  if (!fs.existsSync(p)) return { sections: [] };
  try {
    const html = fs.readFileSync(p, 'utf-8');
    const inner = extractIntelInner(html);
    if (inner === null) return { sections: [] };
    // 与迁移桥同口径改写内部链接（../news/*.html -> /matlas/news/* 等），再拆 section。
    return { sections: splitSections(rewriteLegacyFragment(inner)) };
  } catch {
    return { sections: [] };
  }
}
