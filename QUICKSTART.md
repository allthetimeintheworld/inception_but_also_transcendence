# Quick Start Guide

Get the Inception 3-container system running in 5 minutes.

---

## Prerequisites

- Docker 20.10+ and Docker Compose v2.0+
- 4GB RAM minimum
- Git

Check versions:
```bash
docker --version
docker compose version
```

---

## Initial setup

### 1. Clone and navigate
```bash
cd /home/jadyar/Desktop/Inception
```

### 2. Create environment file
```bash
cp env.example .env
```

### 3. Edit `.env` with your secrets
```bash
nano .env
```

Set strong passwords:
```env
MYSQL_ROOT_PASSWORD=super_secure_root_pass_123
MYSQL_DATABASE=inception_db
MYSQL_USER=inception_user
MYSQL_PASSWORD=secure_app_pass_456
```

**Important**: Never commit `.env` to git!

### 4. Make scripts executable
```bash
chmod +x wait-for-it.sh entrypoint.sh migrate.sh
```

---

## Development setup

### Start all services
```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
```

### Check status
```bash
docker compose ps
```

You should see:
- `inception_db` (healthy)
- `inception_app` (running)
- `inception_worker` (running)
- `adminer` (running) - DB admin UI

### View logs
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f app
```

### Access services
- App: http://localhost:8080
- Health check: http://localhost:8080/health
- Adminer (DB UI): http://localhost:8081
  - System: MySQL
  - Server: db
  - Username: inception_user
  - Password: (from your .env)
  - Database: inception_db

### Run migrations
```bash
docker compose exec app bash /app/migrate.sh
```

### Test the API
```bash
curl http://localhost:8080/health
curl http://localhost:8080/api/users
```

---

## Common commands

### Stop services
```bash
docker compose down
```

### Stop and remove volumes (deletes data!)
```bash
docker compose down -v
```

### Restart a service
```bash
docker compose restart app
```

### Exec into container
```bash
docker compose exec app bash
docker compose exec db mysql -u root -p
```

### View resource usage
```bash
docker stats
```

### Rebuild after code changes
```bash
docker compose build app worker
docker compose up -d app worker
```

---

## Troubleshooting

### App can't connect to database
Check DB health:
```bash
docker compose ps db
docker compose logs db
```

Wait for DB to be healthy:
```bash
docker compose exec db mysqladmin ping -h localhost
```

### Port already in use
Change ports in `docker-compose.dev.yml`:
```yaml
app:
  ports:
    - "8081:8080"  # Changed from 8080
```

### Permissions issues
Fix script permissions:
```bash
chmod +x *.sh
```

### See more details
Check `TROUBLESHOOTING.md` for comprehensive debugging steps.

---

## Next steps

1. Read `ARCHITECTURE.md` for system design
2. Review `PAIN-POINTS.md` for common issues
3. Check `SECURITY.md` for production hardening
4. Follow `PRODUCTION-CHECKLIST.md` before deploying to production

---

## Clean shutdown

```bash
# Stop services (keeps data)
docker compose down

# Stop and remove everything including volumes
docker compose down -v

# Remove images too
docker compose down -v --rmi all
```

---

## Getting help

- Check logs: `docker compose logs -f [service]`
- Inspect container: `docker inspect inception_app`
- Network issues: `docker network ls` and `docker network inspect inception_default`
- Read documentation in this repo

## Development workflow

1. Make code changes
2. Rebuild: `docker compose build app`
3. Restart: `docker compose up -d app`
4. Check logs: `docker compose logs -f app`
5. Test: `curl http://localhost:8080/health`
