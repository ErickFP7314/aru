// Corre dentro de un VS Code de verdad. La lanza pruebas/integracion.sh.
"use strict";

const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const vscode = require("vscode");

const RAIZ = join(__dirname, "..", "..", "..", "..");

async function hasta(condicion, que) {
  for (let i = 0; i < 100; i++) {
    const x = await condicion();
    if (x) return x;
    await new Promise((r) => setTimeout(r, 100));
  }
  throw new Error(`no pasó: ${que}`);
}

exports.run = async () => {
  const texto = readFileSync(join(RAIZ, "ejemplos", "condicion.aru"), "utf8");
  const documento = await vscode.workspace.openTextDocument({ language: "aru", content: texto });
  await vscode.window.showTextDocument(documento);
  const avisos = () => vscode.languages.getDiagnostics(documento.uri);

  await hasta(() => avisos().length === 1, "el subrayado");
  const [aviso] = avisos();
  assert.equal(aviso.severity, vscode.DiagnosticSeverity.Error);
  assert.equal(documento.getText(aviso.range), "jakhu kuti");

  const pistas = await vscode.commands.executeCommand(
    "vscode.executeInlayHintProvider",
    documento.uri,
    new vscode.Range(0, 0, documento.lineCount, 0),
  );
  assert.deepEqual(pistas.map((p) => p.label), ["← dato recibido"]);

  const [ayuda] = await vscode.commands.executeCommand(
    "vscode.executeHoverProvider",
    documento.uri,
    new vscode.Position(2, 2),
  );
  assert.match(ayuda.contents[0].value, /a, hacia/);

  const colores = await vscode.commands.executeCommand(
    "vscode.provideDocumentSemanticTokens",
    documento.uri,
  );
  assert.ok(colores.data.length >= 5 * 10);
  // Muchos temas no piden estos colores. Sin este ajuste, las palabras saldrían todas grises.
  assert.equal(
    vscode.workspace.getConfiguration("editor", documento).get("semanticHighlighting.enabled"),
    true,
    "los colores dependen del tema",
  );

  const acciones = await vscode.commands.executeCommand(
    "vscode.executeCodeActionProvider",
    documento.uri,
    aviso.range,
    vscode.CodeActionKind.QuickFix.value,
  );
  const arreglo = acciones.find((a) => a.title === "Comprobar el dato antes");
  assert.ok(arreglo, "falta el arreglo");
  await vscode.workspace.applyEdit(arreglo.edit);
  await hasta(() => avisos().length === 0, "que el arreglo quite el aviso");
  assert.match(documento.getText(), /jakhu \(jakhu < 10\)/);
  console.log("INTEGRACION OK");
};
