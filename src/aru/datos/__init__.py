"""Lee las palabras del lenguaje y comprueba que cada una tenga fuente."""

import tomllib
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

CLASES = ("nominal", "caso", "oracional")


class DatosInvalidos(ValueError):
    """Los archivos de datos no cumplen las reglas del proyecto."""


@dataclass(frozen=True, slots=True)
class Cita:
    obra: str
    lugar: str


@dataclass(frozen=True, slots=True)
class Entrada:
    """Una palabra o un sufijo, con sus variantes y de dónde salió."""

    id: str
    forma: str
    glosa: str
    fuentes: tuple[Cita, ...]
    variantes: dict[str, tuple[Cita, ...]]
    reducida: str = ""
    fuentes_reducida: tuple[Cita, ...] = ()
    clase: str = ""
    nota: str = ""
    estado: str = "sin_revisar"

    @property
    def formas(self) -> tuple[str, ...]:
        """Todas las maneras de escribirla; la primera es la principal."""
        return tuple(f for f in (self.forma, self.reducida, *self.variantes) if f)

    def fuentes_de(self, forma: str) -> tuple[Cita, ...]:
        """De dónde salió esa manera de escribirla."""
        if forma == self.reducida:
            return self.fuentes_reducida
        return self.variantes.get(forma, self.fuentes)


@dataclass(frozen=True, slots=True)
class Datos:
    obras: dict[str, dict[str, Any]]
    acciones: dict[str, Entrada]
    palabras: dict[str, Entrada]
    interrogativos: dict[str, Entrada]
    sufijos: dict[str, Entrada]
    unidades: dict[int, Entrada]
    potencias: dict[int, Entrada]
    _por_forma: dict[str, Entrada] = field(default_factory=dict, repr=False)

    def entradas(self) -> Iterator[Entrada]:
        for grupo in (self.acciones, self.palabras, self.interrogativos, self.sufijos):
            yield from grupo.values()
        yield from self.unidades.values()
        yield from self.potencias.values()

    def buscar(self, forma: str) -> Entrada | None:
        """La palabra (no el sufijo) que se escribe así, en cualquiera de sus variantes."""
        return self._por_forma.get(forma)

    def describir(self, cita: Cita) -> str:
        obra = self.obras[cita.obra]
        return f"{obra['autor']} {obra['anio']}, {cita.lugar}"


def cargar(carpeta: Path) -> Datos:
    """Lee los TOML de `carpeta`. Lanza `DatosInvalidos` con todos los problemas juntos."""
    problemas: list[str] = []
    obras = _toml(carpeta, "obras")
    lexico, numerales = _toml(carpeta, "lexico"), _toml(carpeta, "numerales")

    def leer(grupo: str, crudos: dict[str, Any]) -> dict[str, Entrada]:
        return {k: _entrada(f"{grupo}.{k}", v, obras, problemas) for k, v in crudos.items()}

    datos = Datos(
        obras=obras,
        acciones=leer("acciones", lexico["acciones"]),
        palabras=leer("palabras", lexico["palabras"]),
        interrogativos=leer("interrogativos", lexico["interrogativos"]),
        sufijos=leer("sufijos", _toml(carpeta, "sufijos")),
        unidades={int(k): v for k, v in leer("unidades", numerales["unidades"]).items()},
        potencias={int(k): v for k, v in leer("potencias", numerales["potencias"]).items()},
    )
    for e in datos.sufijos.values():
        if e.clase not in CLASES:
            problemas.append(f"{e.id}: clase desconocida: {e.clase}")
    sufijos: set[str] = set()
    for e in datos.entradas():
        vistas = sufijos if e.clase else datos._por_forma
        for forma in e.formas:
            if forma in vistas:
                problemas.append(f"{e.id}: forma repetida: {forma}")
            elif isinstance(vistas, set):
                vistas.add(forma)
            else:
                vistas[forma] = e
    if problemas:
        raise DatosInvalidos("\n".join(problemas))
    return datos


def _toml(carpeta: Path, nombre: str) -> dict[str, Any]:
    return tomllib.loads((carpeta / f"{nombre}.toml").read_text("utf-8"))


def _entrada(ruta: str, x: dict[str, Any], obras: dict[str, Any], problemas: list[str]) -> Entrada:
    def citas(crudas: list[str], forma: str) -> tuple[Cita, ...]:
        if forma and not crudas:
            problemas.append(f"{ruta}: sin fuente: {forma}")
        salida = tuple(Cita(*c.split(" ", 1)) for c in crudas)
        for c in salida:
            if c.obra not in obras:
                problemas.append(f"{ruta}: obra desconocida: {c.obra}")
        return salida

    forma, nota, estado = x["forma"], x.get("nota", ""), x.get("estado", "sin_revisar")
    if not forma and not nota:
        problemas.append(f"{ruta}: hueco sin nota")
    if estado == "revisado" and not (x.get("revisor") and x.get("fecha")):
        problemas.append(f"{ruta}: revisado sin revisor ni fecha")
    reducida = x.get("reducida", {"forma": "", "fuentes": []})
    return Entrada(
        id=ruta,
        forma=forma,
        glosa=x.get("glosa", ruta.rsplit(".", 1)[-1]),
        fuentes=citas(x.get("fuentes", []), forma),
        variantes={v["forma"]: citas(v["fuentes"], v["forma"]) for v in x.get("variantes", [])},
        reducida=reducida["forma"],
        fuentes_reducida=citas(reducida["fuentes"], reducida["forma"]),
        clase=x.get("clase", ""),
        nota=nota,
        estado=estado,
    )


DATOS = cargar(Path(__file__).parent)
