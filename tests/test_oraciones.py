"""Oraciones simples: mostrar, preguntar y guardar."""

import pytest
from ayuda import PALABRAS, arbol, falla

from aru.arbol import RESPUESTA, Azar, Guardar, Literal, Mostrar, Nombre, Operacion, Preguntar
from aru.errores import Codigo as C


def forma(x):
    """El árbol sin posiciones, corto para comparar."""
    match x:
        case Literal():
            return x.valor
        case Nombre():
            return f"${x.nombre}"
        case Operacion():
            return (x.op, forma(x.izq), forma(x.der))
        case Azar():
            return ("azar", forma(x.desde), forma(x.hasta))
        case Preguntar():
            return ("?", x.pregunta)
        case Guardar():
            return ("guardar", x.nombre, forma(x.valor))
        case Mostrar():
            return ("mostrar", *map(forma, x.valores))
    raise AssertionError(x)


def una(plantilla):
    """La última instrucción del programa."""
    return forma(arbol(plantilla)[-1])


@pytest.mark.parametrize(
    "plantilla",
    [
        '"hola" 5 {mostrar}.',
        '"hola" 5 {mostrar}',
        '"hola", 5 {mostrar}.',
        '"hola" 5 {mostrar}wa.',
        '"hola" 5 {mostrar}-wa.',
    ],
)
def test_mostrar_varios(plantilla):
    assert una(plantilla) == ("mostrar", "hola", 5)


def test_preguntar():
    assert una('"¿Cómo te llamas?" {preguntar}.') == (
        "guardar",
        RESPUESTA,
        ("?", "¿Cómo te llamas?"),
    )
    assert una("¿kunasa? {preguntar}.") == ("guardar", RESPUESTA, ("?", "¿kunasa?"))
    assert una("suti kunas {preguntar}.") == ("guardar", RESPUESTA, ("?", "suti kunas"))


def test_una_pregunta_necesita_su_sufijo():
    e = falla("kuna {preguntar}.")
    assert (e.codigo, e.datos["sugerencia"]) == (C.INTERROGATIVO_SIN_SA, "kunasa")


def test_preguntar_sin_pregunta():
    for plantilla in ("{preguntar}.", "5 {preguntar}.", "suti {preguntar}."):
        e = falla(plantilla)
        assert (e.codigo, e.datos["falta"]) == (C.FALTA_ARGUMENTO, "pregunta")


def test_guardar_en_cualquier_orden():
    esperado = ("guardar", "suti", f"${RESPUESTA}")
    assert una("sutiru {respuesta} {guardar}.") == esperado
    assert una("{respuesta} suti-ru {guardar}.") == esperado


def test_precedencia_y_parentesis():
    assert una("jakhuru 2 + 3 × 4 {guardar}.") == ("guardar", "jakhu", ("+", 2, ("*", 3, 4)))
    assert una("jakhuru (2 + 3) × 4 {guardar}.") == ("guardar", "jakhu", ("*", ("+", 2, 3), 4))
    assert una("9 - 3 - 2 {mostrar}.") == ("mostrar", ("-", ("-", 9, 3), 2))


def test_numerales():
    assert una("tunka payani {mostrar}.") == ("mostrar", 12)
    assert una("tunka payani 5 {mostrar}.") == ("mostrar", 12, 5)
    e = falla("tunka paya {mostrar}.")
    assert (e.codigo, e.datos["sugerencia"]) == (C.NUMERAL_MAL_FORMADO, "tunka payani")


def test_tras_un_numero_sobra_el_plural():  # compendio p.235
    for plantilla in ("tunka utanaka {mostrar}.", "10 utanaka {mostrar}."):
        e = falla(plantilla)
        assert (e.codigo, e.datos["sugerencia"]) == (C.PLURAL_TRAS_NUMERAL, "uta")


def test_nombres_que_terminan_como_un_sufijo():
    assert una("jilataru 5 {guardar}.\njilata {mostrar}.") == ("mostrar", "$jilata")
    assert una("aruru 5 {guardar}.\naru {mostrar}.") == ("mostrar", "$aru")
    e = falla("aru 5 {guardar}.")
    assert (e.codigo, e.datos["falta"]) == (C.FALTA_ARGUMENTO, "destino")


def test_guion_y_resta():
    antes = "jakhu-ru 5 {guardar}.\n"
    for resta in ("jakhu-1", "jakhu - 1", "jakhu −1"):
        assert una(antes + resta + " {mostrar}.") == ("mostrar", ("-", "$jakhu", 1))
    assert una("(-3) {mostrar}.") == ("mostrar", -3)
    assert una(antes + "-jakhu {mostrar}.") == ("mostrar", ("-", 0, "$jakhu"))


def test_un_nombre_en_castellano_necesita_guion():
    assert una("total-ru 5 {guardar}.") == ("guardar", "total", 5)
    e = falla("totalru 5 {guardar}.")
    assert (e.codigo, e.datos["sugerencia"]) == (C.FALTA_ARGUMENTO, "total-ru")


def test_sufijo_sobrante():
    e = falla("jakhuru 5 {guardar}.\njakhuru {mostrar}.")
    assert (e.codigo, e.datos) == (
        C.SUFIJO_SOBRANTE,
        {"palabra": "jakhuru", "raiz": "jakhu", "sufijo": "ru"},
    )


def test_oracion_ambigua():
    assert falla("sutiru jakhuru {guardar}.").codigo is C.ORACION_AMBIGUA


def test_un_nombre_ya_guardado_deshace_la_ambiguedad():
    programa = "wararuru 5 {guardar}.\njakhuru wararu {guardar}."
    assert una(programa) == ("guardar", "jakhu", "$wararu")


@pytest.mark.parametrize("nombre", ["maya", "{respuesta}", "{vez}", "kuna", "tunka"])
def test_nombre_reservado(nombre):
    assert falla(nombre + "-ru 5 {guardar}.").codigo is C.NOMBRE_RESERVADO


@pytest.mark.parametrize(
    "plantilla",
    ["(jakhu < 10) {mostrar}.", "sutiru jakhu = 1 {guardar}.", "1 + (2 < 3) {mostrar}."],
)
def test_una_verdad_solo_vive_en_una_condicion(plantilla):
    assert falla(plantilla).codigo is C.VERDAD_FUERA_DE_CONDICION


def test_errores_de_accion():
    e = falla('{mostrar} "hola"')
    assert (e.codigo, e.inicio, e.datos["accion"]) == (C.ACCION_NO_FINAL, 0, PALABRAS["mostrar"])
    assert falla('"hola"').codigo is C.FALTA_ACCION
    assert falla("jakhuru 5 {guardar}.\njakhu").codigo is C.FALTA_ACCION
    e = falla('"hola" unachtayana')
    assert (e.codigo, e.datos["sugerencia"]) == (C.ACCION_DESCONOCIDA, PALABRAS["mostrar"])
    e = falla("sutiru 5 emaña")
    assert (e.codigo, e.datos["motivo"]) == (C.ACCION_DESCONOCIDA, "vocal")
    assert "sugerencia" not in falla('"hola" qwerty').datos


def test_errores_de_argumentos():
    assert falla("{mostrar}.").datos["falta"] == "valor"
    assert falla("sutiru {guardar}.").datos["falta"] == "valor"
    assert falla("sutiru 1 2 {guardar}.").codigo is C.ARGUMENTO_SOBRANTE
    assert falla("jakhu + {mostrar}.").codigo is C.EXPRESION_INCOMPLETA
    assert falla("() {mostrar}.").codigo is C.EXPRESION_INCOMPLETA
    assert falla("(1 + 2 {mostrar}.").codigo is C.PARENTESIS_SIN_CERRAR
    assert falla("1 + 2) {mostrar}.").codigo is C.PARENTESIS_SIN_CERRAR


def test_r6_azar():
    assert una("(1-ta 6-ru {azar}) {mostrar}.") == ("mostrar", ("azar", 1, 6))
    assert una("(6-ru 1-ta {azar}) {mostrar}.") == ("mostrar", ("azar", 1, 6))
    assert una("jakhuru 1 + (1-ta 6-ru {azar}) {guardar}.")[2] == ("+", 1, ("azar", 1, 6))
    assert falla("(1-ta {azar}) {mostrar}.").codigo is C.FALTA_ARGUMENTO


def test_las_posiciones_senalan_el_texto():
    texto = "jakhuru 5 {guardar}.\njakhu {mostrar}."
    guardar, mostrar = arbol(texto)
    completo = texto.format(**PALABRAS)
    assert completo[guardar.inicio : guardar.fin] == f"jakhuru 5 {PALABRAS['guardar']}"
    nombre = mostrar.valores[0]
    assert completo[nombre.inicio : nombre.fin] == "jakhu"


@pytest.mark.parametrize("texto", ["", "\n\n", "-- nada"])
def test_programa_vacio(texto):
    assert arbol(texto) == []


def test_lo_muy_anidado_o_largo_se_rechaza_sin_romper_python():
    assert falla("(" * 5_000 + "1" + ")" * 5_000 + " {mostrar}.").codigo is C.DEMASIADO_ANIDADO
    assert falla("- " * 1_000 + "1 {mostrar}.").codigo is C.DEMASIADO_ANIDADO
    assert falla("1" + " + 1" * 5_000 + " {mostrar}.").codigo is C.DEMASIADO_ANIDADO


def test_quien_escribe_en_castellano_recibe_la_palabra():
    e = falla('"hola" mostrar')
    assert (e.datos["sugerencia"], e.datos["motivo"]) == (PALABRAS["mostrar"], "castellano")


def test_quien_guarda_con_un_igual_recibe_la_forma_correcta():
    assert falla("jakhu = 5").datos["motivo"] == "igual"
    assert "motivo" not in falla("1 = 5").datos
    assert "motivo" not in falla("jakhu < 5").datos


def test_la_forma_sugerida_siempre_funciona():
    for nombre in ("jakhu", "total", "x", "aru"):
        destino = falla(f"{nombre} = 5").datos["destino"]
        assert una(f"{destino} 5 {{guardar}}.") == ("guardar", nombre, 5)
