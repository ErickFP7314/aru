"""Avisar antes de ejecutar."""

import random
import time

from ayuda import arbol, con_palabras, correr
from generador import programa

from aru.errores import Codigo as C
from aru.revision import revisar

PEDIR = '"¿n?" {preguntar}.\njakhuru {respuesta} {guardar}.\n'
REPETIR = "jakhu {vez}\n    1 {mostrar}.\n"
VERIFICAR = "jakhu (jakhu < 10) {verificar}.\n"


def avisos(plantilla):
    return [(a.codigo, a.seguro) for a in revisar(arbol(plantilla)).avisos]


def test_un_programa_sano_no_tiene_avisos():
    assert avisos(PEDIR + VERIFICAR + "    jakhu {vez}\n        1 {mostrar}.") == []
    assert avisos("3 {vez}\n    1 {mostrar}.") == []


def test_repetir_con_un_dato_recibido_falla_seguro():
    revision = revisar(arbol(PEDIR + REPETIR))
    [aviso] = revision.avisos
    assert (aviso.codigo, aviso.seguro) == (C.PROCEDENCIA_INSUFICIENTE, True)
    texto = con_palabras(PEDIR + REPETIR)
    assert texto[aviso.inicio : aviso.fin] == con_palabras("jakhu {vez}")


def test_una_condicion_comun_no_alcanza():
    si = PEDIR + "(jakhu < 10)-{si}\n    jakhu {vez}\n        1 {mostrar}."
    assert avisos(si) == [(C.PROCEDENCIA_INSUFICIENTE, True)]


def test_verificar_sin_bloque_puede_fallar():
    """Si la comprobación no se cumple, el programa sigue y el dato queda igual."""
    assert avisos(PEDIR + VERIFICAR + REPETIR) == [(C.PROCEDENCIA_INSUFICIENTE, False)]


def test_si_las_dos_ramas_arreglan_el_dato_no_hay_aviso():
    programa = PEDIR + VERIFICAR + "    1 {mostrar}.\n{si_no}\n    jakhuru 3 {guardar}.\n" + REPETIR
    assert avisos(programa) == []


def test_nombres_que_no_existen():
    assert avisos("jakhu {mostrar}.") == [(C.NOMBRE_DESCONOCIDO, True)]
    assert avisos("{respuesta} {mostrar}.") == [(C.NOMBRE_DESCONOCIDO, True)]
    quizas = "1 < 2-{si}\n    jakhuru 1 {guardar}.\njakhu {mostrar}."
    assert avisos(quizas) == [(C.NOMBRE_DESCONOCIDO, False)]


def test_un_nombre_desconocido_se_avisa_una_sola_vez():
    assert len(avisos("jakhu {mostrar}.\njakhu {mostrar}.")) == 1


def test_una_repeticion_puede_cambiar_el_dato_de_la_vuelta_siguiente():
    programa = f"""jakhuru 2 {{guardar}}.
2 {{vez}}
    jakhu {{vez}}
        1 {{mostrar}}.
    {PEDIR.strip().replace(chr(10), chr(10) + "    ")}"""
    assert avisos(programa) == [(C.PROCEDENCIA_INSUFICIENTE, False)]


def test_lo_guardado_dentro_de_una_repeticion_quizas_no_existe():
    programa = "2 {vez}\n    jakhuru 1 {guardar}.\njakhu {mostrar}."
    assert avisos(programa) == [(C.NOMBRE_DESCONOCIDO, False)]


def test_la_verificacion_debe_hablar_del_nombre():
    assert avisos(PEDIR + "jakhu (1 < 2) {verificar}.") == [(C.VERIFICACION_SIN_NOMBRE, True)]


def test_dice_como_se_supo_cada_dato_guardado():
    texto = PEDIR + VERIFICAR + "sutiru 1 {guardar}.\nutaru jakhu + suti {guardar}."
    guardados = [(g.nombre, sorted(p.value for p in g.procedencias)) for g in _guardados(texto)]
    assert guardados == [
        ("jakhu", ["no_testimonial"]),
        ("suti", ["testimonial"]),
        ("uta", ["no_testimonial", "testimonial"]),
    ]


def _guardados(plantilla):
    return revisar(arbol(plantilla)).guardados


def test_todo_error_que_ocurre_fue_avisado_antes():
    azar = random.Random(2027)
    vigilados = {C.PROCEDENCIA_INSUFICIENTE, C.NOMBRE_DESCONOCIDO, C.VERIFICACION_SIN_NOMBRE}
    vistos = dict.fromkeys(vigilados, 0)
    limpios = 0
    for _ in range(2_000):
        plantilla = programa(azar)
        avisados = {(a.codigo, a.inicio, a.fin) for a in revisar(arbol(plantilla)).avisos}
        respuestas = [str(azar.randint(0, 4)) for _ in range(400)]
        _, error = correr(plantilla, *respuestas, max_pasos=300)
        if error and error.codigo in vigilados:
            assert (error.codigo, error.inicio, error.fin) in avisados, con_palabras(plantilla)
            vistos[error.codigo] += 1
        limpios += not avisados
    assert vistos[C.PROCEDENCIA_INSUFICIENTE] > 50
    assert vistos[C.NOMBRE_DESCONOCIDO] > 50
    assert limpios > 50


def test_un_aviso_seguro_nunca_es_falsa_alarma():
    """Si se llega a esa línea, falla. Se comprueba con el primer aviso seguro de nivel cero."""
    azar = random.Random(11)
    comprobados = 0
    for _ in range(1_500):
        plantilla = programa(azar, tamano=3)
        texto = con_palabras(plantilla)
        avisos = revisar(arbol(plantilla)).avisos
        seguros = [a for a in avisos if a.seguro and _al_margen(texto, a.inicio)]
        if not seguros:
            continue
        respuestas = [str(azar.randint(0, 4)) for _ in range(400)]
        _, error = correr(plantilla, *respuestas, max_pasos=2_000)
        assert error is not None, texto
        agotado = error.codigo is C.PRESUPUESTO_AGOTADO
        assert agotado or _linea(texto, error.inicio) <= _linea(texto, seguros[0].inicio), texto
        comprobados += 1
    assert comprobados > 50


def _linea(texto, posicion):
    return texto.count("\n", 0, posicion)


def _al_margen(texto, posicion):
    comienzo = texto.rfind("\n", 0, posicion) + 1
    return not texto[comienzo].isspace()


def test_muchas_repeticiones_anidadas_se_revisan_rapido():
    """Cada nivel cambia algo para la vuelta siguiente: es el peor caso para la revisión."""
    lineas = []
    for n in range(40):
        lineas += ["    " * n + f"nombre{n}-ru 1 {{guardar}}.", "    " * n + "2 {vez}"]
    lineas.append("    " * 40 + '"¿n?" {preguntar}.')
    lineas += ["    " * n + f"nombre{n}-ru {{respuesta}} {{guardar}}." for n in range(40, 0, -1)]
    comienzo = time.perf_counter()
    revisar(arbol("\n".join(lineas)))
    assert time.perf_counter() - comienzo < 5
