"use client";

import { useEffect, useRef, useState } from "react";
import { Message } from "./Message";
import { PhaseIndicator } from "./PhaseIndicator";
import { sendChat, sendChatStream } from "@/lib/api";
import type { ChatMessage } from "@/lib/types";

const INITIAL_QUICK = [
  "Quiero inscribirme",
  "¿Qué modalidades hay?",
  "¿Cuándo es el examen?",
  "Consultar mis resultados",
  "Hablar con un asesor",
];

export function ChatWindow() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [phase, setPhase] = useState("atención");
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      agent: "greeting",
      confidence: 0.99,
      content:
        "¡Hola! Soy el asistente virtual de admisión de la UPLA. Te puedo ayudar a conocer las modalidades, inscribirte, consultar fechas o resultados, o derivarte con un asesor. ¿En qué te puedo ayudar hoy?",
      quick_replies: INITIAL_QUICK,
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [quickReplies, setQuickReplies] = useState<string[]>(INITIAL_QUICK);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function send(text: string) {
    if (!text.trim() || loading) return;
    setInput("");
    setQuickReplies([]);
    // Insertar el mensaje del usuarío + un placeholder vacío para streaming
    setMessages((m) => [
      ...m,
      { role: "user", content: text },
      { role: "assistant", content: "", agent: null, streaming: true } as any,
    ]);
    setLoading(true);

    try {
      await sendChatStream(
        {
          session_id: sessionId ?? undefined,
          message: text,
        },
        {
          onStart: (ev) => {
            setSessionId(ev.session_id);
            setPhase(ev.phase);
            // Anotar el agente en el mensaje streaming
            setMessages((m) => {
              const copy = [...m];
              const last = copy[copy.length - 1];
              if (last && last.role === "assistant") {
                copy[copy.length - 1] = {
                  ...last,
                  agent: ev.agent,
                  phase: ev.phase,
                  intent: ev.intent ?? undefined,
                } as any;
              }
              return copy;
            });
          },
          onChunk: (chunkText) => {
            // Append al content del último mensaje
            setMessages((m) => {
              const copy = [...m];
              const last = copy[copy.length - 1];
              if (last && last.role === "assistant") {
                copy[copy.length - 1] = {
                  ...last,
                  content: (last.content ?? "") + chunkText,
                };
              }
              return copy;
            });
          },
          onDone: (final) => {
            // Reemplazar el mensaje streaming por el payload final (con citations)
            setPhase(final.phase);
            setMessages((m) => {
              const copy = [...m];
              const last = copy[copy.length - 1];
              if (last && last.role === "assistant") {
                copy[copy.length - 1] = {
                  role: "assistant",
                  content: final.reply,
                  agent: final.agent,
                  citations: final.citations,
                  confidence: final.confidence,
                  requires_handoff: final.requires_handoff,
                  phase: final.phase,
                  intent: final.intent ?? undefined,
                } as any;
              }
              return copy;
            });
            setQuickReplies(final.quick_replies ?? []);
          },
        },
      );
    } catch (e: any) {
      // Fallback no-streaming: algunos proxies/tunnels (cloudflared quick tunnels,
      // ciertos corporate proxies) bufferean o cortan SSE sobre POST. Si el stream
      // falla, reintentamos contra /chat (no-streaming) para que el chat siga vivo.
      try {
        const final = await sendChat({
          session_id: sessionId ?? undefined,
          message: text,
        });
        setSessionId(final.session_id);
        setPhase(final.phase);
        setMessages((m) => {
          const copy = [...m];
          const last = copy[copy.length - 1];
          if (last && last.role === "assistant") {
            copy[copy.length - 1] = {
              role: "assistant",
              content: final.reply,
              agent: final.agent,
              citations: final.citations,
              confidence: final.confidence,
              requires_handoff: final.requires_handoff,
              phase: final.phase,
              intent: final.intent ?? undefined,
            } as any;
          }
          return copy;
        });
        setQuickReplies(final.quick_replies ?? []);
      } catch (e2: any) {
        setMessages((m) => {
          const copy = [...m];
          const last = copy[copy.length - 1];
          const errMsg = `Ups, tuve un problema para conectar con el servidor. ${e2?.message ?? e?.message ?? ""}`;
          if (last && last.role === "assistant" && !last.content) {
            copy[copy.length - 1] = {
              role: "assistant",
              content: errMsg,
              agent: "error",
              confidence: 0,
            };
          } else {
            copy.push({
              role: "assistant",
              content: errMsg,
              agent: "error",
              confidence: 0,
            });
          }
          return copy;
        });
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex h-[calc(100vh-4rem)] flex-col bg-upla-ink-50">
      <PhaseIndicator current={phase} />

      <div className="flex-1 overflow-y-auto px-4 py-4">
        <div className="mx-auto max-w-3xl space-y-4">
          {messages.map((m, i) => (
            <Message key={i} msg={m} />
          ))}
          {loading && (
            <div className="flex items-center gap-2 text-sm text-slate-400">
              <span className="typing-dot h-2 w-2 rounded-full bg-upla-primary/50"></span>
              <span className="typing-dot h-2 w-2 rounded-full bg-upla-primary/50"></span>
              <span className="typing-dot h-2 w-2 rounded-full bg-upla-primary/50"></span>
            </div>
          )}
          <div ref={endRef} />
        </div>
      </div>

      {quickReplies.length > 0 && (
        <div className="border-t border-upla-ink-100 bg-white px-4 py-2">
          <div className="mx-auto flex max-w-3xl flex-wrap gap-2">
            {quickReplies.map((q) => (
              <button
                key={q}
                onClick={() => send(q)}
                className="rounded-full border border-upla-ink-300 bg-white px-3 py-1 text-xs text-upla-ink-700 transition hover:border-upla-primary hover:bg-upla-primary-light hover:text-upla-primary"
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
        className="border-t border-upla-ink-100 bg-white px-4 py-3"
      >
        <div className="mx-auto flex max-w-3xl items-center gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Escribe tu pregunta…"
            className="flex-1 rounded-lg border border-upla-ink-300 bg-white px-4 py-2 text-sm text-upla-ink-900 placeholder:text-upla-ink-500 focus:border-upla-primary focus:outline-none focus:ring-2 focus:ring-upla-primary/20"
            disabled={loading}
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="rounded-lg bg-upla-primary px-5 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-upla-primary-dark disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Enviar
          </button>
        </div>
        <div className="mx-auto mt-1 max-w-3xl text-[10px] text-upla-ink-500">
          Sesión: {sessionId ?? "(nueva)"} · Las respuestas citan el Reglamento 311-2025-CU-UPLA.
        </div>
      </form>
    </div>
  );
}
