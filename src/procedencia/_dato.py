"""Datos que recuerdan cómo se supieron.

La idea viene del aymara, cuyo verbo obliga a decir si quien habla vivió lo que cuenta o se
enteró de otro modo (Hardman y otros 1973, p. 37 del PDF). Es una analogía de diseño: la lengua
no contiene un lenguaje de programación.
"""

from __future__ import annotations

import functools
import inspect
import operator
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from typing import Any, Generic, ParamSpec, TypeVar

T = TypeVar("T")
U = TypeVar("U")
P = ParamSpec("P")


class Procedencia(Enum):
    """Cómo se supo un dato, del nivel más fuerte al más débil."""

    TESTIMONIAL = "testimonial"
    """Lo escribió el programa, lo calculó solo con datos propios o lo verificó."""

    NO_TESTIMONIAL = "no_testimonial"
    """Llegó de afuera: lo que escribe una persona, un archivo, la red."""

    SUPUESTO = "supuesto"
    """Nadie lo sabe: azar, valores por defecto, estimaciones."""

    def al_menos(self, minimo: Procedencia) -> bool:
        return _NIVEL[self] <= _NIVEL[minimo]

    @property
    def nombre(self) -> str:
        return self.value.replace("_", " ")


_NIVEL = {p: i for i, p in enumerate(Procedencia)}


def mas_debil(*procedencias: Procedencia) -> Procedencia:
    """La procedencia de un resultado es la del dato menos seguro con que se calculó."""
    return max(procedencias, key=_NIVEL.__getitem__)


class ErrorDeProcedencia(ValueError):
    """Base de los errores de esta biblioteca."""


class ProcedenciaInsuficiente(ErrorDeProcedencia):
    """Se usó un dato sin verificar donde hace falta uno testimonial."""


class VerificacionFallida(ErrorDeProcedencia):
    """El dato no cumplió la condición con que se quiso verificar."""


def _operacion(f: Callable[[Any, Any], Any], invertida: bool = False) -> Callable[..., Any]:
    def metodo(self: Dato[Any], otro: object) -> Dato[Any]:
        otro_valor, otra = _abrir(otro)
        a, b = (otro_valor, self.valor) if invertida else (self.valor, otro_valor)
        return Dato(f(a, b), mas_debil(self.procedencia, otra))

    return metodo


def _abrir(x: object) -> tuple[Any, Procedencia]:
    """Un valor común está escrito en el programa: cuenta como testimonial."""
    if isinstance(x, Dato):
        return x.valor, x.procedencia
    return x, Procedencia.TESTIMONIAL


@dataclass(frozen=True, slots=True, eq=False)
class Dato(Generic[T]):
    """Un valor junto con la forma en que se supo.

    `dato.valor` lo entrega desnudo: es la salida de emergencia, y queda a la vista en el código.
    """

    valor: T
    procedencia: Procedencia

    __add__ = _operacion(operator.add)
    __radd__ = _operacion(operator.add, invertida=True)
    __sub__ = _operacion(operator.sub)
    __rsub__ = _operacion(operator.sub, invertida=True)
    __mul__ = _operacion(operator.mul)
    __rmul__ = _operacion(operator.mul, invertida=True)
    __truediv__ = _operacion(operator.truediv)
    __rtruediv__ = _operacion(operator.truediv, invertida=True)
    __floordiv__ = _operacion(operator.floordiv)
    __rfloordiv__ = _operacion(operator.floordiv, invertida=True)
    __mod__ = _operacion(operator.mod)
    __rmod__ = _operacion(operator.mod, invertida=True)
    __pow__ = _operacion(operator.pow)
    __rpow__ = _operacion(operator.pow, invertida=True)
    __and__ = _operacion(operator.and_)
    __rand__ = _operacion(operator.and_, invertida=True)
    __or__ = _operacion(operator.or_)
    __ror__ = _operacion(operator.or_, invertida=True)
    __lt__ = _operacion(operator.lt)
    __le__ = _operacion(operator.le)
    __gt__ = _operacion(operator.gt)
    __ge__ = _operacion(operator.ge)
    __eq__ = _operacion(operator.eq)
    __ne__ = _operacion(operator.ne)

    # `==` devuelve un Dato, no un bool: no puede ser clave de un diccionario.
    __hash__ = None  # type: ignore[assignment]

    def __bool__(self) -> bool:
        # Decidir no exige certeza: una condición común no sube ni rechaza nada.
        return bool(self.valor)

    def __index__(self) -> int:
        # Python llama aquí desde range() y los índices: ahí sí hace falta certeza.
        return operator.index(self.exigir(Procedencia.TESTIMONIAL))  # type: ignore[arg-type]

    def __int__(self) -> int:
        return int(self.exigir(Procedencia.TESTIMONIAL))  # type: ignore[call-overload, no-any-return]

    def __float__(self) -> float:
        return float(self.exigir(Procedencia.TESTIMONIAL))  # type: ignore[arg-type]

    def __round__(self, decimales: int | None = None) -> Dato[Any]:
        return self.aplicar(lambda v: round(v, decimales))  # type: ignore[call-overload]

    def __neg__(self) -> Dato[Any]:
        return self.aplicar(operator.neg)  # type: ignore[arg-type]

    def __abs__(self) -> Dato[Any]:
        return self.aplicar(abs)  # type: ignore[arg-type]

    def __str__(self) -> str:
        return format(self)

    def __format__(self, formato: str) -> str:
        """El formato se aplica al valor. Si no es testimonial, la marca queda a la vista."""
        texto = format(self.valor, formato)
        if self.procedencia is Procedencia.TESTIMONIAL:
            return texto
        return f"{texto} [{self.procedencia.nombre}]"

    def aplicar(self, f: Callable[[T], U]) -> Dato[U]:
        """Transforma el valor y conserva cómo se supo.

        Si `f` devuelve otro dato, el resultado es tan seguro como el más débil de los dos.
        """
        valor, otra = _abrir(f(self.valor))
        return Dato(valor, mas_debil(self.procedencia, otra))

    def verificar(self, condicion: Callable[[T], object]) -> Dato[T]:
        """La única forma de subir a testimonial: comprobarlo a propósito."""
        if not condicion(self.valor):
            raise VerificacionFallida(f"{self.valor!r} no cumple la condición")
        return Dato(self.valor, Procedencia.TESTIMONIAL)

    def exigir(self, minimo: Procedencia, nombre: str = "este dato") -> T:
        """Entrega el valor si su procedencia alcanza; si no, explica qué falta."""
        if not self.procedencia.al_menos(minimo):
            raise ProcedenciaInsuficiente(
                f"{nombre} es {self.procedencia.nombre} y aquí hace falta uno {minimo.nombre}: "
                "compruébalo antes con .verificar(condición)"
            )
        return self.valor


def vivido(x: T | Dato[T]) -> Dato[T]:
    """Un dato propio del programa. Envolver uno ajeno no lo fortalece."""
    return _envolver(x, Procedencia.TESTIMONIAL)


def contado(x: T | Dato[T]) -> Dato[T]:
    """Un dato que llegó de afuera."""
    return _envolver(x, Procedencia.NO_TESTIMONIAL)


def supuesto(x: T | Dato[T]) -> Dato[T]:
    """Un dato que nadie comprobó: azar, valor por defecto, estimación."""
    return _envolver(x, Procedencia.SUPUESTO)


def texto(plantilla: Any) -> Dato[str]:
    """Arma un texto desde una plantilla `t"…"` sin perder cómo se supo lo que lleva adentro.

    Un f-string no sirve: cuando llega aquí ya es un texto común. Las plantillas son de Python 3.14.
    """
    if not hasattr(plantilla, "interpolations"):
        raise TypeError('texto() necesita una plantilla t"…": un f-string ya perdió la marca')
    partes: list[str] = []
    procedencias = [Procedencia.TESTIMONIAL]
    for parte in plantilla:
        if isinstance(parte, str):
            partes.append(parte)
            continue
        valor, procedencia = _abrir(parte.value)
        convertir = {"r": repr, "s": str, "a": ascii}.get(parte.conversion)
        partes.append(format(convertir(valor) if convertir else valor, parte.format_spec))
        procedencias.append(procedencia)
    return Dato("".join(partes), mas_debil(*procedencias))


def _envolver(x: T | Dato[T], procedencia: Procedencia) -> Dato[T]:
    valor, previa = _abrir(x)
    return Dato(valor, mas_debil(previa, procedencia))


def exige(
    minimo: Procedencia = Procedencia.TESTIMONIAL,
) -> Callable[[Callable[P, U]], Callable[..., U]]:
    """Protege una función: rechaza datos más débiles que `minimo` y entrega valores desnudos."""

    def decorar(f: Callable[P, U]) -> Callable[..., U]:
        firma = inspect.signature(f)

        @functools.wraps(f)
        def envoltura(*args: Any, **kwargs: Any) -> U:
            llamada = firma.bind(*args, **kwargs)
            llamada.apply_defaults()  # un valor por defecto también puede ser supuesto
            for nombre, x in llamada.arguments.items():
                tipo = firma.parameters[nombre].kind
                if tipo is inspect.Parameter.VAR_POSITIONAL:
                    llamada.arguments[nombre] = tuple(_pasar(y, nombre) for y in x)
                elif tipo is inspect.Parameter.VAR_KEYWORD:
                    llamada.arguments[nombre] = {k: _pasar(y, k) for k, y in x.items()}
                else:
                    llamada.arguments[nombre] = _pasar(x, nombre)
            return f(*llamada.args, **llamada.kwargs)

        return envoltura

    def _pasar(x: object, nombre: str) -> Any:
        return x.exigir(minimo, nombre) if isinstance(x, Dato) else x

    return decorar
