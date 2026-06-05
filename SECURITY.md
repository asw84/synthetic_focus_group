# Security Policy

Synthetic Focus Group can process private product documents, customer research,
and internal business material. Please treat security and privacy issues with
care.

## Supported Versions

The `master` branch is the actively maintained development branch.

## Reporting a Vulnerability

Please do not open a public issue for vulnerabilities that expose secrets,
private documents, authentication bypasses, or remote code execution.

Instead, contact the maintainer through GitHub profile contact options and
include:

- affected commit or version;
- a clear reproduction path;
- expected impact;
- suggested remediation if known.

## Security Expectations

- Never commit `.env` files or API keys.
- Use a strong `JWT_SECRET` outside local development.
- Run production deployments behind HTTPS.
- Restrict `CORS_ORIGINS` for public deployments.
- Use managed secrets for API keys and database credentials.
- Review uploaded document handling before exposing the service publicly.

## Known Hardening Work

- Add rate limiting for auth and upload endpoints.
- Add file size and MIME validation for uploads.
- Add database migrations for production deployments.
- Add dependency scanning and CI checks.
