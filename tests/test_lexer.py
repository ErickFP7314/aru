"""Del texto a las piezas, con posiciones del texto original."""

import unicodedata

import pytest

from aru.errores import Codigo, FalloAru
from aru.lexer import separar


def tipos(texto):
    return [t.tipo for t in separar(texto)]


def textos(texto):
    return [t.texto for t in separar(texto) if t.tipo not in ("coma", "fin", "abre", "cierra")]


def falla(texto):
    with pytest.raises(FalloAru) as e:
        separar(texto)
    return e.value


def test_oracion_simple():
    texto = '"hola" jakhu 12.'
    piezas = separar(texto)
    assert [p.tipo for p in piezas] == ["texto", "palabra", "cifra", "fin"]
    assert [texto[p.inicio : p.fin] for p in piezas] == ['"hola"', "jakhu", "12", "."]
    assert piezas[2].valor == 12


def test_las_posiciones_son_del_texto_original():
    texto = unicodedata.normalize("NFD", "ñaña jakhu")
    ultima = separar(texto)[1]
    assert texto[ultima.inicio : ultima.fin] == "jakhu"


def test_texto_escrito_en_un_telefono():
    telefono = separar("“hola” Jakhu’a imaña.\r\n")
    simple = separar('"hola" jakhu\'a imaña.\n')
    assert [(p.tipo, p.texto) for p in telefono] == [(p.tipo, p.texto) for p in simple]


def test_el_contenido_de_un_texto_no_se_toca():
    assert textos('"Él dijo: ¿-ru 3.5?"') == ["Él dijo: ¿-ru 3.5?"]
    assert textos('«dijo "sí"»') == ['dijo "sí"']


def test_guiones():
    assert textos("jakhu-ru") == ["jakhu-ru"]
    assert textos("jakhu-naka-ru") == ["jakhu-naka-ru"]
    assert textos("total-nakaru") == ["total-nakaru"]
    assert textos("jakhu-suti") == ["jakhu", "-", "suti"]
    assert textos("jakhu-suti-ru") == ["jakhu", "-", "suti-ru"]
    assert textos("jakhu-1") == ["jakhu", "-", "1"]
    assert textos("jakhu - 1") == ["jakhu", "-", "1"]
    for texto in ("10-chixa", "10chixa"):
        cifra, palabra, _ = separar(texto)
        assert (cifra.texto, palabra.texto, palabra.pegada) == ("10", "chixa", True)
    assert separar(")-chixa")[1].pegada
    assert not separar("10 chixa")[1].pegada


def test_simbolos_y_signos():
    assert textos("2 × 3 − 1") == ["2", "*", "3", "-", "1"]
    assert textos("¿kunasa?, ¡jallalla!") == ["kunasa", "jallalla"]
    assert textos("⟨azar⟩") == ["⟨azar⟩"]


def test_comentarios():
    assert textos("1 -- nada de esto cuenta\n2") == ["1", "2"]


def test_varios_finales_dan_uno():
    assert tipos("1.\n\n\n2") == ["cifra", "fin", "cifra", "fin"]
    assert tipos("") == []
    assert tipos("\n  \n-- nada\n") == []


def test_sangria():
    texto = "1\n    2\n\n        3\n  -- comentario suelto\n4"
    assert tipos(texto) == [
        *("cifra", "fin", "abre", "cifra", "fin", "abre", "cifra", "fin"),
        *("cierra", "cierra", "cifra", "fin"),
    ]


def test_la_sangria_se_cierra_al_final():
    assert tipos("1\n\t2")[-2:] == ["fin", "cierra"]


def test_una_tabulacion_vale_cuatro_espacios():
    assert tipos("1\n\t2\n    3") == ["cifra", "fin", "abre", *("cifra", "fin") * 2, "cierra"]


def test_sangria_inconsistente():
    e = falla("1\n    2\n  3")
    assert (e.codigo, e.inicio) == (Codigo.SANGRIA_INCONSISTENTE, 10)


@pytest.mark.parametrize("numero", ["3.5", "1.000", "3,5"])
def test_numero_con_punto(numero):
    e = falla(numero)
    assert (e.codigo, e.datos) == (Codigo.NUMERO_CON_PUNTO, {"numero": numero})


def test_punto_final_tras_una_cifra():
    assert tipos("3.") == ["cifra", "fin"]


def test_texto_sin_cerrar():
    e = falla('1 "hola\n2')
    assert (e.codigo, e.inicio) == (Codigo.TEXTO_SIN_CERRAR, 2)


def test_caracter_desconocido():
    e = falla("jakhu @")
    assert (e.codigo, e.inicio, e.datos) == (Codigo.CARACTER_DESCONOCIDO, 6, {"caracter": "@"})


def test_una_cifra_enorme_no_rompe_el_lector():
    assert separar("9" * 10_000)[0].valor > 2**53


@pytest.mark.parametrize("signo", ["!=", "<=", ">=", "==", "<>", "=<", "≠", "≤", "≥", "! ="])
def test_una_comparacion_que_no_existe_nunca_se_lee_como_otra(signo):
    """`!=` ignorando el `!` sería `=`: justo lo contrario de lo que se quiso decir."""
    e = falla(f"1 {signo} 2")
    assert (e.codigo, e.datos["signo"]) == (Codigo.COMPARACION_DESCONOCIDA, signo.replace(" ", ""))


def test_el_punto_y_coma_separa_oraciones():
    assert tipos("1; 2") == ["cifra", "fin", "cifra", "fin"]


def test_exclamar_sigue_siendo_libre():
    assert textos("¡jallalla! 5") == ["jallalla", "5"]


def test_una_exclamacion_al_final_de_la_linea_no_se_junta_con_la_siguiente():
    assert falla("1 !\n= 2 @").codigo is Codigo.CARACTER_DESCONOCIDO
