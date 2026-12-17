"""Fallos que encontró una revisión independiente el 2026-12-17. Cada uno tuvo su programa."""

import io

import pytest
from ayuda import PALABRAS, arbol, con_palabras, correr, falla
from test_editor import aplicar, primer_arreglo
from test_oraciones import una

from aru.cli import principal
from aru.editor import informe
from aru.errores import Codigo as C
from aru.lexer import separar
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
        assert (e.codigo, e.datos["palabra"]) == (C.PALABRA_PEGADA, "jakhu")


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
