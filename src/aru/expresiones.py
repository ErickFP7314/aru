"""Valores y condiciones dentro de una oración."""

from collections.abc import Collection, Sequence
from dataclasses import replace
from typing import cast

from . import arbol
from .datos import DATOS, Entrada
from .errores import Codigo, FalloAru
from .lexer import Pieza
from .morfologia import analizar
from .numerales import es_numeral, leer

MAX_ANIDADO = 50
MAX_OPERACIONES = 100
COMPARACIONES = ("=", "<", ">")
MARCA_AZAR = DATOS.acciones["azar"].forma or "⟨azar⟩"


def es_simbolo(p: Pieza | None, *simbolos: str) -> bool:
    return p is not None and p.tipo == "simbolo" and p.texto in simbolos


def grupo(palabra: str) -> str:
    """ "acciones", "palabras"…, o "" si la palabra no es del lenguaje."""
    entrada = DATOS.buscar(palabra)
    return entrada.id.split(".")[0] if entrada else ""


def cierre(piezas: Sequence[Pieza], abre: int) -> int:
    """El índice del paréntesis que cierra al de `abre`."""
    nivel = 0
    for i in range(abre, len(piezas)):
        nivel += es_simbolo(piezas[i], "(") - es_simbolo(piezas[i], ")")
        if nivel == 0:
            return i
    raise FalloAru(Codigo.PARENTESIS_SIN_CERRAR, piezas[abre].inicio, piezas[abre].fin)


def valores(
    piezas: Sequence[Pieza], ligados: Collection[str], padre: "_Lector | None" = None
) -> list[arbol.Expresion]:
    """Todos los valores seguidos de una oración."""
    lector, salida = _Lector(piezas, ligados, padre), []
    while (p := lector.actual) is not None:
        if p.tipo == "coma":
            lector.i += 1
            continue
        previa = piezas[lector.i - 1] if lector.i else None
        pegado = previa is not None and previa.fin == p.inicio and previa.tipo != "coma"
        if pegado and not es_simbolo(p, ")"):
            # `2(3 + 1)` o `10jakhu`: quizás quiso multiplicar. No se adivina.
            raise FalloAru(Codigo.DATOS_PEGADOS, p.inicio, p.fin)
        salida.append(lector.suma())
    return salida


def condicion(piezas: Sequence[Pieza], ligados: Collection[str], donde: Pieza) -> arbol.Comparacion:
    """Una sola comparación, con o sin paréntesis alrededor."""
    for _ in range(MAX_ANIDADO):
        if not (piezas and es_simbolo(piezas[0], "(") and cierre(piezas, 0) == len(piezas) - 1):
            break
        piezas = piezas[1:-1]
    marcas = [i for i in _al_nivel_cero(piezas) if es_simbolo(piezas[i], *COMPARACIONES)]
    if not marcas:
        inicio, fin = (piezas[0].inicio, piezas[-1].fin) if piezas else (donde.inicio, donde.fin)
        raise FalloAru(Codigo.CONDICION_SIN_COMPARACION, inicio, fin)
    if len(marcas) > 1:
        sobra = piezas[marcas[1]]
        raise FalloAru(Codigo.VERDAD_FUERA_DE_CONDICION, sobra.inicio, sobra.fin)
    marca = piezas[marcas[0]]
    izq, der = (
        _uno(lado, ligados, marca) for lado in (piezas[: marcas[0]], piezas[marcas[0] + 1 :])
    )
    op = cast(arbol.Relacion, marca.texto)
    return arbol.Comparacion(izq.inicio, der.fin, op, izq, der)


def _uno(
    piezas: Sequence[Pieza],
    ligados: Collection[str],
    donde: Pieza,
    padre: "_Lector | None" = None,
) -> arbol.Expresion:
    todos = valores(piezas, ligados, padre)
    if not todos:
        raise FalloAru(Codigo.EXPRESION_INCOMPLETA, donde.inicio, donde.fin)
    if len(todos) > 1:
        raise FalloAru(Codigo.ARGUMENTO_SOBRANTE, todos[1].inicio, todos[1].fin)
    return todos[0]


def _al_nivel_cero(piezas: Sequence[Pieza]) -> list[int]:
    nivel, indices = 0, []
    for i, p in enumerate(piezas):
        if nivel == 0:
            indices.append(i)
        nivel += es_simbolo(p, "(") - es_simbolo(p, ")")
    return indices


class _Lector:
    """Descenso recursivo: suma, producto, factor."""

    def __init__(
        self, piezas: Sequence[Pieza], ligados: Collection[str], padre: "_Lector | None" = None
    ) -> None:
        self.piezas = piezas
        self.ligados = ligados
        self.anidado: int = padre.anidado + 1 if padre else 0
        # Se comparte con los paréntesis de adentro: el tope es de toda la cuenta.
        self.gasto: list[int] = padre.gasto if padre else [0]
        self.i = 0

    @property
    def actual(self) -> Pieza | None:
        return self.piezas[self.i] if self.i < len(self.piezas) else None

    def suma(self) -> arbol.Expresion:
        izq = self._producto()
        while (p := self.actual) and es_simbolo(p, "+", "-"):
            izq = self._operar(p, izq, self._producto)
        if (p := self.actual) and es_simbolo(p, *COMPARACIONES):
            raise FalloAru(Codigo.VERDAD_FUERA_DE_CONDICION, p.inicio, p.fin)
        return izq

    def _producto(self) -> arbol.Expresion:
        izq = self._factor()
        while (p := self.actual) and es_simbolo(p, "*"):
            izq = self._operar(p, izq, self._factor)
        return izq

    def _operar(self, p: Pieza, izq: arbol.Expresion, lado: object) -> arbol.Expresion:
        self._gastar(p)
        self.i += 1
        der = self._factor() if lado == self._factor else self._producto()
        op = cast(arbol.Signo, p.texto)
        return arbol.Operacion(izq.inicio, der.fin, op, izq, der)

    def _gastar(self, p: Pieza) -> None:
        self.gasto[0] += 1
        if self.gasto[0] > MAX_OPERACIONES:
            raise FalloAru(Codigo.DEMASIADO_ANIDADO, p.inicio, p.fin)

    def _factor(self) -> arbol.Expresion:
        p = self.actual
        if p is None:
            previa = self.piezas[-1] if self.piezas else Pieza("fin", "", 0, 0)
            raise FalloAru(Codigo.EXPRESION_INCOMPLETA, previa.inicio, previa.fin)
        if p.tipo == "palabra":
            return self._palabra(p)
        self.i += 1
        if p.tipo == "cifra":
            return arbol.Literal(p.inicio, p.fin, p.valor)
        if p.tipo == "texto":
            return arbol.Literal(p.inicio, p.fin, p.texto)
        if p.texto == "-":
            return self._negativo(p)
        if p.texto == "(":
            return self._parentesis(p)
        if p.texto == ")":
            raise FalloAru(Codigo.PARENTESIS_SIN_CERRAR, p.inicio, p.fin)
        raise FalloAru(Codigo.EXPRESION_INCOMPLETA, p.inicio, p.fin)

    def _negativo(self, p: Pieza) -> arbol.Expresion:
        self.anidado += 1
        if self.anidado > MAX_ANIDADO:
            raise FalloAru(Codigo.DEMASIADO_ANIDADO, p.inicio, p.fin)
        x = self._factor()
        self.anidado -= 1
        if isinstance(x, arbol.Literal) and isinstance(x.valor, int):
            return arbol.Literal(p.inicio, x.fin, -x.valor)
        return arbol.Operacion(p.inicio, x.fin, "-", arbol.Literal(p.inicio, p.fin, 0), x)

    def _parentesis(self, abre: Pieza) -> arbol.Expresion:
        if self.anidado >= MAX_ANIDADO:
            raise FalloAru(Codigo.DEMASIADO_ANIDADO, abre.inicio, abre.fin)
        fin = cierre(self.piezas, self.i - 1)
        adentro, cierra = self.piezas[self.i : fin], self.piezas[fin]
        self.i = fin + 1
        if adentro and adentro[-1].texto == MARCA_AZAR:
            return self._azar(adentro[:-1], abre, cierra)
        lector = _Lector(adentro, self.ligados, self)
        if not adentro:
            raise FalloAru(Codigo.EXPRESION_INCOMPLETA, abre.inicio, cierra.fin)
        x = lector.suma()
        if sobra := lector.actual:
            codigo = (
                Codigo.PARENTESIS_SIN_CERRAR
                if es_simbolo(sobra, ")")
                else Codigo.ARGUMENTO_SOBRANTE
            )
            raise FalloAru(codigo, sobra.inicio, sobra.fin)
        return x

    def _azar(self, adentro: Sequence[Pieza], abre: Pieza, cierra: Pieza) -> arbol.Expresion:
        """`(1-ta 6-ru ⟨azar⟩)`: de 1 a 6, en cualquier orden."""
        limites: dict[str, arbol.Expresion] = {}
        tramo: list[Pieza] = []
        nivel = 0
        for p in adentro:
            nivel += es_simbolo(p, "(") - es_simbolo(p, ")")
            caso = None if nivel else con_caso(p, "origen") or con_caso(p, "destino")
            if caso is None:
                tramo.append(p)
                continue
            raiz, sufijo = caso
            if raiz is not None:
                tramo.append(raiz)
            if sufijo.id in limites:
                raise FalloAru(Codigo.ARGUMENTO_SOBRANTE, tramo[0].inicio, p.fin)
            limites[sufijo.id] = _uno(tramo, self.ligados, p, self)
            tramo = []
        for id_, falta in (("sufijos.origen", "desde"), ("sufijos.destino", "hasta")):
            if id_ not in limites:
                raise FalloAru(Codigo.FALTA_ARGUMENTO, abre.inicio, cierra.fin, falta=falta)
        if sobra := [p for p in tramo if p.tipo != "coma"]:
            raise FalloAru(Codigo.ARGUMENTO_SOBRANTE, sobra[0].inicio, sobra[-1].fin)
        return arbol.Azar(
            abre.inicio, cierra.fin, limites["sufijos.origen"], limites["sufijos.destino"]
        )

    def _palabra(self, p: Pieza) -> arbol.Expresion:
        if es_numeral(p.texto):
            return self._numeral()
        self.i += 1
        return nombre(p, self.ligados)

    def _numeral(self) -> arbol.Expresion:
        desde = self.i
        while (p := self.actual) and p.tipo == "palabra" and es_numeral(p.texto):
            self.i += 1
        serie = self.piezas[desde : self.i]
        inicio, fin = serie[0].inicio, serie[-1].fin
        try:
            return arbol.Literal(inicio, fin, leer([p.texto for p in serie]))
        except FalloAru as e:
            raise FalloAru(e.codigo, inicio, fin, **e.datos) from None


def con_caso(p: Pieza, id_: str) -> tuple[Pieza | None, Entrada] | None:
    """Si la palabra lleva solo ese sufijo de caso, la raíz (o `None` si iba pegado) y el sufijo."""
    sufijo = DATOS.sufijos[id_]
    if p.tipo != "palabra":
        return None
    if p.pegada and p.texto in sufijo.formas:
        return None, sufijo
    for lectura in analizar(p.texto):
        if lectura.sufijos == (sufijo,):
            return replace(p, texto=lectura.raiz, fin=p.fin - len(p.texto) + len(lectura.raiz)), (
                sufijo
            )
    return None


def nombre(p: Pieza, ligados: Collection[str]) -> arbol.Nombre:
    """Un nombre de la persona. Lo que no existe lo informa el intérprete, no el lector."""
    if p.texto in ligados:
        return arbol.Nombre(p.inicio, p.fin, p.texto)
    entrada = DATOS.buscar(p.texto)
    if entrada is DATOS.palabras["respuesta"]:
        return arbol.Nombre(p.inicio, p.fin, arbol.RESPUESTA)
    if entrada or es_numeral(p.texto):
        raise FalloAru(Codigo.NOMBRE_RESERVADO, p.inicio, p.fin, palabra=p.texto)
    for lectura in analizar(p.texto)[1:]:
        if lectura.raiz in ligados or grupo(lectura.raiz) == "palabras":
            sufijo = p.texto.removeprefix(lectura.raiz).removeprefix("-")
            raise FalloAru(
                Codigo.SUFIJO_SOBRANTE,
                p.inicio,
                p.fin,
                palabra=p.texto,
                raiz=lectura.raiz,
                sufijo=sufijo,
            )
    return arbol.Nombre(p.inicio, p.fin, p.texto)
