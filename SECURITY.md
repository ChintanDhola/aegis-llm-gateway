# Security Policy

## Reporting a Vulnerability

Please do **not** open public GitHub issues for security vulnerabilities or leaked credentials. Report them privately to the repository maintainer via GitHub Security Advisories.

## Production Hardening Checklist

Before running Aegis LLM Gateway outside a local development environment:

- Replace the default `ADMIN_API_KEY` in `.env` with a cryptographically random secret.
- Replace the default PostgreSQL (`aegis/aegis`) and Grafana (`admin/admin`) credentials in `docker-compose.yml`.
- Enable Redis authentication (`--requirepass`) and restrict PostgreSQL/Redis ports from public networks.
- Terminate TLS in front of the gateway (reverse proxy or ingress controller).
- Never commit `.env` files or upstream provider API keys to Git history.
