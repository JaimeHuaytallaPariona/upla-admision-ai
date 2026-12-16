import type { Metadata, Viewport } from "next";
import Link from "next/link";
import Script from "next/script";
import { UserMenu } from "@/components/auth/UserMenu";
import "./globals.css";

export const metadata: Metadata = {
  metadataBase: new URL(
    process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000"
  ),
  title: {
    default: "UPLA Admisión AI — Asistente Virtual",
    template: "%s · UPLA Admisión AI",
  },
  description:
    "Asistente conversacional del proceso de admisión de la Universidad Peruana Los Andes. Resuelve dudas, inscripciones, consultas de resultados y derivación a asesor 24/7.",
  applicationName: "UPLA Admisión AI",
  authors: [{ name: "Universidad Peruana Los Andes" }],
  keywords: [
    "UPLA",
    "Universidad Peruana Los Andes",
    "admisión",
    "asistente virtual",
    "chatbot admisión",
    "Huancayo",
    "PWA",
    "aplicación móvil",
  ],
  manifest: "/manifest.json",
  icons: {
    icon: [
      { url: "/favicon.ico", sizes: "any" },
      { url: "/icons/icon-192.png", type: "image/png", sizes: "192x192" },
      { url: "/icons/icon-512.png", type: "image/png", sizes: "512x512" },
    ],
    shortcut: "/favicon.ico",
    apple: [
      { url: "/icons/apple-touch-icon.png", sizes: "180x180", type: "image/png" },
    ],
  },
  appleWebApp: {
    capable: true,
    title: "UPLA Admisión",
    statusBarStyle: "default",
    startupImage: [
      {
        url: "/splash/splash-iphone-14.png",
        media:
          "(device-width: 390px) and (device-height: 844px) and (-webkit-device-pixel-ratio: 3)",
      },
      {
        url: "/splash/splash-iphone-se.png",
        media:
          "(device-width: 375px) and (device-height: 667px) and (-webkit-device-pixel-ratio: 2)",
      },
      {
        url: "/splash/splash-ipad-air.png",
        media:
          "(device-width: 820px) and (device-height: 1180px) and (-webkit-device-pixel-ratio: 2)",
      },
    ],
  },
  formatDetection: {
    telephone: false,
    email: false,
    address: false,
  },
  openGraph: {
    type: "website",
    locale: "es_PE",
    siteName: "UPLA Admisión AI",
    title: "UPLA Admisión AI — Asistente Virtual",
    description:
      "Asistente conversacional del proceso de admisión UPLA. Atención, inscripción, examen, resultados y matrícula en un solo lugar.",
    images: [
      {
        url: "/upla-logo-full.png",
        width: 400,
        height: 100,
        alt: "UPLA · Universidad Peruana Los Andes",
      },
    ],
  },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#0063A8" },
    { media: "(prefers-color-scheme: dark)", color: "#003963" },
  ],
  width: "device-width",
  initialScale: 1,
  maximumScale: 5,
  viewportFit: "cover",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es-PE">
      <head>
        {/* Google Fonts: Montserrat (tipografía institucional UPLA) */}
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="" />
        <link
          href="https://fonts.googleapis.com/css2?family=Montserrat:ital,wght@0,400;0,500;0,600;0,700;0,800;1,400;1,600&display=swap"
          rel="stylesheet"
        />

        {/* Meta tags PWA iOS (complementan appleWebApp de metadata) */}
        <meta name="apple-mobile-web-app-capable" content="yes" />
        <meta name="apple-mobile-web-app-status-bar-style" content="default" />
        <meta name="apple-mobile-web-app-title" content="UPLA Admisión" />
        <meta name="mobile-web-app-capable" content="yes" />
        <meta name="application-name" content="UPLA Admisión AI" />
        <meta name="msapplication-TileColor" content="#0063A8" />
        <meta name="msapplication-tap-highlight" content="no" />
      </head>
      <body className="font-sans">
        <header className="border-b border-upla-ink-100 bg-white">
          <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-3">
            <Link href="/" className="flex items-center gap-3 group">
              <img
                src="/upla-logo-full.png"
                alt="UPLA — Universidad Peruana Los Andes"
                className="h-10 w-auto min-w-[113px] transition-transform group-hover:scale-[1.02]"
              />
              <span className="hidden sm:inline-block rounded-full border border-upla-primary-light bg-upla-primary-lighter px-3 py-1 text-xs font-semibold text-upla-primary">
                Admisión AI
              </span>
            </Link>
            <nav className="flex items-center gap-2 sm:gap-4">
              <Link
                href="/chat"
                className="rounded-md px-3 py-1.5 text-sm font-medium text-upla-ink-700 transition hover:bg-upla-primary-light hover:text-upla-primary"
              >
                Chat
              </Link>
              <Link
                href="/admin"
                className="rounded-md px-3 py-1.5 text-sm font-medium text-upla-ink-700 transition hover:bg-upla-primary-light hover:text-upla-primary"
              >
                Admin
              </Link>
              <Link
                href="/panel"
                className="hidden sm:inline-block rounded-md px-3 py-1.5 text-sm font-medium text-upla-ink-500 transition hover:bg-upla-ink-100"
              >
                Panel legacy
              </Link>
              <UserMenu />
            </nav>
          </div>
        </header>
        {children}

        {/* Registro del Service Worker PWA — solo en producción */}
        <Script id="sw-register" strategy="afterInteractive">
          {`
            if ("serviceWorker" in navigator && window.location.protocol === "https:" || window.location.hostname === "localhost") {
              window.addEventListener("load", function () {
                navigator.serviceWorker
                  .register("/sw.js", { scope: "/" })
                  .then(function (reg) {
                    console.log("[PWA] Service Worker registrado:", reg.scope);
                  })
                  .catch(function (err) {
                    console.warn("[PWA] Registro del Service Worker falló:", err);
                  });
              });
            }
          `}
        </Script>
      </body>
    </html>
  );
}
