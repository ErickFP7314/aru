"""Ejecuta un programa paso a paso, sobre la biblioteca `procedencia`.

`ejecutar` es un generador: avisa cada paso, cada salida y cada pregunta. Quien lo usa contesta las
preguntas con `send(texto)`. No lee ni escribe nada por su cuenta.
"""

import random
import unicodedata
from collections.abc import Callable, Generator, Mapping
from dataclasses import dataclass, field

from procedencia import (
    Dato,
    Procedencia,
    ProcedenciaInsuficiente,
    VerificacionFallida,
    contado,
    supuesto,
    vivido,
)

from . import arbol
from .datos import DATOS
from .errores import Codigo, FalloAru
from .numerales import leer_numero

MAX_ENTERO = 2**53 - 1
"""El mismo tope que Taypi, para que los dos den el mismo resultado."""

Valor = Dato[int] | Dato[str]
_VEZ = DATOS.palabras["vez"].forma
SorteoEntre = Callable[[int, int], int]


@dataclass(frozen=True, slots=True)
class Paso:
    """Va a ejecutarse la instrucción que ocupa ese lugar del texto."""

    inicio: int
    fin: int
    entorno: Mapping[str, Valor]


@dataclass(frozen=True, slots=True)
class Salida:
    datos: tuple[Valor, ...]


@dataclass(frozen=True, slots=True)
class Pregunta:
    texto: str


Evento = Paso | Salida | Pregunta
Corrida = Generator[Evento, str | None, None]


def ejecutar(
    programa: list[arbol.Instruccion],
    *,
    sortear: SorteoEntre = random.randint,
    max_pasos: int = 10_000,
) -> Corrida:
    """Lanza `FalloAru` si el programa falla."""
    yield from _Maquina(sortear, max_pasos).bloque(programa)


@dataclass(slots=True)
class _Maquina:
    sortear: SorteoEntre
    max_pasos: int
    pasos: int = 0
    entorno: dict[str, Valor] = field(default_factory=dict)

    def _contar(self, i: arbol.Instruccion) -> None:
        self.pasos += 1
        if self.pasos > self.max_pasos:
            raise FalloAru(Codigo.PRESUPUESTO_AGOTADO, i.inicio, i.fin, maximo=self.max_pasos)

    def bloque(self, cuerpo: list[arbol.Instruccion]) -> Corrida:
        for i in cuerpo:
            self._contar(i)
            yield Paso(i.inicio, i.fin, dict(self.entorno))
            yield from self._instruccion(i)

    def _instruccion(self, i: arbol.Instruccion) -> Corrida:
        match i:
            case arbol.Mostrar():  # R4: acepta todo y conserva la marca
                yield Salida(tuple([self._valor(x) for x in i.valores]))
            case arbol.Guardar(valor=arbol.Preguntar() as p):
                # NFC: dos textos que se ven iguales tienen que ser iguales.
                respuesta = unicodedata.normalize("NFC", (yield Pregunta(p.pregunta)) or "")
                n = leer_numero(respuesta)
                self.entorno[i.nombre] = (
                    contado(respuesta.strip()) if n is None else contado(_en_rango(n, p))
                )
            case arbol.Guardar():
                self.entorno[i.nombre] = self._valor(i.valor)
            case arbol.Si():  # R2 y R5: no sube ni contamina nada
                yield from self.bloque(i.entonces if self._cumple(i.condicion) else i.si_no)
            case arbol.Verificar():
                yield from self.bloque(self._verificar(i))
            case arbol.Repetir():
                for _ in range(self._veces(i)):
                    self._contar(i)  # un cuerpo vacío también gasta
                    yield from self.bloque(i.cuerpo)

    def _verificar(self, i: arbol.Verificar) -> list[arbol.Instruccion]:
        """R2: la única forma de subir. Solo sube el nombre verificado."""
        actual = self._nombre(i.nombre, i)
        if not menciona(i.condicion, i.nombre):
            raise FalloAru(Codigo.VERIFICACION_SIN_NOMBRE, i.inicio, i.fin, nombre=i.nombre)
        cumple = self._cumple(i.condicion)
        try:
            self.entorno[i.nombre] = actual.verificar(lambda _: cumple)
        except VerificacionFallida:
            return i.si_no
        return i.entonces

    def _veces(self, i: arbol.Repetir) -> int:
        """R3: repetir exige un dato testimonial."""
        veces = self._valor(i.veces)
        if not isinstance(veces.valor, int):
            raise FalloAru(
                Codigo.TIPO_INCOMPATIBLE, i.inicio, i.fin, op=_VEZ, izq="texto", der="número"
            )
        try:
            n = veces.exigir(Procedencia.TESTIMONIAL)
        except ProcedenciaInsuficiente:
            x = i.veces
            raise FalloAru(
                Codigo.PROCEDENCIA_INSUFICIENTE,
                i.inicio,
                i.fin,
                procedencia=veces.procedencia.value,
                nombre=x.nombre if isinstance(x, arbol.Nombre) else "",
            ) from None
        assert isinstance(n, int)
        if n < 0:
            raise FalloAru(Codigo.REPETICION_NEGATIVA, i.inicio, i.fin, veces=n)
        return n

    def _cumple(self, c: arbol.Comparacion) -> bool:
        a, b = self._valor(c.izq), self._valor(c.der)
        if type(a.valor) is not type(b.valor) or (c.op != "=" and isinstance(a.valor, str)):
            raise _incompatibles(c, a, b)
        return bool(a == b if c.op == "=" else a < b if c.op == "<" else a > b)

    def _nombre(self, nombre: str, donde: arbol.Nombre | arbol.Verificar) -> Valor:
        if nombre not in self.entorno:
            raise FalloAru(Codigo.NOMBRE_DESCONOCIDO, donde.inicio, donde.fin, nombre=nombre)
        return self.entorno[nombre]

    def _valor(self, x: arbol.Expresion) -> Valor:
        match x:
            case arbol.Literal(valor=str(texto)):
                return vivido(texto)
            case arbol.Literal(valor=int(n)):
                return vivido(_en_rango(n, x))
            case arbol.Nombre():
                return self._nombre(x.nombre, x)
            case arbol.Operacion():
                return self._operar(x)
            case arbol.Azar():
                return self._azar(x)
        raise AssertionError(x)

    def _operar(self, x: arbol.Operacion) -> Dato[int]:
        """R1: la biblioteca baja el resultado al dato más débil."""
        a, b = self._valor(x.izq), self._valor(x.der)
        if not isinstance(a.valor, int) or not isinstance(b.valor, int):
            raise _incompatibles(x, a, b)
        r: Dato[int] = a + b if x.op == "+" else a - b if x.op == "-" else a * b
        _en_rango(r.valor, x)
        return r

    def _azar(self, x: arbol.Azar) -> Dato[int]:
        """R6: lo que sale al azar es supuesto."""
        a, b = self._valor(x.desde), self._valor(x.hasta)
        if not isinstance(a.valor, int) or not isinstance(b.valor, int):
            raise _incompatibles(x, a, b)
        if a.valor > b.valor:
            raise FalloAru(
                Codigo.RANGO_AZAR_INVALIDO, x.inicio, x.fin, desde=a.valor, hasta=b.valor
            )
        return supuesto(self.sortear(a.valor, b.valor))


def _en_rango(n: int, donde: arbol.Expresion) -> int:
    if abs(n) > MAX_ENTERO:
        raise FalloAru(Codigo.DESBORDE_ENTERO, donde.inicio, donde.fin, maximo=MAX_ENTERO)
    return n


def menciona(x: arbol.Expresion | arbol.Comparacion, nombre: str) -> bool:
    match x:
        case arbol.Nombre():
            return x.nombre == nombre
        case arbol.Operacion() | arbol.Comparacion():
            return menciona(x.izq, nombre) or menciona(x.der, nombre)
        case arbol.Azar():
            return menciona(x.desde, nombre) or menciona(x.hasta, nombre)
    return False


def _incompatibles(
    x: arbol.Comparacion | arbol.Operacion | arbol.Azar, a: Valor, b: Valor
) -> FalloAru:
    def tipo(d: Valor) -> str:
        return "número" if isinstance(d.valor, int) else "texto"

    op = "azar" if isinstance(x, arbol.Azar) else x.op
    return FalloAru(Codigo.TIPO_INCOMPATIBLE, x.inicio, x.fin, op=op, izq=tipo(a), der=tipo(b))
