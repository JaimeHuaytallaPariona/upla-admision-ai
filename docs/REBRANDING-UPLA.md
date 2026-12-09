# Guia de identidad visual UPLA — Manual-compliant

**Version:** 2.0 (manual-compliant) · 8 de diciembre de 2026
**Alcance:** apps/web (frontend Next.js 14 + Tailwind)
**Fuente autoritativa:** Manual de Marca Identidad Institucional de la
Universidad Peruana Los Andes (Registro Indecopi Exp. 952962-2022/DSD,
Resolucion N. 15-2022-AU, Resolucion N. 1741-2022-CU). Oficina de
Marketing y Comunicaciones UPLA, diciembre 2022.

**Cambio respecto a v1.0:** la version inicial del rebranding usaba un
acento ambar/dorado (`#f7b500`) que NO esta codificado en el manual
oficial. Esta version 2.0 elimina toda referencia a colores no permitidos
e incorpora los elementos simbolicos del isotipo documentados en la
pagina 9 del manual.

---

## 1. Colores oficiales

### Unicos colores de marca permitidos

Segun pagina 17 del manual, los colores oficiales UPLA son dos:

| Token | Valor | Uso |
|---|---|---|
| **upla-primary** | **HEX `#0063A8`** · Pantone 106-8C · CMYK 100/53/0/0 · RGB 0/99/168 | Color institucional oficial unico |
| **upla-white** | `#FFFFFF` | Fondo institucional, fondos de contraste |

### Variantes tonales derivadas (permitidas por legibilidad web)

| Token | Hex | Uso |
|---|---|---|
| `upla-primary-dark` | `#004d82` | Hover de botones, titulos, contornos fuertes |
| `upla-primary-darker` | `#003963` | Fondos oscuros (footer), texto de maxima jerarquia |
| `upla-primary-light` | `#e6f1f9` | Fondos de highlight, chat bubbles del asistente |
| `upla-primary-lighter` | `#f2f7fc` | Fondos de seccion |

### Grises funcionales (no de marca)

Son convenciones web universales para legibilidad, no color de marca:
`ink-900`, `ink-700`, `ink-500`, `ink-300`, `ink-100`, `ink-50`.

### Semanticos (no de marca)

Convenciones universales para estados:
- `upla-success` (`#16a34a`) — estado OK
- `upla-warn` (`#eab308`) — advertencia (NO usar como acento decorativo)
- `upla-danger` (`#dc2626`) — error

### Colores PROHIBIDOS explicitamente

Segun pagina 20 del manual:
- Degrades o efectos en el color del logo
- Colores alternativos no definidos
- **El acento ambar/dorado `#f7b500` NO esta en el manual y queda prohibido** en este sistema.
- Las "paletas secundarias por facultades" (p. 18-19 del manual) no aplican a sistemas transversales como este.

---

## 2. Tipografia

### Tipografia oficial

Segun p. 27-28 del manual:

| Rol | Fuente oficial | Disponibilidad web | Decision |
|---|---|---|---|
| Primaria | Woodford Bourne (Fina, Negra, Ultra) | **No disponible en Google Fonts** (comercial) | No viable en web |
| Secundaria | Geomanist, Goldplay Alt Black Italic, **Montserrat Semibold Italic** | Montserrat SI esta en Google Fonts | **Se usa Montserrat** |

### Carga en web

```html
<link href="https://fonts.googleapis.com/css2?family=Montserrat:ital,wght@0,400;0,500;0,600;0,700;0,800;1,400;1,600&display=swap" rel="stylesheet">
```

Woodford Bourne queda documentada como la fuente para materiales impresos
oficiales (afiches, documentos institucionales, cartoneria), que no son
alcance de este sistema web.

---

## 3. Logos

### Versiones oficiales usadas

| Archivo | Dimension | Uso | Referencia manual |
|---|---:|---|---|
| `upla-logo-full.png` | 401x139 | Header institucional, Open Graph | Original horizontal (p. 10) |
| `upla-logo-iso.png` | 46x51 | Avatar del asistente, favicon, dentro de hexagono | Logo digital (p. 33) |
| `upla-logo-white.png` | 400x138 | Footer sobre fondo primary-darker | Version invertida (p. 11) |

### Reglas obligatorias

1. **Area de reserva** (p. 29): respetar margen minimo alrededor del logo
   igual a la mitad del ancho del hexagono. Implementado en header con
   `padding` adecuado.

2. **Tamano minimo** (p. 30):
   - Formato horizontal: minimo 40 mm fisico / **113 px digital**.
     Enforced via `min-w-[113px]` en el `<img>` del header.
   - Formato vertical: minimo 10 mm / 25 px.

3. **Proporciones aureas** (p. 31): no deformar, no girar, no cambiar
   escala en un eje.

4. **Modificaciones prohibidas** (p. 20):
   - No cambiar colores del logo
   - No agregar sombras, degrades o efectos
   - No separar los elementos (isotipo + texto)
   - No cambiar tipografia del texto del logo
   - No cambiar composicion ni proporciones

---

## 4. Elementos simbolicos del isotipo

Segun p. 9 del manual, el isotipo UPLA incorpora seis simbolos. La landing
los documenta en la seccion "Los seis principios de la marca UPLA, vivos
en el asistente":

| Simbolo | Significado | Aplicacion en el asistente |
|---|---|---|
| Ciencia (hexagono) | Metodo cientifico: 6 pasos | Arquitectura RAG con citacion verificable |
| Cambio (fuego) | Transformacion del desarrollo humano y academico | Rediseno del proceso de admision via IA |
| Conocimiento (libro) | Transferencia perenne del saber | 245 chunks estructurados del Reglamento y SGC |
| Ensenanza-aprendizaje (runa) | Conexion humano-divino | Orquestador multiagente que acompana al postulante |
| Identidad andina (cordillera/triangulo) | Cultura andina, geometria pitagorica | Asistente para contexto normativo peruano |
| Respeto (condor) | Libertad y patrimonio natural | Human-in-the-loop: deriva ante incertidumbre |

---

## 5. Motivo hexagonal como elemento decorativo

El hexagono es la forma base del isotipo y representa el metodo cientifico.
Se incorpora al diseno web como:

- **Avatares del bot**: `.upla-hex` aplica `clip-path` hexagonal a divs
  con `aspect-ratio: 1`
- **Marcadores numericos** (en seccion de los 6 principios)
- **Patron de fondo opcional**: clase `.upla-hex-bg` con gradient tiles

### CSS de la forma hexagonal

```css
.upla-hex {
  clip-path: polygon(25% 5%, 75% 5%, 100% 50%, 75% 95%, 25% 95%, 0% 50%);
  aspect-ratio: 1;
}
```

---

## 6. Convencion institucional "PERU"

Segun p. 32 del manual, cuando la marca se usa para "difusion en el
exterior donde la marca tenga participacion", debe acompanarse de la
palabra **PERU**. Aplica para "congresos, presentaciones y ferias en el
exterior".

Nuestro sistema sera accedido desde internet por postulantes de la region
y potencialmente desde otros paises. Por conformidad con esta convencion:
el footer incluye la palabra PERU bajo el logo blanco.

---

## 7. Accesibilidad

- Contraste `upla-primary (#0063a8)` sobre blanco: **AA** (ratio 6.12:1)
- Contraste `upla-primary-darker (#003963)` sobre blanco: **AAA** (ratio 11.3:1)
- `:focus-visible` tiene outline `upla-primary` de 2px con offset de 2px
- Seleccion de texto usa `upla-primary` al 18% para feedback visual
- Tamano minimo del logo digital: 113 px (cumple con manual p. 30)

---

## 8. Checklist para nuevos componentes

- [ ] Usa SOLO `upla-primary*` o `upla-ink-*` para colores institucionales
- [ ] Si necesita acento, usa `upla-primary-dark` o `upla-primary-darker` (NO colores alternativos)
- [ ] Tipografia body: `font-sans` (Montserrat)
- [ ] Logos cumplen tamano minimo (113px horizontal, 25px vertical)
- [ ] No deforma, no gira, no cambia composicion del logo
- [ ] Si usa hexagono decorativo: aplicar `.upla-hex` no reinventar
- [ ] Alt descriptivo en cada `<img>` con el logo

---

## 9. Historial

| Version | Fecha | Cambio |
|---|---|---|
| 2.0 | 2026-12-08 | Manual-compliant: eliminado acento `#f7b500`, Montserrat como tipografia, hexagono decorativo, 6 simbolos del isotipo en landing, "PERU" en footer |
| 1.0 | 2026-12-02 | Rebranding inicial con paleta #0063a8 + 3 logos (revisada en v2.0) |

---

## 10. Autoridad de referencia

Para cualquier duda o aplicacion no documentada, consultar con la Oficina
de Marketing y Comunicaciones de la Universidad Peruana Los Andes
(comunicaciones@upla.edu.pe).

El Manual de Marca Identidad Institucional de la UPLA tiene validez
institucional por:
- Resolucion de Asamblea Universitaria N. 15-2022-AU
- Resolucion de Consejo Universitario N. 1741-2022-CU
- Registro Indecopi Exp. 952962-2022/DSD
