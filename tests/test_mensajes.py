"""Cada error se explica con una frase que enseña."""

import tomllib
from pathlib import Path

import pytest
from ayuda import PALABRAS, correr, falla

from aru.errores import Codigo, FalloAru
from aru.mensajes import escribir_dato, explicar
from procedencia import contado, supuesto, vivido

CRUDOS = tomllib.loads(
    (Path(__file__).parent.parent / "src/aru/datos/mensajes.toml").read_text("utf-8")
)["errores"]
JERGA = ("token", "parser", "sintaxis", "argumento", "expresión", "identificador", "excepción")


def test_cada_codigo_tiene_mensaje_y_cada_mensaje_un_codigo():
    codigos = {c.value for c in Codigo}
    assert codigos <= set(CRUDOS)
    for clave in CRUDOS:
        assert any(clave == c or clave.startswith(c + "_") for c in codigos), clave


@pytest.mark.parametrize("clave", CRUDOS)
def test_los_mensajes_son_cortos_y_sin_jerga(clave):
    texto = CRUDOS[clave]
    assert len(texto) <= 160
    assert not [p for p in JERGA if p in texto.lower()]


@pytest.mark.parametrize(
    ("plantilla", "trozo"),
    [
        ("jakhu @", "«@»"),
        ("1 != 2-{si}", "=, < o >"),
        ("1 == 2-{si}", "un solo ="),
        ("'hola' {mostrar}.", "comillas dobles"),
        ("jakhu = 5", "jakhuru 5 " + PALABRAS["guardar"]),
        ('"hola" mostrar', PALABRAS["mostrar"]),
        ("10 verificar", PALABRAS["verificar"]),
        ('"hola', "comillas"),
        ("3.5 {mostrar}.", "«3.5»"),
        ("1\n    2\n  3", "alineada"),
        ('    "a" {mostrar}.', "Quita los espacios"),
        ("3 {vez}", "cuatro espacios"),
        ("3 {vez} 1 {mostrar}.", PALABRAS["vez"]),
        ("{si_no}\n    1 {mostrar}.", PALABRAS["si_no"]),
        ('"hola"', PALABRAS["mostrar"]),
        ('"hola" qwerty', "«qwerty»"),
        ('"hola" unachtayana', PALABRAS["mostrar"]),
        ("sutiru 5 emaña", "a, i, u"),
        ("{mostrar} 1", "al final"),
        ("{mostrar}.", "Falta el dato"),
        ("5 {guardar}.", "dónde guardarlo"),
        ("totalru 5 {guardar}.", "total-ru"),
        ("{preguntar}.", "Falta la pregunta"),
        ("jakhu {verificar}.", "condición"),
        ("(1 < 2) {verificar}.", "qué dato"),
        ("(1-ta {azar}) {mostrar}.", "hasta"),
        ("sutiru 1 2 {guardar}.", "sobra"),
        ("jakhuru 5 {guardar}.\njakhuru {mostrar}.", "solo jakhu"),
        ("sutiru jakhuru {guardar}.", "«sutiru»"),
        ("mayaru 5 {guardar}.", "«maya»"),
        ("tunka paya {mostrar}.", "tunka payani"),
        ("tunka pataka {mostrar}.", "bien armado"),
        ("tunka waranqa {mostrar}.", "9999"),
        ("10 utanaka {mostrar}.", "solo uta"),
        ("kuna {preguntar}.", "kunasa"),
        ("(1 < 2) {mostrar}.", "decidir"),
        ("5-{si}\n    1 {mostrar}.", "comparar"),
        ("1 + {mostrar}.", "incompleta"),
        ("(1 {mostrar}.", "pareja"),
        ("- " * 60 + "1 {mostrar}.", "Divídelo"),
    ],
)
def test_explicar_al_leer(plantilla, trozo):
    mensaje = explicar(falla(plantilla))
    assert trozo in mensaje
    assert "{" not in mensaje and "}" not in mensaje


@pytest.mark.parametrize(
    ("plantilla", "trozo"),
    [
        ('"¿n?" {preguntar}.\n{respuesta} {vez}\n    1 {mostrar}.', PALABRAS["verificar"]),
        ("(1-ta 6-ru {azar}) {vez}\n    1 {mostrar}.", "supuesto"),
        ("jakhu {mostrar}.", "«jakhu»"),
        ("{respuesta} {mostrar}.", "Todavía no hay"),
        ('"a" + 1 {mostrar}.', "un texto y un número"),
        ("9" * 30 + " {mostrar}.", "demasiado grande"),
        ("(-1) {vez}\n    1 {mostrar}.", "-1 veces"),
        ("9999 {vez}\n    9 {vez}\n        1 {mostrar}.", "10000 pasos"),
        ("(6-ta 1-ru {azar}) {mostrar}.", "6"),
        ("jakhuru 1 {guardar}.\njakhu (1 < 2) {verificar}.", "«jakhu»"),
    ],
)
def test_explicar_al_ejecutar(plantilla, trozo):
    _, e = correr(plantilla, "4")
    mensaje = explicar(e)
    assert trozo in mensaje
    assert "{" not in mensaje and "}" not in mensaje


def test_un_dato_con_llaves_no_rompe_el_mensaje():
    assert "«{x}»" in explicar(FalloAru(Codigo.CARACTER_DESCONOCIDO, caracter="{x}"))


def test_escribir_un_dato():
    assert escribir_dato(vivido(5)) == "5"
    assert escribir_dato(contado("Ana")) == "Ana [dato recibido]"
    assert escribir_dato(supuesto(5)) == "5 [supuesto]"


def test_un_mensaje_nombra_la_respuesta_con_su_palabra():
    _, e = correr('"?" {preguntar}.\n{respuesta} (5 < 10) {verificar}.', "2")
    assert e.codigo is Codigo.VERIFICACION_SIN_NOMBRE
    assert f"«{PALABRAS['respuesta']}»" in explicar(e)
