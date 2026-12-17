"""El programa ya leído. Una comparación no es una expresión: no se puede mostrar ni guardar."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal as Uno

Signo = Uno["+", "-", "*"]
Relacion = Uno["=", "<", ">"]

RESPUESTA = "⟨respuesta⟩"
"""Nombre interno de la última respuesta. Nadie puede escribirlo: lleva signos reservados."""


@dataclass(frozen=True, slots=True)
class _Nodo:
    inicio: int
    fin: int


@dataclass(frozen=True, slots=True)
class Literal(_Nodo):
    valor: int | str


@dataclass(frozen=True, slots=True)
class Nombre(_Nodo):
    nombre: str


@dataclass(frozen=True, slots=True)
class Operacion(_Nodo):
    op: Signo
    izq: Expresion
    der: Expresion


@dataclass(frozen=True, slots=True)
class Azar(_Nodo):
    desde: Expresion
    hasta: Expresion


@dataclass(frozen=True, slots=True)
class Preguntar(_Nodo):
    pregunta: str


Expresion = Literal | Nombre | Operacion | Azar | Preguntar


@dataclass(frozen=True, slots=True)
class Comparacion(_Nodo):
    op: Relacion
    izq: Expresion
    der: Expresion


@dataclass(frozen=True, slots=True)
class Mostrar(_Nodo):
    valores: list[Expresion]


@dataclass(frozen=True, slots=True)
class Guardar(_Nodo):
    nombre: str
    valor: Expresion


@dataclass(frozen=True, slots=True)
class Si(_Nodo):
    condicion: Comparacion
    entonces: list[Instruccion]
    si_no: list[Instruccion]


@dataclass(frozen=True, slots=True)
class Verificar(_Nodo):
    nombre: str
    condicion: Comparacion
    entonces: list[Instruccion]
    si_no: list[Instruccion]


@dataclass(frozen=True, slots=True)
class Repetir(_Nodo):
    veces: Expresion
    cuerpo: list[Instruccion]


Instruccion = Mostrar | Guardar | Si | Verificar | Repetir
