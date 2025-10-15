# Architecture Model — Inception (3-container Docker system)

## Overview
This document describes a 3-container architecture:

- app — the application container (web server / API). Runs the app server and performs migrations at startup.
- worker — a background worker / job processor (optional but included as second service).
- db (MariaDB) — relational database, stateful, persistent storage using a Docker volume.

All containers run on a single Docker network and use environment variables for configuration.

## High-level component responsibilities
- app: Handles HTTP requests, business logic, and migrations. Depends on `db` availability.
- worker: Processes background tasks and jobs; may also depend on `db`.
- db: MariaDB instance storing persistent state. Exposes port 3306 to the internal network only.

## Data flow
1. Client -> app (HTTP)
2. app -> db (SQL queries)
3. worker -> db (long-running/background updates)

## Networking
- Create a user-defined bridge network in the compose file (default compose network is fine).
- Do not publish DB port to the host in production; keep DB internal and reachable via service name `db`.

## Storage & Persistence
- Use a named Docker volume for MariaDB data: `mariadb_data` mapped to `/var/lib/mysql`.
- Ensure consistent UID/GID for mounted volumes if using bind mounts on host.

## Startup ordering & health
- MariaDB typically needs more time to initialize than stateless services.
- Use healthchecks on MariaDB and `wait-for` logic in `app` and `worker` to avoid crash loops.
- Do not rely solely on `depends_on` for readiness; `depends_on` only controls start order.

## Failover & scaling
- This 3-container setup is for development. For production:
  - Use managed DB or cluster (Galera cluster, managed MariaDB).
  - Scale `app` and `worker` horizontally; they are stateless and should share the DB.
  - Introduce a load balancer or reverse proxy (Traefik / Nginx) in front of `app` services.

## Backups
- Regularly backup the MariaDB volume using `mysqldump` or filesystem snapshot tools.
- Store backups off-host (S3, remote storage) and test restores.

## Healthchecks & readiness
- MariaDB healthcheck: check socket or run `mysqladmin ping`.
- App healthcheck: HTTP GET /health returning 200 when healthy.

## Security
- Use a secrets manager for DB credentials (Docker secrets, Vault, environment variable injection with enforced protection in CI/CD).
- Ensure TLS termination at the edge and secure internal traffic if required.

## Operational runbook (short)
- Start: `docker compose up -d`
- Check logs: `docker compose logs -f app` / `docker compose logs -f db`
- Backup: run `mysqldump` against the container or host-mounted port.
- Restore: stop app and worker, restore DB volume, start services.

## Assumptions
- This is a single-host Docker Compose development setup.
- App and worker are containerized and can wait for DB readiness using scripts.

## Next steps
- Add CI to run migrations and tests.
- Replace `.env` usage with a secrets manager for production.
- Replace single MariaDB with a highly available cluster for production.
