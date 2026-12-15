'use client';

import { ReactNode, useEffect } from 'react';

/**
 * 与旧站 layout.py 末尾「积分榜轮播」脚本同源：
 * 左右箭头根据当前选中 radio 动态指向上/下一张，首尾循环。
 * 只挂交互，不产生额外 DOM（与旧站 SSR 结构逐字一致）。
 */
export default function StandingsCarousel({ children }: { children: ReactNode }) {
  useEffect(() => {
    const cleanups: (() => void)[] = [];
    document.querySelectorAll('.fm-st-carousel').forEach((box) => {
      const radios = Array.from(box.querySelectorAll<HTMLInputElement>('.fm-st-radio'));
      const prev = box.querySelector('.fm-st-prev');
      const next = box.querySelector('.fm-st-next');
      if (radios.length < 2 || !prev || !next) return;
      const current = () => {
        const i = radios.findIndex((r) => r.checked);
        return i < 0 ? 0 : i;
      };
      const sync = () => {
        const i = current();
        const n = radios.length;
        prev.setAttribute('for', radios[(i - 1 + n) % n].id);
        next.setAttribute('for', radios[(i + 1) % n].id);
      };
      radios.forEach((r) => r.addEventListener('change', sync));
      sync();
      cleanups.push(() => radios.forEach((r) => r.removeEventListener('change', sync)));
    });
    return () => cleanups.forEach((fn) => fn());
  }, []);
  return <>{children}</>;
}
