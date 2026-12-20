"""Convierte un error en una frase que dice qué pasó y qué hacer."""

import tomllib
from collections.abc import Collection
from pathlib import Path

from procedencia import Dato, Procedencia, mas_debil

from .arbol import RESPUESTA
from .datos import DATOS
from .errores import Codigo, FalloAru
from .expresiones import MARCA_AZAR
from .ortografia import APOSTROFOS

_CRUDOS = tomllib.loads(
    (Path(__file__).parent / "datos" / "mensajes.toml").read_text("utf-8"),
)
_ERRORES: dict[str, str] = _CRUDOS["errores"]
_ETIQUETAS: dict[str, str] = _CRUDOS["etiquetas"]
_PALABRAS = {
    **{k: e.forma for k, e in (DATOS.acciones | DATOS.palabras).items()},
    "azar": MARCA_AZAR,
    "ru": DATOS.sufijos["destino"].forma,
    "ta": DATOS.sufijos["origen"].forma,
}


def explicar(e: FalloAru) -> str:
    clave = e.codigo.value
    for detalle in _detalles(e):
        if f"{clave}_{detalle}" in _ERRORES:
            clave = f"{clave}_{detalle}"
    datos = dict(e.datos)
    if datos.get("nombre") == RESPUESTA:  # su nombre interno no le dice nada a la persona
        datos["nombre"] = _PALABRAS["respuesta"]
    return _ERRORES[clave].format_map(_PALABRAS | datos)


def _detalles(e: FalloAru) -> list[str]:
    """Lo que hace más preciso al mensaje, de lo general a lo particular."""
    d = e.datos
    detalles = [str(d.get("falta", "")).replace("ó", "o"), str(d.get("motivo", ""))]
    if d.get("sugerencia"):
        detalles.append("sugerencia")
    if e.codigo is Codigo.PROCEDENCIA_INSUFICIENTE:
        detalles.append(str(d["procedencia"]))
    if d.get("caracter") in tuple(APOSTROFOS):
        detalles.append("comilla")
    if d.get("signo") == "==":
        detalles.append("doble")
    if d.get("nombre") == RESPUESTA:
        detalles.append("respuesta")
    return detalles


def etiqueta(posibles: Collection[Procedencia]) -> str:
    """Cómo se sabe un dato que podría tener varias procedencias; "" si es testimonial seguro."""
    if not posibles:
        return ""
    peor = mas_debil(*posibles)
    if peor is Procedencia.TESTIMONIAL:
        return ""
    return _ETIQUETAS[peor.value] if len(posibles) == 1 else f"quizás {_ETIQUETAS[peor.value]}"


def escribir_dato(dato: Dato[int] | Dato[str]) -> str:
    if dato.procedencia is Procedencia.TESTIMONIAL:
        return str(dato.valor)
    return f"{dato.valor} [{_ETIQUETAS[dato.procedencia.value]}]"
