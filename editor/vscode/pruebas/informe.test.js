// Prueba con la orden `aru` real. Uso, desde la raíz: node --test "editor/vscode/pruebas/*.test.js"
"use strict";

const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { test } = require("node:test");
const { AruNoResponde, explicar, pedirInforme } = require("../informe.js");

const RAIZ = join(__dirname, "..", "..", "..");
const ARU = ["uv", "run", "--project", RAIZ, "aru"];
const ejemplo = (nombre) => readFileSync(join(RAIZ, "ejemplos", nombre), "utf8");

test("un programa con un dato sin comprobar", async () => {
  const informe = await pedirInforme(ARU, ejemplo("condicion.aru"));
  assert.equal(informe.avisos.length, 1);
  const [aviso] = informe.avisos;
  assert.equal(aviso.codigo, "procedencia_insuficiente");
  assert.equal(aviso.seguro, true);
  assert.ok(aviso.arreglo.texto.includes("\n"));
  assert.deepEqual(informe.guardados.map((g) => g.etiqueta), ["dato recibido"]);
});

test("un programa sano", async () => {
  const informe = await pedirInforme(ARU, ejemplo("contar.aru"));
  assert.deepEqual(informe.avisos, []);
  assert.ok(informe.palabras.length > 5);
});

test("la explicación trae significado y fuente", async () => {
  const informe = await pedirInforme(ARU, ejemplo("contar.aru"));
  const conSufijo = informe.palabras.find((p) => p.partes.length === 2);
  const texto = explicar(conSufijo);
  assert.match(texto, /un nombre de este programa/);
  assert.match(texto, /a, hacia/);
  assert.match(texto, /Sin revisar por hablantes/);
});

test("si aru no está instalado, el aviso dice qué revisar", async () => {
  await assert.rejects(pedirInforme(["aru-que-no-existe"], ""), (e) => {
    assert.ok(e instanceof AruNoResponde);
    assert.match(e.message, /Instálala/);
    assert.match(e.message, /aru\.comando/);
    return true;
  });
  await assert.rejects(pedirInforme([], ""), AruNoResponde);
});

test("si el comando responde otra cosa, también avisa", async () => {
  await assert.rejects(pedirInforme(["node", "-e", "console.log('hola')", "--"], ""), AruNoResponde);
});
