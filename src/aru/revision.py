"""Revisa un programa sin ejecutarlo: sigue cómo se sabe cada dato por todos los caminos posibles.

De cada nombre se guarda el conjunto de procedencias que podría tener en ese punto. Donde dos
caminos se juntan, los conjuntos se unen.

Un aviso es **seguro** si, cada vez que el programa llega a esa línea, falla. Que llegue o no puede
depender de una condición: eso no se adivina.
"""

from collections.abc import Iterator
from dataclasses import dataclass, field

from procedencia import Procedencia, mas_debil

from . import arbol
from .errores import Codigo, FalloAru
from .interprete import menciona

# `None` quiere decir "quizás este nombre todavía no existe".
Posibles = frozenset[Procedencia | None]
Entorno = dict[str, Posibles]

AUSENTE: Posibles = frozenset({None})
PROPIO: Posibles = frozenset({Procedencia.TESTIMONIAL})
RECIBIDO: Posibles = frozenset({Procedencia.NO_TESTIMONIAL})


@dataclass(frozen=True, slots=True)
class Aviso:
    fallo: FalloAru
    seguro: bool

    @property
    def codigo(self) -> Codigo:
        return self.fallo.codigo

    @property
    def inicio(self) -> int:
        return self.fallo.inicio

    @property
    def fin(self) -> int:
        return self.fallo.fin


@dataclass(frozen=True, slots=True)
class Guardado:
    """Un `imaña` del programa y cómo podría saberse lo que guarda."""

    nombre: str
    inicio: int
    fin: int
    procedencias: frozenset[Procedencia]


@dataclass(frozen=True, slots=True)
class Revision:
    avisos: list[Aviso]
    guardados: list[Guardado]


def revisar(programa: list[arbol.Instruccion]) -> Revision:
    revisor = _Revisor()
    revisor.bloque(programa, {})
    return Revision(
        sorted(revisor.avisos.values(), key=lambda a: (a.inicio, a.fin)),
        sorted(revisor.guardados.values(), key=lambda g: g.inicio),
    )


def _unir(a: Entorno, b: Entorno) -> Entorno:
    return {n: a.get(n, AUSENTE) | b.get(n, AUSENTE) for n in a.keys() | b.keys()}


@dataclass(slots=True)
class _Revisor:
    avisos: dict[tuple[int, int, Codigo], Aviso] = field(default_factory=dict)
    guardados: dict[int, Guardado] = field(default_factory=dict)
    alcanzado: dict[int, Entorno] = field(default_factory=dict)
    """Hasta dónde llegó cada repetición, por su lugar en el texto. Retomarlo evita que las anidadas
    empiecen de cero en cada vuelta de la de afuera, que duplicaría el trabajo por nivel."""

    def _avisar(self, fallo: FalloAru, seguro: bool) -> None:
        self.avisos[fallo.inicio, fallo.fin, fallo.codigo] = Aviso(fallo, seguro)

    def bloque(self, cuerpo: list[arbol.Instruccion], e: Entorno) -> Entorno:
        for i in cuerpo:
            e = self._instruccion(i, e)
        return e

    def _instruccion(self, i: arbol.Instruccion, e: Entorno) -> Entorno:
        match i:
            case arbol.Mostrar():
                for x in i.valores:
                    self._valor(x, e)
                return e
            case arbol.Guardar():
                posibles = self._valor(i.valor, e)
                if i.nombre != arbol.RESPUESTA:
                    claras = frozenset(p for p in posibles if p)
                    self.guardados[i.inicio] = Guardado(i.nombre, i.inicio, i.fin, claras)
                return e | {i.nombre: posibles}
            case arbol.Si():
                self._condicion(i.condicion, e)
                return _unir(self.bloque(i.entonces, dict(e)), self.bloque(i.si_no, dict(e)))
            case arbol.Verificar():
                return self._verificar(i, e)
            case arbol.Repetir():
                return self._repetir(i, e)

    def _verificar(self, i: arbol.Verificar, e: Entorno) -> Entorno:
        self._existe(i.nombre, i, e)
        if not menciona(i.condicion, i.nombre):
            fallo = FalloAru(Codigo.VERIFICACION_SIN_NOMBRE, i.inicio, i.fin, nombre=i.nombre)
            self._avisar(fallo, seguro=True)
        self._condicion(i.condicion, e)
        cumple = self.bloque(i.entonces, e | {i.nombre: PROPIO})
        return _unir(cumple, self.bloque(i.si_no, dict(e)))

    def _repetir(self, i: arbol.Repetir, e: Entorno) -> Entorno:
        # Una vuelta puede cambiar cómo se sabe algo en la siguiente: se sigue hasta que nada
        # cambie. Termina porque los conjuntos solo crecen y son finitos.
        veces = self._valor(i.veces, e)
        debiles = [p for p in veces if p and p is not Procedencia.TESTIMONIAL]
        if debiles:
            fallo = FalloAru(
                Codigo.PROCEDENCIA_INSUFICIENTE,
                i.inicio,
                i.fin,
                procedencia=mas_debil(*debiles).value,
                nombre=i.veces.nombre if isinstance(i.veces, arbol.Nombre) else "",
            )
            self._avisar(fallo, seguro=Procedencia.TESTIMONIAL not in veces)
        if previo := self.alcanzado.get(i.inicio):
            e = _unir(e, previo)
        while (siguiente := _unir(e, self.bloque(i.cuerpo, dict(e)))) != e:
            e = siguiente
        self.alcanzado[i.inicio] = e
        return e

    def _condicion(self, c: arbol.Comparacion, e: Entorno) -> None:
        self._valor(c.izq, e)
        self._valor(c.der, e)

    def _valor(self, x: arbol.Expresion, e: Entorno) -> Posibles:
        match x:
            case arbol.Literal():
                return PROPIO
            case arbol.Preguntar():
                return RECIBIDO
            case arbol.Nombre():
                return self._existe(x.nombre, x, e)
            case arbol.Operacion():
                return _combinar(self._valor(x.izq, e), self._valor(x.der, e))
            case arbol.Azar():
                self._valor(x.desde, e)
                self._valor(x.hasta, e)
                return frozenset({Procedencia.SUPUESTO})

    def _existe(self, nombre: str, donde: arbol.Nombre | arbol.Verificar, e: Entorno) -> Posibles:
        posibles = e.get(nombre, AUSENTE)
        if None in posibles:
            fallo = FalloAru(Codigo.NOMBRE_DESCONOCIDO, donde.inicio, donde.fin, nombre=nombre)
            self._avisar(fallo, seguro=posibles == AUSENTE)
            # Si el programa pasó de aquí, el nombre existía: no se repite el aviso.
            posibles = posibles - AUSENTE or PROPIO
            e[nombre] = posibles
        return posibles


def _combinar(a: Posibles, b: Posibles) -> Posibles:
    return frozenset(_pares(a, b))


def _pares(a: Posibles, b: Posibles) -> Iterator[Procedencia]:
    for x in a:
        for y in b:
            if x and y:
                yield mas_debil(x, y)
