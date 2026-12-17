import unicodedata

import pytest

from aru.ortografia import APOSTROFOS, normalizar, sugerir


@pytest.mark.parametrize("apostrofo", APOSTROFOS)
def test_normalizar_unifica_apostrofos_y_mayusculas(apostrofo):
    assert normalizar(f"Uñacht{apostrofo}ayaña") == "uñacht'ayaña"


def test_normalizar_junta_la_tilde_de_la_enie():
    assert normalizar(unicodedata.normalize("NFD", "uñacht'ayaña")) == "uñacht'ayaña"


def test_sugerir_explica_las_vocales_que_no_existen():
    assert sugerir("emaña", ["jiskt'aña", "imaña"]) == ("imaña", "vocal")


def test_sugerir_ignora_marcas_olvidadas():
    assert sugerir("unachtayana", ["uñacht'ayaña", "imaña"]) == ("uñacht'ayaña", "parecida")


def test_sugerir_acepta_un_error_de_dedo():
    assert sugerir("imañs", ["imaña"]) == ("imaña", "parecida")
    assert sugerir("uñacht'ayxñx", ["uñacht'ayaña"]) == ("uñacht'ayaña", "parecida")


def test_sugerir_calla_si_nada_se_parece():
    assert sugerir("xyz", ["imaña"]) is None
    assert sugerir("xyz", []) is None
