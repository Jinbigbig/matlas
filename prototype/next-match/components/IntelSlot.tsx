'use client';

import { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import MatchIntel from './MatchIntel';
import type { IntelData } from '../lib/matchIntel';

/**
 * 阶段 2：情报块客户端接管。
 * SSR 保留旧站情报 pane 的完整 DOM（首屏/无 JS 1:1），hydration 后清空该 pane
 * 的旧子节点，用 React 组件渲染同构的 <section class="panel"> 序列接管。
 * 外层 pane 与 radio 标签不动，一级 tab 切换机制不受影响。
 */
export default function IntelSlot(props: IntelData) {
  const [host, setHost] = useState<HTMLElement | null>(null);

  useEffect(() => {
    const el = document.querySelector<HTMLElement>('[data-intel-slot="1"]');
    if (!el) return;
    el.replaceChildren();
    el.removeAttribute('data-intel-slot');
    setHost(el);
  }, []);

  return host ? createPortal(<MatchIntel {...props} />, host) : null;
}
