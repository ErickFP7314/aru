#!/usr/bin/env bash
# Abre un VS Code aparte, con perfil vacío y en una pantalla invisible, y prueba la extensión.
set -euo pipefail
raiz="$(cd "$(dirname "$0")/../../.." && pwd)"
perfil="$(mktemp -d)"
trap 'rm -rf "$perfil"' EXIT
mkdir -p "$perfil/datos/User"
cat > "$perfil/datos/User/settings.json" <<JSON
{ "aru.comando": ["uv", "run", "--project", "$raiz", "aru"], "telemetry.telemetryLevel": "off",
  "update.mode": "none", "security.workspace.trust.enabled": false }
JSON
env -u ELECTRON_RUN_AS_NODE xvfb-run -a "${VSCODE:-/usr/share/code/code}" \
  --user-data-dir "$perfil/datos" --extensions-dir "$perfil/extensiones" \
  --disable-gpu --disable-workspace-trust --skip-welcome --skip-release-notes \
  --extensionDevelopmentPath="$raiz/editor/vscode" \
  --extensionTestsPath="$raiz/editor/vscode/pruebas/integracion"
