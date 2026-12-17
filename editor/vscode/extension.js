// Extensión de Aru. Todo lo que sabe del lenguaje se lo pregunta a la orden `aru`.
"use strict";

const vscode = require("vscode");
const { explicar, pedirInforme } = require("./informe.js");

const ESPERA_MS = 250;
const TIPOS = ["aruAccion", "aruPalabra", "aruSufijo", "aruNumero", "aruNombre"];
const TIPO_DE_CLASE = {
  accion: "aruAccion",
  palabra: "aruPalabra",
  sufijo: "aruSufijo",
  numero: "aruNumero",
  nombre: "aruNombre",
};
const LEYENDA = new vscode.SemanticTokensLegend(TIPOS);

const comando = () => vscode.workspace.getConfiguration("aru").get("comando", ["aru"]);
const rango = ({ desde, hasta }) => new vscode.Range(...desde, ...hasta);

class Informes {
  /** Un informe por versión del documento: todos los que preguntan comparten la misma respuesta. */
  constructor() {
    this.pedidos = new Map();
    this.avisado = false;
  }

  de(documento) {
    const clave = documento.uri.toString();
    const previo = this.pedidos.get(clave);
    if (previo?.version === documento.version) return previo.informe;
    const informe = pedirInforme(comando(), documento.getText()).then(
      (x) => {
        this.avisado = false;
        return x;
      },
      (error) => {
        this.avisar(error);
        return null;
      },
    );
    this.pedidos.set(clave, { version: documento.version, informe });
    return informe;
  }

  /** Una sola vez, no en cada tecla. */
  async avisar(error) {
    if (this.avisado) return;
    this.avisado = true;
    const ajustes = "Abrir ajustes";
    if ((await vscode.window.showErrorMessage(`Aru: ${error.message}`, ajustes)) === ajustes) {
      vscode.commands.executeCommand("workbench.action.openSettings", "aru.comando");
    }
  }

  olvidar(documento) {
    this.pedidos.delete(documento.uri.toString());
  }
}

function activate(contexto) {
  const informes = new Informes();
  const diagnosticos = vscode.languages.createDiagnosticCollection("aru");
  const cambio = new vscode.EventEmitter();
  const relojes = new Map();

  async function revisar(documento) {
    if (documento.languageId !== "aru") return;
    const version = documento.version;
    const informe = await informes.de(documento);
    if (!informe || documento.isClosed || documento.version !== version) return;
    diagnosticos.set(documento.uri, informe.avisos.map(diagnostico));
    cambio.fire();
  }

  function revisarPronto(documento) {
    const clave = documento.uri.toString();
    clearTimeout(relojes.get(clave));
    relojes.set(
      clave,
      setTimeout(() => {
        relojes.delete(clave);
        revisar(documento);
      }, ESPERA_MS),
    );
  }

  const aru = { language: "aru" };
  contexto.subscriptions.push(
    diagnosticos,
    cambio,
    vscode.workspace.onDidOpenTextDocument(revisar),
    vscode.workspace.onDidChangeTextDocument((e) => revisarPronto(e.document)),
    vscode.workspace.onDidCloseTextDocument((d) => {
      clearTimeout(relojes.get(d.uri.toString()));
      informes.olvidar(d);
      diagnosticos.delete(d.uri);
    }),
    vscode.workspace.onDidChangeConfiguration((e) => {
      if (!e.affectsConfiguration("aru.comando")) return;
      informes.pedidos.clear();
      informes.avisado = false;
      vscode.workspace.textDocuments.forEach(revisar);
    }),
    vscode.languages.registerHoverProvider(aru, {
      async provideHover(documento, lugar) {
        const informe = await informes.de(documento);
        const palabra = informe?.palabras.find((p) => rango(p).contains(lugar));
        return palabra && new vscode.Hover(new vscode.MarkdownString(explicar(palabra)), rango(palabra));
      },
    }),
    vscode.languages.registerInlayHintsProvider(aru, {
      onDidChangeInlayHints: cambio.event,
      async provideInlayHints(documento, visible) {
        const informe = await informes.de(documento);
        return (informe?.guardados ?? [])
          .filter((g) => g.etiqueta && visible.contains(rango(g).end))
          .map((g) => {
            const pista = new vscode.InlayHint(rango(g).end, `← ${g.etiqueta}`);
            pista.paddingLeft = true;
            return pista;
          });
      },
    }),
    vscode.languages.registerDocumentSemanticTokensProvider(
      aru,
      {
        onDidChangeSemanticTokens: cambio.event,
        async provideDocumentSemanticTokens(documento) {
          const informe = await informes.de(documento);
          const fichas = new vscode.SemanticTokensBuilder(LEYENDA);
          for (const palabra of informe?.palabras ?? []) {
            for (const parte of palabra.partes) fichas.push(rango(parte), TIPO_DE_CLASE[parte.clase]);
          }
          return fichas.build();
        },
      },
      LEYENDA,
    ),
    vscode.languages.registerCodeActionsProvider(
      aru,
      {
        async provideCodeActions(documento, _lugar, { diagnostics }) {
          const informe = await informes.de(documento);
          return (informe?.avisos ?? [])
            .filter((a) => a.arreglo && diagnostics.some((d) => d.range.isEqual(rango(a))))
            .map((a) => arreglo(documento, a, diagnostics));
        },
      },
      { providedCodeActionKinds: [vscode.CodeActionKind.QuickFix] },
    ),
    vscode.commands.registerCommand("aru.ejecutar", ejecutar),
  );
  vscode.workspace.textDocuments.forEach(revisar);
}

function diagnostico(aviso) {
  const { Error, Warning } = vscode.DiagnosticSeverity;
  const mensaje = aviso.seguro ? aviso.mensaje : `Según lo que pase antes: ${aviso.mensaje}`;
  const d = new vscode.Diagnostic(rango(aviso), mensaje, aviso.seguro ? Error : Warning);
  d.source = "Aru";
  d.code = aviso.codigo;
  return d;
}

function arreglo(documento, aviso, diagnostics) {
  const accion = new vscode.CodeAction("Comprobar el dato antes", vscode.CodeActionKind.QuickFix);
  accion.edit = new vscode.WorkspaceEdit();
  accion.edit.replace(documento.uri, rango(aviso.arreglo), aviso.arreglo.texto);
  accion.diagnostics = diagnostics.filter((d) => d.range.isEqual(rango(aviso)));
  accion.isPreferred = true;
  return accion;
}

async function ejecutar() {
  const documento = vscode.window.activeTextEditor?.document;
  if (documento?.languageId !== "aru") return;
  if (documento.isUntitled || !(await documento.save())) {
    vscode.window.showInformationMessage("Aru: guarda el programa en un archivo para ejecutarlo.");
    return;
  }
  const [programa, ...partes] = comando();
  // ProcessExecution no pasa por la terminal del sistema: una ruta con espacios o comillas no la rompe.
  const tarea = new vscode.Task(
    { type: "aru" },
    vscode.workspace.getWorkspaceFolder(documento.uri) ?? vscode.TaskScope.Global,
    "Ejecutar",
    "Aru",
    new vscode.ProcessExecution(programa, [...partes, documento.uri.fsPath]),
  );
  tarea.presentationOptions = { clear: true, focus: true, showReuseMessage: false };
  await vscode.tasks.executeTask(tarea);
}

module.exports = { activate };
