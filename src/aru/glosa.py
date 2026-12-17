"""Explica un programa palabra por palabra: raíz, sufijos, significado y fuente."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Literal

from .datos import DATOS, Entrada
from .lexer import Pieza, separar
from .morfologia import Lectura, analizar
from .ortografia import normalizar

_SI_NO = DATOS.palabras["si_no"]


Clase = Literal["accion", "palabra", "numero", "sufijo", "nombre"]
_CLASES: dict[str, Clase] = {
    "acciones": "accion",
    "palabras": "palabra",
    "interrogativos": "palabra",
    "sufijos": "sufijo",
    "unidades": "numero",
    "potencias": "numero",
}


@dataclass(frozen=True, slots=True)
class Parte:
    """Un trozo de la palabra. Un nombre de la persona no tiene glosa ni fuente."""

    forma: str
    inicio: int
    fin: int
    clase: Clase = "nombre"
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
            fin = piezas[i].fin
            salida.append(Glosa(dos, p.inicio, fin, (_parte(dos, p.inicio, fin, _SI_NO),)))
            i += 1
            continue
        salida.append(Glosa(p.texto, p.inicio, p.fin, tuple(_partes(texto, p, sueltas))))
    return salida


def _partes(texto: str, p: Pieza, sueltas: set[str]) -> Iterator[Parte]:
    i = p.inicio
    for forma, entrada in _trozos(p, sueltas):
        while texto[i] in "-−":
            i += 1
        # En el texto original una letra con tilde puede ocupar dos lugares: se mide, no se supone.
        fin = i + 1
        while normalizar(texto[i:fin]) != forma and fin < p.fin:
            fin += 1
        yield _parte(forma, i, fin, entrada)
        i = fin


def _trozos(p: Pieza, sueltas: set[str]) -> Iterator[tuple[str, Entrada | None]]:
    if p.pegada:
        for e in DATOS.sufijos.values():
            if p.texto in e.formas:
                yield p.texto, e
                return
    lectura = _elegir(p.texto, sueltas)
    yield lectura.raiz, DATOS.buscar(lectura.raiz)
    resto = p.texto.removeprefix(lectura.raiz)
    for e in lectura.sufijos:
        resto = resto.removeprefix("-")
        forma = max((f for f in e.formas if resto.startswith(f)), key=len)
        yield forma, e
        resto = resto.removeprefix(forma)


def _elegir(palabra: str, sueltas: set[str]) -> Lectura:
    """Entre varias lecturas, la de raíz conocida; si no hay, la palabra entera."""
    lecturas = analizar(palabra)
    otras = sueltas - {palabra}
    return (
        next((x for x in lecturas if DATOS.buscar(x.raiz)), None)
        or next((x for x in lecturas if x.raiz in otras), None)
        or next((x for x in lecturas if f"{x.raiz}-" in palabra), lecturas[0])
    )


def _parte(forma: str, inicio: int, fin: int, e: Entrada | None) -> Parte:
    if e is None:
        return Parte(forma, inicio, fin)
    citas = e.variantes.get(forma) or e.fuentes
    fuente = DATOS.describir(citas[0]) if citas else ""
    return Parte(forma, inicio, fin, _CLASES.get(e.id.split(".")[0], "nombre"), e.glosa, fuente)
