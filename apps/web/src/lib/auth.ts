// Cliente de autenticacion — singleton con pub/sub + persistencia en localStorage.
// Expone authFetch() que inyecta Authorization: Bearer <token> automaticamente.

const API_BASE = "/api";
const STORAGE_KEY = "upla.auth.v1";

export type Role = "anonymous" | "postulante" | "staff" | "admin";

export interface Identity {
  user_id: string;
  role: Role;
  display_name: string;
  email: string | null;
  dni: string | null;
  is_authenticated: boolean;
}

interface AuthState {
  token: string | null;
  refresh_token: string | null;
  identity: Identity;
}

type Listener = (state: AuthState) => void;

const ANONYMOUS: Identity = {
  user_id: "anon",
  role: "anonymous",
  display_name: "Visitante",
  email: null,
  dni: null,
  is_authenticated: false,
};

class AuthClient {
  private state: AuthState = {
    token: null,
    refresh_token: null,
    identity: ANONYMOUS,
  };
  private listeners: Set<Listener> = new Set();

  constructor() {
    if (typeof window !== "undefined") {
      try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (raw) {
          const parsed = JSON.parse(raw);
          if (parsed?.token && parsed?.identity) {
            this.state = parsed;
          }
        }
      } catch {
        // ignore
      }
    }
  }

  getState(): AuthState {
    return this.state;
  }

  get identity(): Identity {
    return this.state.identity;
  }

  get token(): string | null {
    return this.state.token;
  }

  subscribe(listener: Listener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  private persist() {
    if (typeof window === "undefined") return;
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(this.state));
    } catch {
      // ignore
    }
  }

  private setState(next: Partial<AuthState>) {
    this.state = { ...this.state, ...next };
    this.persist();
    this.listeners.forEach((l) => l(this.state));
  }

  async login(username: string, password: string): Promise<Identity> {
    const r = await fetch(`${API_BASE}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    if (!r.ok) {
      throw new Error(`Login fallido (${r.status})`);
    }
    const data = await r.json();
    this.setState({
      token: data.access_token,
      refresh_token: data.refresh_token,
      identity: data.identity,
    });
    return data.identity;
  }

  async logout(): Promise<void> {
    if (this.state.token) {
      try {
        await fetch(`${API_BASE}/auth/logout`, {
          method: "POST",
          headers: { Authorization: `Bearer ${this.state.token}` },
        });
      } catch {
        // ignore
      }
    }
    this.setState({ token: null, refresh_token: null, identity: ANONYMOUS });
  }

  async me(): Promise<Identity> {
    const r = await authFetch(`${API_BASE}/auth/me`);
    if (!r.ok) {
      this.setState({ identity: ANONYMOUS });
      return ANONYMOUS;
    }
    const identity: Identity = await r.json();
    this.setState({ identity });
    return identity;
  }
}

export const authClient = new AuthClient();

/** fetch wrapper que inyecta Authorization: Bearer automaticamente. */
export async function authFetch(input: RequestInfo | URL, init: RequestInit = {}): Promise<Response> {
  const token = authClient.token;
  const headers = new Headers(init.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  return fetch(input, { ...init, headers });
}
