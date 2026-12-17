"""Lo que un editor necesita saber de un programa, en datos simples para pasar a JSON."""

from typing import Any

from .errores import FalloAru
from .glosa import glosar
from .mensajes import etiqueta, explicar
from .parser import leer
from .revision import Aviso, revisar


def informe(texto: str) -> dict[str, Any]:
    """Avisos, cómo se sabe cada dato guardado y la glosa de cada palabra. No lanza `FalloAru`."""
    palabras: list[Any] = []
    guardados: list[Any] = []
    try:
        palabras = [
            {
                **_rango(texto, g.inicio, g.fin),
                "partes": [
                    {"forma": p.forma, "glosa": p.glosa, "fuente": p.fuente} for p in g.partes
                ],
            }
            for g in glosar(texto)
        ]
        revision = revisar(leer(texto))
        avisos = revision.avisos
        guardados = [
            {
                "nombre": g.nombre,
                **_rango(texto, g.inicio, g.fin),
                "etiqueta": etiqueta(g.procedencias),
            }
            for g in revision.guardados
        ]
    except FalloAru as e:
        avisos = [Aviso(e, seguro=True)]
    return {
        "avisos": [
            {
                "codigo": a.codigo.value,
                "mensaje": explicar(a.fallo),
                "seguro": a.seguro,
                **_rango(texto, a.inicio, a.fin),
            }
            for a in avisos
        ],
        "guardados": guardados,
        "palabras": palabras,
    }


def _rango(texto: str, inicio: int, fin: int) -> dict[str, list[int]]:
    return {"desde": _lugar(texto, inicio), "hasta": _lugar(texto, fin)}


def _lugar(texto: str, posicion: int) -> list[int]:
    """Línea y columna desde cero. La columna cuenta como JavaScript, en unidades UTF-16."""
    comienzo = texto.rfind("\n", 0, posicion) + 1
    columna = len(texto[comienzo:posicion].encode("utf-16-le")) // 2
    return [texto.count("\n", 0, posicion), columna]
