"""Errores de Aru: un código, el lugar del texto y los datos para explicarlo.

El mensaje que lee la persona está en `datos/mensajes.toml`, no aquí.
"""

from enum import StrEnum, auto


class Codigo(StrEnum):
    # Al leer el texto
    CARACTER_DESCONOCIDO = auto()
    TEXTO_SIN_CERRAR = auto()
    NUMERO_CON_PUNTO = auto()
    COMPARACION_DESCONOCIDA = auto()
    PALABRA_PEGADA = auto()
    SANGRIA_INCONSISTENTE = auto()
    # Al armar las oraciones
    SANGRIA_INESPERADA = auto()
    BLOQUE_VACIO = auto()
    BLOQUE_EN_LINEA = auto()
    SI_NO_SUELTO = auto()
    FALTA_ACCION = auto()
    ACCION_DESCONOCIDA = auto()
    ACCION_NO_FINAL = auto()
    FALTA_ARGUMENTO = auto()
    ARGUMENTO_SOBRANTE = auto()
    SUFIJO_SOBRANTE = auto()
    ORACION_AMBIGUA = auto()
    NOMBRE_RESERVADO = auto()
    NUMERAL_MAL_FORMADO = auto()
    NUMERAL_FUERA_DE_RANGO = auto()
    PLURAL_TRAS_NUMERAL = auto()
    INTERROGATIVO_SIN_SA = auto()
    VERDAD_FUERA_DE_CONDICION = auto()
    CONDICION_SIN_COMPARACION = auto()
    EXPRESION_INCOMPLETA = auto()
    PARENTESIS_SIN_CERRAR = auto()
    DEMASIADO_ANIDADO = auto()
    # Al ejecutar
    PROCEDENCIA_INSUFICIENTE = auto()
    NOMBRE_DESCONOCIDO = auto()
    TIPO_INCOMPATIBLE = auto()
    DESBORDE_ENTERO = auto()
    REPETICION_NEGATIVA = auto()
    PRESUPUESTO_AGOTADO = auto()
    RANGO_AZAR_INVALIDO = auto()
    VERIFICACION_SIN_NOMBRE = auto()


class FalloAru(Exception):
    """Un error en el programa de la persona. `inicio` y `fin` son posiciones del texto original."""

    def __init__(self, codigo: Codigo, inicio: int = 0, fin: int = 0, **datos: str | int) -> None:
        super().__init__(codigo)
        self.codigo = codigo
        self.inicio = inicio
        self.fin = fin
        self.datos = datos
