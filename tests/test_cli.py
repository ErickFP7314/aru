"""La orden `aru`, como la usa una persona en la terminal."""

import subprocess
import sys
from pathlib import Path

import pytest
from ayuda import PALABRAS

from aru.cli import principal

EJEMPLOS = Path(__file__).parent.parent / "ejemplos"


@pytest.fixture
def aru(monkeypatch, capsys):
    def correr(*args, respuestas=()):
        pendientes = iter(respuestas)

        def entrada(mensaje=""):
            print(mensaje, end="")
            try:
                return next(pendientes)
            except StopIteration:
                raise EOFError from None

        monkeypatch.setattr("builtins.input", entrada)
        codigo = principal([str(a) for a in args])
        salida = capsys.readouterr()
        return codigo, salida.out, salida.err

    return correr


def test_ejecutar(aru):
    assert aru(EJEMPLOS / "nombre.aru", respuestas=["Ana"]) == (
        0,
        "¿Cómo te llamas? ¡Jallalla! Ana [dato recibido]\n",
        "",
    )


def test_un_error_dice_donde_y_que_hacer(aru):
    codigo, salida, error = aru(EJEMPLOS / "condicion.aru", respuestas=["3"])
    assert codigo == 1
    assert salida.endswith("jallalla\n")
    lineas = error.splitlines()
    assert lineas[0].startswith("Línea 6: ") and PALABRAS["verificar"] in lineas[0]
    assert lineas[1:] == ["    jakhu kuti", "    ^^^^^^^^^^"]


def test_el_error_se_ve_antes_de_ejecutar_nada(aru, tmp_path):
    programa = tmp_path / "x.aru"
    programa.write_text(f'"a" {PALABRAS["mostrar"]}.\n"b"\n', "utf-8")
    codigo, salida, error = aru(programa)
    assert (codigo, salida) == (1, "")
    assert error.startswith("Línea 2: ")


def test_traza(aru):
    _, salida, _ = aru(EJEMPLOS / "sumar.aru", "--traza", respuestas=["4"])
    assert "  4 │ jakhu " in salida
    assert "jakhu = 5 [dato recibido]" in salida


def test_glosar(aru):
    codigo, salida, _ = aru("glosar", EJEMPLOS / "sumar.aru")
    assert codigo == 0
    assert "jakhu + ru (a, hacia)" in salida
    assert "Laime, Lucero y Arteaga 2020, p.251" in salida


def test_archivo_que_no_existe_o_no_es_texto(aru, tmp_path):
    codigo, _, error = aru(tmp_path / "nada.aru")
    assert codigo == 2 and "No encuentro" in error
    (tmp_path / "binario.aru").write_bytes(b"\xff\xfe\x00")
    codigo, _, error = aru(tmp_path / "binario.aru")
    assert codigo == 2 and "UTF-8" in error


def test_acepta_la_marca_invisible_del_bloc_de_notas(aru, tmp_path):
    programa = tmp_path / "x.aru"
    programa.write_text(f"5 {PALABRAS['mostrar']}.", "utf-8-sig")
    assert aru(programa)[:2] == (0, "5\n")


def test_cerrar_la_entrada_no_muestra_un_error_de_python(aru):
    codigo, _, error = aru(EJEMPLOS / "nombre.aru")
    assert codigo == 1 and "Traceback" not in error and error


def test_funciona_como_modulo():
    r = subprocess.run(
        [sys.executable, "-m", "aru", EJEMPLOS / "numerales.aru"], capture_output=True, text=True
    )
    assert (r.returncode, r.stdout) == (0, "12\n21\njallalla\njallalla\njallalla\n")
