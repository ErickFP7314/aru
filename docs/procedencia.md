# `procedencia` en código de verdad

La biblioteca no sabe nada de aymara. Sirve en cualquier programa de Python que reciba datos de afuera. Los
ejemplos de esta página se ejecutan en las pruebas.

## El patrón

1. **Marca al entrar.** Todo lo que llega de una persona, un archivo o la red pasa por `contado()`.
2. **Calcula normal.** La duda se contagia sola.
3. **Exige al salir.** Lo que cobra, borra, envía o guarda lleva `@exige()`.
4. **Verifica en medio, a propósito.** Es el único modo de pasar de 1 a 3.

```python
>>> from procedencia import contado, exige, supuesto, vivido
>>> @exige()
... def borrar(carpeta):
...     return f"borrada {carpeta}"
>>> pedido = contado("/")
>>> borrar(pedido)
Traceback (most recent call last):
    ...
procedencia._dato.ProcedenciaInsuficiente: carpeta es no testimonial y aquí hace falta uno testimonial: compruébalo antes con .verificar(condición)
>>> PERMITIDAS = {"borradores", "papelera"}
>>> borrar(contado("papelera").verificar(PERMITIDAS.__contains__))
'borrada papelera'

```

El error aparece donde se **usa** el dato, con el nombre del parámetro. Nadie tuvo que acordarse de revisar: lo
que hay que recordar es marcar la entrada, y eso ocurre en pocos lugares.

## El tercer nivel: lo supuesto

Un valor por defecto no es mentira de nadie, pero tampoco lo comprobó nadie. Al mezclarlo, se nota:

```python
>>> precio = vivido(100)
>>> descuento = supuesto(0.1)  # nadie confirmó todavía el de este cliente
>>> total = precio * (1 - descuento)
>>> print(f"Total: {total:.2f}")
Total: 90.00 [supuesto]

```

Sirve igual para estimaciones, promedios con datos que faltan o lo que responde un modelo de IA.

## Recetas

**Convertir.** `aplicar` cambia el valor y conserva la marca. Si la función falla, falla como siempre. En cambio
`int(dato)` exige que esté verificado, porque devuelve un número sin marca.

```python
>>> contado(" 42 ").aplicar(str.strip).aplicar(int) + 1
Dato(valor=43, procedencia=<Procedencia.NO_TESTIMONIAL: 'no_testimonial'>)

```

**Armar textos.** Con `+`, la marca se conserva. Con un f-string se pierde, porque lo que sale es un texto común:

```python
>>> "/tmp/" + contado("informe")
Dato(valor='/tmp/informe', procedencia=<Procedencia.NO_TESTIMONIAL: 'no_testimonial'>)
>>> f"/tmp/{contado('informe')}"
'/tmp/informe [no testimonial]'

```

Desde Python 3.14 hay plantillas `t"…"`, que todavía recuerdan sus partes. `texto()` las arma sin perder nada:

```python
from procedencia import contado, texto

carpeta = texto(t"/tmp/{contado('informe')}/copia")  # no testimonial
```

**Verificar y avisar.** `VerificacionFallida` es un `ValueError`.

```python
>>> try:
...     contado(500).verificar(lambda n: 1 <= n <= 100)
... except ValueError as e:
...     print(e)
500 no cumple la condición

```

**Aceptar algo menos que testimonial.** Una función que solo muestra puede pedir menos:

```python
>>> from procedencia import Procedencia
>>> @exige(Procedencia.NO_TESTIMONIAL)
... def publicar(texto):
...     return texto
>>> publicar(contado("hola"))
'hola'

```

**Salir de la biblioteca.** `dato.valor` entrega el valor desnudo. Búscalo en tu código con `grep "\.valor"`:
cada aparición es un lugar donde alguien decidió confiar.

## Qué no protege

- **No decide si tu condición es buena.** `verificar(lambda x: True)` sube cualquier cosa. La biblioteca
  obliga a comprobar, no a comprobar bien.
- **Solo conoce lo que marcaste.** Un dato que entra sin `contado()` cuenta como propio del programa.
- **Un `if` pierde la pista.** Si guardas `"sí"` o `"no"` según un dato recibido, ese texto sale sin marca. Es una
  decisión, no un descuido: seguir también las decisiones marcaría casi todo.
- **Un f-string, `str()` o `%` pierden la pista.** El resultado lleva la marca escrita, pero es un texto común y
  `@exige()` lo acepta. Usa `+` o `texto()`.
- **`and`, `or`, `not` y `a < b < c` también pierden la pista**, porque Python decide ahí mismo. Para juntar dos
  comparaciones sin perderla usa `&` y `|`, con paréntesis: `(a < b) & (b < c)`.
- **Lo que está dentro de una lista o un diccionario** sigue marcado, pero `@exige()` no entra a buscarlo.
- **No reemplaza las defensas de siempre.** Para SQL, consultas con parámetros. Para HTML, plantillas que
  escapan.
- **`.valor` está abierto.** Es una ayuda para quien quiere hacerlo bien, no una barrera contra quien no.

## Cuánto cuesta

Cada operación crea un objeto. Medido en una laptop con Python 3.13:

| Operación | Sin marca | Con marca |
|---|---|---|
| sumar | 0,01 µs | 1 µs |
| llamar a una función | 0,02 µs | 3,5 µs con `@exige()` |

No se nota al procesar un formulario. No la uses dentro de un cálculo con millones de números: verifica antes de
entrar y trabaja con `.valor`.

## Parecidos y diferencias

- **`typing.LiteralString`** ([PEP 675](https://peps.python.org/pep-0675/)) separa el texto escrito en el
  programa del resto. No cuesta nada al ejecutar, pero solo cubre textos y necesita un revisor de tipos.
- **El modo *taint* de Perl** ([perlsec](https://perldoc.perl.org/perlsec)) hace algo parecido dentro del
  intérprete, sin que haya que marcar la entrada.
- **"Parsear, no validar"**: convertir la entrada en un tipo propio (`Edad`, `Correo`) es más fuerte cuando el
  dato tiene una forma clara. Se llevan bien: verifica y construye tu tipo.

Lo que agrega `procedencia` es el nivel de lo supuesto y una pregunta que el aymara hace siempre: *¿esto lo
viste o te lo contaron?*
