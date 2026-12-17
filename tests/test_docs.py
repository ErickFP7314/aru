"""Los ejemplos de `docs/procedencia.md` se ejecutan tal como están escritos."""

import doctest
from pathlib import Path

DOCUMENTO = Path(__file__).parent.parent / "docs" / "procedencia.md"


def test_los_ejemplos_de_la_biblioteca():
    fallas, intentos = doctest.testfile(
        str(DOCUMENTO), module_relative=False, encoding="utf-8", optionflags=doctest.ELLIPSIS
    )
    assert fallas == 0
    assert intentos > 10
