// Series Diary offline helper: keeps a copy of the app so it opens without internet.
// Network first, so a new version on GitHub is picked up whenever you're online.
// If the connection hangs, the saved copy opens after a few seconds and the new version is kept for next time.
const CACHE = "series-diary-v32";
const FILES = ["./", "./manifest.webmanifest",
  "./icons/icon-192.png", "./icons/icon-512.png", "./icons/icon-maskable-512.png",
  "./icons/apple-touch-icon.png", "./icons/favicon-64.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith("series-diary-") && k !== CACHE) /* only our own: the other apps share this address */.map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

const WAIT = 4000;
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return;
  const page = req.mode === "navigate", key = page ? "./" : req;            // the page is big: keep one copy of it, not one per address
  const saved = () => caches.open(CACHE).then(c => c.match(key, {ignoreSearch: true}));
  const net = fetch(req);
  e.waitUntil(net.then(res => { if (!res.ok) return; const copy = res.clone(); return caches.open(CACHE).then(c => c.put(key, copy)); }).catch(() => {}));
  const slow = page ? new Promise(ok => setTimeout(ok, WAIT)).then(saved) : new Promise(() => {});
  e.respondWith(Promise.race([net, slow.then(hit => hit || net)]).catch(() => saved().then(hit => hit || Response.error())));
});
