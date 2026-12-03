#!/bin/sh
# Container entrypoint: fix volume ownership, wait for the database,
# migrate, seed, then run the CMD (as the unprivileged "app" user).
set -eu

UPLOAD_DIR="${UPLOAD_DIR:-/app/uploads}"

# PaaS providers (Railway, Render, ...) mount persistent disks as root.
# Fix ownership on the mount point, then re-run this same entrypoint as the
# unprivileged "app" user so migrations and seeding still happen.
if [ "$(id -u)" = "0" ]; then
    mkdir -p /app/data "$UPLOAD_DIR" 2>/dev/null || true
    chown app:app /app/data 2>/dev/null || true
    chown app:app "$UPLOAD_DIR" 2>/dev/null || true
    exec gosu app "$0" "$@"
fi

mkdir -p data "$UPLOAD_DIR"

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
    echo "Running database migrations..."
    attempt=0
    until alembic upgrade head; do
        attempt=$((attempt + 1))
        if [ "$attempt" -ge 30 ]; then
            echo "Database is not reachable after 30 attempts; giving up." >&2
            exit 1
        fi
        echo "Database not ready (attempt $attempt/30), retrying in 2s..."
        sleep 2
    done
fi

if [ "${SEED_DB:-true}" = "true" ]; then
    echo "Seeding default data (idempotent)..."
    python -m database.seeders.seed || echo "Seeding skipped (already present or failed)."
fi

exec "$@"
