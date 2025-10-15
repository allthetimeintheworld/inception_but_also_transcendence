# Inception — v1.1 🐳

**A production-ready 3-container Docker architecture using MariaDB**

This repository contains comprehensive documentation, examples, and best practices for building a robust Docker-based application with MariaDB as the persistence layer.

## 🎯 What's included

### Core Architecture
- **3-container setup**: app (web service), worker (background processor), and MariaDB database
- **Production-ready patterns**: health checks, wait-for scripts, graceful shutdown, resource limits
- **Environment-specific configs**: separate dev and prod compose files

### 📚 Documentation (v1.1)

#### Getting Started
- **[QUICKSTART.md](QUICKSTART.md)** — Get running in 5 minutes
- **[ARCHITECTURE.md](ARCHITECTURE.md)** — System design, components, data flow, and scaling
- **[DOCKER-COMPOSE.md](DOCKER-COMPOSE.md)** — Compose setup, healthchecks, and startup ordering

#### Pain Points & Solutions
- **[PAIN-POINTS.md](PAIN-POINTS.md)** — 12+ comprehensive pain points with solutions:
  - MariaDB slow startup & race conditions
  - Environment variable & secrets management  
  - Data persistence & volume management
  - Migrations & schema evolution
  - Network isolation & port exposure
  - Resource limits & OOM kills
  - Logging & observability
  - Connection pooling & exhaustion
  - Timezone & character encoding
  - Backup & disaster recovery
  - Development vs. production parity
  - Container updates & rolling restarts

#### Operations & Production
- **[MIGRATIONS-GUIDE.md](MIGRATIONS-GUIDE.md)** — 4 migration strategies with examples
- **[SECURITY.md](SECURITY.md)** — Secrets, credentials, network hardening, auditing
- **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)** — Common issues and debugging steps
- **[PRODUCTION-CHECKLIST.md](PRODUCTION-CHECKLIST.md)** — Complete pre-launch checklist

### 📦 Example Code

- `app.py` — Flask app with DB connection retry logic and health endpoint
- `worker.py` — Background job processor example
- `migrate.sh` — Database initialization and migration script
- `docker-compose.yml` — Base compose configuration
- `docker-compose.dev.yml` — Development overrides (hot reload, Adminer UI)
- `docker-compose.prod.yml` — Production config (secrets, resource limits, backups)
- `Dockerfile.app` / `Dockerfile.worker` — Multi-stage builds with non-root users
- `config/mariadb/my.cnf` — Tuned MariaDB configuration

### 🛠 Helper Scripts

- `wait-for-it.sh` — Block until MariaDB accepts connections
- `entrypoint.sh` — Container entrypoint with migration support
- `env.example` — Environment variable template
- `.gitignore` — Prevents committing secrets

---

## 🚀 Quick Start

```bash
# 1. Copy environment template
cp env.example .env

# 2. Edit .env with your secrets
nano .env

# 3. Make scripts executable
chmod +x *.sh

# 4. Start services (development)
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d

# 5. Run migrations
docker compose exec app bash /app/migrate.sh

# 6. Test
curl http://localhost:8080/health
```

See **[QUICKSTART.md](QUICKSTART.md)** for detailed setup instructions.

---

## 📋 Key Pain Points Addressed

### 1. MariaDB Startup Race Condition
**Problem**: App crashes because MariaDB isn't ready  
**Solution**: `wait-for-it.sh` + healthchecks + retry logic

### 2. Secrets in `.env` Files
**Problem**: Accidental credential leaks  
**Solution**: Docker secrets for prod, `.gitignore` for dev, secrets manager integration

### 3. Data Persistence
**Problem**: Data loss on container removal  
**Solution**: Named volumes + automated backup container

### 4. Migration Conflicts
**Problem**: Multiple containers racing to run migrations  
**Solution**: Single migration job or advisory locks

See **[PAIN-POINTS.md](PAIN-POINTS.md)** for 12+ detailed pain points with solutions.

---

## 🏗 Architecture Overview

```
┌─────────────┐         ┌─────────────┐         ┌─────────────┐
│     App     │────────▶│   MariaDB   │◀────────│   Worker    │
│  (Flask)    │         │  (Persist)  │         │ (BG Jobs)   │
│  Port 8080  │         │  Volume     │         │             │
└─────────────┘         └─────────────┘         └─────────────┘
       │                                                │
       └────────────────────────────────────────────────┘
                    Internal Docker Network
```

- **app**: HTTP API server with health endpoint
- **worker**: Background job processor
- **db**: MariaDB with persistent volume and healthcheck

See **[ARCHITECTURE.md](ARCHITECTURE.md)** for complete details.

---

## ⚠️ Important Warnings

### Development
- ❌ **Never commit `.env` to git** — use `env.example` as template
- ✅ Use `docker-compose.dev.yml` for local development
- ✅ DB port exposed locally for debugging (port 3306)

### Production
- ❌ **Don't use `.env` files** — use Docker secrets or secrets manager
- ❌ **Don't expose DB port to host** — keep internal only
- ✅ Set resource limits on all containers
- ✅ Configure automated backups (example in `docker-compose.prod.yml`)
- ✅ Use secrets manager (Vault, AWS Secrets Manager)
- ✅ Complete **[PRODUCTION-CHECKLIST.md](PRODUCTION-CHECKLIST.md)** before launch

---

## 📖 Documentation Guide

| If you want to... | Read this |
|-------------------|-----------|
| Get started quickly | [QUICKSTART.md](QUICKSTART.md) |
| Understand the architecture | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Solve startup race conditions | [PAIN-POINTS.md](PAIN-POINTS.md#1-mariadb-slow-startup--race-conditions) |
| Handle migrations safely | [MIGRATIONS-GUIDE.md](MIGRATIONS-GUIDE.md) |
| Secure secrets | [SECURITY.md](SECURITY.md) |
| Debug an issue | [TROUBLESHOOTING.md](TROUBLESHOOTING.md) |
| Prepare for production | [PRODUCTION-CHECKLIST.md](PRODUCTION-CHECKLIST.md) |

---

## 🔧 Development Workflow

```bash
# Start development environment
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d

# View logs
docker compose logs -f app

# Make code changes (hot reload enabled in dev)
# ...

# Rebuild after dependency changes
docker compose build app
docker compose up -d app

# Run tests
docker compose exec app pytest

# Check DB in Adminer
# Open http://localhost:8081
```

---

## 🚢 Production Deployment

```bash
# 1. Set up secrets (using Docker Swarm secrets example)
echo "super_secure_password" | docker secret create mysql_root_password -
echo "app_password" | docker secret create mysql_password -

# 2. Deploy with production config
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# 3. Run migrations
docker compose run --rm app python migrate.py

# 4. Monitor
docker compose ps
docker compose logs -f
```

See **[PRODUCTION-CHECKLIST.md](PRODUCTION-CHECKLIST.md)** for complete deployment guide.

---

## 🤝 Contributing

Improvements welcome! Please ensure:
- Documentation is updated
- Examples are tested
- Security best practices followed

---

## 📝 License

This is example documentation and code for educational purposes.

---

## 🔗 Related Resources

- [Docker Compose documentation](https://docs.docker.com/compose/)
- [MariaDB documentation](https://mariadb.com/kb/en/)
- [12-Factor App methodology](https://12factor.net/)
- [Docker security best practices](https://docs.docker.com/engine/security/)

---

**Version**: 1.1  
**Last updated**: October 15, 2025
# inception_but_also_transcendence
