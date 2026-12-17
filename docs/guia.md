# Guía de Aru

Para quien nunca vio Aru. No hace falta saber aymara ni programar.

Cada programa de esta guía se ejecuta en las pruebas del proyecto. Lo que ves en «Muestra» es lo que sale de
verdad. Ninguna palabra aymara está revisada por hablantes todavía: todas llevan su libro y página en
[`src/aru/datos/`](../src/aru/datos/).

## 1. Mostrar

```aru
"Hola" uñacht'ayaña.
```

Muestra:

```
Hola
```

*Uñacht'ayaña* es "mostrar". **La acción va siempre al final.** El punto final es opcional: también termina
la oración un fin de línea.

Puedes mostrar varios datos juntos, con o sin comas:

```aru
"Dos más tres es", 2 + 3 uñacht'ayaña.
```

Muestra:

```
Dos más tres es 5
```

Entre dos datos va un espacio o una coma. Si los pegas, como `2(3 + 1)`, Aru no adivina: te pide que los
separes o que escribas `×`. Para mostrar un número negativo después de otro dato usa la coma, porque sin ella es
una resta:

```aru
10, -3 uñacht'ayaña.
10 -3 uñacht'ayaña.
```

Muestra:

```
10 -3
7
```

Lo que sigue a `--` es un comentario: Aru no lo lee.

## 2. Guardar

```aru
jakhuru 5 imaña.
jakhu + 1 uñacht'ayaña.
```

Muestra:

```
6
```

*Imaña* es "guardar". El nombre que lleva *-ru*, "a, hacia", dice **dónde** se guarda. El orden no importa:
`5 jakhuru imaña` es lo mismo.

*Jakhu* significa "número", pero puedes usar el nombre que quieras. Si no termina en vocal, separa el sufijo
con un guion:

```aru
total-ru 10 imaña.
total × 2 uñacht'ayaña.
```

Muestra:

```
20
```

Aru sabe sumar (`+`), restar (`-`) y multiplicar (`×` o `*`), con paréntesis y números enteros.

## 3. Preguntar

```aru
"¿Cómo te llamas?" jiskt'aña.
sutiru jaysawi imaña.
"Hola" suti uñacht'ayaña.
```

Si respondes Ana, muestra:

```
Hola Ana [dato recibido]
```

*Jiskt'aña* es "preguntar" y *jaysawi*, "respuesta". *Suti* es "nombre".

**Fíjate en la marca.** Aru recuerda que "Ana" no lo escribiste tú en el programa: te lo contaron. En aymara
esa diferencia es parte del verbo. Aquí es parte del dato.

| Cómo se supo | Marca al mostrarlo |
|---|---|
| lo escribiste, se calculó solo con eso, o lo comprobaste | ninguna |
| llegó de afuera | `[dato recibido]` |
| salió al azar | `[supuesto]` |

Si mezclas datos, el resultado es tan seguro como el peor de ellos:

```aru
"¿Qué número?" jiskt'aña.
jaysawi + 1 uñacht'ayaña.
```

Si respondes 4, muestra:

```
5 [dato recibido]
```

También puedes responder con un número en aymara, como *tunka payani*. Si la respuesta se puede leer como
número, Aru la guarda como número. Tiene un costo que conocemos: quien responda *Maya* como nombre verá un 1, y
`007` se guarda como 7.

## 4. Decidir

```aru
"¿Qué número?" jiskt'aña.
jakhuru jaysawi imaña.
jakhu < 10-chixa
    "Es menor que diez." uñacht'ayaña.
jan ukhamächixa
    "No es menor que diez." uñacht'ayaña.
```

Si respondes 4, muestra:

```
Es menor que diez.
```

*-chixa* va pegado al final de la condición y aquí hace de "si…". **Es la palabra de la que menos seguros estamos**:
los libros dan varias formas, y esta podría sonar como "ya que…". Si hablas aymara,
[dinos cuál usarías](https://github.com/ErickFP7314/aru/issues/new?template=palabra.yml). *Jan ukhamächixa* es "si no es así". Lo que
se hace en cada caso se escribe abajo, **con cuatro espacios al comienzo**.

Se compara con `=`, `<` y `>`. Una comparación solo sirve para decidir: no se puede mostrar ni guardar.

## 5. Repetir

```aru
3 kuti
    "jallalla" uñacht'ayaña.
```

Muestra:

```
jallalla
jallalla
jallalla
```

*Kuti* es "vez".

## 6. Comprobar

Aquí está la idea de Aru. Este programa pregunta cuántas veces repetir:

```aru
"¿Cuántas veces?" jiskt'aña.
jaysawi kuti
    "jallalla" uñacht'ayaña.
```

Si respondes 3, se detiene:

```
Línea 2: Este número lo dijo alguien de afuera y nadie lo comprobó. Usa uñakipaña antes de repetir.
```

¿Y si alguien responde un millón? Repetir con un dato que nadie comprobó es confiar a ciegas. *Uñakipaña*,
"verificar", es la forma de hacerse cargo:

```aru
"¿Cuántas veces?" jiskt'aña.
jaysawi (jaysawi < 10) uñakipaña.
    jaysawi kuti
        "jallalla" uñacht'ayaña.
jan ukhamächixa
    "Son demasiadas." uñacht'ayaña.
```

Si respondes 2, muestra:

```
jallalla
jallalla
```

Primero va el dato que compruebas y después, entre paréntesis, la condición. Desde ahí el dato es tuyo: ya
no es algo que te contaron, es algo que viste.

**Decidir no es comprobar.** Un *-chixa* pregunta, pero no te hace responsable del dato. Por eso este programa
también se detiene:

```aru
"¿Cuántas veces?" jiskt'aña.
jaysawi < 10-chixa
    jaysawi kuti
        "jallalla" uñacht'ayaña.
```

Si respondes 3, se detiene:

```
Línea 3: Este número lo dijo alguien de afuera y nadie lo comprobó. Usa uñakipaña antes de repetir.
```

Para encontrar estos errores sin ejecutar el programa: `aru revisar programa.aru`.

## 7. Números en aymara

```aru
tunka payani uñacht'ayaña.
pä tunka uñacht'ayaña.
kimsa kuti
    "jallalla" uñacht'ayaña.
```

Muestra:

```
12
20
jallalla
jallalla
jallalla
```

Doce es *tunka payani*, "diez que tiene dos". Veinte es *pä tunka*, "dos diez".

| | | | | |
|---|---|---|---|---|
| 1 *maya* | 2 *paya* | 3 *kimsa* | 4 *pusi* | 5 *phisqa* |
| 6 *suxta* | 7 *paqallqu* | 8 *kimsaqallqu* | 9 *llatunka* | 10 *tunka* |
| 100 *pataka* | 1000 *waranqa* | | | |

Aru los lee hasta 9.999. Después de un número no hace falta el plural, y si lo pones te lo dice.

## 8. Azar

No encontramos una palabra aymara publicada para "azar" con este sentido, y no la inventamos. En su lugar hay
un hueco, `⟨azar⟩`:

```aru
jakhuru (1-ta 6-ru ⟨azar⟩) imaña.
jakhu (jakhu < 7) uñakipaña.
"Salió un número del uno al seis." uñacht'ayaña.
```

Muestra:

```
Salió un número del uno al seis.
```

*-ta* es "desde" y *-ru*, "hasta". Lo que sale es un dato supuesto: para repetir con él, también hay que
comprobarlo.

## Las palabras, juntas

| Palabra | Qué hace |
|---|---|
| *uñacht'ayaña* | mostrar |
| *jiskt'aña* | preguntar |
| *jaysawi* | la última respuesta |
| *imaña* | guardar |
| *uñakipaña* | comprobar |
| *kuti* | repetir |
| *-chixa* | si… |
| *jan ukhamächixa* | si no |
| *-ru* | a, hacia, hasta |
| *-ta* | de, desde |

`aru glosar programa.aru` explica cada palabra de un programa y dice de qué libro salió.
