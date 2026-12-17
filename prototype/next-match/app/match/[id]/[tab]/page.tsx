import { notFound } from 'next/navigation';
import { getFmMatchIds } from '../../../../lib/fmMatch';
import { renderFmRoute } from '../../../../components/fm/FmRoute';
import { FM_TABS } from '../../../../components/fm/FmShell';

export const dynamic = 'force-static';
export const dynamicParams = false;

const TAB_ROUTES = FM_TABS.filter((t) => t.key !== 'facts');

export function generateStaticParams() {
  const params: { id: string; tab: string }[] = [];
  for (const id of getFmMatchIds()) {
    for (const t of TAB_ROUTES) params.push({ id, tab: t.route });
  }
  return params;
}

export default function MatchTabPage({ params }: { params: { id: string; tab: string } }) {
  const hit = TAB_ROUTES.find((t) => t.route === params.tab);
  if (!hit) notFound();
  const el = renderFmRoute(params.id, hit.key);
  if (!el) notFound();
  return el;
}
