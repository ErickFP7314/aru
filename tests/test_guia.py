"""Los programas de la guía y del README hacen lo que ahí se dice."""

import re
from pathlib import Path

import pytest
from ayuda import correr_texto

from aru.cli import linea_de
from aru.errores import FalloAru
from aru.mensajes import escribir_dato, explicar
from procedencia import Dato, Procedencia

RAIZ = Path(__file__).parent.parent
TEXTOS = {x: (RAIZ / x).read_text("utf-8") for x in ("docs/guia.md", "README.md", "README.en.md")}
CASO = re.compile(
    r"```aru\n(.*?)```\n\n(?:Si respondes|If you answer)?\s?(?:([^,\n]+), )?"
    r"(muestra|se detiene|it shows|it stops):\n\n```\n(.*?)```",
    flags=re.DOTALL | re.IGNORECASE,
)
CASOS = [
    pytest.param(*c, id=f"{x}-{i}") for x in TEXTOS for i, c in enumerate(CASO.findall(TEXTOS[x]))
]


@pytest.mark.parametrize(("programa", "respuesta", "como", "esperado"), CASOS)
def test_la_guia_dice_la_verdad(programa, respuesta, como, esperado):
    salidas, error = correr_texto(programa, *([respuesta] if respuesta else []))
    visto = [
        " ".join(escribir_dato(Dato(v, Procedencia(p))) for v, p in valores) for valores in salidas
    ]
    if como in ("se detiene", "it stops"):
        assert isinstance(error, FalloAru)
        visto.append(f"Línea {linea_de(programa, error.inicio)}: {explicar(error)}")
    else:
        assert error is None
    assert visto == esperado.splitlines()


def test_ningun_programa_queda_sin_probar():
    assert len(CASOS) == sum(x.count("```aru") for x in TEXTOS.values()) >= 17
