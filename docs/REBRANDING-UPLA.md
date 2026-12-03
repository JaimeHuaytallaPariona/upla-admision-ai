# Guía de rebranding institucional UPLA

**Versión:** 1.0 · 2 de diciembre de 2026
**Alcance:** apps/web (frontend Next.js 14 + Tailwind)
**Fuente:** [upla.edu.pe](https://upla.edu.pe/) — meta theme-color confirmado `#0063a8`

Este documento es la fuente de verdad para la identidad visual del sistema.
Cualquier cambio a colores, tipografía o logos debe pasar por aquí primero y
después aplicarse al código (`tailwind.config.ts` + `globals.css`).

---

## 1. Paleta oficial

### Color primario

| Token | Hex | Uso |
|---|---|---|
| `upla-primary` | `#0063a8` | Color institucional — CTAs, enlaces activos, bordes y rings de foco, chips del bot |
| `upla-primary-dark` | `#004d82` | Hover de botones primarios, headers, íconos énfasis |
| `upla-primary-darker` | `#003963` | Títulos principales, fondo del footer, texto sobre fondos claros |
| `upla-primary-light` | `#e6f1f9` | Fondo de chat bubbles del asistente, badges informativos |
| `upla-primary-lighter` | `#f2f7fc` | Fondos sutiles, zonas de énfasis bajo |

### Acento institucional

| Token | Hex | Uso |
|---|---|---|
| `upla-accent` | `#f7b500` | CTAs secundarios, badges "nuevo", citas destacadas |
| `upla-accent-dark` | `#d49900` | Hover del acento, notificaciones |
| `upla-accent-light` | `#fff4d1` | Fondo de badges de derivación a humano |

### Escala neutra (ink)

| Token | Hex | Uso |
|---|---|---|
| `upla-ink-900` | `#0f172a` | Texto principal (body) |
| `upla-ink-700` | `#334155` | Texto secundario, botones outline |
| `upla-ink-500` | `#64748b` | Texto terciario, metadata, captions |
| `upla-ink-300` | `#cbd5e1` | Bordes de inputs y cards |
| `upla-ink-100` | `#e2e8f0` | Bordes sutiles, divisores |
| `upla-ink-50`  | `#f8fafc` | Fondo general de la app |

### Semánticos

| Token | Hex | Uso |
|---|---|---|
| `upla-success` | `#16a34a` | Estados OK, fase completada |
| `upla-warn` | `#eab308` | Advertencias |
| `upla-danger` | `#dc2626` | Errores, acciones destructivas |

### Aliases legacy

Se mantienen `upla-navy`, `upla-blue`, `upla-gold`, `upla-cream`, `upla-ink`
remapeados a la paleta oficial para no romper componentes previos a v0.6.
Nuevos componentes deben usar tokens `primary`/`accent`/`ink-*`.

---

## 2. Tipografía

- **Familia:** Inter (Google Fonts), pesos 400, 500, 600, 700, 800.
- **Fallback:** `system-ui, -apple-system, Segoe UI, Roboto, sans-serif`.
- **Heading display:** Inter 700-800 para títulos de hero y secciones.
- **Body:** Inter 400 / 500.
- **Mono (chips de agente, citas):** fuente mono del sistema.

Carga vía `<link>` en `layout.tsx`. No se usan fuentes de pago.

---

## 3. Logos

Los 3 archivos oficiales viven en `apps/web/public/`:

| Archivo | Dimensión | Uso | Ejemplo en código |
|---|---:|---|---|
| `upla-logo-iso.png` | 46×51 | Header, avatar del bot, favicon, chat preview | `<Image src="/upla-logo-iso.png" width={40} height={40} />` |
| `upla-logo-full.png` | 401×139 | Open Graph (previews al compartir), header expandido en pantallas grandes | `metadata.openGraph.images[0].url` |
| `upla-logo-white.png` | 400×138 | Footer sobre fondo `upla-primary-darker`, overlays sobre imágenes | `<Image src="/upla-logo-white.png" className="h-10 w-auto" />` |

Fuente: descargados desde upla.edu.pe en nov/2026. Para actualizarlos, ir a la
web oficial y reemplazar en su lugar (no renombrar).

---

## 4. Shadows y efectos

| Token | Definición | Uso |
|---|---|---|
| `shadow-chat` | `0 4px 24px rgba(0, 99, 168, 0.10)` | Tarjetas del chat, previews |
| `shadow-card` | sombra Tailwind estándar con tinte | Cards de embudo, StatCards |
| `shadow-hover` | `0 6px 20px rgba(0, 99, 168, 0.15)` | Hover de CTAs primarios |

Gradients:
- `bg-upla-hero`: `linear-gradient(135deg, #003963 0%, #0063a8 50%, #3b8fcc 100%)` para heros oscuros
- `bg-upla-soft`: `linear-gradient(180deg, #ffffff 0%, #f2f7fc 100%)` para fondos de página claros

---

## 5. Metadata y PWA

`layout.tsx` declara:

- `themeColor: "#0063a8"` (viewport) — color de la barra del navegador móvil
- `icons.icon`: `/upla-logo-iso.png` — favicon
- `icons.apple`: `/upla-logo-iso.png` — ícono al agregar a pantalla iOS
- `openGraph.images[0].url`: `/upla-logo-full.png` (400×100)
- `applicationName`: "UPLA Admisión AI"
- `keywords`: UPLA, Universidad Peruana Los Andes, admisión, asistente virtual, chatbot admisión, Huancayo
- `locale`: `es_PE`

---

## 6. Accesibilidad

- Contraste `upla-primary (#0063a8)` sobre blanco: **AA** (ratio 6.12:1)
- Contraste `upla-primary-darker (#003963)` sobre blanco: **AAA** (ratio 11.3:1)
- Contraste `upla-accent (#f7b500)` sobre `upla-primary-darker`: AA en títulos
- `:focus-visible` tiene outline `upla-primary` de 2px con offset de 2px
- Selección de texto usa `upla-primary` al 18% para feedback visual

---

## 7. Dark mode

**No implementado en v0.6.** Si se habilita en el futuro, usar la variante
derivada:

```css
@media (prefers-color-scheme: dark) {
  :root {
    --upla-ink-900: #f8fafc;
    --upla-ink-50:  #0f172a;
    /* primary y accent se mantienen; aumentar luminosidad del light a #1e3a56 */
  }
}
```

---

## 8. Checklist para nuevos componentes

Al crear un componente visible nuevo:

- [ ] ¿Usa tokens `upla-*` en vez de hex literales?
- [ ] ¿El botón primario usa `bg-upla-primary` + `hover:bg-upla-primary-dark` + `shadow-chat`?
- [ ] ¿El texto principal usa `text-upla-ink-900` o un token derivado?
- [ ] ¿Los links usan `text-upla-primary` + `hover:text-upla-primary-dark`?
- [ ] ¿Los estados de foco son visibles (heredan `:focus-visible` global)?
- [ ] ¿Hay un alt descriptivo en cada `<Image>`?
- [ ] ¿El componente se ve bien en pantallas ≤ 375px (sm)?

---

## Historial

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 2026-12-02 | Rebranding inicial a paleta oficial UPLA (`#0063a8`) + 3 logos |
