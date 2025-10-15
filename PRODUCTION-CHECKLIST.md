# Production Readiness Checklist

Use this checklist before deploying the 3-container system to production.

---

## Security

- [ ] **Secrets management**
  - [ ] No `.env` files committed to git
  - [ ] Using secrets manager (Vault, AWS Secrets Manager, etc.)
  - [ ] Secrets rotated regularly (quarterly at minimum)
  - [ ] Least-privilege DB user created (not using root)

- [ ] **Network security**
  - [ ] MariaDB port not published to host in production
  - [ ] Internal Docker network configured
  - [ ] TLS enabled for external connections
  - [ ] Firewall rules configured on host

- [ ] **Container security**
  - [ ] Running containers as non-root user
  - [ ] Base images from trusted sources
  - [ ] Images scanned for vulnerabilities (Trivy, Snyk)
  - [ ] Read-only root filesystem where possible

- [ ] **Database hardening**
  - [ ] Remote root login disabled
  - [ ] Default test accounts removed
  - [ ] secure_file_priv configured
  - [ ] Binary logging enabled for point-in-time recovery

---

## Reliability

- [ ] **Health checks**
  - [ ] MariaDB healthcheck configured in compose
  - [ ] App healthcheck endpoint implemented (`/health`)
  - [ ] Worker liveness check implemented

- [ ] **Startup dependencies**
  - [ ] `wait-for-it.sh` or equivalent in app/worker
  - [ ] Application retry logic with exponential backoff
  - [ ] Migrations run separately or with locking

- [ ] **Resource limits**
  - [ ] Memory limits set for all containers
  - [ ] CPU limits set appropriately
  - [ ] MariaDB innodb_buffer_pool_size tuned
  - [ ] max_connections configured

- [ ] **Restart policies**
  - [ ] `restart: unless-stopped` or `on-failure` configured
  - [ ] Graceful shutdown handlers implemented
  - [ ] PID 1 zombie reaping handled (tini, dumb-init)

---

## Data persistence

- [ ] **Volumes**
  - [ ] Named Docker volume for MariaDB data
  - [ ] Volume permissions correct
  - [ ] Backup location mounted read-only where possible

- [ ] **Backups**
  - [ ] Automated daily backups configured
  - [ ] Backups stored off-host (S3, remote storage)
  - [ ] Backup retention policy defined (30 days minimum)
  - [ ] Restore tested monthly
  - [ ] Point-in-time recovery enabled (binary logs)

- [ ] **Migrations**
  - [ ] Migration strategy documented
  - [ ] Backward-compatible migrations enforced
  - [ ] Rollback plan for failed migrations

---

## Observability

- [ ] **Logging**
  - [ ] Structured JSON logging in application
  - [ ] Docker logging driver configured
  - [ ] Logs shipped to central system (ELK, Loki, CloudWatch)
  - [ ] Log retention policy defined
  - [ ] MariaDB slow query log enabled

- [ ] **Metrics**
  - [ ] Prometheus exporters configured
  - [ ] Key metrics tracked:
    - [ ] Container CPU/memory usage
    - [ ] MariaDB connection count
    - [ ] Query latency (p50, p95, p99)
    - [ ] Disk I/O and space usage
  - [ ] Grafana dashboards created

- [ ] **Alerting**
  - [ ] Alerts for high memory usage (>80%)
  - [ ] Alerts for disk space (>85%)
  - [ ] Alerts for DB connection exhaustion
  - [ ] Alerts for failed healthchecks
  - [ ] On-call rotation defined

- [ ] **Tracing**
  - [ ] Distributed tracing configured (Jaeger, Zipkin)
  - [ ] Database query tracing enabled

---

## Performance

- [ ] **Database tuning**
  - [ ] InnoDB buffer pool sized correctly
  - [ ] Query cache disabled (InnoDB)
  - [ ] Indexes added for common queries
  - [ ] Slow query log analyzed

- [ ] **Connection pooling**
  - [ ] Connection pool configured in application
  - [ ] Pool size tuned (5-10 per app instance)
  - [ ] max_overflow set appropriately
  - [ ] pool_pre_ping enabled

- [ ] **Caching**
  - [ ] Redis/Memcached for application cache
  - [ ] Query result caching where appropriate

---

## Deployment

- [ ] **CI/CD**
  - [ ] Automated tests in CI pipeline
  - [ ] Integration tests against real DB
  - [ ] Automated deployment to staging
  - [ ] Manual approval for production

- [ ] **Version control**
  - [ ] All configuration in git
  - [ ] Docker image tags pinned (no `:latest`)
  - [ ] Semantic versioning used

- [ ] **Blue-green / Canary**
  - [ ] Zero-downtime deployment strategy
  - [ ] Rollback plan documented
  - [ ] Database migration strategy for zero-downtime

- [ ] **Smoke tests**
  - [ ] Post-deployment smoke tests automated
  - [ ] Critical user flows tested

---

## Documentation

- [ ] **Runbooks**
  - [ ] Incident response procedures
  - [ ] Escalation paths defined
  - [ ] Common failure scenarios documented

- [ ] **Architecture**
  - [ ] Architecture diagram up to date
  - [ ] Data flow documented
  - [ ] Dependencies mapped

- [ ] **Operations**
  - [ ] Backup and restore procedures
  - [ ] Scaling procedures
  - [ ] Monitoring and alerting guide

---

## Compliance & Legal

- [ ] **Data protection**
  - [ ] GDPR compliance (if applicable)
  - [ ] PII handling documented
  - [ ] Data retention policy defined
  - [ ] Right to deletion implemented

- [ ] **Auditing**
  - [ ] Audit logging enabled
  - [ ] Access logs retained
  - [ ] Database audit plugin configured (if required)

---

## Cost optimization

- [ ] **Resource sizing**
  - [ ] Container resources right-sized
  - [ ] Idle resources identified and removed
  - [ ] Spot instances used where appropriate

- [ ] **Storage**
  - [ ] Old backups cleaned up
  - [ ] Log retention optimized
  - [ ] Volume size monitored

---

## Testing

- [ ] **Test coverage**
  - [ ] Unit tests >80% coverage
  - [ ] Integration tests for DB interactions
  - [ ] End-to-end tests for critical flows

- [ ] **Load testing**
  - [ ] Load tests run against staging
  - [ ] Database performance under load verified
  - [ ] Connection pool sizing validated

- [ ] **Chaos engineering**
  - [ ] Database failure tested
  - [ ] Network partition tested
  - [ ] Container restart tested

---

## Post-launch

- [ ] **Monitoring period**
  - [ ] 24-hour monitoring after launch
  - [ ] On-call engineer assigned
  - [ ] Rollback plan ready

- [ ] **Retrospective**
  - [ ] Post-launch review scheduled
  - [ ] Issues documented
  - [ ] Improvements identified

---

## Sign-off

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Developer | | | |
| DevOps | | | |
| Security | | | |
| Product Owner | | | |

---

## Notes

Use this checklist as a living document. Update it as new requirements emerge.

Priority levels:
- **Critical**: Must be done before production launch
- **High**: Should be done within first sprint after launch
- **Medium**: Nice to have, plan for next quarter

For first launch, focus on Security and Reliability sections as critical.
