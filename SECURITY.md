# Security policy

## Reporting a vulnerability

Please report security issues privately to **support@empowsec.com** with "Security" in the subject.
Do not open a public issue, discussion or pull request for a security problem.

Include what you found, where (file, function or version), how to reproduce it and what an attacker
could do with it. We confirm receipt within three business days and keep you informed until the
issue is resolved. Please give us reasonable time to release a fix before you disclose the issue.

This covers the code in this repository. For issues in the EmpowSec service itself, use the same
address.

## How the client handles credentials

- Credentials come from arguments or environment variables (`EMPOWSEC_API_KEY`,
  `EMPOWSEC_CLIENT_ID`, `EMPOWSEC_CLIENT_SECRET`); keep them in a secret store, never in code.
- API keys, client secrets and access tokens never appear in `repr()` output or log records
  (`Authorization`, `X-API-Key` and `Cookie` headers are redacted, query strings are left out).
- TLS certificate verification is always on; the base URL must use `https://` (plain `http://` is
  accepted for `localhost` only, for local mock servers). Redirects are not followed.
- The client sends no telemetry.

## Supported versions

Only the latest release receives fixes.
