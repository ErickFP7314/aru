"""El arreglo que ofrece el editor deja el programa sano."""

import random

import pytest
from ayuda import con_palabras, correr_texto
from generador import programa

from aru.editor import informe

PEDIR = '"¿n?" {preguntar}.\njakhuru {respuesta} {guardar}.\n'
REPETIR = "jakhu {vez}\n    1 {mostrar}.\n"


def aplicar(texto, arreglo):
    """Como lo haría VS Code: reemplaza un rango de líneas completas."""
    lineas = texto.split("\n")
    (a, ca), (b, cb) = arreglo["desde"], arreglo["hasta"]
    assert ca == 0 and cb == len(lineas[b].encode("utf-16-le")) // 2
    return "\n".join([*lineas[:a], arreglo["texto"], *lineas[b + 1 :]])


def primer_arreglo(texto):
    return next((a["arreglo"] for a in informe(texto)["avisos"] if a["arreglo"]), None)


def test_el_arreglo_comprueba_y_mete_la_repeticion_adentro():
    texto = con_palabras(PEDIR + REPETIR + "2 {mostrar}.")
    nuevo = aplicar(texto, primer_arreglo(texto))
    assert nuevo == con_palabras(
        PEDIR
        + "jakhu (jakhu < 10) {verificar}.\n    jakhu {vez}\n        1 {mostrar}.\n2 {mostrar}."
    )
    assert informe(nuevo)["avisos"] == []
    assert correr_texto(nuevo, "3")[1] is None


def test_el_arreglo_respeta_la_sangria():
    texto = con_palabras(PEDIR + "1 < 2-{si}\n    jakhu {vez}\n        1 {mostrar}.")
    nuevo = aplicar(texto, primer_arreglo(texto))
    assert informe(nuevo)["avisos"] == []


def test_el_arreglo_sirve_para_la_respuesta_sin_guardar():
    texto = con_palabras('"¿n?" {preguntar}.\n{respuesta} {vez}\n    1 {mostrar}.')
    nuevo = aplicar(texto, primer_arreglo(texto))
    assert informe(nuevo)["avisos"] == []


@pytest.mark.parametrize(
    "plantilla", ["jakhu {mostrar}.", PEDIR + "jakhu + 1 {vez}\n    1 {mostrar}.", "@"]
)
def test_sin_arreglo_cuando_no_hay_uno_claro(plantilla):
    assert primer_arreglo(con_palabras(plantilla)) is None


def test_aplicar_los_arreglos_termina_con_las_repeticiones_sin_comprobar():
    azar = random.Random(5)
    arreglados = 0
    for _ in range(900):
        texto = con_palabras(programa(azar, tamano=3))
        for _ in range(30):
            arreglo = primer_arreglo(texto)
            if arreglo is None:
                break
            texto = aplicar(texto, arreglo)
            arreglados += 1
        quedan = [a for a in informe(texto)["avisos"] if a["arreglo"]]
        assert quedan == [], texto
    assert arreglados > 50
