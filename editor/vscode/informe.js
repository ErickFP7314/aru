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
      fallar(
        new AruNoResponde(
          `No encuentro la orden «${programa}», y sin ella no hay colores ni avisos. ` +
            "Instálala, o escribe su ruta en el ajuste aru.comando.",
        ),
      ),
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

/** Un informe por versión del documento: todos los que preguntan comparten la misma respuesta. */
class Informes {
  /** @param {(texto: string) => Promise<any>} pedir @param {(error: Error) => void} avisar */
  constructor(pedir, avisar) {
    this.pedir = pedir;
    this.avisar = avisar;
    this.pedidos = new Map();
    this.fallando = false;
  }

  /** `null` si Aru no respondió. Un fallo no se guarda: la próxima vez se intenta de nuevo. */
  de(documento) {
    const clave = documento.uri.toString();
    const previo = this.pedidos.get(clave);
    if (previo?.version === documento.version) return previo.informe;
    const pedido = { version: documento.version };
    pedido.informe = this.pedir(documento.getText()).then(
      (informe) => {
        this.fallando = false;
        return informe;
      },
      (error) => {
        if (this.pedidos.get(clave) === pedido) this.pedidos.delete(clave);
        if (!this.fallando) this.avisar(error);
        this.fallando = true;
        return null;
      },
    );
    this.pedidos.set(clave, pedido);
    return pedido.informe;
  }

  olvidar(documento) {
    this.pedidos.delete(documento.uri.toString());
  }

  olvidarTodo() {
    this.pedidos.clear();
    this.fallando = false;
  }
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

module.exports = { AruNoResponde, Informes, explicar, pedirInforme };
