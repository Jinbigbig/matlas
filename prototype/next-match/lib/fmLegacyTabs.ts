import fs from 'fs';
import path from 'path';
import { rewriteLegacyFragment } from './legacy';

/**
 * 单场页新增一级标签「对比 / 详情 / 情报」数据层。
 *
 * 内容全部来自旧站 Python 渲染层已生成的 `_site/matches/<id>.html`（不重算、不臆造）：
 * - 旧站「数据」标签内嵌二级标签「对比 / 详情」（`_hc_tabs("dv-...", [对比, 详情])`）；
 *   只有一个二级面板有内容时（如未开赛的欧协联场次详情为空），`_hc_tabs` 会直接平铺对比，
 *   此时详情按缺数据留空，由组件显示空态。
 * - 旧站顶层标签「情报」窗格（label 顺序对应 `hc-pane pN`）。
 * 只做与迁移桥一致的链接/资源改写；内联脚本（如趋势图交互）剥离，静态内容保留。
 */

const ROOT = path.resolve(process.cwd(), '../..');
const SITE = path.join(ROOT, '_site');

export type FmLegacyTabs = { compare: string; detail: string; intel: string };

/** 按 div 配对截取 open 处 <div> 的内部 HTML。 */
function innerOfDivAt(html: string, open: number): string | null {
  const gt = html.indexOf('>', open);
  if (gt < 0) return null;
  let depth = 0;
  const re = /<div\b|<\/div>/gi;
  re.lastIndex = gt + 1;
  let m: RegExpExecArray | null;
  while ((m = re.exec(html)) !== null) {
    if (m[0].toLowerCase() === '<div') depth += 1;
    else {
      if (depth === 0) return html.slice(gt + 1, m.index);
      depth -= 1;
    }
  }
  return null;
}

/** 容器内直属的 <div class="hc-pane pN ..."> 内部 HTML（只取 depth=0，不串嵌套 pane）。 */
function directPanes(inner: string): Map<number, string> {
  const out = new Map<number, string>();
  let depth = 0;
  let cur: number | null = null;
  let start = -1;
  const re = /<div\b[^>]*>|<\/div>/gi;
  let m: RegExpExecArray | null;
  while ((m = re.exec(inner)) !== null) {
    if (!/^<\//.test(m[0])) {
      if (depth === 0) {
        const cm = /class="([^"]*)"/i.exec(m[0]);
        const cls = cm ? cm[1] : '';
        const pm = /\bp(\d+)\b/.exec(cls);
        if (/\bhc-pane\b/.test(cls) && pm) {
          cur = Number(pm[1]);
          start = m.index + m[0].length;
        }
      }
      depth += 1;
    } else {
      depth -= 1;
      if (depth === 0 && cur !== null) {
        out.set(cur, inner.slice(start, m.index));
        cur = null;
        start = -1;
      }
    }
  }
  return out;
}

/** 标签顺序（与 pane 序号 1..N 一一对应）：解析第一个 hc-pane 之前的 fm-live-lbl。 */
function paneLabels(inner: string): string[] {
  const firstPane = inner.search(/<div\b[^>]*class="[^"]*\bhc-pane\b/i);
  const prefix = firstPane >= 0 ? inner.slice(0, firstPane) : inner.slice(0, 2000);
  const out: string[] = [];
  const re = /<label\b[^>]*class="[^"]*\bfm-live-lbl\b[^"]*"[^>]*>([^<]+)<\/label>/gi;
  let m: RegExpExecArray | null;
  while ((m = re.exec(prefix)) !== null) out.push(m[1].trim());
  return out;
}

function stripScripts(html: string): string {
  return html.replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, '');
}

const cache = new Map<string, FmLegacyTabs>();

/** 只取某个标签的片段（按标签缓存）。用于按路由注入，避免三段片段全进每页 RSC 负载。 */
export function getFmLegacyTab(id: string, key: 'compare' | 'detail' | 'intel'): string {
  return getFmLegacyTabs(id)[key] || '';
}

export function getFmLegacyTabs(id: string): FmLegacyTabs {
  if (cache.has(id)) return cache.get(id)!;
  const empty: FmLegacyTabs = { compare: '', detail: '', intel: '' };
  const p = path.join(SITE, 'matches', `${id}.html`);
  if (!fs.existsSync(p)) {
    cache.set(id, empty);
    return empty;
  }
  try {
    const html = fs.readFileSync(p, 'utf-8');
    const top = html.search(/<div\b[^>]*class="[^"]*\bhc-tabs\b[^"]*\btabs-top\b[^"]*"[^>]*>/i);
    if (top < 0) {
      cache.set(id, empty);
      return empty;
    }
    const topInner = innerOfDivAt(html, top) || '';
    const panes = directPanes(topInner);
    const labels = paneLabels(topInner);

    // 顶层「情报」pane：按标签顺序定位，找不到标签时回退旧版固定 p7
    let intelRaw = '';
    const intelIdx = labels.indexOf('情报');
    if (intelIdx >= 0) intelRaw = panes.get(intelIdx + 1) || '';
    else intelRaw = panes.get(7) || '';

    // 顶层「数据」pane（p1）：内嵌二级 对比/详情，或平铺对比
    const dataInner = panes.get(1) || '';
    let compareRaw = '';
    let detailRaw = '';
    const nested = dataInner.search(/<div\b[^>]*class="[^"]*\bhc-tabs\b[^"]*"[^>]*>/i);
    if (nested >= 0) {
      const nInner = innerOfDivAt(dataInner, nested) || '';
      const nLabels = paneLabels(nInner);
      const nPanes = directPanes(nInner);
      const ci = nLabels.indexOf('对比');
      const di = nLabels.indexOf('详情');
      if (ci >= 0) compareRaw = nPanes.get(ci + 1) || '';
      if (di >= 0) detailRaw = nPanes.get(di + 1) || '';
    } else {
      compareRaw = dataInner;
    }

    const res: FmLegacyTabs = {
      compare: compareRaw ? rewriteLegacyFragment(stripScripts(compareRaw)) : '',
      detail: detailRaw ? rewriteLegacyFragment(stripScripts(detailRaw)) : '',
      intel: intelRaw ? rewriteLegacyFragment(stripScripts(intelRaw)) : '',
    };
    cache.set(id, res);
    return res;
  } catch {
    cache.set(id, empty);
    return empty;
  }
}
