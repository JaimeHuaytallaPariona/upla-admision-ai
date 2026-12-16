/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  output: "standalone",
  images: {
    // Sin optimizacion sharp: evita dependencias nativas en el runtime Docker;
    // los logos UPLA son estaticos pequenos (~15-40 KB) y no necesitan WebP conversion.
    unoptimized: true,
  },
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${process.env.NEXT_PUBLIC_API_BASE || "http://api:8000"}/api/v1/:path*`,
      },
    ];
  },
  async headers() {
    return [
      {
        // Service Worker: no cachear por el navegador, scope raíz
        source: "/sw.js",
        headers: [
          { key: "Content-Type", value: "application/javascript; charset=utf-8" },
          { key: "Cache-Control", value: "no-cache, no-store, must-revalidate" },
          { key: "Service-Worker-Allowed", value: "/" },
        ],
      },
      {
        // manifest.json: cache corto para que una actualización del manifiesto
        // llegue a los dispositivos sin necesidad de reinstalar la PWA
        source: "/manifest.json",
        headers: [
          { key: "Content-Type", value: "application/manifest+json; charset=utf-8" },
          { key: "Cache-Control", value: "public, max-age=3600, must-revalidate" },
        ],
      },
      {
        // Íconos y splash: cache largo (son inmutables entre versiones)
        source: "/icons/:path*",
        headers: [
          { key: "Cache-Control", value: "public, max-age=31536000, immutable" },
        ],
      },
      {
        source: "/splash/:path*",
        headers: [
          { key: "Cache-Control", value: "public, max-age=31536000, immutable" },
        ],
      },
    ];
  },
};

module.exports = nextConfig;
