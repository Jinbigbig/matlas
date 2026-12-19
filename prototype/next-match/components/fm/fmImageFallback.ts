import { useEffect, type SyntheticEvent } from 'react';

// 个别边缘球员/裁判在 FotMob 没有可用头像（图片地址返回403/被ORB拦截）。
// 失败时统一用本地内联人物轮廓，避免破图或空圆；有真实头像时完全不改动。
export const PLAYER_FALLBACK = 'data:image/svg+xml,' + encodeURIComponent(
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><rect width="48" height="48" fill="#e5e5e5"/><circle cx="24" cy="18" r="8" fill="#a8a8a8"/><path d="M7 48c0-11 7-18 17-18s17 7 17 18" fill="#a8a8a8"/></svg>'
);

export function applyPlayerFallback(img: HTMLImageElement) {
  if (img.dataset.fallback === '1') return;
  img.dataset.fallback = '1';
  img.src = PLAYER_FALLBACK;
}

export function playerImgFallback(e: SyntheticEvent<HTMLImageElement>) {
  applyPlayerFallback(e.currentTarget);
}

/** React水合前图片就可能已403失败，onError不会补发；水合后再扫一次已失败的FotMob人物图。 */
export function usePortraitFallback() {
  useEffect(() => {
    const repair = () => {
      document.querySelectorAll<HTMLImageElement>('img').forEach((img) => {
        if (img.dataset.fallback === '1' || !img.complete || img.naturalWidth > 0) return;
        if (/images\.fotmob\.com\/image_resources\/playerimages\//.test(img.currentSrc || img.src)) applyPlayerFallback(img);
      });
    };
    repair();
    const timers = [250, 1000, 3000].map((ms) => window.setTimeout(repair, ms));
    window.addEventListener('load', repair);
    return () => {
      timers.forEach((id) => window.clearTimeout(id));
      window.removeEventListener('load', repair);
    };
  }, []);
}
