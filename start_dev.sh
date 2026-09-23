#!/usr/bin/env bash
# Lance le backend Django et le frontend Vite en parallèle (une fois).
# Arrêt : Ctrl+C (tue les deux processus).

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-5173}"

port_listener_cmd() {
  local port="$1"
  # Affiche la commande qui écoute sur le port (si connue)
  if command -v ss >/dev/null 2>&1; then
    ss -tlnp 2>/dev/null | awk -v p=":${port}" '$4 ~ p {print; exit}'
  fi
}

ensure_port_free() {
  local port="$1"
  local label="$2"
  if ! command -v ss >/dev/null 2>&1; then
    return 0
  fi
  if ! ss -tln 2>/dev/null | grep -qE "[:.]${port}\\b"; then
    return 0
  fi
  local info
  info="$(port_listener_cmd "$port" || true)"
  if echo "$info" | grep -qiE 'local-mock-api|node.*mock'; then
    echo "→ Port ${port} occupé par un mock API — arrêt du mock…"
    pkill -f 'local-mock-api' 2>/dev/null || true
    sleep 0.4
    if ss -tln 2>/dev/null | grep -qE "[:.]${port}\\b"; then
      echo "Erreur : impossible de libérer le port ${port} (${label})." >&2
      echo "  ${info}" >&2
      exit 1
    fi
    return 0
  fi
  if echo "$info" | grep -qiE 'manage.py|django|python'; then
    echo "→ ${label} déjà actif sur :${port}"
    return 0
  fi
  echo "Erreur : le port ${port} est déjà utilisé (${label})." >&2
  echo "  ${info:-processus inconnu}" >&2
  echo "  Arrêtez-le, ou lancez avec BACKEND_PORT=8001 ./start_dev.sh" >&2
  exit 1
}

cleanup() {
  echo ""
  echo "Arrêt d’EduCore…"
  if [[ -n "${BACKEND_PID:-}" ]] && kill -0 "$BACKEND_PID" 2>/dev/null; then
    kill "$BACKEND_PID" 2>/dev/null || true
  fi
  if [[ -n "${FRONTEND_PID:-}" ]] && kill -0 "$FRONTEND_PID" 2>/dev/null; then
    kill "$FRONTEND_PID" 2>/dev/null || true
  fi
  wait 2>/dev/null || true
  echo "Terminé."
}
trap cleanup EXIT INT TERM

if [[ -d "$ROOT/venv" ]]; then
  # shellcheck source=/dev/null
  source "$ROOT/venv/bin/activate"
elif [[ -d "$ROOT/.venv" ]]; then
  # shellcheck source=/dev/null
  source "$ROOT/.venv/bin/activate"
fi

PYTHON="${PYTHON:-python}"
if ! command -v "$PYTHON" >/dev/null 2>&1; then
  PYTHON=python3
fi

if [[ ! -f "$ROOT/manage.py" ]]; then
  echo "Erreur : manage.py introuvable dans $ROOT" >&2
  exit 1
fi
if [[ ! -d "$ROOT/frontend" ]]; then
  echo "Erreur : dossier frontend/ introuvable." >&2
  exit 1
fi

if [[ -x "$ROOT/scripts/ensure_local_db.sh" ]]; then
  "$ROOT/scripts/ensure_local_db.sh" || {
    echo "Erreur : impossible de démarrer PostgreSQL local." >&2
    exit 1
  }
fi

ensure_port_free "$BACKEND_PORT" "backend Django"

echo "=========================================================="
echo "  EduCore — démarrage backend + frontend"
echo "=========================================================="
echo "  Backend  : http://127.0.0.1:${BACKEND_PORT}/"
echo "  Frontend : http://127.0.0.1:${FRONTEND_PORT}/"
echo "  Arrêt    : Ctrl+C"
echo "=========================================================="

"$PYTHON" manage.py runserver "127.0.0.1:${BACKEND_PORT}" &
BACKEND_PID=$!

(
  cd "$ROOT/frontend"
  if [[ ! -d node_modules ]]; then
    echo "→ npm install (première fois)…"
    npm install
  fi
  npm run dev -- --host 127.0.0.1 --port "${FRONTEND_PORT}"
) &
FRONTEND_PID=$!

# Attendre que les deux ports répondent avant d'afficher « prêt »
echo "→ Attente du backend (:${BACKEND_PORT}) et de Vite (:${FRONTEND_PORT})…"
for _ in $(seq 1 60); do
  be_ok=0
  fe_ok=0
  if command -v curl >/dev/null 2>&1; then
    curl -sf -o /dev/null "http://127.0.0.1:${BACKEND_PORT}/" && be_ok=1 || true
    curl -sf -o /dev/null "http://127.0.0.1:${FRONTEND_PORT}/" && fe_ok=1 || true
  else
    be_ok=1
    fe_ok=1
  fi
  if [[ "$be_ok" -eq 1 && "$fe_ok" -eq 1 ]]; then
    echo "=========================================================="
    echo "  Prêt — ouvrez http://127.0.0.1:${FRONTEND_PORT}/"
    echo "=========================================================="
    break
  fi
  sleep 0.5
done

# Attendre le premier processus qui s’arrête (ou Ctrl+C)
wait -n "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || wait
