# Aru

*Aru* significa "lengua, palabra" en aymara. Este proyecto busca un lenguaje de programación que piense
con la gramática del aymara, en vez de traducirle las palabras a Python.

**Estado: en construcción.** Hoy funciona la biblioteca `procedencia`. El lenguaje viene después.

## La idea

En aymara, el verbo obliga a decir si quien habla vivió lo que cuenta o se enteró de otro modo. Un
programa casi nunca lo hace: un número que escribiste tú y uno que tecleó un desconocido se ven iguales.

```python
from procedencia import contado

veces = contado(input("¿Cuántas veces? ")).aplicar(int)

for _ in range(veces):  # ProcedenciaInsuficiente: este dato es no testimonial
    print("jallalla")
```

Antes de usarlo hay que comprobarlo, a propósito y a la vista:

```python
veces = veces.verificar(lambda n: 0 < n < 10)

for _ in range(veces):  # ahora sí
    print("jallalla")
```

## La biblioteca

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

`dato.valor` entrega el valor sin marca. Es una salida de emergencia, y por eso queda escrita en el código.

## Probarlo

Todavía no está en PyPI. Necesitas [uv](https://docs.astral.sh/uv/):

```bash
git clone https://github.com/ErickFP7314/aru
cd aru
uv run pytest
```

## Sobre el aymara

- Quien programa esto no habla aymara. Cada palabra llevará el libro y la página de donde sale, y
  ninguna se dará por buena hasta que la revise un hablante.
- Que el aymara marque la fuente de lo dicho es un hecho documentado. Usarlo para programar es una
  propuesta nuestra.
- Si hablas aymara y algo suena mal, abre un *issue*: es la ayuda que más necesitamos.

El razonamiento completo está en [`docs/diseno.md`](docs/diseno.md).

## Licencia

Código: Apache-2.0. Datos de la lengua (`src/aru/datos/`): CC BY-SA 4.0.
