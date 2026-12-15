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
  }, []);

  return slot ? createPortal(<MatchHero {...props} />, slot) : null;
}
