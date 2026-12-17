"""Lo que un editor necesita saber de un programa, en datos simples para pasar a JSON."""

from collections.abc import Iterator
from typing import Any

from . import arbol
from .datos import DATOS
from .errores import Codigo, FalloAru
from .glosa import glosar
from .mensajes import etiqueta, explicar
from .parser import leer
from .revision import Aviso, revisar

LIMITE = 10
"""El límite que propone el arreglo automático."""


def informe(texto: str) -> dict[str, Any]:
    """Avisos, cómo se sabe cada dato guardado y la glosa de cada palabra. No lanza `FalloAru`."""
    palabras: list[Any] = []
    guardados: list[Any] = []
    programa: list[arbol.Instruccion] = []
    try:
        palabras = [
            {
                **_rango(texto, g.inicio, g.fin),
                "partes": [
                    {
                        "forma": p.forma,
                        "clase": p.clase,
                        "glosa": p.glosa,
                        "fuente": p.fuente,
                        **_rango(texto, p.inicio, p.fin),
                    }
                    for p in g.partes
                ],
            }
            for g in glosar(texto)
        ]
        programa = leer(texto)
        revision = revisar(programa)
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
                "arreglo": _arreglo(texto, programa, a),
                **_rango(texto, a.inicio, a.fin),
            }
            for a in avisos
        ],
        "guardados": guardados,
        "palabras": palabras,
    }


def _arreglo(texto: str, programa: list[arbol.Instruccion], a: Aviso) -> dict[str, Any] | None:
    """Comprobar el dato y poner la repetición adentro. La persona ajusta el límite."""
    nombre = a.fallo.datos.get("nombre")
    if a.codigo is not Codigo.PROCEDENCIA_INSUFICIENTE or not nombre:
        return None
    if nombre == arbol.RESPUESTA:
        nombre = DATOS.palabras["respuesta"].forma
    comienzo = texto.rfind("\n", 0, a.inicio) + 1
    sangria = texto[comienzo : a.inicio]
    if sangria.strip():
        return None  # hay otra oración antes en la misma línea: no se puede poner nada arriba
    # El final sale del programa leído, no de mirar la sangría: los comentarios no cuentan.
    final = max(_final(i) for i in _todas(programa) if i.inicio == a.inicio)
    fin = texto.find("\n", final)
    fin = len(texto) if fin == -1 else fin
    verificar = DATOS.acciones["verificar"].forma
    nuevas = [f"{sangria}{nombre} ({nombre} < {LIMITE}) {verificar}."]
    nuevas += [f"    {x}" if x.strip() else x for x in texto[comienzo:fin].split("\n")]
    return {**_rango(texto, comienzo, fin), "texto": "\n".join(nuevas)}


def _hijas(i: arbol.Instruccion) -> list[arbol.Instruccion]:
    match i:
        case arbol.Si() | arbol.Verificar():
            return i.entonces + i.si_no
        case arbol.Repetir():
            return i.cuerpo
    return []


def _todas(programa: list[arbol.Instruccion]) -> Iterator[arbol.Instruccion]:
    for i in programa:
        yield i
        yield from _todas(_hijas(i))


def _final(i: arbol.Instruccion) -> int:
    return max([i.fin, *map(_final, _hijas(i))])


def _rango(texto: str, inicio: int, fin: int) -> dict[str, list[int]]:
    return {"desde": _lugar(texto, inicio), "hasta": _lugar(texto, fin)}


def _lugar(texto: str, posicion: int) -> list[int]:
    """Línea y columna desde cero. La columna cuenta como JavaScript, en unidades UTF-16."""
    comienzo = texto.rfind("\n", 0, posicion) + 1
    columna = len(texto[comienzo:posicion].encode("utf-16-le")) // 2
    return [texto.count("\n", 0, posicion), columna]
