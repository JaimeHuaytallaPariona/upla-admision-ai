"""Agente de calendario / cronograma.

Responde preguntas sobre fechas del proceso de admisión UPLA (examen,
inscripciones, pago, simulacro, resultados, matrícula, inicio de clases).

Diseñado como agente dedicado para romper con el gating previo del exam_agent
(que requería detectar carrera antes de revelar cualquier dato temporal). Acá
la fecha es la misma para todos los canales, así que respondemos directo.

Fuente de verdad: chunks RAG tipo source_type=calendario.
Prompt: SYSTEM_CALENDARIO (en app.agents.prompts).
"""
from sqlalchemy.orm import Session

from app.agents.prompts import SYSTEM_CALENDARIO
from app.llm import get_llm
from app.rag.retriever import Retriever, format_context


class CalendarAgent:
    """Responde con fecha + lugar explícitos, sin gating por canal/carrera."""

    def __init__(self, db: Session):
        self.db = db
        self.retriever = Retriever(db)
        self.llm = get_llm()

    def run(self, user_message: str, history: list[dict]) -> dict:
        # Recupera hasta 5 chunks del cronograma. El vector search los rankea por
        # similitud con la pregunta del postulante (ej. "cuándo es el examen" ->
        # chunk CRON-2027-I-EXAMEN primero).
        chunks = self.retriever.retrieve(
            query=user_message,
            source_type="calendario",
            top_k=5,
        )

        # Fallback suave: si no hay chunks de calendario indexados (ej. el ingest
        # aún no se corrió tras el deploy), devolvemos un mensaje honesto y
        # proponemos derivar. NO alucinamos fechas.
        if not chunks:
            return {
                "reply": (
                    "Todavía no tengo cargadas las fechas oficiales del próximo proceso de "
                    "admisión en mi base de conocimiento. Puedes consultar el cronograma "
                    "directamente en el portal de la UPLA o escribirnos al 964 123 456."
                ),
                "citations": [],
                "agent": "calendar",
                "confidence": 0.4,
                "requires_handoff": True,
                "quick_replies": ["Hablar con un asesor", "¿Qué modalidades hay?", "Quiero inscribirme"],
            }

        context = format_context(chunks)
        msgs = history[-4:] + [{
            "role": "user",
            "content": f"FUENTES (Cronograma Oficial):\n{context}\n\nCONSULTA: {user_message}",
        }]
        reply = self.llm.complete(system=SYSTEM_CALENDARIO, messages=msgs, max_tokens=400)

        citations = [
            {
                "source": c.get("metadata", {}).get("source", "Cronograma Oficial"),
                "article": (c.get("metadata") or {}).get("article"),
                "citation": c.get("citation", ""),
                "chunk_id": c["id"],
                "score": c["score"],
            }
            for c in chunks[:2]
        ]

        # Quick replies contextuales: ofrecer siguiente paso del embudo
        quick = [
            "Quiero inscribirme",
            "¿Cuánto cuesta postular?",
            "¿Dónde es el examen?",
        ]

        return {
            "reply": reply,
            "citations": citations,
            "agent": "calendar",
            "confidence": 0.9,
            "requires_handoff": False,
            "quick_replies": quick,
        }
