# Diseño de Aru

Estado: en construcción. Última revisión: 2026-12-17.

## Qué es y para quién

Dos piezas en un mismo paquete, `aru-lang`:

1. **`procedencia`**, una biblioteca de Python. Cada dato recuerda cómo se supo. Sirve a cualquiera que
   reciba datos de afuera, sepa o no algo de aymara.
2. **`aru`**, un lenguaje de programación pequeño cuyas reglas salen de la gramática del aymara. Está
   construido sobre la biblioteca.

No es "Python con palabras aymaras". Traducir palabras clave deja intacta la forma de pensar de otro
idioma. Aquí la palabra se arma con raíz y sufijos, la acción va al final y cada dato carga con su
fuente.

## La idea

En aymara, el verbo obliga a decir si quien habla vivió lo que cuenta o se enteró de otro modo
(Hardman y otros 1973, pdf p.37). Un programa tiene el mismo problema: un número escrito en el código y
uno que tecleó un desconocido no merecen la misma confianza.

| Nivel | Qué datos |
|---|---|
| testimonial | lo escrito en el programa, lo calculado solo con eso, lo verificado |
| no testimonial | lo que llega de afuera |
| supuesto | azar, valores por defecto, estimaciones |

Reglas, con el identificador que usan las pruebas:

- **R1.** Un resultado es tan seguro como el más débil de sus datos.
- **R2.** Solo verificar sube de nivel, y solo el dato verificado. Una condición común no sube nada.
- **R3.** Repetir N veces exige que N sea testimonial.
- **R4.** Mostrar acepta cualquier dato y conserva la marca.
- **R5.** Guardar un dato dentro de una condición no lo contamina con la condición. Es una
  simplificación declarada.
- **R6.** El azar produce datos supuestos.

**Hecho y analogía.** Que el aymara marque la fuente del dato es un hecho con fuente. Que eso sirva para
programar es una propuesta de diseño, y quienes hablan aymara tienen la última palabra.

## Opciones consideradas

| Opción | A favor | En contra |
|---|---|---|
| Solo el lenguaje | fiel a la idea | a quien usa Python no le deja nada para llevarse |
| Solo la biblioteca | útil para muchos | el aymara queda como anécdota |
| **Las dos** (elegida) | la biblioteca se usa el mismo día; el lenguaje muestra de dónde salió | más trabajo |

## Decisiones

- **Python 3.11 o superior, sin dependencias.** Los datos de la lengua están en TOML porque Python lo lee
  sin instalar nada.
- **Las palabras son datos.** Cada una lleva obra y página. Cambiar una no toca el código, y una prueba
  falla si alguna no tiene fuente.
- **No se inventa aymara.** Lo que no tiene fuente publicada queda como hueco y se escribe `⟨así⟩`.
- **Ninguna palabra está revisada por hablantes todavía.** Los datos lo dicen con `sin_revisar`.
- **`range(dato)` falla si el dato no se verificó.** Python llama a `__index__` desde `range()`, `int()` y
  los índices: es el lugar natural para la regla R3.
- **`==` devuelve un dato, no un `bool`**, para que la comparación también recuerde su procedencia. Por
  eso un dato no puede ser clave de un diccionario.

- **Avisar antes de ejecutar.** `aru revisar` sigue cada dato por todos los caminos del programa. Distingue la
  línea que falla siempre que se llega a ella de la que falla según lo que pase antes. No dice si el programa
  va a llegar: eso depende de las respuestas. Las pruebas comparan 2.000 programas al azar: todo error de
  procedencia que ocurre fue avisado.

## Forma de un programa

```
"¿Cuántas veces?" jiskt'aña.
jakhuru jaysawi imaña.
jakhu (jakhu < 10) uñakipaña.
    jakhu kuti
        "jallalla" uñacht'ayaña.
jan ukhamächixa
    "Ese número no sirve." uñacht'ayaña.
```

1. Una instrucción es una oración. Termina en punto o en fin de línea.
2. La acción va al final.
3. Los argumentos se marcan por su sufijo: *jakhu-ru* es "hacia *jakhu*". El orden es libre.
4. Un bloque es lo que sigue con sangría.
5. "Si…" es un sufijo al final de la condición. La marca es un dato reemplazable: hoy, *-chixa*.

## Leer sin adivinar

Lo peor que puede hacer un lenguaje es leer en silencio algo que la persona no escribió. Por eso:

- Dos datos van separados por un espacio o una coma. Pegados son un error.
- Un guion une solo un sufijo conocido: `total-ru` es una palabra y `jakhu-suti`, una resta.
- `!`, `:` y los demás signos se aceptan solo donde se escriben al hablar. `!=` y `!(…)` son errores.
- Una prueba arma programas al azar, los escribe de muchas maneras y exige leer siempre lo mismo.

## Fuera de esta versión

Funciones, listas, personas verbales (quién le hace a quién), "hasta que…" y la plantilla completa de
sufijos verbales.

## Parentesco con Taypi

Taypi lleva el mismo paradigma al navegador, en TypeScript. Comparten las reglas R1 a R6, las palabras con
su fuente y los programas de ejemplo con su resultado esperado.
