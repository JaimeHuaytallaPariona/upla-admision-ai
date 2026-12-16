import Image from "next/image";
import Link from "next/link";
import { InstallPWAButton } from "@/components/pwa/InstallPWAButton";

/**
 * Landing manual-compliant con el Manual de Marca UPLA.
 * - Solo azul #0063a8 y variantes + blanco como colores de marca
 * - Montserrat como tipografia (secundaria oficial del manual, p.28)
 * - Seccion de los 6 simbolos del isotipo UPLA (p.9 del manual)
 * - Footer con "PERÚ" (convención institucional, p.32)
 * - Hexágono como motivo decorativo (base conceptual del isotipo)
 */

const SIMBOLOS = [
  {
    nombre: "Ciencia",
    descripcion: "Hexágono científico: Observación, Formulación del problema, Hipótesis, Verificación, Análisis y Conclusión.",
    aplicacion: "Fundamenta la arquitectura RAG con citación normativa verificable.",
  },
  {
    nombre: "Cambio",
    descripcion: "Fuego como transformación desde la perspectiva del desarrollo humano, social, académico y cultural.",
    aplicacion: "Rediseño del proceso de admisión a través de automatización inteligente.",
  },
  {
    nombre: "Conocimiento",
    descripcion: "Libro simbólico que denota la transferencia perenne del saber.",
    aplicacion: "Base de conocimiento estructurada: 245 fragmentos del Reglamento, SGC e indicadores.",
  },
  {
    nombre: "Enseñanza-Aprendizaje",
    descripcion: "Runa: conexión entre lo humano y lo divino; acción docente y acción estudiante.",
    aplicacion: "Orquestador multiagente que acompaña al postulante paso a paso.",
  },
  {
    nombre: "Identidad andina",
    descripcion: "Cordillera de los Andes como cuna de nuestra cultura. Triángulo de Pitágoras.",
    aplicacion: "Asistente diseñado para el contexto normativo peruano (Res. 311-2025-CU-UPLA).",
  },
  {
    nombre: "Respeto",
    descripcion: "Cóndor que denota libertad. Habita los Andes y simboliza el patrimonio natural.",
    aplicacion: "Human-in-the-loop: ante incertidumbre, el sistema no decide, deriva a un asesor.",
  },
];

export default function Home() {
  return (
    <main className="min-h-screen bg-upla-soft font-sans">
      {/* Hero */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 bg-upla-hero opacity-[0.03] pointer-events-none" />
        <div className="relative mx-auto max-w-7xl px-6 py-16 md:py-20">
          <div className="grid gap-12 md:grid-cols-2 md:items-center">
            <div>
              <span className="inline-flex items-center gap-2 rounded-full border border-upla-primary bg-white px-3 py-1 text-xs font-semibold text-upla-primary-dark">
                <span className="h-2 w-2 rounded-full bg-upla-primary animate-pulse"></span>
                Proceso Ordinarío 2027-I . abierto
              </span>
              <h1 className="mt-4 text-4xl font-bold leading-tight text-upla-primary-darker md:text-5xl">
                Tu proceso de admisión,{" "}
                <span className="text-upla-primary">resuelto en segundos.</span>
              </h1>
              <p className="mt-6 text-lg text-upla-ink-700">
                Nuestro asistente virtual te acompaña durante toda la admisión: resuelve dudas,
                te inscribe, te muestra las materias de tu canal, consulta tus resultados y
                coordina con un asesor cuando lo necesitas - 24 horas, los 7 días.
              </p>
              <div className="mt-8 flex flex-wrap gap-4">
                <Link
                  href="/chat"
                  className="rounded-lg bg-upla-primary px-6 py-3 font-semibold text-white shadow-chat transition hover:bg-upla-primary-dark hover:shadow-hover"
                >
                  Iniciar conversación -&gt;
                </Link>
                <a
                  href="#principios"
                  className="rounded-lg border-2 border-upla-primary bg-white px-6 py-3 font-semibold text-upla-primary transition hover:bg-upla-primary-light"
                >
                  Conoce nuestros principios
                </a>
                <InstallPWAButton variant="outline" className="!px-6 !py-3 !text-base !border-2" />
              </div>
              <div className="mt-6 flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-upla-ink-500">
                <span className="flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-upla-success"></span>
                  Sistema operando
                </span>
                <span className="text-upla-ink-300">.</span>
                <span>Basado en el Reglamento Res. 311-2025-CU-UPLA</span>
              </div>
            </div>

            {/* Mock chat preview */}
            <div className="rounded-2xl bg-white p-6 shadow-chat ring-1 ring-upla-ink-100">
              <div className="flex items-center gap-3 border-b border-upla-ink-100 pb-4">
                <div className="h-11 w-11 bg-upla-primary upla-hex grid place-items-center">
                  <img
                    src="/upla-logo-iso.png"
                    alt="Asistente UPLA"
                    width={22}
                    height={22}
                    className="h-[22px] w-[22px] object-contain"
                  />
                </div>
                <div>
                  <div className="text-sm font-semibold text-upla-primary-darker">Asistente UPLA</div>
                  <div className="text-xs text-upla-ink-500 flex items-center gap-1.5">
                    <span className="h-1.5 w-1.5 rounded-full bg-upla-success"></span>
                    En linea . responde al instante
                  </div>
                </div>
              </div>
              <div className="space-y-3 py-4">
                <div className="rounded-2xl rounded-tl-sm bg-upla-primary-light px-4 py-2.5 text-sm text-upla-ink-900">
                  Hola. Soy el asistente de admisión UPLA. ¿En qué te puedo ayudar?
                </div>
                <div className="ml-auto max-w-[80%] rounded-2xl rounded-tr-sm bg-upla-primary px-4 py-2.5 text-sm text-white">
                  ¿Cuándo es el examen?
                </div>
                <div className="rounded-2xl rounded-tl-sm bg-upla-primary-light px-4 py-2.5 text-sm text-upla-ink-900">
                  El próximo examen de admisión es el{" "}
                  <strong>7 de marzo de 2027</strong>, presencial en la sede central de
                  Huancayo. ¿Qué carrera estás postulando?{" "}
                  <span className="mt-1 block text-[11px] font-mono text-upla-primary">
                    Art. 20 . Res. 311-2025-CU-UPLA
                  </span>
                </div>
              </div>
              <Link
                href="/chat"
                className="block w-full rounded-lg border-2 border-upla-primary bg-white py-2.5 text-center text-sm font-semibold text-upla-primary transition hover:bg-upla-primary-light"
              >
                Probar el asistente -&gt;
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Embudo */}
      <section id="como-funciona" className="bg-white py-16 border-t border-upla-ink-100">
        <div className="mx-auto max-w-7xl px-6">
          <div className="text-center max-w-2xl mx-auto">
            <h2 className="text-3xl font-bold text-upla-primary-darker">
              El asistente cubre todo el embudo
            </h2>
            <p className="mt-3 text-upla-ink-700">
              Cinco fases del proceso de admisión en un solo flujo conversacional.
            </p>
          </div>
          <div className="mt-10 grid gap-5 md:grid-cols-5">
            {[
              { n: "01", t: "Atención", d: "Resuelve dudas sobre modalidades, fechas, pagos y requisitos, citando el Reglamento." },
              { n: "02", t: "Inscripción", d: "Captura tus datos paso a paso y genera tu código de pre-inscripción." },
              { n: "03", t: "Examen", d: "Te muestra las asignaturas y ponderación según el canal de tu carrera." },
              { n: "04", t: "Resultados", d: "Consulta tu puntaje y puesto con tu DNI, en tiempo real." },
              { n: "05", t: "Matrícula", d: "Te orienta sobre los pasos post-ingreso y te deriva a Servicios Académicos." },
            ].map((s) => (
              <div
                key={s.n}
                className="group relative rounded-xl border border-upla-ink-100 bg-white p-5 transition hover:border-upla-primary hover:shadow-card"
              >
                <div className="text-sm font-bold text-upla-primary">{s.n}</div>
                <div className="mt-2 text-lg font-semibold text-upla-primary-darker group-hover:text-upla-primary">
                  {s.t}
                </div>
                <p className="mt-2 text-sm text-upla-ink-700">{s.d}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Principios UPLA — los 6 simbolos del isotipo */}
      <section id="principios" className="bg-upla-primary-lighter py-20 border-t border-upla-ink-100">
        <div className="mx-auto max-w-7xl px-6">
          <div className="text-center max-w-3xl mx-auto">
            <span className="inline-block rounded-full border border-upla-primary bg-white px-3 py-1 text-xs font-semibold text-upla-primary-dark">
              Identidad institucional
            </span>
            <h2 className="mt-4 text-3xl font-bold text-upla-primary-darker">
              Los seis principios de la marca UPLA, vivos en el asistente
            </h2>
            <p className="mt-3 text-upla-ink-700">
              Nuestro isotipo hexagonal recoge seis simbolos que guían la identidad institucional
              de la Universidad Peruana Los Andes. Cada uno se refleja, con rigor técnico, en el
              diseño de este asistente conversacional.
            </p>
          </div>
          <div className="mt-12 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {SIMBOLOS.map((s, i) => (
              <div
                key={s.nombre}
                className="relative rounded-2xl border border-upla-primary-light bg-white p-6 transition hover:border-upla-primary hover:shadow-card"
              >
                <div className="mb-4 flex items-center gap-3">
                  <div className="grid h-12 w-12 place-items-center bg-upla-primary upla-hex text-white font-bold text-lg">
                    {String(i + 1).padStart(2, "0")}
                  </div>
                  <h3 className="text-xl font-bold text-upla-primary-darker">{s.nombre}</h3>
                </div>
                <p className="text-sm text-upla-ink-700 leading-relaxed">{s.descripcion}</p>
                <div className="mt-4 border-t border-upla-ink-100 pt-3">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-upla-primary">
                    En el asistente
                  </div>
                  <p className="mt-1 text-sm text-upla-ink-900 font-medium">{s.aplicacion}</p>
                </div>
              </div>
            ))}
          </div>
          <p className="mt-10 text-center text-xs text-upla-ink-500 italic">
            Elementos del isotipo UPLA según el Manual de Marca Institucional
            (Registro Indecopi Exp. 952962-2022/DSD, Res. N. 1741-2022-CU).
          </p>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-upla-primary-darker py-10 text-upla-primary-light">
        <div className="mx-auto max-w-7xl px-6">
          <div className="flex flex-wrap items-center justify-between gap-6">
            <div className="flex items-center gap-4">
              <img
                src="/upla-logo-white.png"
                alt="UPLA Perú"
                width={140}
                height={46}
                className="h-11 w-auto min-w-[113px]"
              />
              <div className="flex flex-col">
                <span className="text-xs font-bold tracking-widest text-white">PERÚ</span>
                <span className="text-[11px] text-upla-primary-light/70">
                  (c) 2026 . Oficina de Admisión
                </span>
              </div>
            </div>
            <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm">
              <a href="https://upla.edu.pe" className="hover:text-white transition">
                Sitio institucional
              </a>
              <a href="mailto:admision@upla.edu.pe" className="hover:text-white transition">
                admision@upla.edu.pe
              </a>
              <span className="text-upla-primary-light/60">Huancayo . Perú</span>
            </div>
          </div>
        </div>
      </footer>
    </main>
  );
}
