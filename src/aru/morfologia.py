"""Separa una palabra en raíz y sufijos, con las tablas de `datos/sufijos.toml`."""

from dataclasses import dataclass

from .datos import CLASES, DATOS, Entrada

VOCALES = "aiuäïü"


@dataclass(frozen=True, slots=True)
class Lectura:
    raiz: str
    sufijos: tuple[Entrada, ...] = ()


# Los más largos primero: en `-taki` no hay que ver un `-ta` antes.
_SUFIJOS = sorted(
    ((forma, e) for e in DATOS.sufijos.values() for forma in e.formas),
    key=lambda x: -len(x[0]),
)


def analizar(palabra: str) -> list[Lectura]:
    """Todas las lecturas posibles. La primera es siempre la palabra entera, sin separar nada.

    Un guion separa a propósito y sirve para cualquier raíz. Sin guion, la raíz termina en vocal y
    tiene al menos dos: en aymara los morfemas terminan en vocal (Hardman 1973, p. 164 del PDF).
    """
    return [Lectura(palabra), *_separadas(palabra, (), len(CLASES))]


def unir(raiz: str, sufijo: str) -> str:
    """La palabra con su sufijo, con guion solo si hace falta para que se vuelva a separar."""
    return raiz + sufijo if _parece_raiz(raiz) else f"{raiz}-{sufijo}"


def _separadas(resto: str, sufijos: tuple[Entrada, ...], tope: int) -> list[Lectura]:
    lecturas = []
    for forma, entrada in _SUFIJOS:
        clase = CLASES.index(entrada.clase)
        if clase >= tope or not resto.endswith(forma):
            continue
        base = resto.removesuffix(forma)
        explicita = base.endswith("-")
        base = base.removesuffix("-")
        if not base or not (explicita or _parece_raiz(base)):
            continue
        todos = (entrada, *sufijos)
        lecturas += [Lectura(base, todos), *_separadas(base, todos, clase)]
    return lecturas


def _parece_raiz(base: str) -> bool:
    return base[-1] in VOCALES and sum(c in VOCALES for c in base) >= 2
