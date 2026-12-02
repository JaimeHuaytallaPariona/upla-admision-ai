"""Agente RAG: responde consultas informativas citando el Reglamento."""
import re

from sqlalchemy.orm import Session

from app.agents.prompts import SYSTEM_RAG
from app.agents.summarizer import get_or_build_summary, inject_summary_into_messages
from app.config.features import is_enabled
from app.llm import get_llm
from app.rag.retriever import Retriever, format_context


def detect_modalidad(text: str) -> str | None:
    t = text.lower()
    mapping = {
        "regular": "regular",
        "segunda carrera": "segunda_carrera",
        "traslado externo": "traslado_externo",
        "traslado interno": "traslado_interno",
        "primeros puestos": "primeros_puestos",
        "primer puesto": "primeros_puestos",
        "deportista": "deportistas_calificados",
        "deportistas": "deportistas_calificados",
        "discapacidad": "personas_con_discapacidad",
        "egresado": "egresados_institutos",
        "institut": "egresados_institutos",
        "mayores": "mayores_30",
        "primera selecci": "primera_seleccion",
        "oficiales": "oficiales_ffaa_ffpp",
        "suboficiales": "suboficiales_ffaa_ffpp",
        "beca oportunidad": "beca_oportunidad",
    }
    for k, v in mapping.items():
        if k in t:
            return v
    return None


def detect_canal(text: str) -> str | None:
    t = text.lower()
    # Por carrera
    carreras = {
        "I": ["administraci", "contabil", "econom", "turismo"],
        "II": ["ingenier", "arquitect", "sistemas", "civil", "mec", "ambient"],
        "III": ["enfermer", "farmac", "obstetr", "nutric", "psicolog", "tecnolog"],
        "IV": ["derecho", "educaci", "idiomas", "comunicaci"],
        "V": ["medicin", "odontolog"],
    }
    for canal, kws in carreras.items():
        for k in kws:
            if k in t:
                return canal
    # Explícito
    m = re.search(r"canal\s+(i{1,3}|iv|v)\b", t)
    if m:
        return m.group(1).upper()
    return None


class RAGAgent:
    def __init__(self, db: Session):
        self.db = db
        self.retriever = Retriever(db)
        self.llm = get_llm()

    def run(
        self,
        user_message: str,
        history: list[dict],
        sensitivity_max: str = "public",
        session_state: dict | None = None,
    ) -> dict:
        modalidad = detect_modalidad(user_message)
        canal = detect_canal(user_message)

        chunks = self.retriever.retrieve(
            query=user_message,
            modalidad=modalidad,
            canal=canal,
            sensitivity_max=sensitivity_max,
        )

        context = format_context(chunks)
        avg_score = sum(c["score"] for c in chunks) / len(chunks) if chunks else 0.0

        prompt_messages = history[-6:] + [
            {
                "role": "user",
                "content": (
                    f"FUENTES RECUPERADAS:\n{context}\n\n"
                    f"CONSULTA DEL POSTULANTE:\n{user_message}"
                ),
            }
        ]

        # Inyectar summary de la conversación larga si está habilitado
        if session_state is not None and is_enabled("eje7.conversation_memory.enabled"):
            summary, _new_state = get_or_build_summary(history, session_state, self.llm)
            if summary:
                prompt_messages = inject_summary_into_messages(summary, prompt_messages)

        reply = self.llm.complete(system=SYSTEM_RAG, messages=prompt_messages, max_tokens=600)

        citations = [
            {
                "source": "Reglamento General de Admisión",
                "article": (c["metadata"] or {}).get("article"),
                "citation": c.get("citation", ""),
                "chunk_id": c["id"],
                "score": c["score"],
            }
            for c in chunks[:3]
            if c.get("citation")
        ]

        return {
            "reply": reply,
            "citations": citations,
            "agent": "rag",
            "confidence": round(min(avg_score + 0.1, 0.99), 3),
            "requires_handoff": avg_score < 0.45,
            "chunks_used": [c["id"] for c in chunks[:3]],
        }

    def run_stream(
        self,
        user_message: str,
        history: list[dict],
        sensitivity_max: str = "public",
        session_state: dict | None = None,
    ):
        """Yields eventos: {"type": "start"|"chunk"|"done", ...}.

        start  -> primer evento con metadata inicial
        chunk  -> cada pedazo de texto del LLM
        done   -> metadata final (citations, chunks_used, confidence)
        """
        modalidad = detect_modalidad(user_message)
        canal = detect_canal(user_message)

        chunks = self.retriever.retrieve(
            query=user_message,
            modalidad=modalidad,
            canal=canal,
            sensitivity_max=sensitivity_max,
        )
        context = format_context(chunks)
        avg_score = sum(c["score"] for c in chunks) / len(chunks) if chunks else 0.0
        confidence = round(min(avg_score + 0.1, 0.99), 3)

        citations = [
            {
                "source": "Reglamento General de Admisión",
                "article": (c["metadata"] or {}).get("article"),
                "citation": c.get("citation", ""),
                "chunk_id": c["id"],
                "score": c["score"],
            }
            for c in chunks[:3]
            if c.get("citation")
        ]

        yield {
            "type": "start",
            "agent": "rag",
            "confidence": confidence,
        }

        prompt_messages = history[-6:] + [
            {
                "role": "user",
                "content": (
                    f"FUENTES RECUPERADAS:\n{context}\n\n"
                    f"CONSULTA DEL POSTULANTE:\n{user_message}"
                ),
            }
        ]

        # Inyectar summary de la conversación larga si está habilitado
        if session_state is not None and is_enabled("eje7.conversation_memory.enabled"):
            summary, _new_state = get_or_build_summary(history, session_state, self.llm)
            if summary:
                prompt_messages = inject_summary_into_messages(summary, prompt_messages)

        full_reply = ""
        try:
            for chunk_text in self.llm.complete_stream(
                system=SYSTEM_RAG, messages=prompt_messages, max_tokens=600
            ):
                if chunk_text:
                    full_reply += chunk_text
                    yield {"type": "chunk", "text": chunk_text}
        except Exception as e:
            fallback = (
                "Lo siento, estoy teniendo un problema tecnico. "
                f"(Error: {str(e)[:80]})"
            )
            yield {"type": "chunk", "text": fallback}
            full_reply = fallback

        yield {
            "type": "done",
            "reply": full_reply,
            "citations": citations,
            "agent": "rag",
            "confidence": confidence,
            "requires_handoff": avg_score < 0.45,
            "chunks_used": [c["id"] for c in chunks[:3]],
        }
