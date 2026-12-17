"use strict";

const assert = require("node:assert/strict");
const { test } = require("node:test");
const { Informes } = require("../informe.js");

const documento = (version) => ({ uri: "x.aru", version, getText: () => `v${version}` });

test("todos los que preguntan por la misma versión comparten la respuesta", async () => {
  let llamadas = 0;
  const informes = new Informes(async (texto) => ({ texto, n: ++llamadas }), () => {});
  const [a, b] = await Promise.all([informes.de(documento(1)), informes.de(documento(1))]);
  assert.equal(a, b);
  assert.equal((await informes.de(documento(2))).texto, "v2");
  assert.equal(llamadas, 2);
});

test("un fallo no queda guardado: la próxima vez se intenta de nuevo", async () => {
  let falla = true;
  const informes = new Informes(async () => {
    if (falla) throw new Error("no está");
    return "ya";
  }, () => {});
  assert.equal(await informes.de(documento(1)), null);
  falla = false;
  assert.equal(await informes.de(documento(1)), "ya");
});

test("avisa una vez por racha de fallos, no en cada tecla", async () => {
  let falla = true;
  const avisos = [];
  const informes = new Informes(async () => {
    if (falla) throw new Error("no está");
  }, (e) => avisos.push(e.message));
  await informes.de(documento(1));
  await informes.de(documento(2));
  assert.equal(avisos.length, 1);
  falla = false;
  await informes.de(documento(3));
  falla = true;
  await informes.de(documento(4));
  assert.equal(avisos.length, 2);
});

test("el fallo de una versión vieja no borra la respuesta de la nueva", async () => {
  let soltar;
  const informes = new Informes((texto) => {
    if (texto === "v2") return Promise.resolve("nueva");
    return new Promise((_, fallar) => (soltar = fallar));
  }, () => {});
  const vieja = informes.de(documento(1));
  const nueva = informes.de(documento(2));
  soltar(new Error("tarde"));
  await vieja;
  assert.equal(await informes.de(documento(2)), await nueva);
});
