"""Clarification agent — Adenda 3 (v0.4).

Cuando una consulta es demasiado genérica (sin keywords específicos y con
pocas palabras), en vez de lanzar un RAG que va a devolver una respuesta
diluida, responde con una pregunta disambiguadora y quick_replies.

Trigger (todos deben cumplirse):
  - confidence del intent < 0.70
  - len(user_message.split()) <= 3  (query muy corta)
  - NO contiene keywords específicos (dni, modalidad concreta, etc.)

Si se dispara: devuelve dict con reply + quick_replies (sin ir al LLM).
"""
from __future__ import annotations

import logging
import re

log = logging.getLogger(__name__)

# Keywords que hacen la query específica (no necesita clarificar)
_SPECIFIC_KEYWORDS = {
    "modalidad", "modalidades", "ordinario", "cepre", "extraordinario",
    "deportistas", "segunda carrera", "primeros puestos", "titulados",
    "egresados", "mayores", "primera seleccion", "oficiales",
    "examen", "prueba", "preguntas",
    "fecha", "cuando", "cronograma", "calendario",
    "dni", "documento",
    "inscrib", "inscripcion", "postula",
    "pago", "pagar", "costo", "precio", "arancel",
    "resultado", "nota", "puntaje", "aprob", "ingres",
    "carrera", "medicina", "derecho", "ingenieria", "psicologia",
    "beca", "descuento",
    "asesor", "ayuda", "humano",
    "requisito", "documento",
    "indicador", "riesgo", "amfe",
}

AMBIGUOUS_TRIGGERS = {
    "informacion", "información", "info", "ayuda", "consulta",
    "quiero", "necesito", "deseo", "requiero",
    "duda", "pregunta",
    "hola", "buenas", "buenos dias", "buenas tardes",
}


def should_clarify(user_message: str, confidence: float) -> bool:
    """Decide si disparar el clarification agent.

    Dispara en dos casos:
      1. Mensaje muy corto (<=2 tokens) compuesto solo por términos ambiguos
         (p.ej. "informacion", "ayuda") — INDEPENDIENTE del confidence,
         porque los LLMs tienden a dar confianza alta incluso a queries vagas.
      2. Confidence < 0.70 + query corta (<=5 tokens) + sin keywords específicos.
    """
    msg = user_message.lower().strip()
    tokens = re.findall(r"\w+", msg)

    # Caso 1: puramente una palabra de la lista ambigua -> clarificar siempre
    if len(tokens) <= 2 and tokens:
        all_ambiguous = all(t in AMBIGUOUS_TRIGGERS for t in tokens)
        if all_ambiguous:
            return True

    # Caso 2: low confidence + corta + sin keywords específicos
    if confidence >= 0.70:
        return False
    if len(tokens) > 5:
        return False
    joined = " ".join(tokens)
    if any(kw in joined for kw in _SPECIFIC_KEYWORDS):
        return False
    return True


def build_clarification_response(user_message: str) -> dict:
    """Construye la respuesta del Clarification agent."""
    msg_lower = user_message.lower().strip()

    # Variantes de prompt según el disparo
    if any(t in msg_lower for t in ("informacion", "información", "info", "consulta", "duda")):
        reply = (
            "Con gusto te ayudo. ¿Sobre qué tema te gustaría saber más? "
            "Puedo orientarte sobre modalidades de admisión, el examen, "
            "fechas, costos, inscripción o resultados."
        )
    elif any(t in msg_lower for t in ("ayuda", "help")):
        reply = (
            "Estoy aquí para ayudarte con tu proceso de admisión a la UPLA. "
            "¿Qué te gustaría consultar? Puedes preguntarme sobre "
            "modalidades, requisitos, fechas del examen, o iniciar tu inscripción."
        )
    else:
        reply = (
            "Para darte una respuesta más precisa, ¿podrías decirme sobre "
            "qué tema quieres consultar? Por ejemplo: modalidades de admisión, "
            "fechas del examen, requisitos, o algún trámite específico."
        )

    quick_replies = [
        "Modalidades de admisión",
        "Fechas del examen",
        "¿Cómo me inscribo?",
        "Mis resultados",
        "Hablar con un asesor",
    ]

    return {
        "reply": reply,
        "citations": [],
        "agent": "clarification",
        "confidence": 0.95,
        "requires_handoff": False,
        "quick_replies": quick_replies,
    }
