'use client';

import { useCallback, useEffect, useState } from 'react';
import type { FmMatchData, FmH2H } from '../../lib/fmMatch';
import FmShell, { type FmTabKey, fmHashKey, fmTabFromHash } from './FmShell';
import { FmTabContext } from './FmTabContext';
import FmHero from './FmHero';
import {
  FmReviewCard, FmMomentumStatsCard, FmEventsCard, FmLineupCard,
  FmTeamFormCard, FmNextMatchCard, FmNewsCard, FmAboutCard,
} from './FmCards';
import FmSidebar from './FmSidebar';
import FmStatsPanel from './FmStatsPanel';
import { FmTableCard } from './FmTabCards';
import type { FmLegacyTabs } from '../../lib/fmLegacyTabs';

/**
 * 单场页 FotMob DOM 组件树（960+300 两列）。
 * 六个一级标签点击为同页客户端切换（不整页刷新，URL 更新为目标站同款 hash `#<id>:tab=key`）；
 * 同时保留 /match/<id>/<tab> 静态路由，支持直接访问与刷新。
 */
export default function FmMatchPage({ data, tab = 'facts', legacyTabs }: { data: FmMatchData; tab?: FmTabKey; legacyTabs?: FmLegacyTabs }) {
  const [active, setActive] = useState<FmTabKey>(tab);

  const goTab = useCallback((key: FmTabKey) => {
    setActive(key);
    if (typeof window === 'undefined') return;
    const hash = `#${data.id}:tab=${fmHashKey(key)}`;
    if (window.location.hash !== hash) {
      window.history.pushState(null, '', `${window.location.pathname}${window.location.search}${hash}`);
    }
  }, [data.id]);

  useEffect(() => {
    const sync = () => {
      const fromHash = fmTabFromHash(window.location.hash, data.id);
      if (fromHash) setActive(fromHash);
    };
    sync();
    window.addEventListener('hashchange', sync);
    window.addEventListener('popstate', sync);
    return () => {
      window.removeEventListener('hashchange', sync);
      window.removeEventListener('popstate', sync);
    };
  }, [data.id]);

  let content;
  if (active === 'stats') {
    content = <FmStatsPanel d={data} />;
  } else if (active === 'lineup') {
    content = <FmLineupCard d={data} full />;
  } else if (active === 'table') {
    content = <FmTableCard d={data} />;
  } else if (active === 'compare' || active === 'detail' || active === 'intel') {
    const legacy: FmLegacyTabs = legacyTabs || { compare: '', detail: '', intel: '' };
    const html = active === 'compare' ? legacy.compare : active === 'detail' ? legacy.detail : legacy.intel;
    const emptyText = active === 'compare' ? '暂无对比数据' : active === 'detail' ? '暂无详情数据' : '暂无情报数据';
    content = html
      ? <div className="fmx-legacy-pane" dangerouslySetInnerHTML={{ __html: html }} />
      : <section className="fmx-legacy-pane"><section className="panel"><p className="panel-empty">{emptyText}</p></section></section>;
  } else {
    content = (
      <>
        <FmReviewCard d={data} />
        <FmMomentumStatsCard d={data} />
        <FmEventsCard d={data} />
        <FmLineupCard d={data} />
        <FmTeamFormCard d={data} />
        <FmNextMatchCard d={data} />
        <FmNewsCard d={data} />
        <FmAboutCard d={data} />
      </>
    );
  }
  return (
    <FmTabContext.Provider value={goTab}>
      <FmShell
        id={data.id}
        activeTab={active}
        onTab={goTab}
        hero={<FmHero d={data} />}
        content={content}
        right={<FmSidebar d={data} />}
      />
    </FmTabContext.Provider>
  );
}

export type { FmH2H };
