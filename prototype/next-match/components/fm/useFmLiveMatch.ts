'use client';

import { useEffect, useState } from 'react';

export type FmLiveGoal = { side: 'home' | 'away'; name: string; minute: string; own?: boolean };

export type FmLiveMatch = {
  matchId: string;
  status?: string;
  score?: string;
  half?: string;
  minute?: string;
  goals?: FmLiveGoal[] | null;
  red_cards?: { home?: number; away?: number } | null;
  red_events?: FmLiveGoal[] | null;
};

/** 监听旧站实时脚本（_LIVE_JS pollSingle）派发的单场实时状态。
 *  脚本在 React 水合前可能已跑过一次，因此先读取 window.__fmLastLive。
 */
export function useFmLiveMatch(id: string): FmLiveMatch | null {
  const [live, setLive] = useState<FmLiveMatch | null>(null);
  useEffect(() => {
    const onLive = (ev: Event) => {
      const d = (ev as CustomEvent).detail as FmLiveMatch | undefined;
      if (!d || d.matchId !== id) return;
      setLive((prev) => ({ ...(prev || {}), ...d, matchId: id }));
    };
    window.addEventListener('matlas:fm-live', onLive as EventListener);
    const last = (window as unknown as { __fmLastLive?: FmLiveMatch }).__fmLastLive;
    if (last && last.matchId === id) setLive(last);
    return () => window.removeEventListener('matlas:fm-live', onLive as EventListener);
  }, [id]);
  return live;
}

export function fmLiveStatusText(status?: string, minute?: string, fallback = ''): string {
  if (!status) return fallback;
  if (status === '已结束') return '全场';
  if (status === '未开赛') return '未开始';
  if (status === '进行中' && minute) return `${minute} 进行中`;
  return status;
}
