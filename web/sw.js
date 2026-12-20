/* EngFísica Brasil — Offline-First Service Worker */

const CACHE_NAME = "engfisica-brasil-v16";
const PRECACHE_URLS = [
  "./",
  "./index.html",
  "./novidades.html",
  "./privacidade.html",
  "./termos.html",
  "./manifest.json",
  "./css/styles.css",
  "./js/app.js",
  "./js/api.js",
  "./js/google-auth.js",
  "./js/physics-bg.js",
  "./js/brazil-map.js",
  "./js/world-map.js",
  "./js/course-stats.js",
  "./js/pomodoro.js",
  "./js/social-carousel.js",
  "./js/credits.js",
  "./js/novidades.js",
  "./js/privacidade.js",
  "./js/termos.js",
  "./js/graph.js",
  "./js/scheduler.js",
  "./js/calendar.js",
  "./js/diagram.js",
  "./js/drawer-subject.js",
  "./js/views.js",
  "./data/catalog.json",
  "./data/universities.json",
  "./data/brazil-map.json",
  "./data/world-map.json",
  "./data/world-universities.json",
  "./data/social-feed.json",
  "./data/courses-stats.json",
  "./data/changelog.json",
  "./data/google-public-config.json",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./icons/apple-touch-icon.png",
  "./icons/autor.png",
  "./assets/campuses/uems-1.jpg",
  "./assets/campuses/uems-campus.svg",
  "./assets/campuses/ufg-campus.svg",
  "./assets/campuses/ufg-lab.svg",
  "./assets/campuses/ufla-campus.svg",
  "./assets/campuses/ufla-lab.svg",
  "./assets/campuses/ufms-1.jpg",
  "./assets/campuses/ufms-campus.svg",
  "./assets/campuses/ufopa-campus.svg",
  "./assets/campuses/ufopa-lab.svg",
  "./assets/campuses/ufrgs-campus.svg",
  "./assets/campuses/ufrgs-lab.svg",
  "./assets/campuses/ufscar-campus.svg",
  "./assets/campuses/ufscar-lab.svg",
  "./assets/campuses/ufvjm-campus.svg",
  "./assets/campuses/ufvjm-lab.svg",
  "./assets/campuses/unicamp-campus.svg",
  "./assets/campuses/unicamp-lab.svg",
  "./assets/campuses/unila-1.jpg",
  "./assets/campuses/unila-campus.svg",
  "./assets/campuses/usp-eel-campus.svg",
  "./assets/campuses/usp-eel-lab.svg",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(PRECACHE_URLS))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((key) => key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      )
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Never cache /api/* requests so api.js can cleanly fall back to offline storage
  if (url.pathname.startsWith("/api/")) return;

  event.respondWith(
    caches.match(req).then((cached) => {
      const networkFetch = fetch(req)
        .then((res) => {
          if (res && res.status === 200 && res.type === "basic") {
            const copy = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
          }
          return res;
        })
        .catch(() => null);

      if (cached) {
        event.waitUntil(networkFetch);
        return cached;
      }

      return networkFetch.then((res) => {
        if (res) return res;
        if (req.mode === "navigate") {
          return caches.match("./index.html");
        }
        return new Response("Offline", { status: 503, statusText: "Offline" });
      });
    })
  );
});
