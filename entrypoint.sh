#!/usr/bin/env bash
set -e

# entrypoint for app and worker containers
# Wait for DB to be reachable, then run migrations and start the service

DB_HOST=${DATABASE_HOST:-db}
DB_PORT=${DATABASE_PORT:-3306}

/app/wait-for-it.sh "$DB_HOST" "$DB_PORT" -- echo "DB ready"

# Run migrations if present
if [ -f /app/migrate.sh ]; then
  echo "Running migrations..."
  /app/migrate.sh || {
    echo "Migrations failed"
    exit 1
  }
fi

# Exec actual command
exec "$@"
