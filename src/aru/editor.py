"""Lo que un editor necesita saber de un programa, en datos simples para pasar a JSON."""

from typing import Any

from .arbol import RESPUESTA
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
                "arreglo": _arreglo(texto, a),
                **_rango(texto, a.inicio, a.fin),
            }
            for a in avisos
        ],
        "guardados": guardados,
        "palabras": palabras,
    }


def _arreglo(texto: str, a: Aviso) -> dict[str, Any] | None:
    """Comprobar el dato y poner la repetición adentro. La persona ajusta el límite."""
    nombre = a.fallo.datos.get("nombre")
    if a.codigo is not Codigo.PROCEDENCIA_INSUFICIENTE or not nombre:
        return None
    if nombre == RESPUESTA:
        nombre = DATOS.palabras["respuesta"].forma
    lineas = texto.split("\n")
    primera = texto.count("\n", 0, a.inicio)
    sangria = lineas[primera][: _ancho(lineas[primera])]
    ultima = primera
    for i in range(primera + 1, len(lineas)):
        if lineas[i].strip() and _ancho(lineas[i]) <= len(sangria):
            break
        if lineas[i].strip():
            ultima = i
    verificar = DATOS.acciones["verificar"].forma
    nuevas = [f"{sangria}{nombre} ({nombre} < {LIMITE}) {verificar}."]
    nuevas += [f"    {x}" if x.strip() else x for x in lineas[primera : ultima + 1]]
    fin = sum(len(x) + 1 for x in lineas[: ultima + 1]) - 1
    inicio = sum(len(x) + 1 for x in lineas[:primera])
    return {**_rango(texto, inicio, fin), "texto": "\n".join(nuevas)}


def _ancho(linea: str) -> int:
    return len(linea) - len(linea.lstrip())


def _rango(texto: str, inicio: int, fin: int) -> dict[str, list[int]]:
    return {"desde": _lugar(texto, inicio), "hasta": _lugar(texto, fin)}


def _lugar(texto: str, posicion: int) -> list[int]:
    """Línea y columna desde cero. La columna cuenta como JavaScript, en unidades UTF-16."""
    comienzo = texto.rfind("\n", 0, posicion) + 1
    columna = len(texto[comienzo:posicion].encode("utf-16-le")) // 2
    return [texto.count("\n", 0, posicion), columna]
