# SECURITY.md

## Reporting Vulnerabilities

**DO NOT open public GitHub issues for security vulnerabilities.**

Report via: aryhharyanto@proton.me (PGP preferred)

Response SLA: 48 hours acknowledgment, 7 days patch for critical.

## Security Measures

- JWT RS256 tokens via Auth0
- Rate limiting per tier (slowapi)
- Input validation via Pydantic
- SQL injection protection via SQLAlchemy ORM
- No private keys in code (environment variables only)
- Bandit security scanning in CI/CD
- HTTPS enforced in production (TLS 1.3)
- Non-root Docker containers

## Responsible Disclosure

We follow coordinated disclosure. Researchers who report valid vulnerabilities
will be acknowledged in our Hall of Fame.
