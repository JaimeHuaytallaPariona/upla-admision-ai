import type { ChatResponse, PanelMetrics } from "./types";
import { authFetch } from "./auth";

const API_BASE = "/api";

async function handle<T>(r: Response): Promise<T> {
  if (!r.ok) {
    const txt = await r.text();
    throw new Error(`API ${r.status}: ${txt.slice(0, 200)}`);
  }
  return r.json();
}

export async function sendChat(params: {
  session_id?: string;
  message: string;
  channel?: "web" | "whatsapp";
  dni?: string;
}): Promise<ChatResponse> {
  const r = await authFetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      session_id: params.session_id ?? null,
      message: params.message,
      channel: params.channel ?? "web",
      dni: params.dni ?? null,
    }),
  });
  return handle<ChatResponse>(r);
}

export async function getMetrics(): Promise<PanelMetrics> {
  return handle<PanelMetrics>(await authFetch(`${API_BASE}/admin/metrics`, { cache: "no-store" }));
}

export async function getObservations(): Promise<Array<{
  id: string; session_id: string; query: string; reason: string; status: string; created_at: string;
}>> {
  return handle(await authFetch(`${API_BASE}/admin/observations?status=pending`, { cache: "no-store" }));
}

export async function getInscripciones(): Promise<Array<{
  código: string; dni: string; nombres: string; email: string; modalidad: string; carrera: string;
  canal: string; estado: string; created_at: string;
}>> {
  return handle(await authFetch(`${API_BASE}/admin/inscripciones`, { cache: "no-store" }));
}

export async function getSessions(): Promise<Array<{
  id: string; channel: string; identity_level: string; current_phase: string;
  current_intent: string | null; message_count: number; created_at: string; updated_at: string;
}>> {
  return handle(await authFetch(`${API_BASE}/admin/sessions`, { cache: "no-store" }));
}

export async function getInfo(): Promise<{
  app: string; versión: string; env: string; llm_provider: string; llm_model: string;
  embedding_model: string; db_ok: boolean; kb_chunks: number;
}> {
  return handle(await authFetch(`${API_BASE}/info`, { cache: "no-store" }));
}


// ============================================================
// Streaming SSE — Adenda 2 (v0.4)
// ============================================================

export interface StreamStartEvent {
  session_id: string;
  agent: string | null;
  intent: string | null;
  confidence: number;
  phase: string;
  mechanism?: string;
}

export interface StreamDoneEvent extends ChatResponse {}

export interface SendChatStreamHandlers {
  onStart?: (event: StreamStartEvent) => void;
  onChunk?: (text: string) => void;
  onDone?: (event: StreamDoneEvent) => void;
  onError?: (err: Error) => void;
}

/**
 * Envía el mensaje al endpoint streaming /chat/stream y despacha los eventos SSE
 * conforme van llegando. Devuelve una promesa que se resuelve cuando el stream
 * termina (done) o rechaza en caso de error.
 */
export async function sendChatStream(
  params: {
    session_id?: string;
    message: string;
    channel?: "web" | "whatsapp";
    dni?: string;
  },
  handlers: SendChatStreamHandlers = {},
): Promise<void> {
  // Timeout del primer evento SSE. Si un proxy (cloudflared quick tunnel,
  // nginx sin X-Accel-Buffering: no, etc.) buferea la respuesta, no llega
  // nada al navegador hasta que el stream termina completo. Con este
  // timeout, si no llegó el primer chunk, cancelamos y dejamos que
  // ChatWindow caiga al endpoint no-streaming.
  //
  // El valor tiene que superar el tiempo-al-primer-token del LLM configurado:
  //   - Claude Haiku / GPT-4o-mini: <1s → 5s sobra
  //   - Ollama local llama3.1:8b: 10-30s → necesita 15-20s
  //   - Modelos grandes en hardware limitado: puede necesitar más
  // Un valor demasiado bajo cancela streams sanos y duplica trabajo al
  // disparar el fallback innecesariamente. 15s es razonable para la mayoría
  // de stacks y aún detecta buffering de proxies (que no envía NADA nunca).
  const FIRST_CHUNK_TIMEOUT_MS = 15000;
  const controller = new AbortController();
  let firstChunkReceived = false;
  const firstChunkTimer = setTimeout(() => {
    if (!firstChunkReceived) controller.abort();
  }, FIRST_CHUNK_TIMEOUT_MS);

  let r: Response;
  try {
    r = await authFetch(`${API_BASE}/chat/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: params.session_id ?? null,
        message: params.message,
        channel: params.channel ?? "web",
        dni: params.dni ?? null,
      }),
      signal: controller.signal,
    });
  } catch (e: any) {
    clearTimeout(firstChunkTimer);
    if (e?.name === "AbortError") {
      throw new Error("Stream timeout (sin primer chunk en 5s). Proxy posiblemente buferea SSE.");
    }
    throw e;
  }

  if (!r.ok || !r.body) {
    clearTimeout(firstChunkTimer);
    const errText = await r.text().catch(() => "");
    const err = new Error(`Stream API ${r.status}: ${errText.slice(0, 200)}`);
    handlers.onError?.(err);
    throw err;
  }

  const reader = r.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    let read;
    try {
      read = await reader.read();
    } catch (e: any) {
      clearTimeout(firstChunkTimer);
      if (e?.name === "AbortError" && !firstChunkReceived) {
        throw new Error("Stream timeout (sin primer chunk en 5s). Proxy posiblemente buferea SSE.");
      }
      throw e;
    }
    const { done, value } = read;
    if (done) break;

    // Primer BYTE del stream recibido (puede ser heartbeat, comentario SSE o
    // el primer evento real). Marca que el stream está vivo para evitar que
    // el timeout del primer chunk dispare un fallback innecesario.
    if (!firstChunkReceived) {
      firstChunkReceived = true;
      clearTimeout(firstChunkTimer);
    }

    buffer += decoder.decode(value, { stream: true });

    // Procesar eventos completos — separados por "\n\n"
    let idx;
    while ((idx = buffer.indexOf("\n\n")) >= 0) {
      const raw = buffer.slice(0, idx);
      buffer = buffer.slice(idx + 2);

      // Parsear SSE: líneas "event: X" y "data: Y"
      let event = "message";
      let dataLines: string[] = [];
      for (const line of raw.split("\n")) {
        if (line.startsWith("event:")) {
          event = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataLines.push(line.slice(5).trim());
        }
      }
      if (!dataLines.length) continue;

      let payload: any;
      try {
        payload = JSON.parse(dataLines.join("\n"));
      } catch {
        continue;
      }

      if (event === "start") {
        handlers.onStart?.(payload as StreamStartEvent);
      } else if (event === "chunk") {
        handlers.onChunk?.(payload.text ?? "");
      } else if (event === "done") {
        handlers.onDone?.(payload as StreamDoneEvent);
      }
    }
  }
}
