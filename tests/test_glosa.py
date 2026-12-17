"""El glosador dice qué es cada palabra y de dónde salió."""

import unicodedata

from ayuda import PALABRAS, con_palabras

from aru.glosa import glosar
from aru.ortografia import normalizar


def glosas(plantilla):
    texto = con_palabras(plantilla)
    salida = glosar(texto)
    for g in salida:
        assert texto[g.inicio : g.fin].strip("-").lower() == g.palabra
    return {g.palabra: [(p.forma, p.glosa) for p in g.partes] for g in salida}


def test_acciones_y_palabras():
    g = glosas("{respuesta} {mostrar}wa.")
    assert g[PALABRAS["respuesta"]] == [(PALABRAS["respuesta"], "respuesta")]
    assert g[PALABRAS["mostrar"] + "wa"] == [(PALABRAS["mostrar"], "mostrar"), ("wa", "afirmación")]


def test_nombres_y_sufijos():
    g = glosas("jakhuru 5 {guardar}.\njilata jakhu {mostrar}.")
    assert g["jakhuru"] == [("jakhu", ""), ("ru", "a, hacia")]
    assert g["jakhu"] == [("jakhu", "")]
    assert g["jilata"] == [("jilata", "")]


def test_numerales():
    g = glosas("pä tunkani {mostrar}.")
    assert g["pä"] == [("pä", "2")]
    assert g["tunkani"] == [("tunka", "10"), ("ni", "que tiene")]


def test_marcas_pegadas():
    g = glosas("10-{si}\n    (1-ta 6-ru {azar}) {mostrar}.")
    assert g[PALABRAS["si"]] == [(PALABRAS["si"], "si…, suponiendo que…")]
    assert g["ta"] == [("ta", "de, desde")]


def test_si_no_se_explica_entero():
    [g] = glosar(con_palabras("{si_no}"))
    assert (g.palabra, g.partes[0].glosa) == (PALABRAS["si_no"], "si no es así")


def test_cada_palabra_del_lenguaje_trae_su_fuente():
    for g in glosar(con_palabras("jakhuru 5 {guardar}.")):
        for parte in g.partes:
            assert parte.fuente or not parte.glosa


def test_glosar_sirve_aunque_el_programa_tenga_errores():
    assert glosas("{mostrar} {mostrar} (")[PALABRAS["mostrar"]]


def test_cada_parte_sabe_donde_esta_y_que_es():
    texto = con_palabras("Jakhu-ru 5 {guardar}wa.")
    nombre, accion = glosar(texto)
    assert [(texto[p.inicio : p.fin], p.clase) for p in nombre.partes] == [
        ("Jakhu", "nombre"),
        ("ru", "sufijo"),
    ]
    assert [(texto[p.inicio : p.fin], p.clase) for p in accion.partes] == [
        (PALABRAS["guardar"], "accion"),
        ("wa", "sufijo"),
    ]


def test_las_partes_estan_bien_aunque_las_tildes_vengan_sueltas():
    texto = unicodedata.normalize("NFD", con_palabras("pä tunkani {mostrar}wa."))
    for g in glosar(texto):
        for p in g.partes:
            assert normalizar(texto[p.inicio : p.fin]) == p.forma


def test_clases():
    g = glosar(con_palabras("tunka {vez} kunasa"))
    assert [p.clase for x in g for p in x.partes] == ["numero", "palabra", "palabra", "sufijo"]
