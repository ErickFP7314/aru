"""Las pruebas escriben `{mostrar}` y los datos ponen la palabra: cambiar una no rompe pruebas."""

from aru.datos import DATOS
from aru.errores import FalloAru
from aru.interprete import Pregunta, Salida, ejecutar
from aru.parser import leer

PALABRAS = {
    **{k: e.forma or f"⟨{k}⟩" for k, e in DATOS.acciones.items()},
    **{k: e.forma for k, e in DATOS.palabras.items()},
    "si": DATOS.sufijos["condicion"].forma,
}


def con_palabras(plantilla):
    return plantilla.format(**PALABRAS)


def arbol(plantilla):
    return leer(con_palabras(plantilla))


def falla(plantilla):
    texto = con_palabras(plantilla)
    try:
        leer(texto)
    except FalloAru as e:
        assert 0 <= e.inicio <= e.fin <= len(texto)
        return e
    raise AssertionError(f"debía fallar: {texto}")


def correr(plantilla, *respuestas, **opciones):
    """Ejecuta y devuelve ([(valor, procedencia), ...] por salida, error o None)."""
    return correr_texto(con_palabras(plantilla), *respuestas, **opciones)


def correr_texto(texto, *respuestas, **opciones):
    pendientes, salidas = list(respuestas), []
    maquina = ejecutar(leer(texto), **opciones)
    respuesta = None
    try:
        while True:
            evento = maquina.send(respuesta)
            respuesta = None
            if isinstance(evento, Salida):
                salidas.append([(d.valor, d.procedencia.value) for d in evento.datos])
            elif isinstance(evento, Pregunta):
                respuesta = pendientes.pop(0)
    except StopIteration:
        return salidas, None
    except FalloAru as e:
        return salidas, e
