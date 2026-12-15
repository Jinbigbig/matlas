'use client';

import { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import MatchHero from './MatchHero';
import type { HeaderData } from '../lib/matchHeader';

/**
 * 阶段 2：迁移桥顶部比赛卡接管器。
 * SSR 阶段保留旧站 <div class="fm-mh card" data-live-match> 及其子节点
 * （首屏与无 JS 环境 1:1，实时脚本初始 DOM 不变）；
 * hydration 后清空该容器旧子节点，用 React 组件渲染同构 DOM。
 * 外层容器与其 data-live-match 属性不动，实时脚本、收藏/返回等委托事件不受影响。
 */
export default function HeaderSlot(props: HeaderData) {
  const [slot, setSlot] = useState<HTMLElement | null>(null);

  useEffect(() => {
    const el = document.querySelector<HTMLElement>('[data-header-slot="1"]');
    if (!el) return;
    el.replaceChildren();
    // 接管后移除内部标记，使最终 DOM 与旧站完全一致。
    el.removeAttribute('data-header-slot');
    setSlot(el);
    // 实时脚本首次轮询（1.5s）常早于 React hydration，注入的比分会被 replaceChildren 擦掉。
    // 接管后在 hydration 窗口内多次触发脚本的单场更新，确保赛果/赛中状态在接管后稳定恢复。
    const rePoll = () => {
      const fn = (window as unknown as { __livePollSingle?: () => void }).__livePollSingle;
      if (typeof fn === 'function') fn();
    };
    const timers = [0, 600, 1800, 3500].map((d) => window.setTimeout(rePoll, d));
    return () => timers.forEach((t) => window.clearTimeout(t));
  }, []);

  // 进球可点（用户点名改动）：SSR 进球行仍是旧站纯文本，hydration 接管后 MatchHero
  // 渲染为 <a class="fm-goal-link">。点击时阻止默认锚点，切到一级「实况」tab（第 2 个
  // radio），再按进球分钟定位事件行滚动——与旧版 MatchHeader 的 onGoalClick 同语义。
  useEffect(() => {
    const onClick = (ev: MouseEvent) => {
      const link = (ev.target as HTMLElement)?.closest?.('.fm-goal-link') as HTMLAnchorElement | null;
      if (!link) return;
      ev.preventDefault();
      const minute = (link.getAttribute('data-goal-min') || '').trim();
      const top = document.querySelector<HTMLElement>('.hc-tabs.tabs-top');
      if (top) {
        const radios = top.querySelectorAll<HTMLInputElement>('input[type="radio"]');
        if (radios[1]) {
          radios[1].checked = true;
          radios[1].dispatchEvent(new Event('change', { bubbles: true }));
        }
      }
      requestAnimationFrame(() => {
        const pane = document.querySelector<HTMLElement>('.hc-tabs.tabs-top > .hc-pane.p2')
          || document.querySelector<HTMLElement>('.hc-pane.p2');
        if (!pane) return;
        let target: Element | null = null;
        const items = pane.querySelectorAll('.MatchEventItemWrapper');
        for (const it of items) {
          const mc = it.querySelector('.EventTimeMain');
          if (mc && (mc.textContent || '').trim() === minute) { target = it; break; }
        }
        (target || pane).scrollIntoView({ behavior: 'smooth', block: 'center' });
      });
    };
    document.addEventListener('click', onClick, true);
    return () => document.removeEventListener('click', onClick, true);
  }, []);

  return slot ? createPortal(<MatchHero {...props} />, slot) : null;
}
