"""La orden `aru`.

aru programa.aru            ejecuta
aru programa.aru --traza    ejecuta y muestra cada paso
aru revisar programa.aru    avisa de los errores sin ejecutar
aru glosar programa.aru     explica cada palabra y dice de dónde salió
"""

import argparse
import io
import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from .editor import informe
from .errores import FalloAru
from .glosa import glosar
from .interprete import Paso, Pregunta, Salida, ejecutar
from .mensajes import escribir_dato, explicar
from .parser import leer
from .revision import revisar

ORDENES = ("ejecutar", "revisar", "glosar")


def principal(argv: Sequence[str] | None = None) -> int:
    try:
        codigo = _principal(argv)
        sys.stdout.flush()
        return codigo
    except BrokenPipeError:
        # Quien leía la salida se fue, como en `aru programa.aru | head`. No es un error.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0


def _principal(argv: Sequence[str] | None) -> int:
    for flujo in (sys.stdout, sys.stderr):
        if isinstance(flujo, io.TextIOWrapper):
            flujo.reconfigure(encoding="utf-8")
    if isinstance(sys.stdin, io.TextIOWrapper) and not sys.stdin.isatty():
        sys.stdin.reconfigure(encoding="utf-8")  # por una tubería, Windows usaría otra
    argumentos = list(sys.argv[1:] if argv is None else argv)
    if argumentos and argumentos[0] not in (*ORDENES, "-h", "--help"):
        argumentos.insert(0, "ejecutar")
    opciones = _opciones().parse_args(argumentos)
    try:
        texto = _leer_archivo(opciones.archivo)
    except OSError:
        return _avisar(f"No encuentro el archivo {opciones.archivo}, o no puedo leerlo.", 2)
    except UnicodeDecodeError:
        return _avisar(f"{opciones.archivo} no es un texto en UTF-8.", 2)
    try:
        if opciones.orden == "glosar":
            _glosar(texto)
        elif opciones.orden == "revisar":
            return _revisar(texto, opciones.json)
        else:
            _ejecutar(texto, opciones.traza)
    except FalloAru as e:
        return _avisar(_senalar(texto, e), 1)
    except UnicodeDecodeError:
        return _avisar("\nLa respuesta no es un texto en UTF-8.", 1)
    except EOFError:
        return _avisar("\nEl programa se quedó esperando una respuesta.", 1)
    except KeyboardInterrupt:
        return _avisar("\nDetenido.", 130)
    return 0


def _opciones() -> argparse.ArgumentParser:
    principal = argparse.ArgumentParser(
        prog="aru", description="Ejecuta y explica programas escritos en Aru."
    )
    ordenes = principal.add_subparsers(dest="orden", required=True)
    correr = ordenes.add_parser("ejecutar", help="ejecuta un programa (es lo normal)")
    correr.add_argument("--traza", action="store_true", help="muestra cada paso y lo guardado")
    revision = ordenes.add_parser("revisar", help="avisa de los errores sin ejecutar")
    revision.add_argument("--json", action="store_true", help="salida para un editor")
    glosa = ordenes.add_parser("glosar", help="explica cada palabra y de qué libro salió")
    for orden in (correr, revision, glosa):
        orden.add_argument("archivo", type=Path, help="un archivo .aru, o - para la entrada")
    return principal


def _leer_archivo(archivo: Path) -> str:
    if str(archivo) == "-":
        return sys.stdin.buffer.read().decode("utf-8-sig")
    return archivo.read_text("utf-8-sig")


def _avisar(mensaje: str, codigo: int) -> int:
    sys.stdout.flush()  # que el aviso salga después de lo ya mostrado
    print(mensaje, file=sys.stderr)
    return codigo


def _ejecutar(texto: str, traza: bool) -> None:
    corrida = ejecutar(leer(texto))
    respuesta: str | None = None
    while True:
        try:
            evento = corrida.send(respuesta)
        except StopIteration:
            return
        respuesta = None
        match evento:
            case Salida():
                print(*map(escribir_dato, evento.datos))
            case Pregunta():
                respuesta = input(f"{evento.texto} ")
            case Paso() if traza:
                guardado = [
                    f"{nombre} = {escribir_dato(dato)}"
                    for nombre, dato in evento.entorno.items()
                    if not nombre.startswith("⟨")
                ]
                print(f"{linea_de(texto, evento.inicio):3} │ {_linea(texto, evento.inicio)}")
                if guardado:
                    print("    │   " + ", ".join(guardado))


def _revisar(texto: str, en_json: bool) -> int:
    if en_json:
        print(json.dumps(informe(texto), ensure_ascii=False))
        return 0
    try:
        avisos = revisar(leer(texto)).avisos
    except FalloAru as e:
        print(_senalar(texto, e))
        return 1
    for a in avisos:
        print(_senalar(texto, a.fallo, "" if a.seguro else ", según lo que pase antes"))
    if not avisos:
        print("Sin avisos.")
    return int(any(a.seguro for a in avisos))


def _glosar(texto: str) -> None:
    anterior = 0
    for g in glosar(texto):
        numero = linea_de(texto, g.inicio)
        if numero != anterior:
            print(f"{numero:3} │ {_linea(texto, g.inicio)}")
            anterior = numero
        partes = " + ".join(f"{p.forma} ({p.glosa})" if p.glosa else p.forma for p in g.partes)
        fuentes = "; ".join(dict.fromkeys(p.fuente for p in g.partes if p.fuente))
        print(f"    │   {partes}" + (f"  [{fuentes}]" if fuentes else ""))


def linea_de(texto: str, posicion: int) -> int:
    """El número de línea, desde uno."""
    return texto.count("\n", 0, posicion) + 1


def _linea(texto: str, posicion: int) -> str:
    return texto[texto.rfind("\n", 0, posicion) + 1 :].split("\n", 1)[0].strip()


def _senalar(texto: str, e: FalloAru, cuando: str = "") -> str:
    """El mensaje, la línea y una marca debajo del lugar exacto."""
    comienzo = texto.rfind("\n", 0, e.inicio) + 1
    linea = texto[comienzo:].split("\n", 1)[0].rstrip()
    sangria = len(linea) - len(linea.lstrip())
    columna = max(e.inicio - comienzo - sangria, 0)
    ancho = max(min(e.fin, comienzo + len(linea)) - e.inicio, 1)
    return (
        f"Línea {linea_de(texto, e.inicio)}{cuando}: {explicar(e)}\n"
        f"    {linea.lstrip()}\n    {' ' * columna}{'^' * ancho}"
    )
