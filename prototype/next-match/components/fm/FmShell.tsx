'use client';

import { useState, type ReactNode } from 'react';

const TABS: { key: string; label: string }[] = [
  { key: 'facts', label: 'Facts' },
  { key: 'commentary', label: 'Commentary' },
  { key: 'lineup', label: 'Lineup' },
  { key: 'table', label: 'Table' },
  { key: 'stats', label: 'Stats' },
  { key: 'h2h', label: 'Head-to-Head' },
];

export default function FmShell({
  hero, facts, statsPanel, right,
}: { hero: ReactNode; facts: ReactNode; statsPanel: ReactNode; right: ReactNode }) {
  const [tab, setTab] = useState('facts');

  const onTab = (key: string) => {
    setTab(key);
    if (typeof document !== 'undefined') {
      if (key === 'lineup') document.querySelector('.fmx-lineup')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      else if (key === 'commentary') document.querySelector('.fmx-events')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      else if (key === 'table') document.querySelector('.fmx-fixtures-card')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  return (
    <div className="fmx">
      <div className="fmx-topbanner" aria-hidden="true" />
      <div className="fmx-layout">
        <div className="fmx-left">
          <section className="fmx-card fmx-header-card">
            {hero}
            <div className="fmx-tabs" role="tablist" aria-label="Match sections">
              {TABS.map((t) => (
                <button
                  key={t.key}
                  type="button"
                  role="tab"
                  id={`match-facts-tab-${t.key}`}
                  aria-selected={tab === t.key}
                  tabIndex={tab === t.key ? 0 : -1}
                  className={`fmx-tab${tab === t.key ? ' active' : ''}`}
                  onClick={() => onTab(t.key)}
                >{t.label}</button>
              ))}
            </div>
          </section>
          {tab === 'stats' ? statsPanel : facts}
        </div>
        <aside className="fmx-right">{right}</aside>
      </div>
    </div>
  );
}
