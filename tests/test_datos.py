"""Toda palabra aymara del lenguaje tiene una fuente."""

import re
from pathlib import Path

import pytest

from aru.datos import DATOS, Cita, DatosInvalidos, cargar

CARPETA = Path(__file__).parent.parent / "src" / "aru" / "datos"


def test_cada_forma_tiene_fuente_y_cada_hueco_una_nota():
    for entrada in DATOS.entradas():
        if entrada.forma:
            assert entrada.fuentes, entrada.id
        else:
            assert entrada.nota, entrada.id


def test_todo_nace_sin_revisar():
    assert {e.estado for e in DATOS.entradas()} == {"sin_revisar"}


def test_las_palabras_de_la_version_0_1():
    """El único lugar del código donde las acciones se escriben en aymara."""
    assert {k: e.forma for k, e in DATOS.acciones.items()} == {
        "mostrar": "uñacht'ayaña",
        "preguntar": "jiskt'aña",
        "guardar": "imaña",
        "verificar": "uñakipaña",
        "azar": "",
    }
    assert DATOS.palabras["respuesta"].forma == "jaysawi"
    assert DATOS.palabras["vez"].forma == "kuti"
    assert DATOS.palabras["si_no"].forma == "jan ukhamächix"
    assert DATOS.sufijos["condicion"].forma == "chixa"


def test_una_cita_se_lee_y_se_escribe():
    cita = DATOS.acciones["mostrar"].fuentes[0]
    assert cita == Cita("laime-2020", "p.251")
    assert DATOS.describir(cita) == "Laime, Lucero y Arteaga 2020, p.251"


def test_ninguna_palabra_aymara_en_el_codigo():
    formas = {f for e in DATOS.entradas() for f in e.formas if len(f) > 4}
    for archivo in CARPETA.parent.glob("*.py"):
        codigo = re.sub(r'""".*?"""|#[^\n]*', "", archivo.read_text("utf-8"), flags=re.S)
        for forma in formas:
            assert forma not in codigo, f"{archivo.name}: {forma}"


def copiar(destino, archivo, viejo, nuevo):
    for f in CARPETA.glob("*.toml"):
        texto = f.read_text("utf-8")
        if f.name == archivo:
            assert viejo in texto
            texto = texto.replace(viejo, nuevo, 1)
        (destino / f.name).write_text(texto, "utf-8")


@pytest.mark.parametrize(
    ("archivo", "viejo", "nuevo", "problema"),
    [
        ("lexico.toml", 'fuentes = ["laime-2020 p.460"]', "fuentes = []", "sin fuente"),
        ("lexico.toml", "laime-2020 p.460", "nadie p.1", "obra desconocida: nadie"),
        ("lexico.toml", 'nota = "No encontramos', 'otra = "No encontramos', "hueco sin nota"),
        ("lexico.toml", 'forma = "jaysawi"', 'forma = "kuti"', "forma repetida: kuti"),
        ("sufijos.toml", 'clase = "caso"', 'clase = "raro"', "clase desconocida: raro"),
    ],
)
def test_los_datos_malos_se_rechazan(tmp_path, archivo, viejo, nuevo, problema):
    copiar(tmp_path, archivo, viejo, nuevo)
    with pytest.raises(DatosInvalidos, match=problema):
        cargar(tmp_path)


def test_una_entrada_revisada_exige_revisor_y_fecha(tmp_path):
    copiar(
        tmp_path, "lexico.toml", 'glosa = "respuesta"', 'glosa = "respuesta"\nestado = "revisado"'
    )
    with pytest.raises(DatosInvalidos, match="revisado sin revisor ni fecha"):
        cargar(tmp_path)
