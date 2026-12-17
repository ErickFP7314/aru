"""Normaliza una palabra y sugiere la parecida."""

import unicodedata
from collections.abc import Iterable

APOSTROFOS = "'’‘ʼ´`′"
_SIGNOS = str.maketrans(dict.fromkeys(APOSTROFOS, "'") | {"−": "-"})
_VOCALES = str.maketrans("eoéó", "iuiu")


def normalizar(palabra: str) -> str:
    """Forma única de comparar: NFC, minúsculas, un solo apóstrofo y un solo guion."""
    return unicodedata.normalize("NFC", palabra).translate(_SIGNOS).lower()


def sugerir(palabra: str, candidatas: Iterable[str]) -> tuple[str, str] | None:
    """La candidata más cercana y por qué: "vocal" (escribió e u o) o "parecida"."""
    candidatas = list(candidatas)
    con_vocales = palabra.translate(_VOCALES)
    if con_vocales != palabra and con_vocales in candidatas:
        return con_vocales, "vocal"
    for c in candidatas:
        if _esqueleto(c) == _esqueleto(palabra):
            return c, "parecida"
    limite = 1 if len(palabra) <= 5 else 2
    cercana = min(candidatas, key=lambda c: _distancia(palabra, c), default=None)
    if cercana is not None and _distancia(palabra, cercana) <= limite:
        return cercana, "parecida"
    return None


def _esqueleto(palabra: str) -> str:
    sin_marcas = "".join(
        c
        for c in unicodedata.normalize("NFD", palabra.translate(_VOCALES))
        if not unicodedata.combining(c)
    )
    return sin_marcas.replace("'", "").replace("h", "")


def _distancia(a: str, b: str) -> int:
    """Cuántas letras hay que cambiar, poner o quitar para ir de `a` a `b`."""
    if abs(len(a) - len(b)) > 2:
        return 3
    fila = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        previa, fila = fila, [i]
        for j, y in enumerate(b, 1):
            fila.append(min(previa[j] + 1, fila[j - 1] + 1, previa[j - 1] + (x != y)))
    return fila[-1]
