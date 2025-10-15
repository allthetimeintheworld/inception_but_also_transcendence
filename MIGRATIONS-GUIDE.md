# Database Migration Strategy Guide

This document explains how to handle database migrations safely in the 3-container system.

---

## Migration challenges

1. **Timing**: Migrations must run after DB is ready but before app starts serving traffic
2. **Concurrency**: Multiple app replicas may try to run migrations simultaneously
3. **Rollback**: Failed migrations can leave DB in inconsistent state
4. **Zero-downtime**: Need backward-compatible changes for blue-green deployments

---

## Strategy 1: Single migration job (recommended)

Run migrations as a separate one-off job before starting app services.

### docker-compose approach
```bash
# 1. Start DB only
docker compose up -d db

# 2. Wait for DB to be ready
docker compose exec db mysqladmin ping -h localhost --silent

# 3. Run migrations
docker compose run --rm app python manage.py migrate

# 4. Start app and worker
docker compose up -d app worker
```

### Pros
- No race conditions
- Clear separation of concerns
- Easy to add to CI/CD

### Cons
- Requires manual orchestration
- Not automatic with `docker compose up`

---

## Strategy 2: Init container (Kubernetes-style)

Use a separate init container that runs migrations, then starts app.

### docker-compose.yml
```yaml
services:
  migrations:
    build: .
    command: python manage.py migrate
    depends_on:
      db:
        condition: service_healthy
    restart: on-failure
    
  app:
    build: .
    depends_on:
      migrations:
        condition: service_completed_successfully
```

### Pros
- Automatic with `docker compose up`
- Built into compose file

### Cons
- `condition: service_completed_successfully` requires Docker Compose v1.29+
- More complex compose file

---

## Strategy 3: Migration locking in entrypoint

Use advisory locks or migration framework locking.

### Example with PostgreSQL advisory locks (adapt for MySQL)
```python
# migrations/runner.py
import mysql.connector
import time

def run_migrations_with_lock():
    conn = mysql.connector.connect(host='db', user='root', password='...')
    cursor = conn.cursor()
    
    # Acquire advisory lock (MySQL GET_LOCK)
    cursor.execute("SELECT GET_LOCK('migration_lock', 30)")
    result = cursor.fetchone()
    
    if result[0] == 1:  # Lock acquired
        try:
            print("Running migrations...")
            # Run actual migrations
            from alembic import command
            from alembic.config import Config
            alembic_cfg = Config("alembic.ini")
            command.upgrade(alembic_cfg, "head")
        finally:
            cursor.execute("SELECT RELEASE_LOCK('migration_lock')")
    else:
        print("Another process is running migrations, skipping...")
    
    cursor.close()
    conn.close()
```

### entrypoint.sh
```bash
#!/bin/bash
./wait-for-it.sh db:3306
python migrations/runner.py
exec python app.py
```

### Pros
- Safe with multiple app replicas
- Automatic

### Cons
- More complex code
- Lock timeout must be tuned

---

## Strategy 4: Backward-compatible migrations

Write migrations that work with both old and new code.

### Process
1. **Phase 1**: Add new column, keep old column
   ```sql
   ALTER TABLE users ADD COLUMN email_new VARCHAR(255);
   -- Copy data: UPDATE users SET email_new = email;
   ```

2. **Deploy new code** that writes to both columns

3. **Phase 2**: Drop old column
   ```sql
   ALTER TABLE users DROP COLUMN email;
   ALTER TABLE users RENAME COLUMN email_new TO email;
   ```

### Pros
- Zero downtime
- Safe rollback

### Cons
- Requires multiple deployment phases
- More complex

---

## Tools

### Alembic (Python)
```bash
# Generate migration
alembic revision --autogenerate -m "add user email"

# Apply migrations
alembic upgrade head

# Rollback one version
alembic downgrade -1
```

### Django migrations
```bash
# Create migration
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Rollback
python manage.py migrate app_name 0001_previous_migration
```

### Flyway (Java/any)
```bash
flyway migrate
flyway info
flyway repair  # Fix failed migration
```

### Liquibase (XML-based, any language)
```bash
liquibase update
liquibase rollback --count 1
```

---

## CI/CD integration

### GitLab CI example
```yaml
stages:
  - build
  - migrate
  - deploy

build:
  stage: build
  script:
    - docker build -t myapp:$CI_COMMIT_SHA .
    - docker push myapp:$CI_COMMIT_SHA

migrate:
  stage: migrate
  script:
    - docker compose -f docker-compose.prod.yml up -d db
    - docker compose -f docker-compose.prod.yml run --rm app python manage.py migrate
  only:
    - main

deploy:
  stage: deploy
  script:
    - docker compose -f docker-compose.prod.yml up -d app worker
  only:
    - main
```

---

## Testing migrations

### Before production
1. **Test on copy of production data**
   ```bash
   # Restore backup to staging
   cat prod-backup.sql | docker compose exec -T db mysql -u root -p
   
   # Run migrations
   docker compose run --rm app python manage.py migrate
   ```

2. **Test rollback**
   ```bash
   # Rollback migration
   alembic downgrade -1
   
   # Verify app still works
   curl http://localhost:8080/health
   ```

3. **Load test**
   ```bash
   # Ensure migrations don't lock tables too long
   ab -n 1000 -c 10 http://localhost:8080/api/users
   ```

---

## Monitoring migrations

### Log migration success/failure
```python
import logging

logging.info("Migration started", extra={
    "migration": "0001_add_user_email",
    "timestamp": datetime.utcnow().isoformat()
})

# Run migration

logging.info("Migration completed", extra={
    "migration": "0001_add_user_email", 
    "duration_ms": 1234
})
```

### Alert on failed migrations
```yaml
# Prometheus alert
alert: MigrationFailed
expr: migration_failure_total > 0
for: 1m
annotations:
  summary: "Database migration failed"
```

---

## Troubleshooting

### Migration stuck
```sql
-- Check for locks
SHOW PROCESSLIST;

-- Kill blocking query
KILL <process_id>;
```

### Dirty migration state
```bash
# Mark migration as complete manually (use with caution)
alembic stamp head
```

### Schema drift
```bash
# Compare actual schema vs. expected
mysqldump --no-data db_name | diff - expected_schema.sql
```

---

## Best practices

1. **Always test migrations on production copy**
2. **Keep migrations small and atomic**
3. **Avoid data migrations in schema migrations** (run separate scripts)
4. **Use transactions** where possible
5. **Have a rollback plan** for every migration
6. **Monitor migration duration** — long migrations block deploys
7. **Document breaking changes** clearly
8. **Use version control** for migrations (don't edit old migrations)

---

## Example migration checklist

- [ ] Migration tested on staging with production data
- [ ] Migration duration < 30 seconds (or maintenance window scheduled)
- [ ] Rollback tested
- [ ] Breaking changes documented
- [ ] Team notified of deployment window
- [ ] Monitoring dashboard open during deployment
- [ ] Rollback plan ready
