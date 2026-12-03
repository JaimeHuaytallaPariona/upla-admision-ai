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
};

module.exports = nextConfig;
