import type { Config } from "tailwindcss";

/**
 * Paleta oficial UPLA — derivada de upla.edu.pe (azul primario #0063a8).
 * Tokens institucionales reutilizables en todo el frontend.
 */
const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        upla: {
          /* Azul primario oficial — meta theme-color de upla.edu.pe */
          primary: "#0063a8",
          "primary-dark": "#004d82",
          "primary-darker": "#003963",
          "primary-light": "#e6f1f9",
          "primary-lighter": "#f2f7fc",

          /* Acento institucional (ámbar/dorado — mantiene la calidez del branding UPLA) */
          accent: "#f7b500",
          "accent-dark": "#d49900",
          "accent-light": "#fff4d1",

          /* Escala de grises alineada al diseño limpio institucional */
          "ink-900": "#0f172a",
          "ink-700": "#334155",
          "ink-500": "#64748b",
          "ink-300": "#cbd5e1",
          "ink-100": "#e2e8f0",
          "ink-50":  "#f8fafc",

          /* Semánticos */
          success: "#16a34a",
          warn:    "#eab308",
          danger:  "#dc2626",

          /* Legacy aliases (para no romper componentes v0.4 mientras migran) */
          navy:    "#004d82",
          blue:    "#0063a8",
          sky:     "#3b8fcc",
          gold:    "#f7b500",
          cream:   "#f2f7fc",
          charcoal:"#0f172a",
          ink:     "#0f172a",
        },
      },
      fontFamily: {
        sans:    ["Inter", "system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"],
        display: ["Inter", "system-ui", "sans-serif"],
      },
      boxShadow: {
        chat:  "0 4px 24px rgba(0, 99, 168, 0.10)",
        card:  "0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04)",
        hover: "0 6px 20px rgba(0, 99, 168, 0.15)",
      },
      borderRadius: {
        "2xl": "1rem",
      },
      backgroundImage: {
        "upla-hero": "linear-gradient(135deg, #003963 0%, #0063a8 50%, #3b8fcc 100%)",
        "upla-soft": "linear-gradient(180deg, #ffffff 0%, #f2f7fc 100%)",
      },
    },
  },
  plugins: [],
};

export default config;
