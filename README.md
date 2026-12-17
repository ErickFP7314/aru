# Aru

*[Short version in English](README.en.md)*

Un lenguaje de programación que piensa con la gramática del aymara. *Aru* significa "lengua, palabra".

No es Python con las palabras traducidas. En aymara, el verbo obliga a decir si quien habla vivió lo que
cuenta o se enteró de otro modo. En Aru, **cada dato recuerda cómo se supo**, y el lenguaje no te deja
confiar en uno que nadie comprobó.

**Estado: versión de prueba.** Funciona, pero ninguna palabra aymara está revisada por hablantes todavía.

## Un programa

```aru
"¿Cuántas veces?" jiskt'aña.
jakhuru jaysawi imaña.
jakhu (jakhu < 10) uñakipaña.
    jakhu kuti
        "jallalla" uñacht'ayaña.
jan ukhamächixa
    "Ese número no sirve." uñacht'ayaña.
```

Si respondes 2, muestra:

```
jallalla
jallalla
```

| Línea | Qué dice |
|---|---|
| 1 | Pregunta cuántas veces. *Jiskt'aña* es "preguntar", y la acción va al final. |
| 2 | Guarda la respuesta en *jakhu*, "número". El sufijo *-ru* es "a, hacia": marca el destino. |
| 3 | Comprueba que *jakhu* sea menor que 10. Desde aquí es un dato comprobado. |
| 4 y 5 | Lo repite esa cantidad de veces. *Kuti* es "vez". |
| 6 y 7 | "Si no es así", avisa. |

Si te saltas la comprobación, Aru se detiene y lo explica:

```aru
"¿Cuántas veces?" jiskt'aña.
jaysawi kuti
    "jallalla" uñacht'ayaña.
```

Si respondes 2, se detiene:

```
Línea 2: Este número lo dijo alguien de afuera y nadie lo comprobó. Usa uñakipaña antes de repetir.
```

## Probarlo

Todavía no está en PyPI. Necesitas [uv](https://docs.astral.sh/uv/):

```bash
git clone https://github.com/ErickFP7314/aru
cd aru
uv run aru ejemplos/contar.aru             # ejecuta
uv run aru ejemplos/contar.aru --traza     # muestra cada paso y cómo se supo cada dato
uv run aru revisar ejemplos/condicion.aru  # avisa de los errores sin ejecutar
uv run aru glosar ejemplos/contar.aru      # explica cada palabra, con libro y página
```

Para aprender paso a paso: la [guía](docs/guia.md). Hay más programas en [`ejemplos/`](ejemplos/).

## En el editor

La [extensión para VS Code](editor/vscode/) subraya un dato que nadie comprobó antes de que ejecutes el
programa, muestra al final de la línea cómo se supo cada dato y explica cada palabra al pasar el cursor.

![Un programa en Aru dentro de VS Code. «jakhu kuti» está subrayado en rojo y la línea 3 termina con la marca «dato recibido».](docs/editor.png)

## La misma idea en Python

Aru está construido sobre una biblioteca pequeña, `procedencia`, que puedes usar sin saber nada de aymara:

```python
from procedencia import contado

veces = contado(input("¿Cuántas veces? ")).aplicar(int)

for _ in range(veces):  # ProcedenciaInsuficiente: nadie lo comprobó
    print("jallalla")

veces = veces.verificar(lambda n: 0 < n < 10)

for _ in range(veces):  # ahora sí
    print("jallalla")
```

| Nivel | Cómo se crea | Qué es |
|---|---|---|
| testimonial | `vivido(x)`, o un valor común | lo escribió, calculó o verificó el programa |
| no testimonial | `contado(x)` | llegó de afuera |
| supuesto | `supuesto(x)` | azar, valor por defecto, estimación |

- **Mezclar baja.** `vivido(2) + contado(3)` es no testimonial.
- **Solo verificar sube.** Un `if` común no cambia nada.
- **`range()`, `int()` y los índices exigen un dato testimonial.**
- **Mostrar conserva la marca.** `print(contado(5))` escribe `5 [no testimonial]`.
- **`@exige()`** protege tus funciones: rechaza lo que nadie verificó.

Un ejemplo con un error real, cobrar el precio que mandó el navegador:
[`ejemplos/python/tienda.py`](ejemplos/python/tienda.py).

`dato.valor` entrega el valor sin marca. Es una salida de emergencia, y por eso queda a la vista en el
código.

## Sobre el aymara

- Quien programa esto no habla aymara. Cada palabra lleva el libro y la página de donde sale: están en
  [`src/aru/datos/`](src/aru/datos/), y una prueba falla si alguna no tiene fuente.
- Donde no encontramos una palabra publicada, el programa muestra un hueco, como `⟨azar⟩`. No inventamos.
- Que el aymara marque la fuente de lo dicho es un hecho documentado (Hardman y otros 1973). Usarlo para
  programar es una propuesta nuestra.
- **Si hablas aymara y algo suena mal,
  [cuéntanos](https://github.com/ErickFP7314/aru/issues/new?template=palabra.yml).** Es la ayuda que más
  necesitamos, y no hace falta programar. Corregir una palabra es cambiar una línea de datos.

El razonamiento completo está en [`docs/diseno.md`](docs/diseno.md).

## Trabajos parecidos

- El [modo *taint* de Perl](https://perldoc.perl.org/perlsec) marca lo que llega de afuera y exige limpiarlo.
- [`LiteralString`](https://peps.python.org/pep-0675/), de Python, separa el texto escrito en el programa del
  resto.
- [A Taint Mode for Python via a Library](https://research.chalmers.se/en/publication/?id=216267) lo hace como
  biblioteca.

Aru suma un nivel para lo supuesto, un lenguaje entero construido alrededor de la idea y una lengua que ya la
llevaba en su gramática.

## Contribuir

Lee [`CONTRIBUTING.md`](CONTRIBUTING.md). Para programar:

```bash
git config core.hooksPath .githooks     # una vez: verifica antes de cada commit
./verificar.sh                          # formato, estilo, tipos y pruebas
uv run python scripts/mutantes.py       # mete errores a propósito y exige que las pruebas los atrapen
```

## Licencia

Código: Apache-2.0. Datos de la lengua (`src/aru/datos/`): CC BY-SA 4.0.
