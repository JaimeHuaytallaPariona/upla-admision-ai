"use client";

import { useEffect, useState, type ReactNode } from "react";
import { authClient, type Role } from "@/lib/auth";

interface Props {
  roles: Role[];
  children: ReactNode;
  fallback?: ReactNode;
}

/** Renderiza children solo si el usuario actual tiene uno de los roles permitidos. */
export function RoleGuard({ roles, children, fallback = null }: Props) {
  const [currentRole, setCurrentRole] = useState<Role>(authClient.identity.role);

  useEffect(() => {
    const unsub = authClient.subscribe((state) => setCurrentRole(state.identity.role));
    return () => {
      unsub();
    };
  }, []);

  if (!roles.includes(currentRole)) {
    return <>{fallback}</>;
  }
  return <>{children}</>;
}
