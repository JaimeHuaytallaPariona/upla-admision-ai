"use client";

import { useState } from "react";
import { authClient } from "@/lib/auth";

interface Props {
  open: boolean;
  onClose: () => void;
}

const QUICK_LOGINS = [
  { label: "Postulante", username: "postulante.demo", password: "postulante123", color: "#2563eb" },
  { label: "Staff", username: "staff.demo", password: "staff123", color: "#7c3aed" },
  { label: "Admin", username: "admin.demo", password: "admin123", color: "#dc2626" },
];

export function LoginModal({ open, onClose }: Props) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  if (!open) return null;

  const doLogin = async (u: string, p: string) => {
    setError(null);
    setLoading(true);
    try {
      await authClient.login(u, p);
      onClose();
      setUsername("");
      setPassword("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error de autenticación");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(0,0,0,0.5)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        zIndex: 1000,
      }}
      onClick={onClose}
    >
      <div
        style={{
          background: "white",
          padding: "2rem",
          borderRadius: "12px",
          minWidth: "360px",
          boxShadow: "0 10px 25px rgba(0,0,0,0.2)",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <h2 style={{ marginTop: 0, marginBottom: "0.5rem" }}>Iniciar sesión</h2>
        <p style={{ color: "#666", fontSize: "0.85rem", marginBottom: "1rem" }}>
          Demo stub — usuarios pre-registrados
        </p>

        <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1rem" }}>
          {QUICK_LOGINS.map((q) => (
            <button
              key={q.username}
              onClick={() => doLogin(q.username, q.password)}
              disabled={loading}
              style={{
                flex: 1,
                padding: "0.5rem",
                background: q.color,
                color: "white",
                border: "none",
                borderRadius: "6px",
                cursor: loading ? "not-allowed" : "pointer",
                opacity: loading ? 0.6 : 1,
              }}
            >
              {q.label}
            </button>
          ))}
        </div>

        <hr style={{ margin: "1rem 0", border: "none", borderTop: "1px solid #eee" }} />

        <form
          onSubmit={(e) => {
            e.preventDefault();
            doLogin(username, password);
          }}
        >
          <input
            type="text"
            placeholder="Usuario"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            style={{ width: "100%", padding: "0.5rem", marginBottom: "0.5rem", borderRadius: "6px", border: "1px solid #ddd" }}
          />
          <input
            type="password"
            placeholder="Contraseña"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            style={{ width: "100%", padding: "0.5rem", marginBottom: "1rem", borderRadius: "6px", border: "1px solid #ddd" }}
          />
          <button
            type="submit"
            disabled={loading}
            style={{
              width: "100%",
              padding: "0.5rem",
              background: "#1f2937",
              color: "white",
              border: "none",
              borderRadius: "6px",
              cursor: loading ? "not-allowed" : "pointer",
              opacity: loading ? 0.6 : 1,
            }}
          >
            {loading ? "Entrando..." : "Entrar"}
          </button>
        </form>

        {error && (
          <div style={{ color: "#dc2626", marginTop: "0.75rem", fontSize: "0.9rem" }}>{error}</div>
        )}

        <button
          onClick={onClose}
          style={{
            marginTop: "1rem",
            width: "100%",
            padding: "0.4rem",
            background: "transparent",
            color: "#666",
            border: "none",
            cursor: "pointer",
            fontSize: "0.85rem",
          }}
        >
          Cerrar
        </button>
      </div>
    </div>
  );
}
