/** 单场页一级标签：各自有独立静态路由（直接访问/刷新可用），点击时同页切换并更新 hash（对齐目标站 #<id>:tab=key）。 */
import type { ReactNode } from 'react';
import { BASE } from '../../lib/fmBase';

export type FmTabKey = 'facts' | 'commentary' | 'lineup' | 'table' | 'stats' | 'h2h';

export const FM_TABS: { key: FmTabKey; label: string; route: string; hashKey: string }[] = [
  { key: 'facts', label: '数据', route: '', hashKey: 'facts' },
  { key: 'commentary', label: '实况', route: 'commentary', hashKey: 'ticker' },
  { key: 'lineup', label: '阵容', route: 'lineup', hashKey: 'lineup' },
  { key: 'table', label: '积分榜', route: 'table', hashKey: 'table' },
  { key: 'stats', label: '技术统计', route: 'stats', hashKey: 'stats' },
  { key: 'h2h', label: '对决', route: 'h2h', hashKey: 'h2h' },
];

export function fmHashKey(tab: FmTabKey): string {
  return FM_TABS.find((x) => x.key === tab)?.hashKey || 'facts';
}

export function fmTabFromHash(hash: string, id: string): FmTabKey | null {
  const h = (hash || '').replace(/^#/, '');
  const m = /:tab=([a-z]+)/i.exec(h);
  if (!m) return null;
  const key = m[1].toLowerCase();
  const hit = FM_TABS.find((t) => t.hashKey === key || t.key === key);
  return hit ? hit.key : null;
}

export function fmTabHref(id: string, tab: FmTabKey): string {
  const t = FM_TABS.find((x) => x.key === tab);
  const base = `${BASE}/match/${encodeURIComponent(id)}`;
  return t && t.route ? `${base}/${t.route}` : base;
}

export default function FmShell({
  id, activeTab, hero, content, right, onTab,
}: {
  id: string;
  activeTab: FmTabKey;
  hero: ReactNode;
  content: ReactNode;
  right: ReactNode;
  onTab?: (tab: FmTabKey) => void;
}) {
  const activeHash = fmHashKey(activeTab);
  return (
    <div className="fmx">
      <div className="fmx-topbanner" aria-hidden="true" />
      <div className="fmx-layout">
        <div className="fmx-left">
          <section className="fmx-card fmx-header-card">
            {hero}
            <nav className="fmx-tabs" role="tablist" aria-label="比赛栏目">
              {FM_TABS.map((t) => (
                <button
                  key={t.key}
                  type="button"
                  data-tab-key={t.hashKey}
                  id={`match-facts-tab-${t.hashKey}`}
                  role="tab"
                  aria-controls={`match-facts-panel-${t.hashKey}`}
                  aria-selected={activeTab === t.key}
                  tabIndex={activeTab === t.key ? 0 : -1}
                  className={`fmx-tab${activeTab === t.key ? ' active' : ''}`}
                  onClick={() => onTab?.(t.key)}
                >{t.label}</button>
              ))}
            </nav>
          </section>
          <div id={`match-facts-panel-${activeHash}`} role="tabpanel" aria-labelledby={`match-facts-tab-${activeHash}`}>
            {content}
          </div>
        </div>
        <aside className="fmx-right">{right}</aside>
      </div>
    </div>
  );
}

export { BASE };
