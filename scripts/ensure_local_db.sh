#!/usr/bin/env bash
# Démarre PostgreSQL local (embedded) sur DB_PORT du .env si besoin.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ -f "$ROOT/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/.env"
  set +a
fi

DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5433}"
DB_NAME="${DB_NAME:-edupro_db}"
DB_USER="${DB_USER:-edupro_user}"
DB_PASSWORD="${DB_PASSWORD:?Définissez DB_PASSWORD dans .env ou dans l'environnement}"

PGDATA="${PGDATA:-$ROOT/.pgdata}"

PG_BIN=""
for candidate in "$ROOT"/venv/lib/python*/site-packages/embedded_postgres/pginstall/bin; do
  if [[ -x "$candidate/pg_ctl" ]]; then
    PG_BIN="$candidate"
    break
  fi
done

if [[ -z "$PG_BIN" ]]; then
  echo "PostgreSQL embarqué introuvable. Installez : ./venv/bin/pip install 'embedded-postgres==18.*'" >&2
  exit 1
fi

PG_LIB="$(dirname "$PG_BIN")/lib"
export PATH="$PG_BIN:$PATH"
export LD_LIBRARY_PATH="$PG_LIB:${LD_LIBRARY_PATH:-}"

if "$PG_BIN/pg_isready" -h "$DB_HOST" -p "$DB_PORT" >/dev/null 2>&1; then
  echo "→ PostgreSQL déjà prêt sur ${DB_HOST}:${DB_PORT}"
  exit 0
fi

if [[ ! -f "$PGDATA/PG_VERSION" ]]; then
  echo "→ Initialisation de $PGDATA…"
  mkdir -p "$PGDATA"
  "$PG_BIN/initdb" -D "$PGDATA" --auth=trust --auth-local=trust --encoding=UTF8 -U postgres
  cat >> "$PGDATA/postgresql.conf" <<EOF

# EduCore local
listen_addresses = '127.0.0.1'
port = ${DB_PORT}
EOF
  cat > "$PGDATA/pg_hba.conf" <<'EOF'
# TYPE  DATABASE        USER            ADDRESS                 METHOD
local   all             all                                     trust
host    all             all             127.0.0.1/32            scram-sha-256
host    all             all             ::1/128                 scram-sha-256
EOF
fi

echo "→ Démarrage PostgreSQL (:${DB_PORT})…"
"$PG_BIN/pg_ctl" -D "$PGDATA" -l "$PGDATA/logfile" -w start

psql -p "$DB_PORT" -U postgres -d postgres -v ON_ERROR_STOP=1 \
  -c "DO \$\$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '${DB_USER}') THEN CREATE ROLE ${DB_USER} LOGIN PASSWORD '${DB_PASSWORD}'; ELSE ALTER ROLE ${DB_USER} WITH LOGIN PASSWORD '${DB_PASSWORD}'; END IF; END \$\$;"

if ! psql -p "$DB_PORT" -U postgres -d postgres -tc "SELECT 1 FROM pg_database WHERE datname='${DB_NAME}'" | grep -q 1; then
  psql -p "$DB_PORT" -U postgres -d postgres -c "CREATE DATABASE ${DB_NAME} OWNER ${DB_USER};"
fi
psql -p "$DB_PORT" -U postgres -d "${DB_NAME}" \
  -c "GRANT ALL ON SCHEMA public TO ${DB_USER}; ALTER SCHEMA public OWNER TO ${DB_USER};" >/dev/null

"$PG_BIN/pg_isready" -h "$DB_HOST" -p "$DB_PORT"
echo "→ Base ${DB_NAME} prête (${DB_USER}@${DB_HOST}:${DB_PORT})"
