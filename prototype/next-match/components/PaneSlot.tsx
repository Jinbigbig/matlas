'use client';

import { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import MatchPanes from './MatchPanes';
import type { MatchPane } from '../lib/matchPanes';

/**
 * 阶段 2：一级 tabs 六个 pane 的客户端接管器。
 *
 * SSR 保留旧站 tabs-top 容器及各 pane 的完整 DOM（首屏/无 JS 环境 1:1）；
 * hydration 后，按 data-pane-slot="N" 找到每个直属 pane，清空旧子节点，
 * 用 React 组件渲染同构 DOM 接管。不动 radio 头、外层容器与实时脚本，
 * 一级/二级 tab 切换（纯 CSS radio）与事件委托均不受影响。
 */
export default function PaneSlot({ panes }: { panes: MatchPane[] }) {
  const [hosts, setHosts] = useState<{ p: number; el: HTMLElement }[]>([]);

  useEffect(() => {
    const next: { p: number; el: HTMLElement }[] = [];
    for (const pane of panes) {
      const el = document.querySelector<HTMLElement>(`[data-pane-slot="${pane.p}"]`);
      if (!el) continue;
      el.replaceChildren();
      el.removeAttribute('data-pane-slot');
      next.push({ p: pane.p, el });
    }
    setHosts(next);
    // panes 来自带 cache 的数据层，首屏后不再变化；空依赖避免重复 replaceChildren。
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // p2 实况 pane 内的比赛势头图由旧站内联脚本（_CHART_JS）异步加载 recharts 渲染。
  // React 接管 replaceChildren 后，脚本首轮抓到的旧容器已被丢弃，重新注入的 .mm-chart
  // 容器不会再被渲染。这里在 portal 挂载后主动再跑一次幂等渲染入口，补画新容器。
  useEffect(() => {
    if (!hosts.length) return;
    const raf = requestAnimationFrame(() => {
      const fn = (window as unknown as { __renderMomentumCharts?: () => void }).__renderMomentumCharts;
      if (typeof fn === 'function') fn();
    });
    return () => cancelAnimationFrame(raf);
  }, [hosts]);

  if (!hosts.length) return null;
  return (
    <>
      {hosts.map(({ p, el }) => {
        const pane = panes.find((x) => x.p === p);
        if (!pane) return null;
        // 每个 pane 单独 portal 一个 PaneNodes（单 pane 片段，避免多 pane 混排）
        return createPortal(<SinglePane pane={pane} />, el);
      })}
    </>
  );
}

function SinglePane({ pane }: { pane: MatchPane }) {
  return <MatchPanes panes={[pane]} />;
}
