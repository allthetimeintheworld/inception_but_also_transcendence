# Docker Compose — Example and explanation

This file explains the example `docker-compose.yml` included in the repo and the strategies used to handle MariaDB slow startup and secrets.

## Key points

- Use a `wait-for-it.sh` or `wait-for` script for the `app` and `worker` containers to wait until MariaDB is accepting connections.
- Use Docker healthchecks for MariaDB so orchestrators can tell when the DB is healthy.
- Avoid publishing the DB port to host unless needed for local debugging.
- Example compose demonstrates a named volume for DB data and environment variable passing via `.env`.

## Limitations of Compose
- `depends_on` does NOT wait for service readiness — only for container start. Use healthchecks and wait-for scripts for readiness.
- Compose healthcheck results are not automatically used to reorder or restart dependent services (unless you use external orchestrators or extra tooling).

## Recommended improvements
- Run migrations in a one-off job with `docker compose run --rm app migrate` after DB is healthy.
- Use a tiny-init container that blocks until DB is ready and then triggers `app` startup.
- Consider `restart: on-failure` for app and worker or a process supervisor.

## Files in this repo
- `docker-compose.yml` — example setup
- `wait-for-it.sh` — blocking script used in `command` or `entrypoint`
- `entrypoint.sh` — shows how to wait and run database migrations before starting the app

## Notes about `.env`
- `docker compose` automatically reads `.env` in the compose folder and injects variables into `docker-compose.yml`. Do not commit `.env`.
- For production, use Docker secrets or an external secrets store.

