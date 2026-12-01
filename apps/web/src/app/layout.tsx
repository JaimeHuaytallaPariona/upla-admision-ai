import type { Metadata } from "next";
import { UserMenu } from "@/components/auth/UserMenu";
import "./globals.css";

export const metadata: Metadata = {
  title: "UPLA Admisión AI — Asistente Virtual",
  description:
    "Asistente conversacional del proceso de admisión de la Universidad Peruana Los Andes.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body>
        <header
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            padding: "0.75rem 1.5rem",
            borderBottom: "1px solid #eee",
            background: "white",
          }}
        >
          <a href="/" style={{ fontWeight: 600, color: "#1f2937", textDecoration: "none" }}>
            UPLA Admisión AI
          </a>
          <nav style={{ display: "flex", gap: "1rem", alignItems: "center" }}>
            <a href="/chat" style={{ color: "#555", textDecoration: "none", fontSize: "0.9rem" }}>Chat</a>
            <a href="/admin" style={{ color: "#555", textDecoration: "none", fontSize: "0.9rem" }}>Admin</a>
            <a href="/panel" style={{ color: "#555", textDecoration: "none", fontSize: "0.9rem" }}>Panel (legacy)</a>
            <UserMenu />
          </nav>
        </header>
        {children}
      </body>
    </html>
  );
}
