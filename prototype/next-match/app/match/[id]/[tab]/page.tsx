import { notFound } from 'next/navigation';
import { getFmMatchData, getFmMatchIds } from '../../../../lib/fmMatch';
import { renderFmRoute } from '../../../../components/fm/FmRoute';
import { FM_ALL_TABS, FM_PRE_KEYS } from '../../../../components/fm/FmShell';

export const dynamic = 'force-static';
export const dynamicParams = false;

const TAB_ROUTES = FM_ALL_TABS.filter((t) => t.key !== 'facts');

export function generateStaticParams() {
  const params: { id: string; tab: string }[] = [];
  for (const id of getFmMatchIds()) {
    const data = getFmMatchData(id);
    const finished = !!data?.finished;
    for (const t of TAB_ROUTES) {
      if (!finished && !FM_PRE_KEYS.includes(t.key)) continue;
      params.push({ id, tab: t.route });
    }
  }
  return params;
}

export default function MatchTabPage({ params }: { params: { id: string; tab: string } }) {
  const hit = TAB_ROUTES.find((t) => t.route === params.tab);
  if (!hit) notFound();
  const data = getFmMatchData(params.id);
  // 未开赛场次只有赛前标签（预览/对决/数据/对比/详情/情报）。
  if (data && !data.finished && !FM_PRE_KEYS.includes(hit.key)) notFound();
  const el = renderFmRoute(params.id, hit.key);
  if (!el) notFound();
  return el;
}
