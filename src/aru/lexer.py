"""Del texto a las piezas: palabras, cifras, textos, símbolos, finales de oración y sangría."""

import re
import unicodedata
from dataclasses import dataclass
from typing import Literal

from .datos import DATOS
from .errores import Codigo, FalloAru
from .numerales import entero
from .ortografia import APOSTROFOS, normalizar

Tipo = Literal["palabra", "cifra", "texto", "simbolo", "fin", "abre", "cierra"]

ANCHO_TABULACION = 4
_SIMBOLOS = {"×": "*", "−": "-"} | {c: c for c in "+-*=<>()"}
_SEPARADORES = ",:¿?¡!"
_COMILLAS = {"«": "»"} | dict.fromkeys('"“”', '"“”')
_COMPARACION = re.compile(r"[<>=!][ \t]*=|=[ \t]*[<>]|<[ \t]*>|[≠≤≥]")
_SUFIJOS = {f for e in DATOS.sufijos.values() for f in e.formas}
_VEZ = DATOS.palabras["vez"].formas
_CIFRAS = re.compile(r"[0-9]+")
_CON_PUNTO = re.compile(r"[0-9]+(?:[.,][0-9]+)+")


@dataclass(frozen=True, slots=True)
class Pieza:
    """`texto` ya está normalizado; `inicio` y `fin` señalan el texto original."""

    tipo: Tipo
    texto: str
    inicio: int
    fin: int
    valor: int = 0
    pegada: bool = False
    """Es un sufijo que sigue sin espacio a una cifra, a un paréntesis o a un texto: `10-chixa`."""


def separar(texto: str) -> list[Pieza]:
    piezas: list[Pieza] = []
    columnas = [0]
    i = 0
    while i < len(texto):
        i = _comienzo_de_linea(texto, i, columnas, piezas)
        i = _linea(texto, i, piezas)
    _terminar(piezas, len(texto), len(texto))
    piezas += [Pieza("cierra", "", len(texto), len(texto))] * (len(columnas) - 1)
    return piezas


def _comienzo_de_linea(texto: str, i: int, columnas: list[int], piezas: list[Pieza]) -> int:
    """Abre o cierra bloques. Una línea vacía o de solo comentario no cuenta."""
    columna = 0
    while i < len(texto) and texto[i] != "\n" and texto[i].isspace():
        columna += ANCHO_TABULACION if texto[i] == "\t" else 1
        i += 1
    if i == len(texto) or texto[i] == "\n" or texto.startswith("--", i):
        return i
    if columna > columnas[-1]:
        columnas.append(columna)
        piezas.append(Pieza("abre", "", i, i))
    while columna < columnas[-1]:
        columnas.pop()
        piezas.append(Pieza("cierra", "", i, i))
    if columna != columnas[-1]:
        raise FalloAru(Codigo.SANGRIA_INCONSISTENTE, i, i)
    return i


def _linea(texto: str, i: int, piezas: list[Pieza]) -> int:
    """Lee hasta pasar el fin de línea."""
    while i < len(texto):
        c = texto[i]
        pegada = bool(piezas) and piezas[-1].fin == i and _admite_pegada(piezas[-1])
        if c == "\n":
            _terminar(piezas, i, i + 1)
            return i + 1
        if raro := _COMPARACION.match(texto, i):
            # Antes de ignorar un `!`: leer `!=` como `=` diría lo contrario.
            signo = "".join(raro[0].split())
            raise FalloAru(Codigo.COMPARACION_DESCONOCIDA, i, raro.end(), signo=signo)
        if c.isspace() or c in _SEPARADORES:
            i += 1
        elif texto.startswith("--", i):
            while i < len(texto) and texto[i] != "\n":
                i += 1
        elif c in ".;":
            _terminar(piezas, i, i + 1)
            i += 1
        elif c in _COMILLAS:
            i = _texto(texto, i, piezas)
        elif m := _CIFRAS.match(texto, i):
            if punto := _CON_PUNTO.match(texto, i):
                raise FalloAru(Codigo.NUMERO_CON_PUNTO, i, punto.end(), numero=punto[0])
            piezas.append(Pieza("cifra", m[0], i, m.end(), valor=entero(m[0].lstrip("0") or "0")))
            i = m.end()
        elif c == "⟨" or _es_letra(c):
            i = _palabra(texto, i, pegada, piezas)
        elif c in "-−" and pegada and _leer_palabra(texto, i + 1)[0] in _SUFIJOS:
            # `10-chixa` lleva un sufijo; `10-jakhu` es una resta.
            sufijo, fin = _leer_palabra(texto, i + 1)
            piezas.append(Pieza("palabra", sufijo, i, fin, pegada=True))
            i = fin
        elif c in _SIMBOLOS:
            piezas.append(Pieza("simbolo", _SIMBOLOS[c], i, i + 1))
            i += 1
        else:
            raise FalloAru(Codigo.CARACTER_DESCONOCIDO, i, i + 1, caracter=c)
    return i


def _admite_pegada(p: Pieza) -> bool:
    return p.tipo in ("cifra", "texto") or p.texto == ")"


def _terminar(piezas: list[Pieza], inicio: int, fin: int) -> None:
    if piezas and piezas[-1].tipo not in ("fin", "abre", "cierra"):
        piezas.append(Pieza("fin", "", inicio, fin))


def _texto(texto: str, i: int, piezas: list[Pieza]) -> int:
    cierre = _COMILLAS[texto[i]]
    j = i + 1
    while j < len(texto) and texto[j] != "\n":
        if texto[j] in cierre:
            piezas.append(Pieza("texto", texto[i + 1 : j], i, j + 1))
            return j + 1
        j += 1
    raise FalloAru(Codigo.TEXTO_SIN_CERRAR, i, j)


def _palabra(texto: str, i: int, pegada: bool, piezas: list[Pieza]) -> int:
    palabra, fin = _leer_palabra(texto, i)
    es_sufijo = pegada and palabra in _SUFIJOS
    if pegada and piezas[-1].tipo != "texto" and not (es_sufijo or palabra.startswith(_VEZ)):
        # `10jakhu` no puede leerse como dos datos sueltos: quizás quiso multiplicar.
        raise FalloAru(Codigo.PALABRA_PEGADA, i, fin, palabra=palabra)
    piezas.append(Pieza("palabra", palabra, i, fin, pegada=es_sufijo))
    return fin


def _leer_palabra(texto: str, i: int) -> tuple[str, int]:
    """La palabra normalizada que empieza en `i` y dónde termina; "" si ahí no empieza ninguna."""
    if texto[i : i + 1] == "⟨":
        j = texto.find("⟩", i) + 1
        if j == 0 or "\n" in texto[i:j]:
            raise FalloAru(Codigo.CARACTER_DESCONOCIDO, i, i + 1, caracter="⟨")
        return normalizar(texto[i:j]), j
    if i >= len(texto) or not _es_letra(texto[i]):
        return "", i
    j = i + 1
    while j < len(texto) and (_continua(texto[j]) or _guion_interno(texto, j)):
        j += 1
    return normalizar(texto[i:j]), j


def _es_letra(c: str) -> bool:
    return unicodedata.category(c).startswith("L")


def _continua(c: str) -> bool:
    return unicodedata.category(c)[0] in "LM" or c in APOSTROFOS or c in "0123456789"


def _guion_interno(texto: str, j: int) -> bool:
    return texto[j] in "-−" and j + 1 < len(texto) and _es_letra(texto[j + 1])
