"""Numerales aymaras, de ida y vuelta.

Multiplicar es anteponer (20 es "dos diez") y sumar es «tener»: 12 es "diez que tiene dos", con el
sufijo -ni en el último tramo (Compendio, pp. 203-204 del PDF).
"""

import re
from collections.abc import Sequence
from typing import NamedTuple

from .datos import DATOS
from .errores import Codigo, FalloAru
from .ortografia import normalizar

MAXIMO = 9_999
MIL = 1_000
_NI = DATOS.sufijos["enumerador"].forma
_UNIDADES = {f: n for n, e in DATOS.unidades.items() for f in e.formas}
_POTENCIAS = {f: n for n, e in DATOS.potencias.items() for f in e.formas}
_CIFRAS = re.compile(r"([+\-−]?)0*([0-9]+)")


class _Pieza(NamedTuple):
    valor: int
    es_potencia: bool
    sufijo: str  # "", "ni" o la forma corta "n"


def _pieza(palabra: str) -> _Pieza | None:
    if palabra in _UNIDADES:
        return _Pieza(_UNIDADES[palabra], False, "")
    for sufijo in ("", _NI, _NI[0]):
        base = palabra.removesuffix(sufijo) if sufijo else palabra
        if (not sufijo or base != palabra) and base in _POTENCIAS:
            return _Pieza(_POTENCIAS[base], True, sufijo)
    base = palabra.removesuffix(_NI)
    if base != palabra and base in _UNIDADES:
        return _Pieza(_UNIDADES[base], False, _NI)
    return None


def es_numeral(palabra: str) -> bool:
    return _pieza(palabra) is not None


def escribir(n: int) -> str | None:
    """El numeral en su forma plena, o `None` fuera de 1 a 9 999."""
    if not 1 <= n <= MAXIMO:
        return None
    tramos = []
    for potencia in (1_000, 100, 10):
        veces, n = divmod(n, potencia)
        if veces:
            unidad = DATOS.unidades[veces]
            antes = "" if veces == 1 else f"{unidad.reducida or unidad.forma} "
            tramos.append(antes + DATOS.potencias[potencia].forma)
    if n:
        tramos.append(DATOS.unidades[n].forma)
    return " ".join(tramos) + (_NI if len(tramos) > 1 else "")


def leer(palabras: Sequence[str]) -> int:
    """El número que dice una serie de palabras. Lanza `FalloAru` si está mal formada."""
    piezas = [_pieza(p) for p in palabras]
    total, anterior, i = 0, MAXIMO + 1, 0
    sufijos: list[str] = []
    ordenado = bool(piezas)
    estricto = True
    while i < len(piezas) and ordenado:
        pieza = piezas[i]
        if pieza is None:
            ordenado = False
            break
        siguiente = piezas[i + 1] if i + 1 < len(piezas) else None
        potencia, veces = 1, pieza.valor
        if pieza.es_potencia:
            potencia, veces = pieza.valor, 1
            if siguiente and siguiente.es_potencia and siguiente.valor == MIL and not pieza.sufijo:
                raise FalloAru(Codigo.NUMERAL_FUERA_DE_RANGO, maximo=MAXIMO)
        elif siguiente and siguiente.es_potencia and not pieza.sufijo:
            potencia = siguiente.valor
            # Anteponer «uno» solo se documenta con mil.
            estricto = estricto and (veces > 1 or potencia == MIL)
            pieza = siguiente
            i += 1
        ordenado = potencia < anterior
        anterior = potencia
        total += potencia * veces
        sufijos.append(pieza.sufijo)
        i += 1
    if not ordenado:
        raise FalloAru(Codigo.NUMERAL_MAL_FORMADO)
    final = _NI if len(sufijos) > 1 else ""
    if not estricto or sufijos[-1] != final:
        raise FalloAru(Codigo.NUMERAL_MAL_FORMADO, sugerencia=escribir(total) or "")
    return total


def entero(digitos: str) -> int:
    """Como `int`, pero un número de miles de cifras no detiene a Python: igual se sale de rango."""
    return int(digitos[:20])


def leer_numero(texto: str) -> int | None:
    """Un número en cifras o en aymara; `None` si el texto es otra cosa."""
    texto = texto.strip()
    if m := _CIFRAS.fullmatch(texto):
        return entero(m[2]) * (1 if m[1] in ("", "+") else -1)
    palabras = [normalizar(p) for p in texto.split()]
    if not palabras or not all(es_numeral(p) for p in palabras):
        return None
    try:
        return leer(palabras)
    except FalloAru:
        return None
