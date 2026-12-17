import { legacyPage } from '../../lib/legacy';
import { getFmMatchData } from '../../lib/fmMatch';
import { getFmLegacyTabs } from '../../lib/fmLegacyTabs';
import FmMatchPage from './FmMatchPage';
import type { FmTabKey } from './FmShell';

/**
 * 有 fotmob_details 的场次：SSR 直接输出新组件树，复用旧站 header/footer 外壳与实时脚本。
 * 一级标签各自独立页面（facts / lineup / table / stats / compare / detail / intel）。
 */
export function renderFmRoute(id: string, tab: FmTabKey) {
  const fmData = getFmMatchData(id);
  if (!fmData) return null;
  const raw = legacyPage(`matches/${id}.html`);
  if (!raw) return null;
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
      <main className="wrap fmx-main"><FmMatchPage data={fmData} tab={tab} legacyTabs={getFmLegacyTabs(id)} /></main>
      <div suppressHydrationWarning dangerouslySetInnerHTML={{ __html: after }} />
      {raw.scripts.map((code, i) => (
        <script key={i} dangerouslySetInnerHTML={{ __html: code }} />
      ))}
    </>
  );
}
