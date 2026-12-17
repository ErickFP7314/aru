"""Los programas de `docs/guia.md` hacen lo que la guía dice."""

import re
from pathlib import Path

import pytest
from ayuda import correr_texto

from aru.cli import linea_de
from aru.errores import FalloAru
from aru.mensajes import escribir_dato, explicar
from procedencia import Dato, Procedencia

GUIA = (Path(__file__).parent.parent / "docs" / "guia.md").read_text("utf-8")
CASOS = re.findall(
    r"```aru\n(.*?)```\n\n(?:Si respondes ([^,]+), )?(muestra|se detiene):\n\n```\n(.*?)```",
    GUIA,
    flags=re.DOTALL | re.IGNORECASE,
)


@pytest.mark.parametrize(("programa", "respuesta", "como", "esperado"), CASOS)
def test_la_guia_dice_la_verdad(programa, respuesta, como, esperado):
    salidas, error = correr_texto(programa, *([respuesta] if respuesta else []))
    visto = [
        " ".join(escribir_dato(Dato(v, Procedencia(p))) for v, p in valores) for valores in salidas
    ]
    if como == "se detiene":
        assert isinstance(error, FalloAru)
        visto.append(f"Línea {linea_de(programa, error.inicio)}: {explicar(error)}")
    else:
        assert error is None
    assert visto == esperado.splitlines()


def test_ningun_programa_de_la_guia_queda_sin_probar():
    assert len(CASOS) == GUIA.count("```aru") >= 12
