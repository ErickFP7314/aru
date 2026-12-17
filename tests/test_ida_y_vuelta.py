"""Un mismo programa escrito de muchas maneras se lee siempre igual.

Se arma un árbol al azar, se escribe con espacios, comas, guiones y signos distintos, y al leerlo
tiene que salir el mismo árbol. Es la prueba contra lo peor: leer en silencio algo que la persona no
escribió.
"""

import random
import re

from ayuda import arbol
from test_oraciones import forma

from aru.numerales import escribir

NOMBRES = ("jakhu", "suti", "total", "wararu", "s", "utanaka", "pachix")


def _expresion(azar, nivel=0):
    tipo = azar.choice("nnccmao" if nivel < 3 else "nc")
    if tipo == "n":
        return "$" + azar.choice(NOMBRES)
    if tipo == "c":
        return azar.randint(0, 9999)
    if tipo == "m":
        return -azar.randint(1, 99)
    if tipo == "a":
        return ("azar", _expresion(azar, nivel + 1), _expresion(azar, nivel + 1))
    return (azar.choice("+-*"), _expresion(azar, nivel + 1), _expresion(azar, nivel + 1))


def _espacio(azar, minimo=0):
    return " " * max(minimo, azar.choice([0, 1, 1, 2]))


def _escribir(azar, x):
    """El texto de una expresión, con paréntesis solo alrededor de lo compuesto."""
    if isinstance(x, str):
        return x[1:]
    if isinstance(x, int):
        if x > 0 and azar.random() < 0.3:
            return f"({escribir(x)})"
        return f"({azar.choice('-−')}{-x})" if x < 0 else str(x)
    if x[0] == "azar":
        limites = [f"({_escribir(azar, x[1])})-ta", f"({_escribir(azar, x[2])})-ru"]
        azar.shuffle(limites)
        return f"({azar.choice([' ', ', ']).join(limites)} {{azar}})"
    op, izq, der = x
    signo = {"+": "+", "-": azar.choice("-−"), "*": azar.choice("*×")}[op]
    # Dos signos menos juntos empiezan un comentario: la persona tiene que poner un espacio.
    return f"({_escribir(azar, izq)}{_espacio(azar)}{signo}{_espacio(azar)}{_escribir(azar, der)})"


def _sin_resta_pegada(texto):
    """`9-s` resta un nombre que es también un sufijo: ahí Aru pide el espacio, y está bien."""
    return not re.search(r"[\w)][-−]s\b", texto)


def test_lo_que_se_escribe_es_lo_que_se_lee():
    azar = random.Random(2027)
    antes = "".join(f"{n}-ru 1 {{guardar}}.\n" for n in NOMBRES)
    probados = 0
    for _ in range(4_000):
        datos = [_expresion(azar) for _ in range(azar.randint(1, 4))]
        separador = azar.choice([" ", ", ", " , ", "  "])  # `5,3` es un decimal: se rechaza
        texto = separador.join(_escribir(azar, d) for d in datos)
        if not _sin_resta_pegada(texto):
            continue
        fin = azar.choice(["{mostrar}.", "{mostrar}", "{mostrar}wa.", "{mostrar}-wa;"])
        leido = forma(arbol(f"{antes}{texto} {fin}")[-1])
        assert leido == ("mostrar", *map(_sin_parentesis, datos)), texto
        probados += 1
    assert probados > 3_000


def _sin_parentesis(x):
    return tuple(map(_sin_parentesis, x)) if isinstance(x, tuple) else x


def test_guardar_se_lee_igual_en_cualquier_orden():
    azar = random.Random(7)
    antes = "".join(f"{n}-ru 1 {{guardar}}.\n" for n in NOMBRES)
    for _ in range(1_500):
        nombre, valor = azar.choice(NOMBRES), _expresion(azar)
        texto = _escribir(azar, valor)
        if not _sin_resta_pegada(texto):
            continue
        partes = [f"{nombre}-ru", texto]
        azar.shuffle(partes)
        leido = forma(arbol(f"{antes}{azar.choice([' ', ', ']).join(partes)} {{guardar}}.")[-1])
        assert leido == ("guardar", nombre, valor), texto
