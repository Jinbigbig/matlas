'use client';

import { useEffect } from 'react';

/** 历史采集别名静态页：浏览器端替换到唯一规范地址，同时保留无脚本可点的链接。 */
export default function LegacyAliasRedirect({ target, label = '世界杯' }: { target: string; label?: string }) {
  useEffect(() => { window.location.replace(target); }, [target]);
  return (
    <main style={{ padding: 40, fontFamily: 'sans-serif' }}>
      <p>正在前往「{label}」…</p>
      <a href={target}>如果没有自动跳转，请点击这里 →</a>
    </main>
  );
}
