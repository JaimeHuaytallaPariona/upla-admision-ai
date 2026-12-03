"use client";

import Image from "next/image";
import ReactMarkdown from "react-markdown";
import type { ChatMessage } from "@/lib/types";

export function Message({ msg }: { msg: ChatMessage }) {
  const isUser = msg.role === "user";

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      {!isUser && (
        <div className="mr-3 mt-1 grid h-9 w-9 flex-shrink-0 place-items-center rounded-full bg-white ring-2 ring-upla-primary-light shadow-sm">
          <Image
            src="/upla-logo-iso.png"
            alt="Asistente UPLA"
            width={24}
            height={24}
            className="h-6 w-6"
          />
        </div>
      )}
      <div
        className={`max-w-[75%] rounded-2xl px-4 py-3 shadow-sm ${
          isUser
            ? "rounded-tr-sm bg-upla-primary text-white"
            : "rounded-tl-sm bg-white ring-1 ring-upla-ink-100"
        }`}
      >
        <div className={`prose-chat text-sm ${isUser ? "text-white" : "text-upla-ink-900"}`}>
          <ReactMarkdown>{msg.content}</ReactMarkdown>
        </div>

        {msg.citations && msg.citations.length > 0 && (
          <div className="mt-3 border-t border-upla-ink-100 pt-2 text-xs">
            <div className="mb-1 font-semibold text-upla-ink-500">Fuentes:</div>
            <ul className="space-y-1">
              {msg.citations.map((c, i) => (
                <li key={i} className="flex items-start gap-1.5 text-upla-primary">
                  <span className="text-upla-accent">▸</span>
                  <span className="font-mono text-[11px]">{c.citation}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {!isUser && msg.agent && (
          <div className="mt-2 flex flex-wrap items-center gap-2 text-[10px] text-upla-ink-500">
            <span className="rounded bg-upla-primary-light px-1.5 py-0.5 font-mono text-upla-primary-dark">
              {msg.agent}
            </span>
            {msg.confidence !== undefined && (
              <span>
                conf: <strong className="text-upla-ink-700">{(msg.confidence * 100).toFixed(0)}%</strong>
              </span>
            )}
            {msg.requires_handoff && (
              <span className="rounded bg-upla-accent-light px-1.5 py-0.5 font-medium text-upla-accent-dark">
                → derivar a humano
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
