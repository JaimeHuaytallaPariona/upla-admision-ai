"use client";

import { useEffect, useState } from "react";
import { authClient, type Identity } from "@/lib/auth";
import { LoginModal } from "./LoginModal";

const ROLE_COLORS: Record<string, string> = {
  anonymous: "#6b7280",
  postulante: "#2563eb",
  staff: "#7c3aed",
  admin: "#dc2626",
};

const ROLE_LABELS: Record<string, string> = {
  anonymous: "Visitante",
  postulante: "Postulante",
  staff: "Staff",
  admin: "Admin",
};

export function UserMenu() {
  const [identity, setIdentity] = useState<Identity>(authClient.identity);
  const [showLogin, setShowLogin] = useState(false);

  useEffect(() => {
    const unsub = authClient.subscribe((state) => setIdentity(state.identity));
    return () => {
      unsub();
    };
  }, []);

  const roleColor = ROLE_COLORS[identity.role] ?? "#6b7280";
  const roleLabel = ROLE_LABELS[identity.role] ?? identity.role;

  if (!identity.is_authenticated) {
    return (
      <>
        <button
          onClick={() => setShowLogin(true)}
          style={{
            padding: "0.5rem 1rem",
            background: "#1f2937",
            color: "white",
            border: "none",
            borderRadius: "6px",
            cursor: "pointer",
            fontSize: "0.9rem",
          }}
        >
          Iniciar sesión
        </button>
        <LoginModal open={showLogin} onClose={() => setShowLogin(false)} />
      </>
    );
  }

  return (
    <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
      <span
        style={{
          padding: "0.25rem 0.6rem",
          background: roleColor,
          color: "white",
          borderRadius: "999px",
          fontSize: "0.75rem",
          fontWeight: 600,
          textTransform: "uppercase",
        }}
      >
        {roleLabel}
      </span>
      <span style={{ fontSize: "0.9rem", color: "#333" }}>{identity.display_name}</span>
      <button
        onClick={() => authClient.logout()}
        style={{
          padding: "0.4rem 0.8rem",
          background: "transparent",
          color: "#666",
          border: "1px solid #ddd",
          borderRadius: "6px",
          cursor: "pointer",
          fontSize: "0.85rem",
        }}
      >
        Salir
      </button>
    </div>
  );
}
