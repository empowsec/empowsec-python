# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-18

### Added

- `PartnerClient` and `AsyncPartnerClient` for the Partner (Reseller) API: companies (create, update,
  suspend, unsuspend, delete), company seats, company users, seat summary, usage/training/phishing/
  SMS/voice reports, dead-account lifecycles and the OAuth token endpoint (29 operations).
- `CompanyClient` and `AsyncCompanyClient` for the Company API: users (including bulk create),
  user training and phishing data, training/phishing/SMS/voice/risk-score/governance reports,
  governance evidence, compliance packs and control evidence, SIEM connector health and tests,
  evidence exports and the OAuth token endpoint (22 operations).
- Authentication with API keys or OAuth client credentials (tokens fetched, reused and renewed
  automatically); environment variable fallbacks `EMPOWSEC_API_KEY`, `EMPOWSEC_CLIENT_ID`,
  `EMPOWSEC_CLIENT_SECRET`, `EMPOWSEC_BASE_URL`.
- Automatic pagination, typed exceptions carrying the API error code, details, field errors and
  request id, retries with backoff honouring `Retry-After`, timeouts.
- `TypedDict` models for every request and response body, checked against the OpenAPI description.
- Examples: list companies, sync seat allocations from CSV, export the phishing report to CSV.

[0.1.0]: https://github.com/empowsec/empowsec-python/releases/tag/v0.1.0
