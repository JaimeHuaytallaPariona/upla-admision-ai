import type { Metadata, Viewport } from "next";
import Link from "next/link";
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
  ],
  icons: {
    icon: [
      { url: "/upla-logo-iso.png", type: "image/png" },
    ],
    shortcut: "/upla-logo-iso.png",
    apple: "/upla-logo-iso.png",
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
  themeColor: "#0063a8",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="" />
        <link
          href="https://fonts.googleapis.com/css2?family=Montserrat:ital,wght@0,400;0,500;0,600;0,700;0,800;1,400;1,600&display=swap"
          rel="stylesheet"
        />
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
      </body>
    </html>
  );
}
