"""Explica un programa palabra por palabra: raíz, sufijos, significado y fuente."""

from dataclasses import dataclass

from .datos import DATOS, Entrada
from .lexer import Pieza, separar
from .morfologia import Lectura, analizar

_SI_NO = DATOS.palabras["si_no"]


@dataclass(frozen=True, slots=True)
class Parte:
    """Un trozo de la palabra. Un nombre de la persona no tiene glosa ni fuente."""

    forma: str
    glosa: str = ""
    fuente: str = ""


@dataclass(frozen=True, slots=True)
class Glosa:
    palabra: str
    inicio: int
    fin: int
    partes: tuple[Parte, ...]


def glosar(texto: str) -> list[Glosa]:
    """Una glosa por palabra, en orden. Funciona aunque las oraciones tengan errores."""
    piezas = [p for p in separar(texto) if p.tipo in ("palabra", "fin")]
    sueltas = {p.texto for p in piezas if p.tipo == "palabra"}
    salida, i = [], 0
    while i < len(piezas):
        p = piezas[i]
        i += 1
        if p.tipo == "fin":
            continue
        if i < len(piezas) and (dos := f"{p.texto} {piezas[i].texto}") in _SI_NO.formas:
            salida.append(Glosa(dos, p.inicio, piezas[i].fin, (_parte(dos, _SI_NO),)))
            i += 1
            continue
        salida.append(Glosa(p.texto, p.inicio, p.fin, _partes(p, sueltas)))
    return salida


def _partes(p: Pieza, sueltas: set[str]) -> tuple[Parte, ...]:
    if p.pegada:
        for e in DATOS.sufijos.values():
            if p.texto in e.formas:
                return (_parte(p.texto, e),)
    lectura = _elegir(p.texto, sueltas)
    resto = p.texto.removeprefix(lectura.raiz)
    partes = [_parte(lectura.raiz, DATOS.buscar(lectura.raiz))]
    for e in lectura.sufijos:
        resto = resto.removeprefix("-")
        forma = max((f for f in e.formas if resto.startswith(f)), key=len)
        partes.append(_parte(forma, e))
        resto = resto.removeprefix(forma)
    return tuple(partes)


def _elegir(palabra: str, sueltas: set[str]) -> Lectura:
    """Entre varias lecturas, la de raíz conocida; si no hay, la palabra entera."""
    lecturas = analizar(palabra)
    otras = sueltas - {palabra}
    return (
        next((x for x in lecturas if DATOS.buscar(x.raiz)), None)
        or next((x for x in lecturas if x.raiz in otras), None)
        or next((x for x in lecturas if f"{x.raiz}-" in palabra), lecturas[0])
    )


def _parte(forma: str, e: Entrada | None) -> Parte:
    if e is None:
        return Parte(forma)
    citas = e.variantes.get(forma) or e.fuentes
    return Parte(forma, e.glosa, DATOS.describir(citas[0]) if citas else "")
