import { legacyPage } from '../../lib/legacy';
import { getFmMatchData } from '../../lib/fmMatch';
import { getFmLegacyTabs } from '../../lib/fmLegacyTabs';
import FmMatchPage from './FmMatchPage';
import type { FmTabKey } from './FmShell';

/**
 * 有 fotmob_details 的场次：SSR 直接输出新组件树，复用旧站 header/footer 外壳与实时脚本。
 * 一级标签各自独立页面（facts / lineup / table / stats / compare / detail / intel）。
 *
 * 旧站内容（对比/详情/情报）服务端只注入当前路由那一段，控制首屏负载；
 * 其余两段由客户端点击时 fetch 对应静态路由、抽取 .fmx-legacy-pane 并缓存，不再跳页。
 */
export function renderFmRoute(id: string, tab: FmTabKey) {
  const fmData = getFmMatchData(id);
  if (!fmData) return null;
  const raw = legacyPage(`matches/${id}.html`);
  if (!raw) return null;
  const all = getFmLegacyTabs(id);
  // 未开赛只保留 对比/详情/情报：其它路由（含默认 /match/<id>）一律落到「对比」
  const effTab: FmTabKey = !fmData.finished && !['compare', 'detail', 'intel'].includes(tab) ? 'compare' : tab;
  const legacyTabs = {
    compare: effTab === 'compare' ? all.compare : '',
    detail: effTab === 'detail' ? all.detail : '',
    intel: effTab === 'intel' ? all.intel : '',
  };
  const body = raw.body;
  const mainStart = body.search(/<main\b[^>]*>/);
  const mainOpenEnd = mainStart >= 0 ? body.indexOf('>', mainStart) + 1 : -1;
  const mainClose = body.lastIndexOf('</main>');
  if (mainStart < 0 || mainOpenEnd <= 0 || mainClose <= mainOpenEnd) return null;
  const before = body.slice(0, mainStart);
  const after = body.slice(mainClose + '</main>'.length);
  return (
    <>
      <div dangerouslySetInnerHTML={{ __html: before }} />
      <main className="wrap fmx-main"><FmMatchPage data={fmData} tab={effTab} legacyTabs={legacyTabs} /></main>
      <div suppressHydrationWarning dangerouslySetInnerHTML={{ __html: after }} />
      {raw.scripts.map((code, i) => (
        <script key={i} dangerouslySetInnerHTML={{ __html: code }} />
      ))}
    </>
  );
}
