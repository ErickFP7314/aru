"""Las reglas R1 a R6 de `docs/diseno.md`, vistas desde un programa."""

import random

from ayuda import arbol, con_palabras, correr, correr_texto

from aru.arbol import Comparacion, Repetir, Si, Verificar
from aru.errores import Codigo as C
from aru.errores import FalloAru
from aru.interprete import MAX_ENTERO, Paso, ejecutar
from aru.parser import leer

T, N, S = "testimonial", "no_testimonial", "supuesto"
PEDIR = '"¿n?" {preguntar}.\njakhuru {respuesta} {guardar}.\n'
DADO = "(1-ta 6-ru {azar})"


def salidas(plantilla, *respuestas, **opciones):
    s, error = correr(plantilla, *respuestas, **opciones)
    assert error is None, (error, error.datos)
    return s


def error(plantilla, *respuestas, **opciones):
    _, e = correr(plantilla, *respuestas, **opciones)
    assert e is not None
    return e


def test_r1_un_resultado_es_tan_seguro_como_su_dato_mas_debil():
    assert salidas("2 + 3 {mostrar}.") == [[(5, T)]]
    assert salidas(PEDIR + "jakhu + 1 {mostrar}.", "4") == [[(5, N)]]
    programa = PEDIR + f"jakhu + {DADO} {{mostrar}}."
    assert salidas(programa, "4", sortear=lambda a, b: 6) == [[(10, S)]]


def test_r2_verificar_sube_el_dato():
    programa = PEDIR + "jakhu (jakhu < 10) {verificar}.\njakhu {mostrar}."
    assert salidas(programa, "4") == [[(4, T)]]
    assert salidas(programa, "40") == [[(40, N)]]


def test_r2_una_condicion_comun_no_sube_nada():
    assert salidas(PEDIR + "jakhu < 10-{si}\n    jakhu {mostrar}.", "4") == [[(4, N)]]


def test_r2_verificar_solo_sube_el_nombrado():
    programa = (
        PEDIR
        + '"¿m?" {preguntar}.\nsutiru {respuesta} {guardar}.\n'
        + "jakhu (jakhu < suti) {verificar}.\njakhu suti {mostrar}."
    )
    assert salidas(programa, "1", "5") == [[(1, T), (5, N)]]


def test_r2_guardar_de_nuevo_quita_la_verificacion():
    programa = PEDIR + "jakhu (jakhu < 10) {verificar}.\n" + PEDIR + "jakhu {vez}\n    1 {mostrar}."
    assert error(programa, "1", "2").codigo is C.PROCEDENCIA_INSUFICIENTE


def test_r2_la_verificacion_debe_hablar_del_nombre():
    assert error(PEDIR + "jakhu (1 < 2) {verificar}.", "4").codigo is C.VERIFICACION_SIN_NOMBRE


def test_r3_repetir_exige_un_dato_testimonial():
    repetir = "jakhu {vez}\n    1 {mostrar}."
    e = error(PEDIR + repetir, "3")
    assert (e.codigo, e.datos) == (
        C.PROCEDENCIA_INSUFICIENTE,
        {"procedencia": N, "nombre": "jakhu"},
    )
    assert len(salidas(PEDIR + "jakhu (jakhu < 10) {verificar}.\n" + repetir, "3")) == 3
    assert len(salidas("3 {vez}\n    1 {mostrar}.")) == 3
    assert error(f"{DADO} {{vez}}\n    1 {{mostrar}}.").datos["procedencia"] == S


def test_r4_mostrar_acepta_todo_y_conserva_la_marca():
    programa = PEDIR + f'"hola" jakhu {DADO} {{mostrar}}.'
    assert salidas(programa, "4", sortear=lambda a, b: a) == [[("hola", T), (4, N), (1, S)]]


def test_r5_guardar_dentro_de_una_condicion_no_contamina():
    programa = PEDIR + "jakhu < 10-{si}\n    sutiru 1 {guardar}.\nsuti {mostrar}."
    assert salidas(programa, "4") == [[(1, T)]]


def test_r6_el_azar_es_supuesto_y_respeta_sus_limites():
    for _ in range(50):
        [[(n, procedencia)]] = salidas(f"{DADO} {{mostrar}}.")
        assert 1 <= n <= 6 and procedencia == S
    assert error("(6-ta 1-ru {azar}) {mostrar}.").codigo is C.RANGO_AZAR_INVALIDO


def test_una_respuesta_se_lee_como_numero_si_se_puede():
    assert salidas(PEDIR + "jakhu {mostrar}.", " 4 ") == [[(4, N)]]
    assert salidas(PEDIR + "jakhu {mostrar}.", "tunka payani") == [[(12, N)]]
    assert salidas(PEDIR + "jakhu {mostrar}.", " Ana ") == [[("Ana", N)]]
    assert salidas(PEDIR + "jakhu {mostrar}.", "") == [[("", N)]]


def test_si_no():
    programa = PEDIR + '(jakhu < 10)-{si}\n    "sí" {mostrar}.\n{si_no}\n    "no" {mostrar}.'
    assert salidas(programa, "4") == [[("sí", T)]]
    assert salidas(programa, "40") == [[("no", T)]]


def test_comparar():
    for condicion, vale in [("1 < 2", 1), ("2 < 1", 0), ("2 > 1", 1), ("1 = 1", 1), ("1 = 2", 0)]:
        assert len(salidas(condicion + "-{si}\n    1 {mostrar}.")) == vale
    assert len(salidas('"a" = "a"-{si}\n    1 {mostrar}.')) == 1


def test_errores_al_ejecutar():
    assert error("jakhu {mostrar}.").datos == {"nombre": "jakhu"}
    assert error('"a" + 1 {mostrar}.').datos == {"op": "+", "izq": "texto", "der": "número"}
    assert error('"a" < "b"-{si}\n    1 {mostrar}.').codigo is C.TIPO_INCOMPATIBLE
    assert error('"a" = 1-{si}\n    1 {mostrar}.').codigo is C.TIPO_INCOMPATIBLE
    assert error('"a" {vez}\n    1 {mostrar}.').codigo is C.TIPO_INCOMPATIBLE
    assert error("(-1) {vez}\n    1 {mostrar}.").codigo is C.REPETICION_NEGATIVA


def test_numeros_fuera_de_rango():
    assert salidas(f"{MAX_ENTERO} {{mostrar}}.") == [[(MAX_ENTERO, T)]]
    for plantilla in (f"{MAX_ENTERO} + 1", f"{MAX_ENTERO} × {MAX_ENTERO}", "9" * 9_000):
        assert error(plantilla + " {mostrar}.").codigo is C.DESBORDE_ENTERO
    assert error(PEDIR, "9" * 9_000).codigo is C.DESBORDE_ENTERO


def test_ningun_programa_corre_para_siempre():
    anidado = "".join("    " * n + "1000 {vez}\n" for n in range(3)) + "    " * 3 + "1 {mostrar}."
    assert error(anidado, max_pasos=500).codigo is C.PRESUPUESTO_AGOTADO
    assert error("5000 {vez}\n    0 {vez}\n        1 {mostrar}.").codigo is C.PRESUPUESTO_AGOTADO


def test_cada_paso_muestra_lo_guardado_hasta_ahi():
    texto = con_palabras("jakhuru 5 {guardar}.\njakhu {mostrar}.")
    pasos = [e for e in ejecutar(leer(texto)) if isinstance(e, Paso)]
    assert [texto[p.inicio : p.fin].split()[0] for p in pasos] == ["jakhuru", "jakhu"]
    assert [sorted(p.entorno) for p in pasos] == [[], ["jakhu"]]


def test_leer_nunca_lanza_otra_cosa():
    """Trozos al azar: o es un programa, o es un error que señala un lugar del texto."""
    azar = random.Random(2027)
    trozos = [
        *(con_palabras(f"{{{p}}}") for p in ("mostrar", "preguntar", "guardar", "verificar")),
        *(con_palabras(f"{{{p}}}") for p in ("azar", "respuesta", "vez", "si_no")),
        *("jakhu", "jakhuru", "jakhu-ru", "maya", "tunka", "payani", "utanaka", "kuna", "kunasa"),
        *(con_palabras("-{si}"), "12", "3.5", '"hola"', '"', "“", "@", "⟨", "-", "--", "ñ", "'"),
        *("+", "×", "(", ")", "<", "=", ".", ",", "\n", "\n    ", "\n        ", "\t", " "),
    ]
    validos = 0
    for _ in range(5_000):
        texto = azar.choice(["", " "]).join(azar.choices(trozos, k=azar.randint(1, 12)))
        try:
            leer(texto)
            validos += 1
        except FalloAru as e:
            assert 0 <= e.inicio <= e.fin <= len(texto), (texto, e.codigo)
        else:
            _, e = correr_texto(texto, *["4"] * 12, max_pasos=200)
            assert e is None or 0 <= e.inicio <= e.fin <= len(texto)
    assert validos > 50


def test_r2_solo_la_palabra_de_verificar_produce_una_verificacion():
    """Si un «si…» se leyera como verificar, subiría datos que nadie comprobó."""
    azar = random.Random(7)
    vistos = {Si: 0, Verificar: 0, Repetir: 0}

    def bloque(nivel):
        sangria, lineas = "    " * nivel, []
        for _ in range(azar.randint(1, 3)):
            tipo = azar.choice([None, Si, Verificar, Repetir] if nivel < 3 else [None])
            if tipo is None:
                lineas.append(sangria + "jakhu {mostrar}.")
                continue
            vistos[tipo] += 1
            lineas.append(
                sangria
                + {
                    Si: "(jakhu < 10)-{si}",
                    Verificar: "jakhu (jakhu > 1) {verificar}.",
                    Repetir: "2 {vez}",
                }[tipo]
            )
            lineas += bloque(nivel + 1)
            if tipo is not Repetir and azar.random() < 0.5:
                lineas += [sangria + "{si_no}", *bloque(nivel + 1)]
        return lineas

    def contar(instrucciones):
        for i in instrucciones:
            if type(i) in encontrados:
                encontrados[type(i)] += 1
            for hijo in ("entonces", "si_no", "cuerpo"):
                contar(getattr(i, hijo, []))
            if isinstance(i, Si | Verificar):
                assert isinstance(i.condicion, Comparacion)

    encontrados = dict.fromkeys(vistos, 0)
    for _ in range(300):
        contar(arbol("\n".join(bloque(0))))
    assert encontrados == vistos
    assert min(vistos.values()) > 50
