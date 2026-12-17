// Llama a `aru revisar --json` y entrega su informe. No conoce a VS Code, así se puede probar solo.
"use strict";

const { spawn } = require("node:child_process");

const TOPE_MS = 10_000;

class AruNoResponde extends Error {}

/** @param {string[]} comando @param {string} texto */
function pedirInforme(comando, texto) {
  return new Promise((listo, fallar) => {
    const [programa, ...partes] = comando;
    if (!programa) return fallar(new AruNoResponde("El ajuste aru.comando está vacío."));
    const proceso = spawn(programa, [...partes, "revisar", "--json", "-"], { timeout: TOPE_MS });
    const salida = [];
    const errores = [];
    proceso.stdout.on("data", (x) => salida.push(x));
    proceso.stderr.on("data", (x) => errores.push(x));
    proceso.on("error", () =>
      fallar(new AruNoResponde(`No pude ejecutar «${programa}». Revisa el ajuste aru.comando.`)),
    );
    proceso.on("close", (codigo) => {
      try {
        listo(JSON.parse(Buffer.concat(salida).toString("utf8")));
      } catch {
        const detalle = Buffer.concat(errores).toString("utf8").trim().split("\n").pop();
        fallar(new AruNoResponde(`Aru terminó con código ${codigo}. ${detalle}`));
      }
    });
    proceso.stdin.on("error", () => {}); // si el programa no existe, ya avisó "error"
    proceso.stdin.end(texto, "utf8");
  });
}

/** Las líneas que explican una palabra, en Markdown. */
function explicar(palabra) {
  return palabra.partes
    .map((p) => {
      if (!p.glosa) return `**${p.forma}**: un nombre de este programa`;
      const fuente = p.fuente ? `  \n_${p.fuente}. Sin revisar por hablantes._` : "";
      return `**${p.clase === "sufijo" ? "-" : ""}${p.forma}**: ${p.glosa}${fuente}`;
    })
    .join("\n\n");
}

module.exports = { AruNoResponde, explicar, pedirInforme };
