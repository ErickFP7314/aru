"""Fallos que encontró una revisión independiente el 2026-12-17. Cada uno tuvo su programa."""

import io
import subprocess
import sys
import time
import unicodedata

import pytest
from ayuda import PALABRAS, arbol, con_palabras, correr, falla
from test_editor import aplicar, primer_arreglo
from test_oraciones import una

from aru.cli import principal
from aru.editor import informe
from aru.errores import Codigo as C
from aru.glosa import glosar
from aru.lexer import separar
from aru.mensajes import explicar
from aru.revision import revisar
from procedencia import Procedencia, ProcedenciaInsuficiente, contado, supuesto, vivido

N = "no_testimonial"
PEDIR = '"¿n?" {preguntar}.\njakhuru {respuesta} {guardar}.\n'


def primera(plantilla, *respuestas):
    salidas, error = correr(plantilla, *respuestas)
    assert error is None, (error, error.datos)
    return [v for v, _ in salidas[0]]


@pytest.mark.parametrize("resta", ["10-jakhu", "(10)-jakhu", "10 - jakhu", "10 -jakhu", "10−jakhu"])
def test_restar_un_nombre_sin_espacios_es_restar(resta):
    assert primera(f"jakhuru 3 {{guardar}}.\n{resta} {{mostrar}}.") == [7]


def test_un_nombre_pegado_a_un_numero_no_se_lee_como_dos_datos():
    for pegado in ("10jakhu", "(10)jakhu"):
        e = falla(f"jakhuru 3 {{guardar}}.\n{pegado} {{mostrar}}.")
        assert e.codigo is C.DATOS_PEGADOS


def test_guardar_un_negativo_con_el_destino_primero():
    for destino in ("jakhuru", "jakhu-ru"):
        assert una(f"{destino} -5 {{guardar}}.") == ("guardar", "jakhu", -5)
    sugerido = falla("x = -5").datos
    assert una(f"{sugerido['destino']} {sugerido['valor']} {{guardar}}.") == ("guardar", "x", -5)


def test_un_nombre_que_acaba_en_ru_todavia_se_puede_restar():
    programa = "wararuru 9 {guardar}.\njakhuru wararu - 5 {guardar}.\njakhu {mostrar}."
    assert primera(programa) == [4]


def test_el_orden_es_libre_tambien_con_nombres_en_naka():
    esperado = ("guardar", "jakhunaka", 5)
    assert una("jakhunakaru 5 {guardar}.") == esperado
    assert una("5 jakhunakaru {guardar}.") == esperado


def test_un_azar_dentro_de_otro():
    salidas, error = correr("(1-ta (2-ta 6-ru {azar})-ru {azar}) {mostrar}.")
    assert error is None and 1 <= salidas[0][0][0] <= 6


def test_un_limite_repetido_no_se_descarta_en_silencio():
    assert falla("(1-ta 3-ta 6-ru {azar}) {mostrar}.").codigo is C.ARGUMENTO_SOBRANTE


def test_muchas_operaciones_en_varios_niveles_no_agotan_la_pila():
    cuenta = "1"
    for _ in range(6):
        cuenta = f"({cuenta}{' + 1' * 199})"
    assert falla(f"{cuenta} {{mostrar}}.").codigo is C.DEMASIADO_ANIDADO
    azares = "6"
    for _ in range(60):
        azares = f"(1-ta {azares}-ru {{azar}})"
    assert falla(f"{azares} {{mostrar}}.").codigo is C.DEMASIADO_ANIDADO


def test_lo_mas_anidado_que_se_acepta_se_puede_ejecutar():
    cuenta = "1" + " + 1" * 60
    for _ in range(40):
        cuenta = f"({cuenta})"
    bloques = "".join("    " * n + "1 {vez}\n" for n in range(45))
    programa = bloques + "    " * 45 + f"{cuenta} {{mostrar}}."
    assert primera(programa) == [61]
    assert informe(con_palabras(programa))["avisos"] == []


def test_el_signo_menos_tipografico_tambien_separa_un_sufijo():
    assert una("jakhu−ru 5 {guardar}.") == ("guardar", "jakhu", 5)
    assert separar("total−ru")[0].texto == "total-ru"


def test_aplicar_una_funcion_que_devuelve_un_dato_no_esconde_su_procedencia():
    r = vivido(2).aplicar(lambda x: x + contado(3))
    assert (r.valor, r.procedencia) == (5, Procedencia.NO_TESTIMONIAL)
    r = contado(2).aplicar(lambda x: supuesto(x))
    assert (r.valor, r.procedencia) == (2, Procedencia.SUPUESTO)


def test_convertir_un_dato_comprobado():
    assert int(contado("5").verificar(str.isdigit)) == 5
    assert int(vivido(3.7)) == 3
    assert float(vivido(2.5)) == 2.5
    for convertir in (int, float):
        with pytest.raises(ProcedenciaInsuficiente):
            convertir(contado("5"))


def test_redondear_conserva_la_procedencia():
    r = round(contado(2.567), 1)
    assert (r.valor, r.procedencia) == (2.6, Procedencia.NO_TESTIMONIAL)
    assert round(vivido(2.6)).valor == 3


def test_el_arreglo_no_parte_una_repeticion_con_comentarios_al_margen():
    cuerpo = 'jakhu {vez}\n    "a" {mostrar}.\n-- nota\n    "b" {mostrar}.\n"fin" {mostrar}.'
    texto = con_palabras(PEDIR + cuerpo)
    salidas, error = correr_arreglado(texto, "2")
    assert error is None
    assert [s[0][0] for s in salidas] == ["a", "b", "a", "b", "fin"]


def test_el_arreglo_entiende_tabulaciones():
    texto = con_palabras(PEDIR + 'jakhu {vez}\n\t"a" {mostrar}.\n\t"b" {mostrar}.')
    salidas, error = correr_arreglado(texto, "1")
    assert error is None and len(salidas) == 2


def test_sin_arreglo_si_hay_algo_antes_en_la_misma_linea():
    texto = con_palabras(PEDIR.replace("\n", " ") + "jakhu {vez}\n    1 {mostrar}.")
    assert informe(texto)["avisos"] != []
    assert primer_arreglo(texto) is None


def correr_arreglado(texto, *respuestas):
    from ayuda import correr_texto

    return correr_texto(aplicar(texto, primer_arreglo(texto)), *respuestas)


def test_una_respuesta_que_no_es_texto_no_muestra_un_error_de_python(tmp_path, monkeypatch, capsys):
    programa = tmp_path / "x.aru"
    programa.write_text(con_palabras(PEDIR), "utf-8")
    entrada = io.TextIOWrapper(io.BytesIO(b"\xff\xfe\n"), encoding="utf-8")
    monkeypatch.setattr("sys.stdin", entrada)
    assert principal([str(programa)]) == 1
    assert "UTF-8" in capsys.readouterr().err


def test_la_repeticion_sigue_aceptando_el_numero_pegado():
    assert len(arbol(f"3{PALABRAS['vez']}\n    1 {{mostrar}}.")) == 1


# --- Segunda ronda ---


def test_la_coma_separa_siempre():
    assert primera("10, -3 {mostrar}.") == [10, -3]
    assert primera("paya, tunka {mostrar}.") == [2, 10]
    assert primera('"T:", -5 {mostrar}.') == ["T:", -5]


def test_una_coma_no_estorba_en_otros_lugares():
    assert una("jakhuru, 5 {guardar}.") == ("guardar", "jakhu", 5)
    assert una("5, jakhuru {guardar},") == ("guardar", "jakhu", 5)
    assert una('"¿n?", {preguntar}.')[2] == ("?", "¿n?")
    assert primera(PEDIR + "jakhu, (jakhu < 10) {verificar}.\njakhu {mostrar}.", "3") == [3]
    assert 1 <= primera("(1-ta, 6-ru, {azar}) {mostrar}.")[0] <= 6


def test_una_coma_no_junta_lo_que_se_guarda():
    assert falla("jakhuru paya, tunka {guardar}.").codigo is C.ARGUMENTO_SOBRANTE


@pytest.mark.parametrize(
    "condicion", ["!(jakhu = 3)", "jakhu =! 3", "! jakhu = 3", "jakhu = 3!", "¬ jakhu = 3"]
)
def test_una_negacion_que_no_existe_nunca_se_ignora(condicion):
    e = falla(PEDIR + condicion + "-{si}\n    1 {mostrar}.")
    assert e.codigo in (C.CARACTER_DESCONOCIDO, C.COMPARACION_DESCONOCIDA)


@pytest.mark.parametrize("raro", ["10:2", "10 : 2", "5!", "5?", "? 5", "a:b"])
def test_un_signo_fuera_de_lugar_no_se_ignora(raro):
    assert falla(raro + " {mostrar}.").codigo is C.CARACTER_DESCONOCIDO


def test_los_signos_naturales_se_aceptan():
    assert una("¿kunasa? {preguntar}.")[2] == ("?", "¿kunasa?")
    assert len(arbol("¡3 {vez}!\n    1 {mostrar}.")) == 1
    assert len(arbol("3 {vez}:\n    1 {mostrar}.")) == 1
    assert len(arbol("3 {vez}:  -- tres\n    1 {mostrar}.")) == 1


@pytest.mark.parametrize(
    "pegados",
    ["2(3 + 1)", "(3)5", "(3)(5)", "jakhu(3)", '"a"5', '5"a"', "10jakhu", "10s", "10-s", "(1)s"],
)
def test_dos_datos_pegados_nunca_son_dos_datos(pegados):
    antes = "jakhuru 3 {guardar}.\ns-ru 3 {guardar}.\n"
    assert falla(antes + pegados + " {mostrar}.").codigo is C.DATOS_PEGADOS


def test_un_nombre_que_empieza_como_kuti_tampoco_se_pega():
    antes = "kutisa-ru 3 {guardar}.\n"
    assert falla(antes + "10kutisa {mostrar}.").codigo is C.DATOS_PEGADOS


def test_un_nombre_que_acaba_como_la_marca_se_lee_entero():
    antes = "pachix-ru 9 {guardar}.\npa-ru 1 {guardar}.\n"
    cuerpo = "\n    1 {mostrar}."
    assert falla(antes + "5 < pachix" + cuerpo).codigo is C.FALTA_ACCION
    assert primera(antes + "5 < pachix-{si}" + cuerpo) == [1]


def test_el_destino_no_junta_lo_que_tiene_a_los_lados():
    for plantilla in ("5 jakhuru -3 {guardar}.", "paya jakhuru tunka {guardar}."):
        assert falla(plantilla).codigo is C.ARGUMENTO_SOBRANTE


def test_revisar_repeticiones_que_reinician_su_dato():
    lineas = []
    for n in range(30):
        lineas += ["    " * n + f"nombre{n}-ru 1 {{guardar}}.", "    " * n + "2 {vez}"]
    lineas.append("    " * 30 + '"¿n?" {preguntar}.')
    for n in range(29, -1, -1):
        lineas.append("    " * (n + 1) + f"nombre{n}-ru {{respuesta}} {{guardar}}.")
    comienzo = time.perf_counter()
    revisar(arbol("\n".join(lineas)))
    assert time.perf_counter() - comienzo < 5


def test_juntar_comparaciones_conserva_la_procedencia():
    r = (supuesto(1) < vivido(5)) & (vivido(5) < vivido(10))
    assert (r.valor, r.procedencia) == (True, Procedencia.SUPUESTO)
    r = (contado(1) > 5) | (vivido(5) < 10)
    assert (r.valor, r.procedencia) == (True, Procedencia.NO_TESTIMONIAL)


def test_la_glosa_de_una_forma_corta_cita_su_propia_fuente():
    fuentes = {g.palabra: g.partes[0].fuente for g in glosar("mä pä maya")}
    assert "p.147" in fuentes["mä"] and "p.166" in fuentes["pä"]
    assert "p.203" in fuentes["maya"]


def test_dos_textos_que_se_ven_iguales_son_iguales():
    suelta = unicodedata.normalize("NFD", "José")
    programa = '"¿?" {preguntar}.\n{respuesta} = "José"-{si}\n    "igual" {mostrar}.'
    assert primera(programa, suelta) == ["igual"]
    assert primera(f'"{suelta}" = "José"-{{si}}\n    "igual" {{mostrar}}.') == ["igual"]


def test_una_respuesta_por_tuberia_se_lee_en_utf8(tmp_path, monkeypatch, capsys):
    programa = tmp_path / "x.aru"
    programa.write_text(con_palabras(PEDIR + "jakhu {mostrar}."), "utf-8")
    entrada = io.TextIOWrapper(io.BytesIO("Ñañu\n".encode()), encoding="cp1252")
    monkeypatch.setattr("sys.stdin", entrada)
    assert principal([str(programa)]) == 0
    assert "Ñañu [dato recibido]" in capsys.readouterr().out


# --- Tercera ronda ---


@pytest.mark.parametrize("decimal", [".5", ",5", "(.5)", "1 + .5", "3 ,5"])
def test_un_decimal_sin_cero_tampoco_se_lee_como_entero(decimal):
    assert falla(decimal + " {mostrar}.").codigo is C.NUMERO_CON_PUNTO


def test_una_coma_pegada_al_dato_siguiente_si_separa():
    assert primera('"a",5 {mostrar}.') == ["a", 5]


@pytest.mark.parametrize("cuenta", ["jakhu!", "jakhu! + 1", "kimsa!"])
def test_un_factorial_no_se_lee_como_el_numero_solo(cuenta):
    e = falla("jakhuru 3 {guardar}.\n" + cuenta + " {mostrar}.")
    assert e.codigo is C.CARACTER_DESCONOCIDO


def test_exclamar_se_acepta_si_se_abrio_o_si_termina():
    assert una("5 {mostrar}!") == ("mostrar", 5)
    assert una("¡5 {mostrar}!") == ("mostrar", 5)
    assert una("kunasa? {preguntar}.")[2] == ("?", "kunasa?")


def test_cortar_la_salida_no_muestra_un_error_de_python(tmp_path):
    programa = tmp_path / "x.aru"
    # Pocas vueltas y líneas largas: llena la tubería sin acercarse al tope de pasos.
    linea = "x" * 1_000
    programa.write_text(con_palabras(f'1000 {{vez}}\n    "{linea}" {{mostrar}}.'), "utf-8")
    r = subprocess.run(
        f'"{sys.executable}" -m aru "{programa}" | head -1',
        shell=True,
        capture_output=True,
        text=True,
    )
    assert (r.stdout, r.stderr) == (linea + "\n", "")


@pytest.mark.parametrize("control", ["\0", "\x1b[31m", "\a"])
def test_un_texto_no_lleva_signos_invisibles_de_control(control):
    e = falla(f'"a{control}b" {{preguntar}}.')
    assert e.codigo is C.CARACTER_DESCONOCIDO
    assert control[0] not in explicar(e)


def test_un_texto_si_puede_llevar_tabulaciones_y_emojis():
    assert primera('"a\tb 🎲" {mostrar}.') == ["a\tb 🎲"]
