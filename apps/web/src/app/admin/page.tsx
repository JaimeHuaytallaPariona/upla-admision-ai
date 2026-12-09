"use client";

import { useEffect, useState } from "react";
import { authClient, authFetch } from "@/lib/auth";
import { RoleGuard } from "@/components/auth/RoleGuard";

const API_BASE = "http://localhost:8000/api/v1";

interface Overview {
  total_inscripciones: number;
  por_modalidad: Record<string, number>;
  requested_by: string;
  role: string;
  source: string;
}

interface Inscripción {
  código?: string;
  dni?: string;
  nombres?: string;
  modalidad?: string;
  carrera?: string;
  canal?: string;
  estado?: string;
}

function StatCard({ label, value, color = "#1f2937" }: { label: string; value: string | number; color?: string }) {
  return (
    <div
      style={{
        padding: "1.5rem",
        background: "white",
        borderRadius: "12px",
        boxShadow: "0 1px 3px rgba(0,0,0,0.1)",
        borderLeft: `4px solid ${color}`,
      }}
    >
      <div style={{ color: "#666", fontSize: "0.85rem", textTransform: "uppercase", letterSpacing: "0.05em" }}>
        {label}
      </div>
      <div style={{ fontSize: "2rem", fontWeight: 700, color, marginTop: "0.5rem" }}>{value}</div>
    </div>
  );
}

function AdminPanel() {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [inscripciones, setInscripciones] = useState<Inscripción[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [r1, r2] = await Promise.all([
          authFetch(`${API_BASE}/admin/overview`),
          authFetch(`${API_BASE}/admin/inscripciones-rbac?limit=20`),
        ]);
        if (!r1.ok) throw new Error(`Overview: ${r1.status}`);
        if (!r2.ok) throw new Error(`Inscripciones: ${r2.status}`);
        const ov = await r1.json();
        const ins = await r2.json();
        if (!cancelled) {
          setOverview(ov);
          setInscripciones(ins.items ?? []);
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : "Error");
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  if (loading) return <div style={{ padding: "2rem" }}>Cargando...</div>;
  if (error) return <div style={{ padding: "2rem", color: "#dc2626" }}>Error: {error}</div>;
  if (!overview) return null;

  return (
    <div style={{ padding: "2rem", maxWidth: "1200px", margin: "0 auto" }}>
      <h1 style={{ marginBottom: "0.5rem" }}>Panel Administrativo</h1>
      <p style={{ color: "#666", marginBottom: "2rem" }}>
        Fuente: <strong>{overview.source}</strong>  ·  Consultado por {overview.requested_by} ({overview.role})
      </p>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "1rem", marginBottom: "2rem" }}>
        <StatCard label="Total Inscripciones" value={overview.total_inscripciones.toLocaleString()} color="#2563eb" />
        <StatCard
          label="Modalidad ordinaria"
          value={(overview.por_modalidad["ordinario"] ?? 0).toLocaleString()}
          color="#059669"
        />
        <StatCard
          label="Modalidad extraordinaria"
          value={(overview.por_modalidad["extraordinario"] ?? 0).toLocaleString()}
          color="#7c3aed"
        />
        <StatCard
          label="CEPRE"
          value={(overview.por_modalidad["cepre"] ?? 0).toLocaleString()}
          color="#dc2626"
        />
      </div>

      <h2 style={{ marginBottom: "1rem" }}>Últimas inscripciones</h2>
      <div style={{ background: "white", borderRadius: "12px", padding: "1rem", boxShadow: "0 1px 3px rgba(0,0,0,0.1)" }}>
        <table style={{ width: "100%", borderCollapse: "collapse" }}>
          <thead>
            <tr style={{ borderBottom: "2px solid #eee" }}>
              <th style={{ textAlign: "left", padding: "0.5rem" }}>Código</th>
              <th style={{ textAlign: "left", padding: "0.5rem" }}>DNI</th>
              <th style={{ textAlign: "left", padding: "0.5rem" }}>Nombres</th>
              <th style={{ textAlign: "left", padding: "0.5rem" }}>Modalidad</th>
              <th style={{ textAlign: "left", padding: "0.5rem" }}>Carrera</th>
              <th style={{ textAlign: "left", padding: "0.5rem" }}>Estado</th>
            </tr>
          </thead>
          <tbody>
            {inscripciones.slice(0, 20).map((i, idx) => (
              <tr key={idx} style={{ borderBottom: "1px solid #f0f0f0" }}>
                <td style={{ padding: "0.5rem", fontFamily: "monospace", fontSize: "0.85rem" }}>{i.código ?? "—"}</td>
                <td style={{ padding: "0.5rem", fontFamily: "monospace" }}>{i.dni ?? "—"}</td>
                <td style={{ padding: "0.5rem" }}>{i.nombres ?? "—"}</td>
                <td style={{ padding: "0.5rem" }}>{i.modalidad ?? "—"}</td>
                <td style={{ padding: "0.5rem" }}>{i.carrera ?? "—"}</td>
                <td style={{ padding: "0.5rem" }}>{i.estado ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default function AdminPage() {
  return (
    <RoleGuard
      roles={["staff", "admin"]}
      fallback={
        <div style={{ padding: "4rem", textAlign: "center" }}>
          <h1>Acceso restringido</h1>
          <p style={{ color: "#666" }}>Debes iniciar sesión como staff o admin para ver este panel.</p>
          <p style={{ color: "#666", fontSize: "0.9rem", marginTop: "1rem" }}>
            Usa el botón "Iniciar sesión" en la barra superior.
          </p>
        </div>
      }
    >
      <AdminPanel />
    </RoleGuard>
  );
}
