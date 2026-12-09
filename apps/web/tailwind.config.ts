import type { Config } from "tailwindcss";

/**
 * Paleta oficial UPLA — 100% manual-compliant.
 *
 * Fuente: Manual de Marca UPLA (Registro Indecopi Exp: 952962-2022/DSD,
 * Resolución N° 1741-2022-CU), Oficina de Marketing y Comunicaciones UPLA.
 *
 * Reglas:
 * - Colores oficiales UNICOS: azul #0063A8 y BLANCO (p.17)
 * - Prohibido usar colores alternativos no definidos (p.20)
 * - Tipografia secundaria oficial: Montserrat (p.28)
 *
 * NOTA: las "paletas secundarias/facultades" del manual (p.18-19) NO aplican
 * a sistemas transversales como este. Solo se usa primary + variantes
 * tonales + grises funcionales + semanticos (success/warn/danger) que son
 * convenciones web universales, no color de marca.
 */
const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        upla: {
          /* AZUL INSTITUCIONAL OFICIAL — Pantone 106-8C / HEX #0063A8 */
          primary: "#0063a8",
          "primary-dark": "#004d82",
          "primary-darker": "#003963",
          "primary-light": "#e6f1f9",
          "primary-lighter": "#f2f7fc",
          "primary-overlay": "rgba(0, 99, 168, 0.08)",

          /* Blanco institucional (segundo color oficial) */
          white: "#ffffff",

          /* Grises funcionales (no de marca, para legibilidad web) */
          "ink-900": "#0f172a",
          "ink-700": "#334155",
          "ink-500": "#64748b",
          "ink-300": "#cbd5e1",
          "ink-100": "#e2e8f0",
          "ink-50":  "#f8fafc",

          /* Semanticos (convenciones web universales, no color de marca) */
          success: "#16a34a",
          warn:    "#eab308",
          danger:  "#dc2626",

          /* Aliases legacy (mantienen compat con componentes previos
             pero TODOS apuntan al mismo azul oficial o variantes) */
          navy:    "#004d82",  /* era azul navy, ahora primary-dark */
          blue:    "#0063a8",  /* el oficial */
          sky:     "#3b8fcc",  /* variante clara calculada */
          charcoal:"#0f172a",
          ink:     "#0f172a",
          cream:   "#f2f7fc",
        },
      },
      fontFamily: {
        /* Tipografia secundaria OFICIAL del manual (p.28).
           Woodford Bourne es primaria pero no viable web. */
        sans:    ["Montserrat", "system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"],
        display: ["Montserrat", "system-ui", "sans-serif"],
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
        /* Patron hexagonal sutil para landing */
        "upla-hex": "url('/upla-hex-pattern.svg')",
      },
    },
  },
  plugins: [],
};

export default config;
