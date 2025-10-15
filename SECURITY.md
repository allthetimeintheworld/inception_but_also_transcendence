# Security considerations

This section explains secrets handling, DB access, and production hardening steps.

## Secrets & .env
- Never commit `.env` or any file containing passwords/keys.
- For local development, use `.env` but add it to `.gitignore`.
- For production, use a secrets manager (HashiCorp Vault, AWS Secrets Manager, Docker Swarm/Kubernetes secrets).
- Example: use a short script to inject secrets into the environment at runtime rather than storing them in plaintext on disk.

## MariaDB credentials
- Use a strong password for the MariaDB root and application user.
- Create a dedicated database user with least privileges required by the app.
- Rotate credentials periodically and make rotation part of your operational checklist.

## Network security
- Don't publish the MariaDB port to the host in production.
- Use internal Docker networks or private subnets.
- Use TLS for external connections when necessary.

## Hardening MariaDB
- Disable remote root login and unnecessary accounts.
- Set secure_file_priv to restrict where files can be loaded from.

## Backups and restore
- Keep encrypted backups off-host with proper access controls.
- Test restores frequently.

## Auditing & logging
- Configure logging on both application and DB for suspicious activity.
- Consider enabling MariaDB auditing plugins if required.

## Minimal checklist for production
- Secrets in secret manager
- DB not accessible from public network
- Backups scheduled and tested
- Monitoring & alerts (disk, memory, DB connections)
- Automated migrations with safe rollback strategy
