'use client';

import { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import MatchSidebar from './MatchSidebar';
import type { SidebarData } from '../lib/matchSidebar';

/**
 * 阶段 2：迁移桥右栏接管器。
 * SSR 阶段仍输出旧站 aside（保证首屏与无 JS 环境 1:1）；
 * hydration 后清空该 aside 的旧子节点，用 React 组件渲染同构 DOM。
 * 不改动实时脚本、数据机制与布局位置。
 */
export default function SidebarSlot(props: SidebarData) {
  const [slot, setSlot] = useState<HTMLElement | null>(null);

  useEffect(() => {
    const el = document.querySelector<HTMLElement>('[data-sidebar-slot="1"]');
    if (!el) return;
    el.replaceChildren();
    // 与 HeaderSlot/IntelSlot 对齐：接管后移除标记，最终 DOM 与旧站完全一致。
    el.removeAttribute('data-sidebar-slot');
    setSlot(el);
  }, []);

  return slot ? createPortal(<MatchSidebar {...props} />, slot) : null;
}
