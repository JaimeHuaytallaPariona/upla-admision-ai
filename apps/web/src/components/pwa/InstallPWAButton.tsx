"use client";

import { useEffect, useState } from "react";

/**
 * Evento beforeinstallprompt estándar del navegador (Chrome/Edge/Samsung).
 * Capturamos y diferimos para disparar manualmente desde nuestro botón.
 */
interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed"; platform: string }>;
}

type Platform = "android-chrome" | "ios-safari" | "desktop" | "other";

function detectPlatform(): Platform {
  if (typeof window === "undefined") return "other";
  const ua = navigator.userAgent.toLowerCase();
  const isIOS = /iphone|ipad|ipod/.test(ua) || (ua.includes("mac") && "ontouchend" in document);
  const isAndroid = /android/.test(ua);
  const isSafari = /safari/.test(ua) && !/chrome|crios|firefox/.test(ua);
  const isMobile = isAndroid || isIOS;

  if (isIOS && isSafari) return "ios-safari";
  if (isAndroid) return "android-chrome";
  if (!isMobile) return "desktop";
  return "other";
}

function isStandalone(): boolean {
  if (typeof window === "undefined") return false;
  // iOS
  if ("standalone" in window.navigator && (window.navigator as { standalone?: boolean }).standalone) return true;
  // Android/desktop
  return window.matchMedia("(display-mode: standalone)").matches;
}

interface Props {
  /** Variante visual del botón. 'primary' = sólido azul UPLA, 'outline' = contorno azul */
  variant?: "primary" | "outline";
  /** Clase adicional de Tailwind */
  className?: string;
}

export function InstallPWAButton({ variant = "primary", className = "" }: Props) {
  const [platform, setPlatform] = useState<Platform>("other");
  const [installed, setInstalled] = useState(false);
  const [deferredPrompt, setDeferredPrompt] = useState<BeforeInstallPromptEvent | null>(null);
  const [showIOSModal, setShowIOSModal] = useState(false);

  useEffect(() => {
    setPlatform(detectPlatform());
    setInstalled(isStandalone());

    const handler = (e: Event) => {
      e.preventDefault();
      setDeferredPrompt(e as BeforeInstallPromptEvent);
    };
    window.addEventListener("beforeinstallprompt", handler);

    const installed = () => setInstalled(true);
    window.addEventListener("appinstalled", installed);

    return () => {
      window.removeEventListener("beforeinstallprompt", handler);
      window.removeEventListener("appinstalled", installed);
    };
  }, []);

  // Si ya está instalada, no mostrar el botón
  if (installed) return null;

  const handleClick = async () => {
    if (deferredPrompt) {
      // Android/Chrome/Edge: usar el prompt nativo
      await deferredPrompt.prompt();
      const { outcome } = await deferredPrompt.userChoice;
      if (outcome === "accepted") {
        setInstalled(true);
      }
      setDeferredPrompt(null);
      return;
    }
    if (platform === "ios-safari") {
      // iOS Safari: mostrar modal con instrucciones manuales
      setShowIOSModal(true);
      return;
    }
    // Fallback: redirigir a /instalar
    window.location.href = "/instalar";
  };

  // Si no hay deferredPrompt en Android y no es iOS, no mostrar nada
  // (navegador no soporta PWA o ya se rechazó el prompt)
  if (!deferredPrompt && platform !== "ios-safari" && platform !== "desktop") {
    return null;
  }

  const baseClasses =
    "inline-flex items-center gap-2 rounded-lg px-5 py-3 text-sm font-semibold transition shadow-sm";
  const variantClasses =
    variant === "primary"
      ? "bg-upla-primary text-white hover:bg-upla-primary-dark"
      : "border border-upla-primary text-upla-primary hover:bg-upla-primary-light";

  return (
    <>
      <button
        type="button"
        onClick={handleClick}
        className={`${baseClasses} ${variantClasses} ${className}`}
        aria-label="Instalar la app UPLA Admisión AI en este dispositivo"
      >
        <svg
          xmlns="http://www.w3.org/2000/svg"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
          className="h-4 w-4"
          aria-hidden="true"
        >
          <path d="M12 3v12" />
          <path d="m7 10 5 5 5-5" />
          <path d="M5 21h14" />
        </svg>
        Instalar app
      </button>

      {showIOSModal && (
        <IOSInstallModal onClose={() => setShowIOSModal(false)} />
      )}
    </>
  );
}

/**
 * Modal con instrucciones específicas para iOS Safari.
 * iOS no soporta beforeinstallprompt, hay que enseñar los 3 pasos:
 * Compartir → Añadir a pantalla de inicio → Agregar.
 */
function IOSInstallModal({ onClose }: { onClose: () => void }) {
  return (
    <div
      className="fixed inset-0 z-50 flex items-end sm:items-center justify-center bg-black/50 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="ios-install-title"
      onClick={onClose}
    >
      <div
        className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl sm:rounded-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-4">
          <h2
            id="ios-install-title"
            className="text-lg font-bold text-upla-primary-darker"
          >
            Instalar en tu iPhone o iPad
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar"
            className="rounded-md p-1 text-upla-ink-500 hover:bg-upla-ink-100"
          >
            <svg
              xmlns="http://www.w3.org/2000/svg"
              className="h-5 w-5"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>

        <p className="mt-3 text-sm text-upla-ink-700">
          Sigue estos tres pasos en Safari para añadir UPLA Admisión AI a tu pantalla de inicio:
        </p>

        <ol className="mt-5 space-y-4">
          <IOSStep
            number={1}
            title="Toca el botón Compartir"
            description="Es el ícono con la flecha hacia arriba, en la barra inferior de Safari."
            icon={
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="h-5 w-5"
              >
                <path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8" />
                <polyline points="16 6 12 2 8 6" />
                <line x1="12" y1="2" x2="12" y2="15" />
              </svg>
            }
          />
          <IOSStep
            number={2}
            title='Elige "Añadir a pantalla de inicio"'
            description="Desplázate en el menú si no la ves de inmediato."
            icon={
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="h-5 w-5"
              >
                <rect x="3" y="3" width="18" height="18" rx="2" />
                <line x1="12" y1="8" x2="12" y2="16" />
                <line x1="8" y1="12" x2="16" y2="12" />
              </svg>
            }
          />
          <IOSStep
            number={3}
            title='Confirma con "Agregar"'
            description="El ícono UPLA aparecerá en tu pantalla de inicio listo para usar."
            icon={
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="h-5 w-5"
              >
                <polyline points="20 6 9 17 4 12" />
              </svg>
            }
          />
        </ol>

        <button
          type="button"
          onClick={onClose}
          className="mt-6 w-full rounded-lg bg-upla-primary py-3 font-semibold text-white hover:bg-upla-primary-dark"
        >
          Entendido
        </button>
      </div>
    </div>
  );
}

function IOSStep({
  number,
  title,
  description,
  icon,
}: {
  number: number;
  title: string;
  description: string;
  icon: React.ReactNode;
}) {
  return (
    <li className="flex items-start gap-3">
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-upla-primary text-sm font-bold text-white">
        {number}
      </div>
      <div className="flex-1">
        <div className="flex items-center gap-2 text-sm font-semibold text-upla-ink-900">
          <span>{title}</span>
          <span className="text-upla-primary">{icon}</span>
        </div>
        <p className="mt-1 text-xs text-upla-ink-700">{description}</p>
      </div>
    </li>
  );
}
