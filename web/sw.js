// Service worker: makes repeat visits load fast and lets the game run offline.
//
// tools/build_web.py fills in VERSION, PRECACHE and PYODIDE_BASE. Unbuilt (when
// web/ is served as it is), PRECACHE is empty and the site always comes from
// the network.

const VERSION = "dev";
const PRECACHE = [];
const PYODIDE_BASE = "";

const SITE_CACHE = `game2048-site-${VERSION}`;
// Pyodide's URLs contain its version, so a cached file never goes stale. A new
// Pyodide version gets a new cache and the old one is deleted.
const PYODIDE_CACHE = `game2048-pyodide-${PYODIDE_BASE}`;

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(SITE_CACHE)
      .then((cache) => cache.addAll(PRECACHE))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      for (const key of await caches.keys()) {
        const ours = key.startsWith("game2048-site-") || key.startsWith("game2048-pyodide-");
        if (ours && key !== SITE_CACHE && key !== PYODIDE_CACHE) await caches.delete(key);
      }
      await self.clients.claim();
    })(),
  );
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  // Music streams with range requests, which can't be cached: leave it to the network.
  if (request.method !== "GET" || request.headers.has("range")) return;

  if (PYODIDE_BASE && request.url.startsWith(PYODIDE_BASE)) {
    event.respondWith(cacheFirst(PYODIDE_CACHE, request));
  } else if (new URL(request.url).origin === self.location.origin) {
    event.respondWith(fromSiteCache(request));
  }
});

// The site's own files: the cached copy if this build precached it, else the network.
async function fromSiteCache(request) {
  const cache = await caches.open(SITE_CACHE);
  // ignoreSearch: "?size=5" is the same page as "./".
  const cached = await cache.match(request, { ignoreSearch: true });
  return cached || fetch(request);
}

async function cacheFirst(cacheName, request) {
  const cache = await caches.open(cacheName);
  const cached = await cache.match(request);
  if (cached) return cached;
  const response = await fetch(request);
  if (response.ok) cache.put(request, response.clone());
  return response;
}
