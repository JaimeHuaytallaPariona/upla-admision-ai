"""Cronograma ficticio del próximo proceso de admisión UPLA 2027-I.

DEPRECATED (v0.5.2): La fuente de verdad del cronograma vive ahora en el RAG como
chunks de source_type=calendario (ver apps/rag-kb/data/cronograma_chunks.jsonl)
y se accede vía CalendarAgent. Este módulo se conserva únicamente como fallback
del ExamAgent cuando responde sobre composición del examen. Será eliminado en v0.6.
"""
import warnings as _warnings
_warnings.warn(
    "app.mock.cronograma está deprecado. Usá CalendarAgent + RAG source_type=calendario.",
    DeprecationWarning,
    stacklevel=2,
)


CRONOGRAMA = {
    "proceso": "Proceso Ordinario 2027-I",
    "inscripciones_inicio": "15 de enero de 2027",
    "inscripciones_fin": "20 de febrero de 2027",
    "pago_derecho": "Hasta el 22 de febrero de 2027",
    "simulacro": "28 de febrero de 2027",
    "examen": "7 de marzo de 2027 (presencial, sede central Huancayo)",
    "resultados": "9 de marzo de 2027",
    "matricula": "Del 15 al 30 de marzo de 2027",
    "inicio_clases": "1 de abril de 2027",
}
