import type { Metadata } from "next";
import Link from "next/link";
import { InstallPWAButton } from "@/components/pwa/InstallPWAButton";

export const metadata: Metadata = {
  title: "Instalar la app",
  description:
    "Instala UPLA Admisión AI en tu dispositivo (tablet, celular, laptop) para acceso rápido desde el ícono de inicio.",
};

export default function InstalarPage() {
  return (
    <main className="min-h-screen bg-upla-primary-lighter">
      {/* Hero */}
      <section className="mx-auto max-w-5xl px-6 pt-10 pb-6">
        <nav className="mb-6 text-sm">
          <Link href="/" className="text-upla-primary hover:underline">
            ← Volver al inicio
          </Link>
        </nav>
        <h1 className="text-3xl font-bold text-upla-primary-darker sm:text-4xl">
          Instala UPLA Admisión AI en tu dispositivo
        </h1>
        <p className="mt-3 max-w-2xl text-upla-ink-700">
          Añade el asistente a la pantalla de inicio de tu tablet o smartphone para abrirlo con un
          toque, sin la barra del navegador, y con acceso offline a consultas previas.
        </p>
        <div className="mt-6">
          <InstallPWAButton variant="primary" />
        </div>
      </section>

      {/* Instrucciones por plataforma */}
      <section className="mx-auto max-w-5xl px-6 py-10">
        <div className="grid gap-6 lg:grid-cols-3">
          {/* Android */}
          <article className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-upla-ink-100">
            <PlatformHeader
              icon={<AndroidIcon />}
              title="Android"
              subtitle="Chrome, Samsung Internet o Edge"
              accent="bg-emerald-500/10 text-emerald-700"
            />
            <ol className="mt-5 space-y-4">
              <Step
                num={1}
                title="Abre esta web en Chrome"
                body="Asegúrate de usar Google Chrome en tu tablet o smartphone."
              />
              <Step
                num={2}
                title='Verás un banner "Instalar app"'
                body='Toca el botón o selecciona el menú (⋮) y elige "Instalar app" o "Añadir a pantalla de inicio".'
              />
              <Step
                num={3}
                title="Confirma la instalación"
                body="En pocos segundos aparecerá el ícono UPLA en tu pantalla de inicio."
              />
            </ol>
          </article>

          {/* iOS */}
          <article className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-upla-ink-100">
            <PlatformHeader
              icon={<AppleIcon />}
              title="iPhone o iPad"
              subtitle="Safari (iOS 16.4 o superior)"
              accent="bg-sky-500/10 text-sky-700"
            />
            <ol className="mt-5 space-y-4">
              <Step
                num={1}
                title="Abre esta web en Safari"
                body="Es obligatorio Safari. Chrome y Firefox en iOS usan motor diferente que no permite instalación."
              />
              <Step
                num={2}
                title="Toca el botón Compartir"
                body="Es el ícono con la flecha hacia arriba en la barra inferior."
              />
              <Step
                num={3}
                title='"Añadir a pantalla de inicio"'
                body='Desplázate en el menú y elige "Añadir a pantalla de inicio". Luego toca "Agregar".'
              />
            </ol>
          </article>

          {/* Desktop */}
          <article className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-upla-ink-100">
            <PlatformHeader
              icon={<DesktopIcon />}
              title="Escritorio"
              subtitle="Windows, macOS o Linux"
              accent="bg-indigo-500/10 text-indigo-700"
            />
            <ol className="mt-5 space-y-4">
              <Step
                num={1}
                title="Abre esta web en Chrome o Edge"
                body="Firefox tiene soporte parcial. Safari solo permite instalación en macOS 14 o superior."
              />
              <Step
                num={2}
                title="Haz clic en el ícono de instalación"
                body="A la derecha de la barra de dirección aparece un ícono ⊕. También puedes usar el menú ⋮ → 'Instalar UPLA Admisión AI'."
              />
              <Step
                num={3}
                title="La app se abre como ventana propia"
                body="Verás un ícono UPLA en tu escritorio, menú Inicio o barra de tareas."
              />
            </ol>
          </article>
        </div>
      </section>

      {/* Beneficios */}
      <section className="mx-auto max-w-5xl px-6 py-10">
        <h2 className="text-2xl font-bold text-upla-primary-darker">
          Qué ganas al instalarla
        </h2>
        <div className="mt-6 grid gap-4 sm:grid-cols-2">
          <Benefit
            title="Acceso con un toque"
            body="El ícono queda en tu pantalla de inicio, listo para abrir en cualquier momento."
          />
          <Benefit
            title="Experiencia de app nativa"
            body="Pantalla completa sin barra del navegador. Se siente como una app descargada de la tienda."
          />
          <Benefit
            title="Funciona sin conexión"
            body="Las consultas más frecuentes y la interfaz quedan en caché. Puedes abrirla sin internet."
          />
          <Benefit
            title="Actualizaciones automáticas"
            body="No necesitas descargar nada. Las mejoras llegan automáticamente la próxima vez que abras la app."
          />
        </div>
      </section>

      {/* Pie */}
      <footer className="mx-auto max-w-5xl px-6 py-10 text-center text-sm text-upla-ink-500">
        <p>
          ¿Problemas instalando? Escríbenos a{" "}
          <a href="mailto:admision@upla.edu.pe" className="text-upla-primary hover:underline">
            admision@upla.edu.pe
          </a>
        </p>
        <p className="mt-2 text-xs tracking-widest text-upla-primary-darker">
          PERÚ · HUANCAYO · UNIVERSIDAD PERUANA LOS ANDES
        </p>
      </footer>
    </main>
  );
}

function PlatformHeader({
  icon,
  title,
  subtitle,
  accent,
}: {
  icon: React.ReactNode;
  title: string;
  subtitle: string;
  accent: string;
}) {
  return (
    <div className="flex items-center gap-3">
      <div className={`flex h-12 w-12 items-center justify-center rounded-xl ${accent}`}>
        {icon}
      </div>
      <div>
        <h3 className="text-lg font-bold text-upla-ink-900">{title}</h3>
        <p className="text-xs text-upla-ink-500">{subtitle}</p>
      </div>
    </div>
  );
}

function Step({ num, title, body }: { num: number; title: string; body: string }) {
  return (
    <li className="flex items-start gap-3">
      <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-upla-primary text-xs font-bold text-white">
        {num}
      </div>
      <div className="flex-1">
        <p className="text-sm font-semibold text-upla-ink-900">{title}</p>
        <p className="mt-0.5 text-xs text-upla-ink-700">{body}</p>
      </div>
    </li>
  );
}

function Benefit({ title, body }: { title: string; body: string }) {
  return (
    <div className="rounded-xl bg-white p-5 shadow-sm ring-1 ring-upla-ink-100">
      <h4 className="text-sm font-bold text-upla-primary-darker">{title}</h4>
      <p className="mt-1 text-xs text-upla-ink-700">{body}</p>
    </div>
  );
}

function AndroidIcon() {
  return (
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" className="h-6 w-6">
      <path d="M17.5 16.5 19 15l-2.2-2.2A7.49 7.49 0 0 0 12 11a7.49 7.49 0 0 0-4.8 1.8L5 15l1.5 1.5a6 6 0 0 1 11 0ZM8.5 14a1 1 0 1 1 0-2 1 1 0 0 1 0 2Zm7 0a1 1 0 1 1 0-2 1 1 0 0 1 0 2Z" />
      <path d="M12 6a4.5 4.5 0 0 0-4.5 4.5h9A4.5 4.5 0 0 0 12 6Z" opacity=".4" />
    </svg>
  );
}

function AppleIcon() {
  return (
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" className="h-6 w-6">
      <path d="M16.5 12.5c0-2.1 1.7-3 1.8-3.1-.9-1.4-2.5-1.6-3-1.6-1.3-.1-2.5.8-3.2.8s-1.7-.8-2.7-.7c-1.4 0-2.7.8-3.4 2.1-1.5 2.6-.4 6.4 1 8.4.7 1 1.5 2.2 2.6 2.1 1-.1 1.4-.7 2.6-.7s1.5.7 2.7.7c1.1 0 1.9-1 2.6-2 .8-1.1 1.2-2.2 1.2-2.3-.1-.1-2.2-.9-2.2-3.3ZM14.4 6c.6-.7 1-1.6.9-2.5-.8 0-1.8.6-2.4 1.3-.5.6-1 1.5-.9 2.4.9.1 1.8-.4 2.4-1.2Z" />
    </svg>
  );
}

function DesktopIcon() {
  return (
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="h-6 w-6">
      <rect x="2" y="3" width="20" height="14" rx="2" />
      <line x1="8" y1="21" x2="16" y2="21" />
      <line x1="12" y1="17" x2="12" y2="21" />
    </svg>
  );
}
