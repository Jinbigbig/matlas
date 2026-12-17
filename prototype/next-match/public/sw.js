const VER = 'matlas-1797478893';
self.addEventListener('install', e => { self.skipWaiting(); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(
    keys.filter(k => k.startsWith('matlas-') && k !== VER).map(k => caches.delete(k))
  )).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  // 图片（本站队徽 + ESPN 外链球员图）：cache-first，命中直接返回，不再联网。
  const isImg = req.destination === 'image' ||
    /\.(png|jpe?g|gif|webp|svg|woff2?)(\?|$)/i.test(url.pathname) ||
    /stitcher\.espn\.com|a\.espncdn\.com/i.test(url.hostname);
  if (isImg) {
    e.respondWith(caches.open(VER).then(cache =>
      cache.match(req).then(hit => hit || fetch(req).then(res => {
        if (res && (res.ok || res.type === 'opaque')) cache.put(req, res.clone());
        return res;
      }).catch(() => hit))));
    return;
  }
  // HTML：network-first，离线回退缓存，保证内容更新与可用性兼顾。
  if (req.mode === 'navigate' || url.pathname.endsWith('.html')) {
    e.respondWith(fetch(req).then(res => {
      if (res && res.ok) caches.open(VER).then(c => c.put(req, res.clone()));
      return res;
    }).catch(() => caches.match(req)));
  }
});
