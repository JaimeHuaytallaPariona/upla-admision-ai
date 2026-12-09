"use client";

const PHASES = [
  { id: "atención", label: "Atención" },
  { id: "inscripción", label: "Inscripción" },
  { id: "examen", label: "Examen" },
  { id: "resultados", label: "Resultados" },
  { id: "matrícula", label: "Matrícula" },
];

export function PhaseIndicator({ current }: { current: string }) {
  const currentIdx = PHASES.findIndex((p) => p.id === current);
  return (
    <div className="flex items-center gap-2 overflow-x-auto px-6 py-3 bg-upla-primary-lighter border-b border-upla-ink-100">
      {PHASES.map((p, i) => {
        const active = i === currentIdx;
        const past = i < currentIdx;
        return (
          <div key={p.id} className="flex items-center gap-2 flex-shrink-0">
            <div
              className={`grid h-7 w-7 place-items-center rounded-full text-xs font-semibold transition ${
                active
                  ? "bg-upla-primary text-white ring-4 ring-upla-primary/20"
                  : past
                  ? "bg-upla-success text-white"
                  : "bg-white text-upla-ink-500 ring-1 ring-upla-ink-300"
              }`}
            >
              {past ? "✓" : i + 1}
            </div>
            <span
              className={`text-xs transition ${
                active
                  ? "font-semibold text-upla-primary-darker"
                  : past
                  ? "text-upla-success font-medium"
                  : "text-upla-ink-500"
              }`}
            >
              {p.label}
            </span>
            {i < PHASES.length - 1 && <span className="mx-1 text-upla-ink-300">›</span>}
          </div>
        );
      })}
    </div>
  );
}
