"""Bloques: si…, verificar, repetir."""

import pytest
from ayuda import arbol, con_palabras, falla
from test_oraciones import forma

from aru.arbol import Repetir, Si, Verificar
from aru.errores import Codigo as C

ANTES = "jakhuru 5 {guardar}.\n"
CUERPO = "\n    1 {mostrar}.\n"


def condicion(c):
    return c.op, forma(c.izq), forma(c.der)


@pytest.mark.parametrize(
    "condicion_escrita",
    [
        "jakhu < 10-{si}",
        "jakhu < 10{si}",
        "(jakhu < 10)-{si}",
        "((jakhu < 10)){si}",
        "jakhu < 10 {si}",
        "jakhu < tunka-{si}",
        "jakhu < tunka{si}",
    ],
)
def test_r2_una_condicion_comun_es_si_y_nunca_verificar(condicion_escrita):
    (_, si) = arbol(ANTES + condicion_escrita + CUERPO)
    assert isinstance(si, Si)
    assert condicion(si.condicion) == ("<", "$jakhu", 10)
    assert [forma(i) for i in si.entonces] == [("mostrar", 1)]
    assert si.si_no == []


def test_la_marca_tras_un_nombre_o_un_numeral_compuesto():
    si = arbol(ANTES + "3 < jakhu{si}" + CUERPO)[1]
    assert condicion(si.condicion) == ("<", 3, "$jakhu")
    si = arbol(ANTES + "jakhu < tunka payani-{si}" + CUERPO)[1]
    assert condicion(si.condicion) == ("<", "$jakhu", 12)


@pytest.mark.parametrize(
    "orden", ["jakhu (jakhu < 10) {verificar}.", "(jakhu < 10) jakhu {verificar}."]
)
def test_r2_verificar(orden):
    (_, v) = arbol(ANTES + orden + CUERPO)
    assert isinstance(v, Verificar)
    assert (v.nombre, condicion(v.condicion)) == ("jakhu", ("<", "$jakhu", 10))
    assert len(v.entonces) == 1


def test_verificar_puede_no_tener_bloque():
    (_, v, siguiente) = arbol(ANTES + "jakhu (jakhu < 10) {verificar}.\n1 {mostrar}.")
    assert v.entonces == [] and v.si_no == []
    assert forma(siguiente) == ("mostrar", 1)


@pytest.mark.parametrize(
    ("veces", "esperado"),
    [("3 {vez}", 3), ("3{vez}", 3), ("tunka {vez}", 10), ("jakhu {vez}", "$jakhu")],
)
def test_r3_repetir(veces, esperado):
    r = arbol(ANTES + veces + CUERPO)[1]
    assert isinstance(r, Repetir)
    assert forma(r.veces) == esperado


@pytest.mark.parametrize("encabezado", ["jakhu < 10-{si}", "jakhu (jakhu < 10) {verificar}."])
def test_si_no(encabezado):
    i = arbol(ANTES + encabezado + CUERPO + "{si_no}\n    2 {mostrar}.\n3 {mostrar}.")
    assert [forma(x) for x in i[1].si_no] == [("mostrar", 2)]
    assert forma(i[2]) == ("mostrar", 3)


def test_si_no_acepta_la_vocal_final_completa():
    i = arbol(ANTES + "jakhu < 10-{si}" + CUERPO + "{si_no}a\n    2 {mostrar}.")
    assert len(i[1].si_no) == 1


def test_si_no_suelto():
    assert falla("{si_no}\n    1 {mostrar}.").codigo is C.SI_NO_SUELTO
    assert falla("3 {vez}" + CUERPO + "{si_no}" + CUERPO).codigo is C.SI_NO_SUELTO


def test_anidar():
    programa = """jakhuru 5 {guardar}.
jakhu (jakhu < 10) {verificar}.
    jakhu {vez}
        "jallalla" {mostrar}.
{si_no}
    "no" {mostrar}.
"""
    v = arbol(programa)[1]
    assert isinstance(v.entonces[0], Repetir)
    assert forma(v.entonces[0].cuerpo[0]) == ("mostrar", "jallalla")
    assert forma(v.si_no[0]) == ("mostrar", "no")


@pytest.mark.parametrize("encabezado", ["3 {vez}", "1 < 2-{si}"])
def test_bloque_vacio(encabezado):
    assert falla(encabezado).codigo is C.BLOQUE_VACIO
    assert falla(encabezado + "\n1 {mostrar}.").codigo is C.BLOQUE_VACIO


def test_bloque_en_la_misma_linea():
    e = falla('3 {vez} "hola" {mostrar}.')
    assert e.codigo is C.BLOQUE_EN_LINEA
    assert con_palabras('3 {vez} "hola"')[e.inicio : e.fin] == con_palabras("{vez}")


def test_sangria_inesperada():
    assert falla('"a" {mostrar}.\n    "b" {mostrar}.').codigo is C.SANGRIA_INESPERADA
    assert falla('    "a" {mostrar}.').codigo is C.SANGRIA_INESPERADA


def test_condicion_sin_comparacion():
    assert falla(ANTES + "jakhu-{si}" + CUERPO).codigo is C.CONDICION_SIN_COMPARACION
    assert falla(ANTES + "jakhu (jakhu) {verificar}.").codigo is C.CONDICION_SIN_COMPARACION


def test_comparacion_encadenada():
    assert falla("1 < 2 < 3-{si}" + CUERPO).codigo is C.VERDAD_FUERA_DE_CONDICION
    assert falla("(1 < 2) = 3-{si}" + CUERPO).codigo is C.VERDAD_FUERA_DE_CONDICION


def test_verificar_mal_escrito():
    assert falla(ANTES + "jakhu {verificar}.").datos["falta"] == "condición"
    assert falla(ANTES + "(jakhu < 10) {verificar}.").datos["falta"] == "nombre"
    assert falla(ANTES + "jakhu 5 (jakhu < 10) {verificar}.").codigo is C.ARGUMENTO_SOBRANTE


def test_el_plural_sobra_tras_kuti():
    assert falla("3 {vez}naka" + CUERPO).codigo is C.PLURAL_TRAS_NUMERAL


def test_demasiados_bloques_anidados():
    texto = "".join(" " * n + "1 {vez}\n" for n in range(500)) + " " * 500 + "1 {mostrar}."
    assert falla(texto).codigo is C.DEMASIADO_ANIDADO
