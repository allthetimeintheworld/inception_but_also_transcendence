# Architecture Diagrams

Visual representations of the Inception system architecture.

---

## System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        Host Machine                          │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │              Docker Network (bridge)                    │ │
│  │                                                          │ │
│  │   ┌──────────────┐      ┌──────────────┐               │ │
│  │   │     App      │      │    Worker    │               │ │
│  │   │  Container   │      │  Container   │               │ │
│  │   │              │      │              │               │ │
│  │   │  Flask API   │      │ Background   │               │ │
│  │   │  Port 8080   │      │   Jobs       │               │ │
│  │   └──────┬───────┘      └──────┬───────┘               │ │
│  │          │                     │                        │ │
│  │          └──────────┬──────────┘                        │ │
│  │                     │                                   │ │
│  │                     ▼                                   │ │
│  │          ┌──────────────────┐                           │ │
│  │          │     MariaDB      │                           │ │
│  │          │   Container      │                           │ │
│  │          │                  │                           │ │
│  │          │  Port 3306       │                           │ │
│  │          │  (internal)      │                           │ │
│  │          └────────┬─────────┘                           │ │
│  │                   │                                     │ │
│  │                   ▼                                     │ │
│  │          ┌──────────────────┐                           │ │
│  │          │  Named Volume    │                           │ │
│  │          │  mariadb_data    │                           │ │
│  │          │  /var/lib/mysql  │                           │ │
│  │          └──────────────────┘                           │ │
│  └──────────────────────────────────────────────────────────┘ │
│                                                              │
│  Port 8080 exposed ──────────────────────────────────────▶  │
└─────────────────────────────────────────────────────────────┘
         ▲
         │
    Internet / Users
```

---

## Container Startup Sequence

```
1. docker compose up
        │
        ▼
2. Start DB container
        │
        ├─▶ Initialize /var/lib/mysql
        │
        ├─▶ Create system tables
        │
        ├─▶ Start mysqld
        │
        └─▶ Healthcheck passes ✓
                │
                ▼
3. Start App & Worker (depends_on DB healthy)
        │
        ├─▶ Run entrypoint.sh
        │     │
        │     ├─▶ wait-for-it.sh db:3306 ✓
        │     │
        │     ├─▶ Run migrations (if present)
        │     │
        │     └─▶ Start application
        │
        └─▶ Services ready ✓
```

---

## Data Flow

```
User Request Flow:
┌──────┐
│Client│
└───┬──┘
    │ HTTP GET /api/users
    ▼
┌─────────────┐
│  App (8080) │
└──────┬──────┘
       │ SELECT * FROM users
       ▼
┌──────────────┐
│   MariaDB    │
│   (3306)     │
└──────┬───────┘
       │ Result set
       ▼
┌─────────────┐
│     App     │
└──────┬──────┘
       │ JSON response
       ▼
┌──────┐
│Client│
└──────┘

Background Job Flow:
┌────────┐
│ Worker │
└────┬───┘
     │ Poll for jobs
     ▼
┌──────────────┐
│   MariaDB    │
│ SELECT job   │
│ WHERE        │
│ status='pending'
└──────┬───────┘
       │ Job data
       ▼
┌────────┐
│ Worker │
│ Process│
└────┬───┘
     │ UPDATE job status
     ▼
┌──────────────┐
│   MariaDB    │
│ UPDATE job   │
│ SET status=  │
│ 'completed'  │
└──────────────┘
```

---

## Network Topology

```
Development (docker-compose.dev.yml):
┌──────────────────────────────────────────┐
│             Host Network                 │
│                                          │
│  Port 8080 ──▶ App:8080                 │
│  Port 3306 ──▶ DB:3306 (for dev tools)  │
│  Port 8081 ──▶ Adminer:8080             │
└──────────────────────────────────────────┘

Production (docker-compose.prod.yml):
┌──────────────────────────────────────────┐
│             Host Network                 │
│                                          │
│  Port 80/443 ──▶ Reverse Proxy          │
│                  (Nginx/Traefik)         │
│                      │                   │
│                      ▼                   │
│              ┌───────────────┐           │
│              │ Internal Net  │           │
│              │               │           │
│              │  App:8080     │           │
│              │  DB:3306 ✗    │  (not    │
│              │  (internal)   │   exposed)│
│              └───────────────┘           │
└──────────────────────────────────────────┘
```

---

## Volume Management

```
Container Lifecycle:
┌─────────────────┐
│  docker compose │
│       up        │
└────────┬────────┘
         │
         ▼
┌────────────────────────┐
│  Create containers     │
│  Create volume if new  │
└────────┬───────────────┘
         │
         ▼
┌────────────────────────┐
│  Mount volume to       │
│  /var/lib/mysql in DB  │
└────────┬───────────────┘
         │
         ▼
┌────────────────────────┐
│  MariaDB writes data   │
│  (persistent)          │
└────────┬───────────────┘
         │
         ▼
┌────────────────────────┐
│  docker compose down   │
│  (volume preserved)    │
└────────────────────────┘

         OR

┌────────────────────────┐
│  docker compose        │
│  down -v               │
│  (volume deleted! ✗)   │
└────────────────────────┘
```

---

## Secrets Management (Production)

```
Development:
┌─────────┐
│  .env   │ ───▶ docker-compose reads ───▶ ENV vars in container
│ (local) │
└─────────┘

Production (Docker Secrets):
┌──────────────┐
│ Secret Store │
│  (Vault/AWS) │
└──────┬───────┘
       │
       ▼
┌─────────────────┐
│ Docker secret   │
│  create         │
└──────┬──────────┘
       │
       ▼
┌─────────────────────┐
│ Mount to container  │
│ /run/secrets/...    │
└──────┬──────────────┘
       │
       ▼
┌─────────────────────┐
│ App reads from file │
│ (not env var)       │
└─────────────────────┘
```

---

## Scaling Strategy

```
Single Host (Current):
┌───────────────────────────┐
│  1 × DB                   │
│  1 × App                  │
│  1 × Worker               │
└───────────────────────────┘

Horizontal Scale (Production):
┌───────────────────────────┐
│  Load Balancer            │
└──────────┬────────────────┘
           │
     ┌─────┼─────┐
     ▼     ▼     ▼
   ┌───┐ ┌───┐ ┌───┐
   │App│ │App│ │App│  (3 replicas)
   └─┬─┘ └─┬─┘ └─┬─┘
     │     │     │
     └─────┼─────┘
           ▼
     ┌──────────┐
     │    DB    │  (single or cluster)
     └────┬─────┘
          │
     ┌────┼────┐
     ▼    ▼    ▼
   ┌────┐┌────┐┌────┐
   │Wkr ││Wkr ││Wkr │ (3 replicas)
   └────┘└────┘└────┘
```

---

## Backup & Recovery

```
Backup Process:
┌─────────────┐
│   MariaDB   │
│  Container  │
└──────┬──────┘
       │ mysqldump
       ▼
┌─────────────┐
│  backup.sql │
│   (local)   │
└──────┬──────┘
       │ rsync/s3 sync
       ▼
┌─────────────┐
│   Remote    │
│  Storage    │
│  (S3/NAS)   │
└─────────────┘

Recovery Process:
┌─────────────┐
│   Remote    │
│  Storage    │
└──────┬──────┘
       │ download
       ▼
┌─────────────┐
│  backup.sql │
└──────┬──────┘
       │ mysql < backup.sql
       ▼
┌─────────────┐
│   MariaDB   │
│  (restored) │
└─────────────┘
```

---

## Monitoring Stack (Optional)

```
┌──────────────────────────────────────────┐
│              Application                 │
│  ┌─────┐  ┌────────┐  ┌──────┐          │
│  │ App │  │ Worker │  │  DB  │          │
│  └──┬──┘  └───┬────┘  └───┬──┘          │
│     │         │           │             │
│     │ metrics │ metrics   │ metrics     │
│     └─────────┼───────────┘             │
└───────────────┼─────────────────────────┘
                │
                ▼
┌───────────────────────────────────────────┐
│           Prometheus                      │
│      (scrapes metrics)                    │
└────────────────┬──────────────────────────┘
                 │
                 ▼
┌───────────────────────────────────────────┐
│            Grafana                        │
│      (visualizes dashboards)              │
└───────────────────────────────────────────┘
```

---

## CI/CD Pipeline

```
┌─────────┐
│  Git    │
│  Push   │
└────┬────┘
     │
     ▼
┌─────────────┐
│   CI/CD     │
│  (GitLab)   │
└──────┬──────┘
       │
   ┌───┴────┐
   │        │
   ▼        ▼
┌──────┐ ┌──────┐
│Build │ │ Test │
│Image │ │      │
└───┬──┘ └───┬──┘
    │        │
    └────┬───┘
         │
         ▼
   ┌──────────┐
   │  Deploy  │
   │  Staging │
   └─────┬────┘
         │
         ▼
   ┌──────────┐
   │  Manual  │
   │ Approval │
   └─────┬────┘
         │
         ▼
   ┌──────────┐
   │  Deploy  │
   │Production│
   └──────────┘
```

These diagrams provide visual context for the documentation. Copy them into presentations or update as your architecture evolves.
