#!/usr/bin/env bash
# Copy the knowledge base (documents, chunks, embeddings, FAQ) from the local development database to the
# pilot database (Supabase), and create the other tables there.
#   scripts/pilot/load-knowledge.sh
# Reads PILOT_DATABASE_URL from .env.pilot (never committed). Use the Supabase "Session pooler" connection string.
# Conversations, cases and staff accounts are NOT copied: the pilot starts with its own.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

# PILOT_DATABASE_URL may also be given in the environment (used to test against a local database).
if [ -z "${PILOT_DATABASE_URL:-}" ]; then
    [ -f .env.pilot ] || { echo ".env.pilot not found (see docs/PILOT_HUGGINGFACE.md)" >&2; exit 1; }
    PILOT_DATABASE_URL="$(grep -E '^PILOT_DATABASE_URL=' .env.pilot | head -1 | cut -d= -f2- | tr -d '\r')"
fi
[ -n "$PILOT_DATABASE_URL" ] || { echo "PILOT_DATABASE_URL is empty in .env.pilot" >&2; exit 1; }
case "$PILOT_DATABASE_URL" in *sslmode=*) ;; *\?*) PILOT_DATABASE_URL="$PILOT_DATABASE_URL&sslmode=require" ;; *) PILOT_DATABASE_URL="$PILOT_DATABASE_URL?sslmode=require" ;; esac
MIGRATE_URL="$PILOT_DATABASE_URL"
# psql runs in a container: a database on this computer is reached there as host.docker.internal
PILOT_DATABASE_URL="$(printf '%s' "$PILOT_DATABASE_URL" | sed -E 's#@(localhost|127\.0\.0\.1):#@host.docker.internal:#')"
export PILOT_DATABASE_URL

env_value() { grep -E "^$1=" .env | head -1 | cut -d= -f2- | tr -d '\r' | sed -E 's/^"(.*)"$/\1/'; }
POSTGRES_USER="$(env_value POSTGRES_USER)"; POSTGRES_DB="$(env_value POSTGRES_DB)"
PY="$ROOT/ai-service/.venv/Scripts/python.exe"; [ -x "$PY" ] || PY="$ROOT/ai-service/.venv/bin/python"
PG_IMAGE="pgvector/pgvector:pg17"
DUMP="$(mktemp -d)/knowledge.sql"

echo "1/4 creating the tables in the pilot database"
DATABASE_URL="$MIGRATE_URL" "$PY" deploy/hf-space/migrate.py --sql-dir db/init

echo "2/4 exporting the local knowledge base (schema kb, with the FAQ)"
docker exec baza-rmb-db-1 pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner --no-privileges -n kb > "$DUMP"
# Portable to the pilot database: drop a PostgreSQL 17-only setting, and follow the schema where the
# vector extension lives there (Supabase may keep extensions in the "extensions" schema).
vec_schema="$(docker run --rm -i -e PILOT_DATABASE_URL "$PG_IMAGE" sh -c \
    'psql "$PILOT_DATABASE_URL" -tA -c "SELECT n.nspname FROM pg_extension e JOIN pg_namespace n ON n.oid = e.extnamespace WHERE e.extname = '"'"'vector'"'"'"' | tr -d '[:space:]')"
sed -i '/^SET transaction_timeout/d' "$DUMP"
if [ -n "$vec_schema" ] && [ "$vec_schema" != "public" ]; then
    sed -i "s/public\.vector/${vec_schema}.vector/g" "$DUMP"
fi
echo "    $(du -h "$DUMP" | cut -f1), vector extension in schema: ${vec_schema:-?}"

echo "3/4 replacing the knowledge base in the pilot database"
docker run --rm -i -e PILOT_DATABASE_URL "$PG_IMAGE" sh -c \
    'psql "$PILOT_DATABASE_URL" -v ON_ERROR_STOP=1 -q -c "DROP SCHEMA IF EXISTS kb CASCADE"' >/dev/null
docker run --rm -i -e PILOT_DATABASE_URL "$PG_IMAGE" sh -c \
    'psql "$PILOT_DATABASE_URL" -v ON_ERROR_STOP=1 -q --single-transaction' < "$DUMP" >/dev/null
rm -f "$DUMP"

echo "4/4 re-applying the database changes that depend on the knowledge base"
docker run --rm -i -e PILOT_DATABASE_URL "$PG_IMAGE" sh -c \
    'psql "$PILOT_DATABASE_URL" -q -c "DELETE FROM public.schema_migrations WHERE filename LIKE '"'"'002%'"'"'"' >/dev/null
DATABASE_URL="$MIGRATE_URL" "$PY" deploy/hf-space/migrate.py --sql-dir db/init

docker run --rm -i -e PILOT_DATABASE_URL "$PG_IMAGE" sh -c \
    'psql "$PILOT_DATABASE_URL" -tA -c "SELECT (SELECT count(*) FROM kb.documents WHERE status = '"'"'active'"'"') || '"'"' documents, '"'"' || (SELECT count(*) FROM kb.chunks) || '"'"' chunks, '"'"' || (SELECT count(*) FROM kb.faq_entries) || '"'"' FAQ entries'"'"'"'
echo "done"
