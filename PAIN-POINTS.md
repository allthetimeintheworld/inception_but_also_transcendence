# Comprehensive Pain Points — Inception 3-container system

This document exhaustively covers common and advanced pain points when running a 3-container Docker setup with MariaDB.

---

## 1. MariaDB slow startup & race conditions

### Problem
MariaDB initialization takes significantly longer than stateless containers (app/worker). The database must:
- Initialize the data directory (`/var/lib/mysql`)
- Create system tables
- Apply initial configuration
- Start accepting connections

This can take 10-30 seconds on first run, or even longer on slow storage.

### Symptoms
- App/worker containers crash with "Connection refused" or "Unknown database"
- Restart loops in logs
- `depends_on` in docker-compose doesn't prevent this

### Why `depends_on` is insufficient
- `depends_on` only ensures containers **start** in order
- It does NOT wait for services to be **ready**
- MariaDB container may be "started" but not accepting connections

### Solutions

#### A) Use healthchecks + condition (Docker Compose v2.1+, deprecated in v3, restored in v3.9+)
```yaml
services:
  db:
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
      interval: 10s
      timeout: 5s
      retries: 10
  
  app:
    depends_on:
      db:
        condition: service_healthy
```

**Caveat**: `condition: service_healthy` may not be supported in all orchestrators (Kubernetes doesn't use Docker Compose healthchecks).

#### B) Wait-for script in entrypoint
Include `wait-for-it.sh` or similar and wrap your app command:
```bash
./wait-for-it.sh db:3306 -- python app.py
```

#### C) Application-level retry logic
Implement exponential backoff in your app's DB connection initialization:
```python
import time
import mysql.connector

def connect_with_retry(max_retries=10):
    for i in range(max_retries):
        try:
            conn = mysql.connector.connect(host='db', user='...', password='...')
            return conn
        except mysql.connector.Error as e:
            print(f"DB not ready, retrying... ({i+1}/{max_retries})")
            time.sleep(2 ** i)  # exponential backoff
    raise Exception("Failed to connect to database")
```

#### D) Init container pattern (Kubernetes-style)
Run a separate "init" container that blocks until DB is ready, then starts app:
```yaml
app:
  depends_on:
    - db-init
    
db-init:
  image: alpine
  command: sh -c 'until nc -z db 3306; do sleep 1; done'
  depends_on:
    - db
```

---

## 2. Environment variable & secrets management

### Problem
Docker Compose reads `.env` files automatically, making it easy to accidentally:
- Commit secrets to git
- Share `.env` files insecurely
- Leak credentials in logs or error messages

### Why this is critical
- `.env` files are plaintext
- Git history retains deleted secrets unless forcibly removed
- Rotating credentials requires manual `.env` updates everywhere

### Solutions

#### A) Never commit `.env` — use `.env.example`
```bash
# In .gitignore
.env
.env.local
*.secret
```

Provide `env.example` as a template:
```
MYSQL_ROOT_PASSWORD=CHANGE_ME
MYSQL_USER=app_user
```

#### B) Use Docker secrets (Swarm/Kubernetes)
```yaml
secrets:
  db_password:
    external: true

services:
  db:
    secrets:
      - db_password
    environment:
      MYSQL_PASSWORD_FILE: /run/secrets/db_password
```

#### C) External secrets manager
Integrate HashiCorp Vault, AWS Secrets Manager, or Azure Key Vault:
```bash
# Fetch secret at runtime
export MYSQL_PASSWORD=$(vault kv get -field=password secret/db)
docker compose up
```

#### D) Encrypted .env with SOPS or git-crypt
Encrypt `.env` in the repo and decrypt at deployment time:
```bash
sops -d .env.encrypted > .env
docker compose up
```

### Additional risks
- **Logs**: Ensure passwords aren't printed in logs (use `***` masking)
- **Error messages**: DB connection errors may expose credentials
- **Container inspect**: `docker inspect` shows environment variables — use secrets instead

---

## 3. Data persistence & volume management

### Problem
- Data loss when containers are removed
- Permissions issues on host-mounted volumes
- Backup and restore complexity

### Symptoms
- Database resets after `docker compose down -v`
- `chown: permission denied` errors
- Slow DB performance with host bind mounts

### Solutions

#### A) Use named Docker volumes (recommended)
```yaml
volumes:
  mariadb_data:
    driver: local
```
- Managed by Docker
- Survives container removal (unless `-v` flag used)
- Better performance than bind mounts on macOS/Windows

#### B) Host bind mounts (for backups/dev)
```yaml
volumes:
  - ./mariadb-data:/var/lib/mysql
```
**Warning**: Ownership issues may occur. Set UID/GID:
```dockerfile
RUN chown -R mysql:mysql /var/lib/mysql
```

#### C) Backup strategy
```bash
# Backup
docker compose exec db mysqldump -u root -p$MYSQL_ROOT_PASSWORD --all-databases > backup.sql

# Restore
docker compose exec -T db mysql -u root -p$MYSQL_ROOT_PASSWORD < backup.sql
```

Automate with cron or backup sidecar container.

#### D) Volume ownership
If using bind mounts, match container user with host user:
```yaml
services:
  db:
    user: "1000:1000"  # Match host UID/GID
```

---

## 4. Migrations & schema evolution

### Problem
- Running migrations before DB is ready
- Multiple containers racing to run migrations
- Failed migrations leaving DB in inconsistent state

### Solutions

#### A) Run migrations in entrypoint (single replica)
```bash
#!/bin/bash
./wait-for-it.sh db:3306
python manage.py migrate
exec python app.py
```

#### B) Dedicated migration job
```bash
docker compose run --rm app python manage.py migrate
docker compose up app worker
```

#### C) Migration locking (multiple replicas)
Use advisory locks or migration tools with built-in locking:
- Django: migrations are transactional
- Alembic: use `--sql` flag and apply via single admin connection
- Flyway/Liquibase: built-in locking

#### D) Blue-green deployment with backward-compatible migrations
- Deploy new code with backward-compatible schema changes
- Run migrations after new code is deployed
- Remove old code

---

## 5. Network isolation & port exposure

### Problem
- Accidentally exposing MariaDB to the internet
- Containers can't communicate across custom networks
- Port conflicts on host

### Solutions

#### A) Don't publish DB port in production
```yaml
# BAD (in production)
db:
  ports:
    - "3306:3306"  # Exposed to host!

# GOOD
db:
  expose:
    - "3306"  # Only accessible on Docker network
```

#### B) Use internal network
```yaml
networks:
  internal:
    internal: true  # No external access

services:
  db:
    networks:
      - internal
```

#### C) Firewall rules
Even if port is published, use host firewall:
```bash
ufw deny 3306
ufw allow from 172.16.0.0/12 to any port 3306  # Docker network only
```

---

## 6. Resource limits & OOM kills

### Problem
- MariaDB consumes all available memory
- Containers killed by OOM (Out of Memory) killer
- Noisy neighbor problem (one service starving others)

### Solutions

#### A) Set resource limits
```yaml
services:
  db:
    deploy:
      resources:
        limits:
          memory: 512M
          cpus: '1.0'
        reservations:
          memory: 256M
```

#### B) Tune MariaDB configuration
```ini
[mysqld]
innodb_buffer_pool_size = 256M  # Primary cache
max_connections = 50             # Limit concurrent connections
query_cache_size = 0             # Disable if using InnoDB
```

#### C) Monitor with cAdvisor or Prometheus
Set up monitoring and alerts for:
- Memory usage > 80%
- High CPU usage
- Connection pool exhaustion

---

## 7. Logging & observability

### Problem
- Logs disappear when containers are removed
- No centralized logging
- Difficult to debug issues across multiple containers

### Solutions

#### A) Configure Docker logging driver
```yaml
services:
  app:
    logging:
      driver: json-file
      options:
        max-size: "10m"
        max-file: "3"
```

#### B) Send logs to external system
```yaml
logging:
  driver: syslog
  options:
    syslog-address: "tcp://logstash:5000"
```

#### C) Use structured logging in application
```python
import logging
import json

logging.basicConfig(format='%(message)s')
logger = logging.getLogger(__name__)

logger.info(json.dumps({
    'event': 'user_login',
    'user_id': 123,
    'timestamp': '2025-10-15T10:00:00Z'
}))
```

#### D) MariaDB slow query log
```ini
[mysqld]
slow_query_log = 1
slow_query_log_file = /var/log/mysql/slow.log
long_query_time = 2
```

---

## 8. Connection pooling & connection exhaustion

### Problem
- App opens too many connections
- MariaDB hits max_connections limit
- Connection leaks in application code

### Symptoms
```
ERROR 1040 (HY000): Too many connections
```

### Solutions

#### A) Use connection pooling in app
```python
# Python example
from sqlalchemy import create_engine

engine = create_engine(
    'mysql://user:pass@db/dbname',
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True  # Verify connections before using
)
```

#### B) Increase MariaDB max_connections
```ini
[mysqld]
max_connections = 150
```

#### C) Monitor active connections
```sql
SHOW PROCESSLIST;
SHOW STATUS LIKE 'Threads_connected';
```

#### D) Close connections properly
```python
# Always use context managers
with engine.connect() as conn:
    result = conn.execute("SELECT ...")
# Connection returned to pool automatically
```

---

## 9. Timezone & character encoding issues

### Problem
- Data stored in wrong timezone
- Character encoding issues (emoji, special characters)
- Inconsistent behavior across environments

### Solutions

#### A) Set timezone explicitly
```yaml
services:
  db:
    environment:
      TZ: UTC
```

In MariaDB config:
```ini
[mysqld]
default-time-zone = '+00:00'
```

#### B) Use UTF-8 everywhere
```ini
[client]
default-character-set = utf8mb4

[mysql]
default-character-set = utf8mb4

[mysqld]
character-set-server = utf8mb4
collation-server = utf8mb4_unicode_ci
```

Create databases with explicit encoding:
```sql
CREATE DATABASE mydb 
  CHARACTER SET utf8mb4 
  COLLATE utf8mb4_unicode_ci;
```

---

## 10. Backup & disaster recovery

### Problem
- No automated backups
- Backups not tested
- Long recovery times

### Solutions

#### A) Automated backup container
```yaml
services:
  backup:
    image: alpine
    volumes:
      - mariadb_data:/var/lib/mysql:ro
      - ./backups:/backups
    command: |
      sh -c 'while true; do
        mysqldump -h db -u root -p$$MYSQL_ROOT_PASSWORD --all-databases > /backups/backup-$$(date +%Y%m%d-%H%M%S).sql
        find /backups -name "backup-*.sql" -mtime +7 -delete
        sleep 86400
      done'
```

#### B) Point-in-time recovery
Enable binary logs:
```ini
[mysqld]
log_bin = /var/log/mysql/mysql-bin.log
expire_logs_days = 7
```

#### C) Test restores regularly
```bash
# Monthly test restore to staging
docker compose -f docker-compose.staging.yml down -v
docker compose -f docker-compose.staging.yml up -d db
cat latest-backup.sql | docker compose -f docker-compose.staging.yml exec -T db mysql -u root -p
```

---

## 11. Development vs. Production parity

### Problem
- Works on dev machine but fails in production
- Different Docker versions
- Missing dependencies

### Solutions

#### A) Use multi-stage builds
```dockerfile
# Build stage
FROM node:18 AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production

# Production stage
FROM node:18-alpine
COPY --from=builder /app/node_modules ./node_modules
COPY . .
CMD ["node", "server.js"]
```

#### B) Pin versions everywhere
```yaml
services:
  db:
    image: mariadb:10.11.5  # Exact version, not :latest
```

#### C) Use override files
```bash
# Development
docker compose -f docker-compose.yml -f docker-compose.dev.yml up

# Production
docker compose -f docker-compose.yml -f docker-compose.prod.yml up
```

---

## 12. Container update & rolling restart

### Problem
- Downtime during updates
- Database locks during restarts
- Connection drops

### Solutions

#### A) Health-aware rolling updates
```yaml
services:
  app:
    deploy:
      update_config:
        parallelism: 1
        delay: 10s
        order: start-first  # Start new before stopping old
```

#### B) Graceful shutdown
```dockerfile
# Add SIGTERM handler in app
STOPSIGNAL SIGTERM
```

```python
import signal
import sys

def graceful_shutdown(sig, frame):
    print("Shutting down gracefully...")
    # Close DB connections, finish requests
    sys.exit(0)

signal.signal(signal.SIGTERM, graceful_shutdown)
```

#### C) Read replicas for zero-downtime
- Use MariaDB replication
- Route reads to replicas during master update

---

## Summary of critical pain points

| Pain Point | Severity | Mitigation |
|------------|----------|------------|
| DB startup race | High | wait-for script + healthcheck |
| Secrets in .env | Critical | secrets manager or encryption |
| Data loss | Critical | named volumes + backup strategy |
| Migration conflicts | Medium | single migration job or locking |
| Network exposure | High | don't publish DB port |
| OOM kills | Medium | resource limits + monitoring |
| Connection leaks | Medium | connection pooling |
| No backups | Critical | automated backup + test restores |

---

## Next steps
1. Implement wait-for script and healthchecks
2. Move secrets to secrets manager
3. Set up automated backups and test restore
4. Add monitoring and alerting
5. Document runbooks for common failures
