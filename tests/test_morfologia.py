"""Palabra = raíz + sufijos."""

import pytest

from aru.morfologia import analizar


def lecturas(palabra):
    return [(x.raiz, *(s.id.split(".")[1] for s in x.sufijos)) for x in analizar(palabra)]


@pytest.mark.parametrize(
    ("palabra", "lectura"),
    [
        ("payani", ("paya", "enumerador")),  # compendio p.204
        ("jumaru", ("juma", "destino")),  # hardman-1973 p.283
        ("nayataki", ("naya", "proposito")),  # hardman-1973 p.299
        ("pusikama", ("pusi", "limite")),  # hardman-1973 p.316
        ("kunasa", ("kuna", "pregunta")),  # compendio p.310
        ("kunas", ("kuna", "pregunta")),  # compendio p.310
        ("utanakaru", ("uta", "plural", "destino")),  # orden: compendio pp.234-238
    ],
)
def test_lecturas_con_fuente(palabra, lectura):
    assert lectura in lecturas(palabra)


def test_la_primera_lectura_es_la_palabra_entera():
    assert lecturas("jilata")[0] == ("jilata",)
    assert ("jila", "origen") in lecturas("jilata")


def test_una_raiz_necesita_dos_vocales_y_terminar_en_vocal():
    assert lecturas("aru") == [("aru",)]
    assert lecturas("totalru") == [("totalru",)]


def test_el_guion_separa_cualquier_raiz():
    assert ("total", "destino") in lecturas("total-ru")
    assert ("x", "destino") in lecturas("x-ru")


def test_los_sufijos_respetan_su_orden():
    for lectura in lecturas("jumarunaka"):
        assert not {"plural", "destino"} <= set(lectura)


def test_nunca_queda_una_raiz_vacia():
    for palabra in ("ru", "-ru", "naka", "chixa", "sa", "s"):
        assert all(raiz for raiz, *_ in lecturas(palabra))
