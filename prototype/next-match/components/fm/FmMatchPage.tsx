'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import type { FmMatchData, FmH2H } from '../../lib/fmMatch';
import FmShell, { type FmTabKey, fmHashKey, fmTabFromHash, fmTabHref, FM_TABS, FM_TABS_PRE } from './FmShell';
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
import { useFmLiveMatch } from './useFmLiveMatch';

/**
 * 单场页 FotMob DOM 组件树（960+300 两列）。
 * 一级标签点击为同页客户端切换（不整页刷新，URL 更新为目标站同款 hash `#<id>:tab=key`）；
 * 同时保留 /match/<id>/<tab> 静态路由，支持直接访问与刷新。
 *
 * 「对比 / 详情 / 情报」用旧站已渲染的内容（服务端按当前路由注入该段），
 * 当前页没有该段时改为跳到对应静态路由，避免把三段内容全塞进每页负载。
 */
export default function FmMatchPage({ data, tab = 'facts', legacyTabs }: { data: FmMatchData; tab?: FmTabKey; legacyTabs?: FmLegacyTabs }) {
  // 实时单场状态：静态构建时可能还是「未开始」，客户端接管后按实时快照切到「全场」并放开赛后标签。
  const live = useFmLiveMatch(data.id);
  const started = data.finished || live?.status === '进行中' || live?.status === '已结束';
  // 未开赛：只展示 对比 / 详情 / 情报；开赛或完赛后展示全部标签
  const tabs = started ? FM_TABS : FM_TABS_PRE;
  const allowed = (key: FmTabKey) => tabs.some((t) => t.key === key);
  const firstTab: FmTabKey = allowed(tab) ? tab : started ? 'facts' : 'compare';
  const [active, setActive] = useState<FmTabKey>(firstTab);
  const wasStarted = useRef(started);
  useEffect(() => {
    if (started && !wasStarted.current) setActive('facts');
    wasStarted.current = started;
  }, [started]);
  const legacy = legacyTabs || { compare: '', detail: '', intel: '' };
  const hasLegacy = (key: FmTabKey) =>
    (key === 'compare' || key === 'detail' || key === 'intel') ? !!legacy[key] : true;

  const goTab = useCallback((key: FmTabKey) => {
    if (typeof window === 'undefined') return;
    if (!started && !['compare', 'detail', 'intel'].includes(key)) return;
    if (!hasLegacy(key)) {
      // 当前页未注入该标签的旧站内容 → 走静态路由（各标签都有预渲染页）
      window.location.assign(fmTabHref(data.id, key));
      return;
    }
    setActive(key);
    const hash = `#${data.id}:tab=${fmHashKey(key)}`;
    if (window.location.hash !== hash) {
      window.history.pushState(null, '', `${window.location.pathname}${window.location.search}${hash}`);
    }
  }, [data.id, started, legacy.compare, legacy.detail, legacy.intel]);

  useEffect(() => {
    const sync = () => {
      const fromHash = fmTabFromHash(window.location.hash, data.id);
      if (!fromHash) return;
      if (!started && !['compare', 'detail', 'intel'].includes(fromHash)) return;
      if (!hasLegacy(fromHash)) {
        window.location.replace(fmTabHref(data.id, fromHash));
        return;
      }
      setActive(fromHash);
    };
    sync();
    window.addEventListener('hashchange', sync);
    window.addEventListener('popstate', sync);
    return () => {
      window.removeEventListener('hashchange', sync);
      window.removeEventListener('popstate', sync);
    };
  }, [data.id, started, legacy.compare, legacy.detail, legacy.intel]);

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
        tabs={tabs}
        hero={<FmHero d={data} live={live} />}
        content={content}
        right={<FmSidebar d={data} />}
      />
    </FmTabContext.Provider>
  );
}

export type { FmH2H };
