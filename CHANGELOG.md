# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.1.1] - 2026-12-22

### Changed

- Brand name written as empowsec.

## [0.1.0] - 2026-12-18

### Added

- `PartnerClient` and `AsyncPartnerClient` for the Partner (Reseller) API: companies (create, update,
  suspend, unsuspend, delete), company seats, company users, seat summary, usage/training/phishing/
  SMS/voice reports, dead-account lifecycles and the OAuth token endpoint (29 operations).
- `CompanyClient` and `AsyncCompanyClient` for the Company API: users (including bulk create),
  user training and phishing data, training/phishing/SMS/voice/risk-score/governance reports,
  governance evidence, compliance packs and control evidence, evidence exports (create, list,
  download) and the OAuth token endpoint (33 operations; OpenAPI description 1.4.0).
- Self-service SIEM connectors (`client.governance.siem_connectors`): list, create, get, update,
  delete, pause, resume, test (sends one real test event; `ok`, `status`, `error_code`
  `NOT_SENT`/`NO_RESPONSE`/`HTTP_ERROR`), health, deliveries, retry one delivery and retry all.
  Secrets are write-only; `endpoint_url` is a masked display with `endpoint_host` and
  `endpoint_url_masked`.
- `client.governance.exports.download()` returns an `EvidenceExportFile` with the exact bytes, the
  file name and the server's SHA-256 checksum; `verify()` raises `ChecksumMismatchError` on a mismatch.
- `GoneError` (HTTP 410) and `ErrorCode` constants `ALREADY_MEMBER`, `EMAIL_ALREADY_EXISTS`,
  `SIEM_CONNECTOR_LIMIT_REACHED`, `EXPORT_NOT_READY`, `EXPORT_EXPIRED`, `EXPORT_FILE_UNAVAILABLE`.
- Governance evidence and export date filters take dates, datetimes or ISO 8601 strings; a date alone
  as `to_date` includes that whole day.
- Authentication with API keys or OAuth client credentials (tokens fetched, reused and renewed
  automatically); environment variable fallbacks `EMPOWSEC_API_KEY`, `EMPOWSEC_CLIENT_ID`,
  `EMPOWSEC_CLIENT_SECRET`, `EMPOWSEC_BASE_URL`.
- Automatic pagination, typed exceptions carrying the API error code, details, field errors and
  request id, retries with backoff honouring `Retry-After`, timeouts.
- `TypedDict` models for every request and response body, checked against the OpenAPI description.
- Examples: list companies, sync seat allocations from CSV, export the phishing report to CSV.

[0.1.1]: https://github.com/empowsec/empowsec-python/releases/tag/v0.1.1
[0.1.0]: https://github.com/empowsec/empowsec-python/releases/tag/v0.1.0
