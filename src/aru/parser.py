"""Arma el programa a partir de las piezas. Cada oración termina en lo que hace."""

from collections.abc import Sequence
from dataclasses import replace
from itertools import pairwise

from . import arbol
from .datos import DATOS
from .errores import Codigo, FalloAru
from .expresiones import MAX_ANIDADO, cierre, con_caso, condicion, es_simbolo, nombre, valores
from .lexer import Pieza, separar
from .morfologia import analizar, unir
from .numerales import es_numeral
from .ortografia import sugerir

_WA = DATOS.sufijos["afirmacion"].formas
_SA = DATOS.sufijos["pregunta"]
_RU = DATOS.sufijos["destino"].forma
_MARCA = sorted(DATOS.sufijos["condicion"].formas, key=len, reverse=True)
_VEZ = DATOS.palabras["vez"].formas
_SI_NO = [f.split() for f in DATOS.palabras["si_no"].formas]
_INTERROGATIVOS = {f for e in DATOS.interrogativos.values() for f in e.formas}


def leer(texto: str) -> list[arbol.Instruccion]:
    """El programa listo para ejecutar. Lanza `FalloAru` en el primer error."""
    return _Lector(texto).programa()


class _Lector:
    def __init__(self, texto: str) -> None:
        self.texto = texto
        self.piezas = separar(texto)
        self.i = 0
        self.anidado = 0
        self.ligados: set[str] = set()

    # --- Bloques ---

    def programa(self) -> list[arbol.Instruccion]:
        return self._instrucciones()

    def _tipo(self) -> str:
        return self.piezas[self.i].tipo if self.i < len(self.piezas) else ""

    def _instrucciones(self) -> list[arbol.Instruccion]:
        salida = []
        while self._tipo() not in ("", "cierra"):
            if self._tipo() == "abre":
                p = self.piezas[self.i]
                raise FalloAru(Codigo.SANGRIA_INESPERADA, p.inicio, p.fin)
            salida.append(self._instruccion(self._oracion()))
        return salida

    def _oracion(self) -> list[Pieza]:
        desde = self.i
        while self.piezas[self.i].tipo != "fin":
            self.i += 1
        self.i += 1
        oracion = self.piezas[desde : self.i - 1]
        return oracion[next((i for i, p in enumerate(oracion) if p.tipo != "coma"), 0) :]

    def _bloque(self, encabezado: Sequence[Pieza], obligatorio: bool) -> list[arbol.Instruccion]:
        if self._tipo() != "abre":
            if obligatorio:
                raise FalloAru(Codigo.BLOQUE_VACIO, encabezado[0].inicio, encabezado[-1].fin)
            return []
        self.anidado += 1
        if self.anidado > MAX_ANIDADO:
            p = self.piezas[self.i]
            raise FalloAru(Codigo.DEMASIADO_ANIDADO, p.inicio, p.fin)
        self.i += 1
        cuerpo = self._instrucciones()
        self.i += 1  # "cierra"
        self.anidado -= 1
        return cuerpo

    def _si_no(self) -> list[arbol.Instruccion]:
        """El bloque «si no», si la oración siguiente es esa."""
        antes = self.i
        if self._tipo() in ("", "abre", "cierra"):
            return []
        oracion = self._oracion()
        if not _es_si_no(oracion):
            self.i = antes
            return []
        return self._bloque(oracion, obligatorio=True)

    # --- Oraciones ---

    def _instruccion(self, o: list[Pieza]) -> arbol.Instruccion:
        inicio, fin, ultima = o[0].inicio, o[-1].fin, o[-1]
        if _es_si_no(o):
            raise FalloAru(Codigo.SI_NO_SUELTO, inicio, fin)
        self._revisar_plural(o)
        accion = _accion(ultima)
        resto = o[:-1]
        if accion != "preguntar":
            self._revisar_orden(resto)
        if accion == "mostrar":
            return arbol.Mostrar(inicio, fin, self._mostrar(resto, ultima))
        if accion == "guardar":
            return arbol.Guardar(inicio, fin, *self._guardar(resto, ultima))
        if accion == "preguntar":
            pregunta = arbol.Preguntar(inicio, fin, self._pregunta(resto, ultima))
            return arbol.Guardar(inicio, fin, arbol.RESPUESTA, pregunta)
        if accion == "verificar":
            quien, comparacion = self._verificar(resto, ultima)
            entonces = self._bloque(o, obligatorio=False)
            return arbol.Verificar(inicio, fin, quien, comparacion, entonces, self._si_no())
        if ultima.tipo == "palabra" and ultima.texto in _VEZ:
            veces = self._un_valor(resto, ultima)
            return arbol.Repetir(inicio, fin, veces, self._bloque(o, obligatorio=True))
        sin_marca = None if ultima.texto in self.ligados else _quitar_marca(o)
        if sin_marca is not None:
            comparacion = condicion(sin_marca, self.ligados, ultima)
            entonces = self._bloque(o, obligatorio=True)
            return arbol.Si(inicio, fin, comparacion, entonces, self._si_no())
        raise self._sin_accion(o)

    def _sin_accion(self, o: Sequence[Pieza]) -> FalloAru:
        ultima = o[-1]
        if len(o) > 2 and o[0].tipo == "palabra" and es_simbolo(o[1], "="):
            valor = self.texto[o[2].inicio : ultima.fin]
            if not (es_numeral(o[0].texto) or DATOS.buscar(o[0].texto)):
                return FalloAru(
                    Codigo.FALTA_ACCION,
                    o[0].inicio,
                    ultima.fin,
                    motivo="igual",
                    destino=unir(o[0].texto, _RU),
                    valor=valor,
                )
        conocida = ultima.texto in self.ligados or DATOS.buscar(ultima.texto)
        if ultima.tipo != "palabra" or conocida or es_numeral(ultima.texto):
            return FalloAru(Codigo.FALTA_ACCION, ultima.inicio, ultima.fin)
        datos = {"palabra": ultima.texto}
        for e in DATOS.acciones.values():
            if e.forma and ultima.texto == e.glosa:
                datos |= {"sugerencia": e.forma, "motivo": "castellano"}
                return FalloAru(Codigo.ACCION_DESCONOCIDA, ultima.inicio, ultima.fin, **datos)
        candidatas = [f for e in DATOS.acciones.values() for f in e.formas]
        if parecida := sugerir(ultima.texto, [*candidatas, *_VEZ]):
            datos |= {"sugerencia": parecida[0], "motivo": parecida[1]}
        return FalloAru(Codigo.ACCION_DESCONOCIDA, ultima.inicio, ultima.fin, **datos)

    def _revisar_orden(self, resto: Sequence[Pieza]) -> None:
        """Lo que hace la oración va al final: nada que abra un bloque o actúe puede ir antes."""
        for p in resto:
            if p.tipo != "palabra" or p.texto in self.ligados:
                continue
            if accion := _accion(p):
                forma = DATOS.acciones[accion].forma
                raise FalloAru(Codigo.ACCION_NO_FINAL, p.inicio, p.fin, accion=forma)
            if p.texto in _VEZ or (p.pegada and p.texto in _MARCA):
                raise FalloAru(Codigo.BLOQUE_EN_LINEA, p.inicio, p.fin, palabra=p.texto)

    def _revisar_plural(self, o: Sequence[Pieza]) -> None:
        for numero, p in pairwise(o):
            es_numero = numero.tipo == "cifra" or es_numeral(numero.texto)
            if not es_numero or p.tipo != "palabra" or p.texto in self.ligados:
                continue
            for lectura in analizar(p.texto)[1:]:
                # Con un sufijo de caso no se está contando: es el destino de un dato.
                contado = all(s.clase != "caso" for s in lectura.sufijos)
                if contado and lectura.sufijos[0] is DATOS.sufijos["plural"]:
                    raise FalloAru(
                        Codigo.PLURAL_TRAS_NUMERAL,
                        p.inicio,
                        p.fin,
                        palabra=p.texto,
                        sugerencia=lectura.raiz,
                    )

    def _mostrar(self, resto: list[Pieza], accion: Pieza) -> list[arbol.Expresion]:
        if not resto:
            raise _falta("valor", accion)
        return valores(resto, self.ligados)

    def _un_valor(self, resto: Sequence[Pieza], donde: Pieza) -> arbol.Expresion:
        return _solo_uno(valores(resto, self.ligados), donde)

    def _guardar(self, resto: list[Pieza], accion: Pieza) -> tuple[str, arbol.Expresion]:
        i, raiz = self._destino(resto, accion)
        if DATOS.buscar(raiz) or es_numeral(raiz):
            raise FalloAru(Codigo.NOMBRE_RESERVADO, resto[i].inicio, resto[i].fin, palabra=raiz)
        # Cada lado se lee por su cuenta: al quitar el destino no deben juntarse.
        lados = valores(resto[:i], self.ligados) + valores(resto[i + 1 :], self.ligados)
        valor = _solo_uno(lados, accion)
        self.ligados.add(raiz)
        return raiz, valor

    def _destino(self, resto: list[Pieza], accion: Pieza) -> tuple[int, str]:
        """La palabra con -ru, que dice dónde se guarda."""
        candidatos, nivel = [], 0
        for i, p in enumerate(resto):
            nivel += es_simbolo(p, "(") - es_simbolo(p, ")")
            antes = resto[i - 1] if i else None
            despues = resto[i + 1] if i + 1 < len(resto) else None
            # En `jakhuru -5 imaña` el signo es del 5, salvo que `jakhuru` ya sea un nombre.
            en_cuenta = (
                es_simbolo(antes, *"+-*=<>")
                or es_simbolo(despues, *"+*=<>")
                or (es_simbolo(despues, "-") and p.texto in self.ligados)
            )
            if nivel or p.pegada or en_cuenta:
                continue
            caso = con_caso(p, "destino")
            if caso and caso[0]:
                candidatos.append((i, caso[0].texto))
        if len(candidatos) > 1:
            candidatos = [(i, r) for i, r in candidatos if resto[i].texto not in self.ligados]
        if len(candidatos) > 1:
            (a, _), (b, _) = candidatos[:2]
            raise FalloAru(
                Codigo.ORACION_AMBIGUA,
                resto[a].inicio,
                resto[b].fin,
                lectura1=resto[a].texto,
                lectura2=resto[b].texto,
            )
        if candidatos:
            return candidatos[0]
        for p in resto:
            base = p.texto.removesuffix(_RU)
            util = base != p.texto and len(base) > 2 and not base.endswith("-")
            if p.tipo == "palabra" and util:
                raise _falta("destino", p, sugerencia=f"{base}-{_RU}")
        raise _falta("destino", accion)

    def _pregunta(self, resto: list[Pieza], accion: Pieza) -> str:
        """Un texto entre comillas, o una frase con un interrogativo que lleva -sa."""
        sin_comas = [p for p in resto if p.tipo != "coma"]
        if len(sin_comas) == 1 and sin_comas[0].tipo == "texto":
            return sin_comas[0].texto
        suelto = None
        for p in resto:
            if p.tipo != "palabra":
                continue
            for lectura in analizar(p.texto):
                if lectura.raiz in _INTERROGATIVOS and lectura.sufijos == (_SA,):
                    inicio = resto[0].inicio
                    while inicio and self.texto[inicio - 1] in "¿¡ ":
                        inicio -= 1
                    return self.texto[inicio : accion.inicio].strip(" ,")
            if p.texto in _INTERROGATIVOS:
                suelto = p
        if suelto:
            raise FalloAru(
                Codigo.INTERROGATIVO_SIN_SA,
                suelto.inicio,
                suelto.fin,
                palabra=suelto.texto,
                sugerencia=suelto.texto + _SA.forma,
            )
        raise _falta("pregunta", accion)

    def _verificar(self, resto: list[Pieza], accion: Pieza) -> tuple[str, arbol.Comparacion]:
        sueltas: list[Pieza] = []
        grupos: list[list[Pieza]] = []
        i = 0
        while i < len(resto):
            if es_simbolo(resto[i], "("):
                fin = cierre(resto, i)
                grupos.append(resto[i : fin + 1])
                i = fin
            elif resto[i].tipo != "coma":
                sueltas.append(resto[i])
            i += 1
        if not grupos:
            raise _falta("condición", accion)
        if not sueltas or sueltas[0].tipo != "palabra":
            raise _falta("nombre", accion)
        for sobra in (*sueltas[1:], *(g[0] for g in grupos[1:])):
            raise FalloAru(Codigo.ARGUMENTO_SOBRANTE, sobra.inicio, sobra.fin)
        quien = nombre(sueltas[0], self.ligados)
        return quien.nombre, condicion(grupos[0], self.ligados, accion)


def _solo_uno(todos: list[arbol.Expresion], donde: Pieza) -> arbol.Expresion:
    if not todos:
        raise _falta("valor", donde)
    if len(todos) > 1:
        raise FalloAru(Codigo.ARGUMENTO_SOBRANTE, todos[1].inicio, todos[1].fin)
    return todos[0]


def _falta(que: str, donde: Pieza, **datos: str) -> FalloAru:
    return FalloAru(Codigo.FALTA_ARGUMENTO, donde.inicio, donde.fin, falta=que, **datos)


def _accion(p: Pieza) -> str:
    """El id de la acción que nombra la palabra, con o sin -wa; "" si no es una acción."""
    if p.tipo != "palabra":
        return ""
    for sufijo in ("", *_WA):
        base = p.texto.removesuffix(sufijo).removesuffix("-") if sufijo else p.texto
        entrada = DATOS.buscar(base)
        if entrada and entrada.id.startswith("acciones."):
            return entrada.id.removeprefix("acciones.")
    return ""


def _es_si_no(o: Sequence[Pieza]) -> bool:
    return [p.texto for p in o if p.tipo == "palabra"] in _SI_NO and len(o) == len(_SI_NO[0])


def _quitar_marca(o: list[Pieza]) -> list[Pieza] | None:
    """La oración sin la marca de «si…», o `None` si no la lleva."""
    ultima = o[-1]
    if ultima.tipo != "palabra":
        return None
    if ultima.texto in _MARCA:
        return o[:-1]
    for marca in _MARCA:
        base = ultima.texto.removesuffix(marca).removesuffix("-")
        if ultima.texto.endswith(marca) and base:
            fin = ultima.fin - len(ultima.texto) + len(base)
            return [*o[:-1], replace(ultima, texto=base, fin=fin)]
    return None
