/* Service Worker — Zamonaviy Kalkulator PWA
 * App-shell keshlash strategiyasi: oflayn ishlash uchun.
 * Kesh versiyasini o'zgartirsangiz (masalan, v1 -> v2),
 * eski kesh avtomatik tozalanadi.
 */
const CACHE_NAME = 'kalkulator-v1';

// Oflayn ishlash uchun keshlanadigan fayllar
const APP_SHELL = [
  'calculator.html',
  'manifest.webmanifest',
  'icons/icon-192.png',
  'icons/icon-512.png',
  'icons/icon-maskable-512.png',
  'icons/apple-touch-icon-180.png',
  'icons/favicon-32.png'
];

// O'rnatish: app-shell ni keshga yuklash
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(APP_SHELL))
      .then(() => self.skipWaiting())
  );
});

// Faollashtirish: eski keshlarni tozalash
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))
      ))
      .then(() => self.clients.claim())
  );
});

// So'rovlar: avval keshdan, bo'lmasa tarmoqdan (cache-first)
self.addEventListener('fetch', (event) => {
  const req = event.request;

  // Faqat GET so'rovlarini keshlaymiz
  if (req.method !== 'GET') return;

  event.respondWith(
    caches.match(req).then((cached) => {
      if (cached) return cached;

      return fetch(req)
        .then((res) => {
          // Yaroqli javobni keshga qo'shamiz (kelajak uchun)
          if (res && res.status === 200 && res.type === 'basic') {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return res;
        })
        .catch(() => {
          // Tarmoq yo'q va keshda ham yo'q — navigatsiya bo'lsa, asosiy sahifani beramiz
          if (req.mode === 'navigate') {
            return caches.match('calculator.html');
          }
        });
    })
  );
});
