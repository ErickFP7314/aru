"""Numerales aymaras: multiplicar es anteponer y sumar es «tener» (-ni)."""

import pytest

from aru.errores import Codigo, FalloAru
from aru.numerales import MAXIMO, es_numeral, escribir, leer, leer_numero


@pytest.mark.parametrize(
    ("n", "forma"),
    [
        (1, "maya"),
        (10, "tunka"),
        (12, "tunka payani"),  # vilca-2021 p.14
        (20, "pä tunka"),
        (100, "pataka"),
        (110, "pataka tunkani"),  # compendio p.204
        (1100, "waranqa patakani"),  # compendio p.204
        (320, "kimsa pataka pä tunkani"),  # compendio p.204
        (3421, "kimsa waranqa pusi pataka pä tunka mayani"),  # vilca-2021 p.16
    ],
)
def test_escribir(n, forma):
    assert escribir(n) == forma


@pytest.mark.parametrize("n", [0, -3, MAXIMO + 1])
def test_escribir_fuera_de_rango(n):
    assert escribir(n) is None


def test_ida_y_vuelta_de_todos():
    for n in range(1, MAXIMO + 1):
        assert leer(escribir(n).split()) == n


@pytest.mark.parametrize(
    ("texto", "n"),
    [
        ("pusi waranq kimsa patakan pä tunkan pusini", 4324),  # compendio p.204
        ("päqalqu", 7),
        ("paqalqu", 7),
        ("llätunka", 9),
        ("paya tunka", 20),
        ("mä", 1),
        ("mä waranqa", 1000),  # vilca-2021 p.16
    ],
)
def test_leer_variantes(texto, n):
    assert leer(texto.split()) == n


@pytest.mark.parametrize(
    ("texto", "sugerencia"),
    [
        ("tunka paya", "tunka payani"),
        ("pä tunkani", "pä tunka"),
        ("mä tunka", "tunka"),
        ("tunka pataka", None),
        ("maya maya", None),
    ],
)
def test_mal_formados(texto, sugerencia):
    with pytest.raises(FalloAru) as e:
        leer(texto.split())
    assert e.value.codigo is Codigo.NUMERAL_MAL_FORMADO
    assert e.value.datos.get("sugerencia") == sugerencia


def test_fuera_de_rango():
    with pytest.raises(FalloAru) as e:
        leer(["tunka", "waranqa"])
    assert e.value.codigo is Codigo.NUMERAL_FUERA_DE_RANGO


def test_es_numeral():
    assert es_numeral("tunka")
    assert es_numeral("payani")
    assert es_numeral("patakan")
    assert not es_numeral("uta")
    assert not es_numeral("ni")


@pytest.mark.parametrize(
    ("texto", "n"),
    [("7", 7), ("+7", 7), ("07", 7), ("-2", -2), ("−2", -2), (" 3 ", 3), ("Tunka payani", 12)],
)
def test_leer_numero(texto, n):
    assert leer_numero(texto) == n


@pytest.mark.parametrize("texto", ["1e3", "1.000", "tunka paya", "Ana", "", "²", "--2"])
def test_leer_numero_devuelve_none(texto):
    assert leer_numero(texto) is None


def test_una_respuesta_que_tambien_es_un_nombre_propio():
    """Decisión del autor: poder responder en aymara vale más que este caso raro."""
    assert leer_numero("Maya") == 1


def test_una_respuesta_gigante_no_rompe_nada():
    assert leer_numero("9" * 10_000) > 2**53
