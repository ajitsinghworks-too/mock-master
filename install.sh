#!/usr/bin/env bash
set -euo pipefail

# One-command installer for Mock Master (macOS / Linux).
# Usage:
#   ./install.sh
#   ./install.sh --host antigravity --scope global

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_NAME="mock-master"
TARGET_HOST=""
SCOPE=""
PROJECT_PATH=""
UNINSTALL=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --host) TARGET_HOST="${2:-}"; shift 2 ;;
    --scope) SCOPE="${2:-}"; shift 2 ;;
    --project) PROJECT_PATH="${2:-}"; shift 2 ;;
    --uninstall) UNINSTALL=1; shift ;;
    -h|--help)
      echo "Usage: ./install.sh [--host antigravity|claude|cursor|codex|all] [--scope global|project] [--project DIR] [--uninstall]"
      exit 0
      ;;
    *) echo "Unknown argument: $1" >&2; exit 1 ;;
  esac
done

if [[ -z "$TARGET_HOST" ]]; then
  echo ""
  echo "=== Mock Master Universal Interview Installer ==="
  echo "1) Antigravity (Recommended)"
  echo "2) Claude Code"
  echo "3) Cursor"
  echo "4) Codex"
  echo "5) All of the above"
  read -r -p "Choose your AI tool [1-5] (default: 1): " choice
  case "${choice:-1}" in
    2) TARGET_HOST="claude" ;;
    3) TARGET_HOST="cursor" ;;
    4) TARGET_HOST="codex" ;;
    5) TARGET_HOST="all" ;;
    *) TARGET_HOST="antigravity" ;;
  esac
fi

if [[ -z "$SCOPE" ]]; then
  echo ""
  echo "Install scope:"
  echo "1) Global (available in every workspace - Recommended)"
  echo "2) Project only (inside one specific folder)"
  read -r -p "Choose scope [1-2] (default: 1): " sc
  if [[ "${sc:-1}" == "2" ]]; then
    SCOPE="project"
  else
    SCOPE="global"
  fi
fi

if [[ "$SCOPE" == "project" ]]; then
  if [[ -z "$PROJECT_PATH" ]]; then
    read -r -p "Enter path to your project folder (default: current dir): " PROJECT_PATH
  fi
  BASE_HOME="${PROJECT_PATH:-$(pwd)}"
else
  BASE_HOME="$HOME"
fi

install_skills() {
  local dest="$1"
  mkdir -p "$dest"
  for d in "$SCRIPT_DIR/skills"/*; do
    [[ -d "$d" ]] || continue
    local name
    name="$(basename "$d")"
    rm -rf "$dest/$name"
    if [[ "$UNINSTALL" -eq 0 ]]; then
      cp -R "$d" "$dest/$name"
    fi
  done
}

run_host() {
  local h="$1"
  case "$h" in
    antigravity)
      local dest
      if [[ "$SCOPE" == "global" ]]; then
        dest="$BASE_HOME/.gemini/config/plugins/$PLUGIN_NAME"
      else
        dest="$BASE_HOME/.agents/plugins/$PLUGIN_NAME"
      fi
      if [[ "$UNINSTALL" -eq 1 ]]; then
        rm -rf "$dest"
        echo "[Antigravity] Removed $dest"
      else
        rm -rf "$dest"
        mkdir -p "$dest"
        for item in "$SCRIPT_DIR"/* "$SCRIPT_DIR"/.*; do
          local base
          base="$(basename "$item")"
          case "$base" in
            .|..|.git|__pycache__|.eval-results|.pytest_cache|_mock|_mock-output) continue ;;
          esac
          [[ -e "$item" ]] && cp -R "$item" "$dest/$base"
        done
        echo "[Antigravity] Installed plugin -> $dest"
      fi
      ;;
    claude)
      install_skills "$BASE_HOME/.claude/skills"
      echo "[Claude Code] $([[ "$UNINSTALL" -eq 1 ]] && echo Removed || echo Installed) skills -> $BASE_HOME/.claude/skills"
      ;;
    cursor)
      install_skills "$BASE_HOME/.cursor/skills"
      echo "[Cursor] $([[ "$UNINSTALL" -eq 1 ]] && echo Removed || echo Installed) skills -> $BASE_HOME/.cursor/skills"
      ;;
    codex)
      install_skills "$BASE_HOME/.codex/skills"
      echo "[Codex] $([[ "$UNINSTALL" -eq 1 ]] && echo Removed || echo Installed) skills -> $BASE_HOME/.codex/skills"
      ;;
    *) echo "Unsupported host: $h" >&2; exit 1 ;;
  esac
}

if [[ "$TARGET_HOST" == "all" ]]; then
  for h in antigravity claude cursor codex; do run_host "$h"; done
else
  run_host "$TARGET_HOST"
fi

if [[ "$UNINSTALL" -eq 0 ]]; then
  echo ""
  echo "Done! Restart or refresh your AI tool if /mock commands do not appear immediately."
fi
