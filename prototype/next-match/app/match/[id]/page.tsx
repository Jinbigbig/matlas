import fs from 'fs';
import path from 'path';
import { legacyPage } from '../../../lib/legacy';
import { getMatchSidebarData } from '../../../lib/matchSidebar';
import { getMatchHeaderData } from '../../../lib/matchHeader';
import SidebarSlot from '../../../components/SidebarSlot';
import HeaderSlot from '../../../components/HeaderSlot';
import IntelSlot from '../../../components/IntelSlot';
import PaneSlot from '../../../components/PaneSlot';
import { getMatchIntel } from '../../../lib/matchIntel';
import { getMatchPanes } from '../../../lib/matchPanes';
import { getFmMatchData } from '../../../lib/fmMatch';
import FmMatchPage from '../../../components/fm/FmMatchPage';

export const dynamic = 'force-static';

const DATA_DIR = path.resolve(process.cwd(), '../..', 'data');

function findMatchDay(id: string): string | null {
  const daysDir = path.join(DATA_DIR, 'days');
  if (!fs.existsSync(daysDir)) return null;
  const files = fs.readdirSync(daysDir).filter((f) => /^\d{4}-\d{2}-\d{2}\.json$/.test(f)).sort().reverse();
  for (const f of files) {
    try {
      const d = JSON.parse(fs.readFileSync(path.join(daysDir, f), 'utf-8'));
      if ((d.matches || []).some((x: any) => x.match_id === id)) return f.slice(0, 10);
    } catch {}
  }
  return null;
}

export function generateStaticParams() {
  const daysDir = path.join(DATA_DIR, 'days');
  if (!fs.existsSync(daysDir)) return [];
  const params: { id: string }[] = [];
  for (const f of fs.readdirSync(daysDir).filter((x) => x.endsWith('.json'))) {
    try {
      const d = JSON.parse(fs.readFileSync(path.join(daysDir, f), 'utf-8'));
      for (const m of d.matches || []) params.push({ id: m.match_id });
    } catch {}
  }
  return params;
}

/**
 * 就地迁移第一步：详情页直接承载现有 Python 站已渲染的 DOM。
 * 右侧常驻栏、情报（原方式原内容）、实况/阵容（赛中赛后）、技术统计、
 * 净胜球、模型视角/进球威胁度/形势分析、返回赛事、进球可点 —— 全部随旧站 DOM 原样继承。
 * 数据方式不变：实时脚本仍轮询 data/live + /api/live。
 */
export default function MatchPage({ params }: { params: { id: string } }) {
  // 阶段 3：有 fotmob_details 的场次走 FotMob DOM 组件树（960+300 两列），
  // SSR 直接输出新组件，仅复用旧站 header/footer 外壳与实时脚本。
  const fmData = getFmMatchData(params.id);
  if (fmData) {
    const raw = legacyPage(`matches/${params.id}.html`);
    if (raw) {
      const body = raw.body;
      const mainStart = body.search(/<main\b[^>]*>/);
      const mainOpenEnd = mainStart >= 0 ? body.indexOf('>', mainStart) + 1 : -1;
      const mainClose = body.lastIndexOf('</main>');
      if (mainStart >= 0 && mainOpenEnd > 0 && mainClose > mainOpenEnd) {
        const before = body.slice(0, mainStart);
        const after = body.slice(mainClose + '</main>'.length);
        return (
          <>
            <div dangerouslySetInnerHTML={{ __html: before }} />
            <main className="wrap fmx-main"><FmMatchPage data={fmData} /></main>
            <div suppressHydrationWarning dangerouslySetInnerHTML={{ __html: after }} />
            {raw.scripts.map((code, i) => (
              <script key={i} dangerouslySetInnerHTML={{ __html: code }} />
            ))}
          </>
        );
      }
    }
  }

  // 阶段 2 兜底：无明细数据的场次仍保留旧站整页 DOM + React 接管（实时/情报等功能不变）。
  const page = legacyPage(`matches/${params.id}.html`, {
    markSidebar: true, markHeader: true, markIntel: true, markPanes: true,
  });
  if (!page) {
    // 旧站没有该 id 的落地页时，退回数据层判断是否存在，给出明确占位（不臆造）
    return <div style={{ padding: 40 }}>该场比赛暂无详情数据 —</div>;
  }
  return (
    <>
      <div dangerouslySetInnerHTML={{ __html: page.body }} />
      <HeaderSlot {...getMatchHeaderData(params.id)} />
      <SidebarSlot {...getMatchSidebarData(params.id)} />
      <PaneSlot panes={getMatchPanes(params.id)} />
      <IntelSlot {...getMatchIntel(params.id)} />
      {page.scripts.map((code, i) => (
        <script key={i} dangerouslySetInnerHTML={{ __html: code }} />
      ))}
    </>
  );
}
