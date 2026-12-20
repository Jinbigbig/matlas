'use client';

import { useEffect } from 'react';
import { BASE } from '../lib/fmBase';

/**
 * 部署版本守卫：页面加载/重新可见/获得焦点时轻量查询 version.json。
 * HTTP 缓存里的旧 HTML 若落后于远端版本，清掉本站 CacheStorage/SW，并用版本参数重载。
 * 这样以后每次发布都无需用户手动 Ctrl+F5；同一版本 30 秒内最多重载一次，避免传播窗口内循环。
 */
export default function VersionGuard({ version }: { version: string }) {
  useEffect(() => {
    if (!version) return;
    let checking = false;
    let stopped = false;

    const check = async () => {
      if (checking || stopped || document.visibilityState !== 'visible') return;
      checking = true;
      try {
        const res = await fetch(`${BASE}/version.json?t=${Date.now()}`, {
          cache: 'no-store',
          headers: { 'Cache-Control': 'no-cache' },
        });
        if (!res.ok) return;
        const data = await res.json().catch(() => null);
        const remote = String(data?.version || '');
        if (!remote || remote === version) return;
        const key = 'matlas_site_version_reload';
        try {
          const last = JSON.parse(sessionStorage.getItem(key) || '{}');
          if (last.v === remote && Date.now() - Number(last.t || 0) < 30000) return;
          sessionStorage.setItem(key, JSON.stringify({ v: remote, t: Date.now() }));
        } catch {
          /* 隐私模式下 sessionStorage 不可用时仍继续重载一次 */
        }
        stopped = true;
        try {
          if ('serviceWorker' in navigator) {
            const regs = await navigator.serviceWorker.getRegistrations();
            await Promise.all(regs.map((r) => r.unregister()));
          }
        } catch {
          /* ignore */
        }
        try {
          if ('caches' in window) {
            const keys = await caches.keys();
            await Promise.all(keys.filter((k) => k.startsWith('matlas-')).map((k) => caches.delete(k)));
          }
        } catch {
          /* ignore */
        }
        try {
          const u = new URL(window.location.href);
          u.searchParams.set('_v', remote);
          window.location.replace(u.toString());
        } catch {
          /* ignore */
        }
      } catch {
        /* 离线或接口瞬断：保留当前页，等下一次可见/焦点/定时检查 */
      } finally {
        checking = false;
      }
    };

    const onVisible = () => {
      if (document.visibilityState === 'visible') void check();
    };
    const timer = window.setTimeout(() => void check(), 600);
    const interval = window.setInterval(() => void check(), 60000);
    document.addEventListener('visibilitychange', onVisible);
    window.addEventListener('focus', onVisible);
    window.addEventListener('pageshow', onVisible);
    return () => {
      stopped = true;
      window.clearTimeout(timer);
      window.clearInterval(interval);
      document.removeEventListener('visibilitychange', onVisible);
      window.removeEventListener('focus', onVisible);
      window.removeEventListener('pageshow', onVisible);
    };
  }, [version]);

  return null;
}
