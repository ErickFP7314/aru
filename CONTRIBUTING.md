# Cómo contribuir

Es un proyecto pequeño, mantenido por una persona con pocas horas por semana. Las respuestas pueden tardar unos
días.

## Si hablas aymara

Es la ayuda que más necesitamos, y **no hace falta programar**. Abre un *issue* con el formulario
["Hablo aymara y quiero corregir algo"](https://github.com/ErickFP7314/aru/issues/new?template=palabra.yml).

- Tú decides sobre la lengua. Quien mantiene el código no puede vetar una palabra porque le guste otra.
- Apareces en los créditos solo si quieres, y puedes pedir que se retire tu aporte o tu nombre.
- Si entre hablantes hay diferencias, se anota de dónde es cada forma. No se borra ninguna.

## Si programas

1. Para un cambio grande, abre antes un *issue*.
2. Prepara el entorno: instala [uv](https://docs.astral.sh/uv/) y ejecuta
   `git config core.hooksPath .githooks`.
3. Escribe primero la prueba y mírala fallar.
4. Antes del *pull request*: `./verificar.sh`. Si tocaste las reglas del lenguaje, también
   `uv run python scripts/mutantes.py`.

El mapa del código y las reglas están en [`AGENTS.md`](AGENTS.md).

**No se aceptan palabras aymaras sin obra y página, o sin un hablante que las haya aprobado.** Tampoco las que
proponga una IA.

## Licencias

Al contribuir aceptas que tu aporte se publique con Apache-2.0 (código y documentos) o CC BY-SA 4.0 (datos de la
lengua, en `src/aru/datos/`).
