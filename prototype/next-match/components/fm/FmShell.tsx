import type { ReactNode } from 'react';
import { BASE } from '../../lib/fmMatch';

export type FmTabKey = 'facts' | 'commentary' | 'lineup' | 'table' | 'stats' | 'h2h';

export const FM_TABS: { key: FmTabKey; label: string; route: string }[] = [
  { key: 'facts', label: '数据', route: '' },
  { key: 'commentary', label: '实况', route: 'commentary' },
  { key: 'lineup', label: '阵容', route: 'lineup' },
  { key: 'table', label: '积分榜', route: 'table' },
  { key: 'stats', label: '技术统计', route: 'stats' },
  { key: 'h2h', label: '对决', route: 'h2h' },
];

export function fmTabHref(id: string, tab: FmTabKey): string {
  const t = FM_TABS.find((x) => x.key === tab);
  const base = `${BASE}/match/${encodeURIComponent(id)}`;
  return t && t.route ? `${base}/${t.route}` : base;
}

export default function FmShell({
  id, activeTab, hero, content, right,
}: {
  id: string;
  activeTab: FmTabKey;
  hero: ReactNode;
  content: ReactNode;
  right: ReactNode;
}) {
  return (
    <div className="fmx">
      <div className="fmx-topbanner" aria-hidden="true" />
      <div className="fmx-layout">
        <div className="fmx-left">
          <section className="fmx-card fmx-header-card">
            {hero}
            <nav className="fmx-tabs" role="tablist" aria-label="比赛栏目">
              {FM_TABS.map((t) => (
                <a
                  key={t.key}
                  href={fmTabHref(id, t.key)}
                  role="tab"
                  id={`match-facts-tab-${t.key}`}
                  aria-selected={activeTab === t.key}
                  className={`fmx-tab${activeTab === t.key ? ' active' : ''}`}
                >{t.label}</a>
              ))}
            </nav>
          </section>
          {content}
        </div>
        <aside className="fmx-right">{right}</aside>
      </div>
    </div>
  );
}
