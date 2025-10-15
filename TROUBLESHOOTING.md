# Troubleshooting — Common pain points and fixes

This file lists common issues you may encounter with the 3-container setup and how to resolve them.

## 1) MariaDB takes longer to initialize than app/worker
Symptoms:
- App or worker crash on startup with "Can't connect to MySQL" or similar error.
Fixes:
- Use `wait-for-it.sh` or an entrypoint script to block until MariaDB responds.
- Use healthcheck in `docker-compose.yml` and run migrations after DB passes healthcheck.

## 2) Environment variable secrets leaked or committed
Symptoms:
- Secrets committed to git, or `.env` included in repos.
Fixes:
- Add `.env` to `.gitignore`.
- Use `git filter-repo`/BFG to remove secrets from history if necessary.
- Move to secrets manager for production credentials.

## 3) Data persistence issues
Symptoms:
- DB data lost when container removed.
Fixes:
- Use named Docker volumes for `/var/lib/mysql`.
- Ensure proper ownership and permissions on host bind mounts.

## 4) Port conflicts on host
Symptoms:
- Compose fails to start due to port already in use.
Fixes:
- Remove host port bindings for DB in production, or change host ports in compose.

## 5) Migrations run multiple times or fail during race conditions
Symptoms:
- Duplicate schema changes or migration failures when scaling multiple app replicas.
Fixes:
- Run migrations as a one-off job, or use leader election for running migrations.
- Use a dedicated migration container or CI step to apply migrations before deploying new app replicas.

## 6) Slow queries or DB resource exhaustion
Symptoms:
- High load, slow responses, connection errors.
Fixes:
- Check `SHOW PROCESSLIST`, slow query log.
- Add indexes, optimize queries, increase DB resources, or move to a managed service.

## Useful commands
- View logs: `docker compose logs -f app`
- Check DB health: `docker compose ps` and `docker inspect --format='{{json .State.Health}}' inception_db_1`
- Exec into DB: `docker compose exec db mysql -u root -p`

## When to escalate
- Repeated corruption, failing restores, or unknown networking errors should trigger escalation to an ops engineer.
