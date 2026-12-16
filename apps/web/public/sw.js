// UPLA Admisión AI - Service Worker
// Versión: v0.5.2-pwa (calendar agent + timeout agresivo SSE para proxies con buffering)
//
// Estrategias de caché:
//   - cache-first  para assets estáticos (/_next/static, /icons, /splash, fuentes)
//   - network-first con fallback para /api (modo offline con respuesta cacheada)
//   - network-first con fallback a offline.html para navegaciones (HTML)
//
// Objetivo: ofrecer funcionalidad básica sin conexión sin sacrificar actualidad
// de respuestas del asistente cuando hay internet.

const CACHE_VERSION = "upla-pwa-v0.5.2";
const STATIC_CACHE = CACHE_VERSION + "-static";
const RUNTIME_CACHE = CACHE_VERSION + "-runtime";
const OFFLINE_URL = "/offline.html";

const PRECACHE_ASSETS = [
  "/",
  "/offline.html",
  "/manifest.json",
  "/icons/icon-192.png",
  "/icons/icon-512.png",
  "/icons/icon-maskable-512.png",
  "/icons/apple-touch-icon.png",
  "/upla-logo-full.png",
  "/upla-logo-iso.png",
  "/upla-logo-white.png",
  "/favicon.ico",
];

// Install: precache assets críticos
self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(STATIC_CACHE)
      .then((cache) => cache.addAll(PRECACHE_ASSETS))
      .then(() => self.skipWaiting())
      .catch((err) => {
        console.error("[SW] Precache falló:", err);
      })
  );
});

// Activate: limpiar caches antiguos de versiones previas del SW
self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((names) =>
        Promise.all(
          names
            .filter((name) => !name.startsWith(CACHE_VERSION))
            .map((name) => caches.delete(name))
        )
      )
      .then(() => self.clients.claim())
  );
});

// Fetch: enrutar por tipo de request
self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);

  // No interceptar métodos mutadores (POST, PUT, DELETE, PATCH)
  if (request.method !== "GET") return;

  // Solo requests del mismo origen (no interferir con APIs externas)
  if (url.origin !== self.location.origin) return;

  // Ignorar hot-reload de Next.js en desarrollo
  if (
    url.pathname.includes("/_next/webpack-hmr") ||
    url.pathname.includes("/__nextjs_")
  )
    return;

  // Estrategia 1: API - network-first con fallback cacheado
  if (url.pathname.startsWith("/api/")) {
    event.respondWith(networkFirstAPI(request));
    return;
  }

  // Estrategia 2: Assets estáticos - cache-first
  if (
    url.pathname.startsWith("/_next/static/") ||
    url.pathname.startsWith("/icons/") ||
    url.pathname.startsWith("/splash/") ||
    /\.(png|jpg|jpeg|svg|webp|woff2?|ttf|ico|css|js)$/.test(url.pathname)
  ) {
    event.respondWith(cacheFirst(request));
    return;
  }

  // Estrategia 3: Navegaciones HTML - network-first con fallback offline
  if (request.mode === "navigate") {
    event.respondWith(networkFirstHTML(request));
    return;
  }

  // Default: dejar pasar al navegador
});

async function networkFirstAPI(request) {
  try {
    const response = await fetch(request);
    if (response.ok) {
      const copy = response.clone();
      caches.open(RUNTIME_CACHE).then((cache) => cache.put(request, copy));
    }
    return response;
  } catch (err) {
    const cached = await caches.match(request);
    if (cached) return cached;
    return new Response(
      JSON.stringify({
        offline: true,
        message:
          "Sin conexión a internet. Vuelve a intentar cuando tengas acceso.",
      }),
      {
        status: 503,
        statusText: "Service Unavailable (Offline)",
        headers: { "Content-Type": "application/json; charset=utf-8" },
      }
    );
  }
}

async function cacheFirst(request) {
  const cached = await caches.match(request);
  if (cached) return cached;
  try {
    const response = await fetch(request);
    if (response.ok) {
      const copy = response.clone();
      caches.open(STATIC_CACHE).then((cache) => cache.put(request, copy));
    }
    return response;
  } catch (err) {
    // Sin conexión y sin caché: devolver 404 silencioso
    return new Response("", { status: 404, statusText: "Not Found (Offline)" });
  }
}

async function networkFirstHTML(request) {
  try {
    const response = await fetch(request);
    if (response.ok) {
      const copy = response.clone();
      caches.open(RUNTIME_CACHE).then((cache) => cache.put(request, copy));
    }
    return response;
  } catch (err) {
    const cached = await caches.match(request);
    if (cached) return cached;
    const offline = await caches.match(OFFLINE_URL);
    return offline || new Response("Sin conexión", { status: 503 });
  }
}

// Mensaje desde la página para invalidar caché (útil al desplegar nueva versión)
self.addEventListener("message", (event) => {
  if (event.data && event.data.type === "SKIP_WAITING") {
    self.skipWaiting();
  }
});
