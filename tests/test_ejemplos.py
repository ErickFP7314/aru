"""Los programas de `ejemplos/` hacen lo que dice su `.json`."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from aru.errores import FalloAru
from aru.interprete import Paso, Pregunta, Salida, ejecutar
from aru.parser import leer

CARPETA = Path(__file__).parent.parent / "ejemplos"
CASOS = [
    pytest.param(p, caso, id=f"{p.stem}-{i}")
    for p in sorted(CARPETA.glob("*.aru"))
    for i, caso in enumerate(json.loads(p.with_suffix(".json").read_text("utf-8"))["casos"])
]


def plano(dato):
    return [dato.valor, dato.procedencia.value]


@pytest.mark.parametrize(("archivo", "caso"), CASOS)
def test_ejemplo(archivo, caso):
    texto = archivo.read_text("utf-8")
    visto = {"lineas": [], "salidas": [], "error": None, "final": {}}
    respuestas = iter(caso["respuestas"])

    def linea(inicio):
        return texto.count("\n", 0, inicio) + 1

    corrida = ejecutar(leer(texto), sortear=lambda a, b: caso["azar"])
    respuesta = None
    try:
        while True:
            evento = corrida.send(respuesta)
            respuesta = None
            match evento:
                case Paso():
                    visto["lineas"].append(linea(evento.inicio))
                    visto["final"] = evento.entorno
                case Salida():
                    visto["salidas"].append([plano(d) for d in evento.datos])
                case Pregunta():
                    respuesta = next(respuestas)
    except StopIteration:
        pass
    except FalloAru as e:
        visto["error"] = [e.codigo.name, linea(e.inicio)]
    visto["final"] = {k: plano(v) for k, v in visto["final"].items() if not k.startswith("⟨")}
    assert visto == {k: caso[k] for k in visto}


def test_hay_ejemplos():
    assert len(CASOS) >= 10


def test_la_tienda_no_cobra_un_precio_que_vino_de_afuera():
    r = subprocess.run(
        [sys.executable, CARPETA / "python" / "tienda.py"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=os.environ | {"PYTHONIOENCODING": "utf-8"},
    )
    rechazo, cobro = r.stdout.splitlines()
    assert rechazo.startswith("No se cobró: total es no testimonial")
    assert cobro == "Cobrado: 36 Bs"
