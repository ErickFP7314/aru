# Para agentes de IA (y personas) que trabajen en este repositorio

Lee antes `docs/diseno.md`. Para entender el lenguaje, `docs/guia.md`.

## Mapa

| Dónde | Qué |
|---|---|
| `src/procedencia/` | la biblioteca. No sabe nada de aymara |
| `src/aru/datos/*.toml` | palabras, sufijos, números y mensajes, con su fuente |
| `src/aru/lexer.py` → `expresiones.py`, `parser.py` → `interprete.py` | del texto al resultado |
| `src/aru/morfologia.py`, `numerales.py`, `ortografia.py` | la parte de la lengua |
| `src/aru/revision.py` | avisa sin ejecutar |
| `src/aru/glosa.py`, `editor.py`, `cli.py` | lo que ven la persona y el editor |
| `editor/vscode/` | la extensión. No sabe nada del lenguaje: le pregunta a `aru revisar --json` |
| `ejemplos/*.aru` + `*.json` | programas con su resultado esperado |

## Órdenes

```bash
git config core.hooksPath .githooks                 # una vez
./verificar.sh                                      # obligatorio antes de cada commit
uv run python scripts/mutantes.py                   # si tocas las reglas R1 a R6
node --test "editor/vscode/pruebas/*.test.js"       # si tocas la extensión o el JSON
editor/vscode/pruebas/integracion.sh                # la prueba dentro de VS Code
```

## Reglas

1. **No inventes aymara.** Toda forma nueva lleva obra y página, o la aprobó por escrito un hablante que
   aceptó aparecer. Sin fuente, queda como hueco: `forma = ""` y una `nota`.
2. **Ninguna palabra aymara en el código.** Van en los datos. Una prueba lo vigila.
3. `estado = "revisado"` exige `revisor` y `fecha`. Solo lo pone quien de verdad habló con ese revisor.
4. Escribe primero la prueba y mírala fallar.
5. Las reglas R1 a R6 de `docs/diseno.md` no cambian sin una decisión del autor.
6. Sin dependencias al ejecutar.
7. Un error le dice a la persona qué pasó y qué hacer, en 160 caracteres y sin jerga.
8. Código y documentos en castellano.
9. Nada se lee "parecido" en silencio. Si algo no existe, como `!=`, es un error. Si cambias cómo se lee el texto,
   `tests/test_ida_y_vuelta.py` es la prueba que manda.
