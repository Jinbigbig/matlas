'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import type { FmMatchData, FmH2H } from '../../lib/fmMatch';
import FmShell, { type FmTabKey, fmHashKey, fmTabFromHash, fmTabHref, FM_TABS, FM_TABS_PRE, FM_PRE_KEYS } from './FmShell';
import { FmTabContext } from './FmTabContext';
import FmHero from './FmHero';
import {
  FmReviewCard, FmMomentumStatsCard, FmEventsCard, FmLineupCard,
  FmTeamFormCard, FmNextMatchCard, FmNewsCard, FmAboutCard,
} from './FmCards';
import FmSidebar from './FmSidebar';
import { FmPreviewTab, FmH2HTab, FmMatchDetailTab } from './FmPreTabs';
import FmStatsPanel from './FmStatsPanel';
import { FmTableCard } from './FmTabCards';
import type { FmLegacyTabs } from '../../lib/fmLegacyTabs';
import { useFmLiveMatch } from './useFmLiveMatch';
import { usePortraitFallback } from './fmImageFallback';

type LegacyKey = 'compare' | 'detail' | 'intel';
const isLegacyKey = (key: FmTabKey): key is LegacyKey =>
  key === 'compare' || key === 'detail' || key === 'intel';

/**
 * 单场页 FotMob DOM 组件树（960+300 两列）。
 * 一级标签点击为同页客户端切换（不整页刷新，URL 更新为目标站同款 hash `#<id>:tab=key`）；
 * 同时保留 /match/<id>/<tab> 静态路由，支持直接访问与刷新。
 *
 * 「对比 / 详情 / 情报」用旧站已渲染的内容：当前路由那一段由服务端注入；
 * 其余两段在首次点击时 fetch 对应静态路由并取出 .fmx-legacy-pane，缓存到当前页状态。
 * 全程只用 history.pushState/hash，不再 window.location.assign/replace，因此点击不刷新、不丢状态。
 */
export default function FmMatchPage({ data, tab = 'facts', legacyTabs }: { data: FmMatchData; tab?: FmTabKey; legacyTabs?: FmLegacyTabs }) {
  // 水合前已失败的裁判/球员肖像也要回退；不能只依赖图片onError（错误可能早于React接管）。
  usePortraitFallback();
  // 实时单场状态：静态构建时可能还是「未开始」，客户端接管后按实时快照切到「全场」并放开赛后标签。
  const live = useFmLiveMatch(data.id);
  const started = data.finished || live?.status === '进行中' || live?.status === '已结束';
  // 未开赛：目标预览/对决在左1、2，后接原有赛前标签；开赛或完赛后展示赛后全部标签。
  const tabs = started ? FM_TABS : FM_TABS_PRE;
  const allowed = (key: FmTabKey) => tabs.some((t) => t.key === key);
  const firstTab: FmTabKey = allowed(tab) ? tab : started ? 'facts' : 'preview';
  const [active, setActive] = useState<FmTabKey>(firstTab);
  const wasStarted = useRef(started);
  useEffect(() => {
    if (started && !wasStarted.current) setActive('facts');
    wasStarted.current = started;
  }, [started]);
  const initialLegacy = legacyTabs || { compare: '', detail: '', intel: '' };
  const [legacy, setLegacy] = useState<FmLegacyTabs>(initialLegacy);
  const legacyRef = useRef<FmLegacyTabs>(initialLegacy);
  const [legacyLoading, setLegacyLoading] = useState<LegacyKey | null>(null);
  const pendingLegacyRef = useRef<Map<LegacyKey, Promise<string>>>(new Map());

  const fillLegacy = useCallback((key: LegacyKey): Promise<string> => {
    if (legacyRef.current[key]) return Promise.resolve(legacyRef.current[key]);
    const pending = pendingLegacyRef.current.get(key);
    if (pending) return pending;
    setLegacyLoading(key);
    const req = fetch(fmTabHref(data.id, key), {
      credentials: 'same-origin', headers: { Accept: 'text/html' },
    })
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.text();
      })
      .then((txt) => {
        const doc = new DOMParser().parseFromString(txt, 'text/html');
        const pane = doc.querySelector('.fmx-legacy-pane');
        const html = pane ? pane.innerHTML : '';
        legacyRef.current = { ...legacyRef.current, [key]: html };
        setLegacy(legacyRef.current);
        pendingLegacyRef.current.delete(key);
        setLegacyLoading((prev) => (prev === key ? null : prev));
        return html;
      })
      .catch(() => {
        pendingLegacyRef.current.delete(key);
        setLegacyLoading((prev) => (prev === key ? null : prev));
        return '';
      });
    pendingLegacyRef.current.set(key, req);
    return req;
  }, [data.id]);

  const goTab = useCallback((key: FmTabKey) => {
    if (typeof window === 'undefined') return;
    if (!started && !FM_PRE_KEYS.includes(key)) return;
    setActive(key);
    const hash = `#${data.id}:tab=${fmHashKey(key)}`;
    if (window.location.hash !== hash) {
      window.history.pushState(null, '', `${window.location.pathname}${window.location.search}${hash}`);
    }
    if (isLegacyKey(key) && !legacyRef.current[key]) void fillLegacy(key);
  }, [data.id, started, fillLegacy]);

  useEffect(() => {
    const sync = () => {
      const fromHash = fmTabFromHash(window.location.hash, data.id);
      if (!fromHash) return;
      if (!started && !FM_PRE_KEYS.includes(fromHash)) return;
      setActive(fromHash);
      if (isLegacyKey(fromHash) && !legacyRef.current[fromHash]) void fillLegacy(fromHash);
    };
    sync();
    window.addEventListener('hashchange', sync);
    window.addEventListener('popstate', sync);
    return () => {
      window.removeEventListener('hashchange', sync);
      window.removeEventListener('popstate', sync);
    };
  }, [data.id, started, fillLegacy]);

  let content;
  if (active === 'preview') {
    content = <FmPreviewTab d={data} />;
  } else if (active === 'h2h') {
    content = <FmH2HTab d={data} />;
  } else if (active === 'stats') {
    content = <FmStatsPanel d={data} />;
  } else if (active === 'lineup') {
    content = <FmLineupCard d={data} full />;
  } else if (active === 'table') {
    content = <FmTableCard d={data} />;
  } else if (active === 'compare' || active === 'detail' || active === 'intel') {
    const html = legacy[active];
    const emptyText = active === 'compare' ? '暂无对比数据' : active === 'detail' ? '暂无详情数据' : '暂无情报数据';
    content = html
      ? <div className="fmx-legacy-pane" dangerouslySetInnerHTML={{ __html: html }} />
      : legacyLoading === active
        ? <section className="fmx-legacy-pane"><section className="panel"><p className="panel-empty">加载中…</p></section></section>
      : active === 'detail'
        ? <FmMatchDetailTab d={data} />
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
