#!/usr/bin/env bash
set -euo pipefail

# Instalación local de workspace-manager sin sudo.
# Preferencia: pipx; alternativa: entorno virtual.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE="${1:-auto}"  # auto|pipx|venv

have() { command -v "$1" >/dev/null 2>&1; }

install_pipx() {
  echo "Instalando con pipx..."
  pipx install "$ROOT_DIR"
  echo "Comando instalado: workspace"
}

install_venv() {
  VENV_DIR="${WORKSPACE_MANAGER_VENV:-$HOME/.local/share/workspace-manager/venv}"
  BIN_DIR="${HOME}/.local/bin"
  mkdir -p "$BIN_DIR"
  echo "Creando entorno virtual en $VENV_DIR"
  python3 -m venv "$VENV_DIR"
  "$VENV_DIR/bin/pip" install --upgrade pip
  "$VENV_DIR/bin/pip" install "$ROOT_DIR"
  ln -sf "$VENV_DIR/bin/workspace" "$BIN_DIR/workspace"
  echo "Comando instalado en $BIN_DIR/workspace"
  case ":$PATH:" in
    *":$BIN_DIR:"*) ;;
    *) echo "Agrega $BIN_DIR a tu PATH si es necesario." ;;
  esac
}

if [[ "$MODE" == "pipx" ]]; then
  install_pipx
elif [[ "$MODE" == "venv" ]]; then
  install_venv
elif have pipx; then
  install_pipx
else
  install_venv
fi
