# Aru para VS Code

Mientras escribes un programa en Aru:

- **subraya un dato que nadie comprobó** antes de que lo ejecutes, y ofrece arreglarlo;
- **muestra cómo se supo** cada dato guardado, al final de la línea;
- **explica cada palabra** al pasar el cursor: raíz, sufijos, significado, libro y página;
- colorea raíces y sufijos por separado.

El botón de ejecutar corre el programa en la terminal.

## Instalar

Todavía no está en la tienda de VS Code. Hace falta la orden `aru`:

```bash
uv tool install git+https://github.com/ErickFP7314/aru
```

Después, desde esta carpeta:

```bash
npx @vscode/vsce package
code --install-extension aru-0.1.1.vsix
```

Si VS Code no encuentra la orden, escribe la ruta en el ajuste `aru.comando`.

## Cómo está hecha

No sabe nada del aymara ni del lenguaje: se lo pregunta todo a `aru revisar --json`. Por eso no tiene
dependencias ni hay que actualizarla cuando cambia una palabra.

```bash
node --test "editor/vscode/pruebas/*.test.js"# desde la raíz del repositorio
```
