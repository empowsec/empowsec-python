# empowsec: Python client for the empowsec API

[![CI](https://github.com/empowsec/empowsec-python/actions/workflows/ci.yml/badge.svg)](https://github.com/empowsec/empowsec-python/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://github.com/empowsec/empowsec-python/blob/main/LICENSE)

A typed Python client for the [empowsec](https://empowsec.com) **Partner API** and **Company API**:
security awareness training, phishing simulation (e-mail, SMS, voice), human risk scores and
mail-security governance evidence.

- **Partner API** (`/api/v1/reseller`): for MSPs and resellers who manage several client companies:
  create and suspend companies, allocate seats, manage users, pull portfolio reports and dead-account
  findings.
- **Company API** (`/api/v1/company`): for one organization: user lifecycle (HR/IdP sync), training
  status, phishing results, risk scores and governance evidence for audits and cyber insurance.

The client covers every operation of the published
[OpenAPI description](https://app.empowsec.com/docs/api/openapi.yaml) (62 operations), with
sync and async clients, OAuth token handling, automatic pagination, retries that honour
`Retry-After`, and typed exceptions. Its only runtime dependency is [httpx](https://www.python-httpx.org/).

## Contents

- [Install](#install)
- [Credentials and scopes](#credentials-and-scopes)
- [Quick start: partners](#quick-start-partners)
- [Quick start: companies](#quick-start-companies)
- [Governance: evidence exports and SIEM connectors](#governance-evidence-exports-and-siem-connectors)
- [Async](#async)
- [Pagination](#pagination)
- [Errors](#errors)
- [Retries, rate limits and timeouts](#retries-rate-limits-and-timeouts)
- [Configuration](#configuration)
- [Types](#types)
- [Examples](#examples)
- [Troubleshooting](#troubleshooting)
- [Development](#development)

Full method reference: [docs/reference.md](https://github.com/empowsec/empowsec-python/blob/main/docs/reference.md).
API documentation: <https://app.empowsec.com/docs>.

## Install

Python 3.9 or newer.

```bash
pip install empowsec
```

Until the package is on PyPI, install a tagged release from GitHub:

```bash
pip install "git+https://github.com/empowsec/empowsec-python@v0.1.1"
```

## Credentials and scopes

Both APIs accept an **API key** or an **OAuth client** (client credentials grant).

| API | Who creates credentials | API key | OAuth access token |
|---|---|---|---|
| Partner API | A Partner Admin, in the partner portal under **API Access** | `rsk_...` | `rst_...` |
| Company API | A Company Admin, on the **API** page of the company settings | `csk_...` | `cst_...` |

Keys and secrets are shown once. Keep them on trusted servers, in environment variables or a secret
store, never in source code. With OAuth the client fetches a token on first use, reuses it and
renews it before it expires (tokens last 24 hours) or when the API rejects it.

Give each integration only the scopes it needs. `*` grants every scope of the API, except the
Company API scope `users:assign_management_roles`, which must be selected by name.

**Partner API scopes**

| Scope | Methods |
|---|---|
| `companies:read` | `companies.list`, `companies.get` |
| `companies:write` | `companies.create`, `companies.update`, `companies.patch`, `companies.suspend`, `companies.unsuspend` |
| `companies:delete` | `companies.delete` |
| `seats:read` | `seats.summary`, `companies.seats.get` |
| `seats:write` | `companies.seats.update`, `companies.seats.sync` |
| `users:read` | `companies.users.list`, `companies.users.get` |
| `users:write` | `companies.users.create`, `companies.users.update`, `companies.users.patch`, `dead_accounts.dismiss`, `dead_accounts.reactivate` |
| `users:delete` | `companies.users.remove`, `dead_accounts.remove_now` |
| `reports:read` | `reports.*`, `dead_accounts.list`, `dead_accounts.get` |

**Company API scopes** (where two are listed, either is enough)

| Scope | Methods |
|---|---|
| `users:read` | `users.list`, `users.get`; `users.training` (or `training:read`), `users.phishing` (or `phishing:read`) |
| `users:write` | `users.create`, `users.bulk_create`, `users.update` |
| `users:assign_management_roles` | With `users:write`: give or change custom roles that carry company management permissions |
| `users:delete` | `users.remove` |
| `reports:read` or `training:read` | `reports.training` |
| `reports:read` or `phishing:read` | `reports.phishing`, `reports.sms`, `reports.voice`, `reports.risk_scores` |
| `reports:read` or `mail_security.governance:read` | `reports.governance` |
| `governance:read` or `mail_security.governance:read` | `governance.evidence`, `governance.compliance_packs.list`, `governance.controls.evidence`, `governance.siem_connectors.health`, `governance.siem_connectors.list`, `governance.siem_connectors.get`, `governance.siem_connectors.deliveries`, `governance.exports.list`, `governance.exports.download` |
| `governance:write` or `mail_security.governance:write` | `governance.siem_connectors.test`, `governance.exports.create` |
| `governance.siem:write` | Every `governance.siem_connectors.*` method except `health`: `list`, `get`, `create`, `update`, `delete`, `pause`, `resume`, `test`, `deliveries`, `retry_deliveries`, `retry_delivery` |

The governance endpoints also need the mail security capability on the company's plan. API access
must be part of the plan (otherwise 403 `API_NOT_INCLUDED`).

## Quick start: partners

```bash
export EMPOWSEC_API_KEY="rsk_..."      # PowerShell: $env:EMPOWSEC_API_KEY = "rsk_..."
```

```python
from empowsec import PartnerClient, UnprocessableEntityError

with PartnerClient() as client:  # reads EMPOWSEC_API_KEY
    # Every company, page after page
    for company in client.companies.list(status="active"):
        print(company["id"], company["name"], company["seats_used"], "/", company["seat_limit"])

    # Onboard a client company and its first admin
    acme = client.companies.create(
        name="Acme Example Ltd",
        contact_email="it@acme.example.com",
        seat_limit_type="hard",
        seat_limit=50,
    )
    client.companies.users.create(
        acme["id"],
        name="Jane Example",
        email="jane.example@acme.example.com",
        password="Example-Passw0rd",
        role="Company Admin",
    )

    # Seats
    try:
        client.companies.seats.update(acme["id"], seat_limit_type="hard", seat_limit=75)
    except UnprocessableEntityError as error:
        if error.code == "INSUFFICIENT_SEATS":
            print("Pool too small, available:", error.details["available"])
    client.companies.seats.sync(acme["id"])
    print(client.seats.summary()["available_to_allocate"])

    # Portfolio reports (default range: the last three months)
    phishing = client.reports.phishing(start_date="2026-09-01", end_date="2026-11-30")
    for row in phishing["by_company"]:
        print(row["company_id"], row["click_rate"])
```

## Quick start: companies

```bash
export EMPOWSEC_API_KEY="csk_..."
```

```python
from empowsec import CompanyClient, InvitationSentError

with CompanyClient() as client:
    # HR onboarding: one person ...
    try:
        user = client.users.create(
            name="Jane Example",
            email="jane.example@example.com",
            department="Finance",
            job_title="Analyst",
            send_invite=True,
        )
    except InvitationSentError as error:  # the address already has an empowsec account
        print("Invitation sent, expires", error.invitation["expires_at"] if error.invitation else "-")

    # ... or up to 100 in one request
    result = client.users.bulk_create(
        [
            {"name": "John Example", "email": "john.example@example.com", "department": "Sales"},
            {"name": "Joan Example", "email": "joan.example@example.com", "office_location": "Berlin"},
        ],
        send_invite=True,
    )
    for row in result["users"]:
        print(row["email"], row["status"], row.get("reason", ""))

    # Offboarding: deactivate (keeps history) or remove
    client.users.update(42, is_active=False)

    # Training and phishing data
    print(client.users.training(42)["summary"]["completion_rate"])
    report = client.reports.training(start_date="2026-09-01")
    risk = client.reports.risk_scores()
    print(risk["summary"]["distribution"])

    # Governance evidence for auditors (needs mail security)
    events = client.governance.evidence(from_date="2026-11-01", limit=250)
    export = client.governance.exports.create(from_date="2026-11-01", to_date="2026-11-30")
    print(export["id"], export["status"], export["checksum_sha256"])
```

OAuth instead of an API key:

```python
client = CompanyClient(client_id="...", client_secret="...", scopes=["users:read", "reports:read"])
# or set EMPOWSEC_CLIENT_ID and EMPOWSEC_CLIENT_SECRET and call CompanyClient()
```

## Governance: evidence exports and SIEM connectors

These endpoints need the mail security capability on the company's plan.

**Evidence exports.** An export is a JSON file of up to 5,000 evidence events, ready at once.
`download()` returns an `EvidenceExportFile` with the exact bytes (`content`), the `filename` and the
`checksum_sha256` the server sent (`X-EmpowSec-Checksum-SHA256`). `verify()` compares the SHA-256 of the
bytes with it, and with a checksum you pass (such as the one in the export list), and raises
`ChecksumMismatchError` when they differ. Each download is recorded as an evidence event.

```python
import datetime as dt

from empowsec import CompanyClient

with CompanyClient() as client:
    export = client.governance.exports.create(
        from_date=dt.date(2026, 11, 1),
        to_date=dt.date(2026, 11, 30),  # a date alone includes that whole day (UTC)
    )
    file = client.governance.exports.download(export["id"])
    file.verify(export["checksum_sha256"])  # raises ChecksumMismatchError on a mismatch
    with open(file.filename or f"evidence-export-{export['id']}.json", "wb") as handle:
        handle.write(file.content)
    print(len(file.json()["events"]), "events")
```

Dates for `governance.evidence()` and `governance.exports.create()` are `datetime.date`,
`datetime.datetime` or ISO 8601 strings (`2026-11-30` or `2026-11-30T23:59:59+00:00`; a time without
an offset is UTC). A date alone as `from_date` means 00:00 UTC; as `to_date` it includes that whole day.

**SIEM connectors** send every new evidence event that matches their filters to Splunk (HEC), Microsoft
Sentinel (through your relay), Elastic or any HTTPS webhook, one request per event. An organization can
have up to 10. Secrets are write-only: answers only say whether one is set, and `endpoint_url` shows
`scheme://host[:port]` only.

```python
import os

from empowsec import CompanyClient

with CompanyClient() as client:  # a key with governance.siem:write
    connector = client.governance.siem_connectors.create(
        name="Splunk production",
        type="splunk_hec",
        endpoint_url="https://splunk.example.com:8088/services/collector/event",
        token=os.environ["SPLUNK_HEC_TOKEN"],
        filters={"severities": ["warning", "critical"]},
    )
    result = client.governance.siem_connectors.test(connector["id"])  # sends one real test event
    if not result["ok"]:
        print(result["error_code"], result["error"])  # NOT_SENT, NO_RESPONSE or HTTP_ERROR

    # A new address needs the saved credential again (token or authorization_header)
    client.governance.siem_connectors.update(
        connector["id"],
        endpoint_url="https://splunk2.example.com:8088/services/collector/event",
        token=os.environ["SPLUNK_HEC_TOKEN"],
    )

    # Find and resend events the SIEM refused
    for delivery in client.governance.siem_connectors.deliveries(connector["id"], status="dead_letter"):
        print(delivery["event_type"], delivery["last_error"])
    client.governance.siem_connectors.retry_deliveries(connector["id"])
```

`pause()` and `resume()` stop and restart sending; `delete()` removes a connector and its credentials.

## Async

`AsyncPartnerClient` and `AsyncCompanyClient` have the same namespaces and methods; every method is
awaited. `list()` methods can be awaited for one page or iterated with `async for` over every item.

```python
import asyncio
from empowsec import AsyncCompanyClient


async def main() -> None:
    async with AsyncCompanyClient() as client:
        async for user in client.users.list(department="Finance"):
            print(user["email"])
        training, phishing = await asyncio.gather(client.reports.training(), client.reports.phishing())


asyncio.run(main())
```

## Pagination

`companies.list`, `companies.users.list`, `dead_accounts.list` (Partner API) and `users.list`
(Company API) return a page. Iterating it yields every item of every page, fetching the next page
when needed; `page.data` holds only the items of that page.

```python
page = client.users.list(per_page=100)
print(page.total, page.current_page, page.last_page)
first_hundred = page.data
everyone = page.to_list()  # all pages
for p in page.iter_pages():  # page by page
    print(p.current_page, len(p.data))
```

## Errors

Every error answer raises a subclass of `empowsec.APIError` with:

| Attribute | Content |
|---|---|
| `status_code` | HTTP status |
| `code` | The API's machine-readable code, for example `SEAT_LIMIT_REACHED` (constants in `empowsec.ErrorCode`) |
| `message` | Human-readable message |
| `details` | `error.details`, for example `{"available": 10, "requested_increase": 20}` |
| `errors` | Field validation messages, `{"email": ["..."]}` (both APIs' formats) |
| `request_id` | The `X-Request-Id` response header, when sent |
| `required_scopes` | The scopes of which the operation needs one |

| Exception | When |
|---|---|
| `AuthenticationError` | 401: missing, wrong, expired or revoked credential; `invalid_client` from the token endpoint |
| `PermissionDeniedError` | 403: missing scope, `API_NOT_INCLUDED`, `ACCOUNT_SUSPENDED`, `USER_ABOVE_OWN`, no mail security |
| `NotFoundError` | 404: the resource does not exist or is not yours |
| `ConflictError` | 409, for example `EXPORT_NOT_READY` |
| `GoneError` | 410: `EXPORT_EXPIRED`, `EXPORT_FILE_UNAVAILABLE` (create a new export) |
| `ValidationError` | 422 `VALIDATION_ERROR` |
| `InvitationSentError` | 422 `INVITATION_SENT` (has `.invitation`) |
| `UnprocessableEntityError` | Any other 422: `ALREADY_MEMBER`, `SEAT_LIMIT_REACHED`, `INSUFFICIENT_SEATS`, `LAST_ADMIN`, `ADMIN_PROTECTED`, `SIEM_CONNECTOR_LIMIT_REACHED`, ... |
| `RateLimitError` | 429 after the retries (has `.retry_after`) |
| `InternalServerError` | 5xx after the retries |
| `APIConnectionError`, `APITimeoutError` | No answer (network, TLS, timeout) |
| `ConfigurationError` | Missing credentials, insecure base URL |
| `ChecksumMismatchError` | `EvidenceExportFile.verify()`: the file does not match its SHA-256 (has `.expected`, `.actual`) |

All of them derive from `empowsec.EmpowSecError`. Error codes: <https://www.empowsec.com/docs/errors>.

`users.bulk_create` returns its per-row result even when no row was created (the API answers 422
with the same body then); it raises only when the request is refused as a whole. A `skipped` row has
`code` `ALREADY_MEMBER`; a `failed` row with `EMAIL_ALREADY_EXISTS` can be sent again.

## Retries, rate limits and timeouts

Each API key and OAuth client may send **60 requests a minute**; the token endpoints allow 20 a
minute per client. Over a limit the API answers 429 with `Retry-After`.

- 429 is retried for every method after the `Retry-After` delay (up to `max_retry_wait`, default 60 s).
- 500, 502, 503, 504 and read errors are retried for GET, PUT, PATCH and DELETE, with exponential
  backoff and jitter (0.5 s, 1 s, 2 s, ... up to 8 s). POST requests are not repeated after the server
  may have acted on them; connection errors before sending are retried for every method.
- `max_retries` (default 2) limits the retries per call; `max_retries=0` turns them off.
- Timeouts: 30 s per request, 10 s to connect. Pass `timeout=` (seconds or `httpx.Timeout`).

## Configuration

| Argument | Environment variable | Default | Meaning |
|---|---|---|---|
| `api_key` | `EMPOWSEC_API_KEY` | - | API key (`rsk_...` Partner, `csk_...` Company) |
| `client_id` | `EMPOWSEC_CLIENT_ID` | - | OAuth client ID |
| `client_secret` | `EMPOWSEC_CLIENT_SECRET` | - | OAuth client secret |
| `scopes` | - | all scopes of the OAuth client | Scopes to request for OAuth tokens |
| `base_url` | `EMPOWSEC_BASE_URL` | `https://app.empowsec.com` | API origin; must be `https://` (plain `http://` only for localhost) |
| `timeout` | - | 30 s (10 s connect) | Request timeout |
| `max_retries` | - | 2 | Retries after 429/5xx/connection errors |
| `max_retry_wait` | - | 60 | Longest `Retry-After` (seconds) to wait for |
| `http_client` | - | own client | Your `httpx.Client` / `httpx.AsyncClient` (proxies, custom CA); not closed by the client |
| `default_headers` | - | - | Extra headers for every request |

Arguments win over environment variables; an API key wins over OAuth variables. The client never
turns TLS verification off, does not follow redirects and sends no telemetry. Debug logging
(`logging.getLogger("empowsec")`) shows method, path, status and request id; credentials are
redacted and query strings left out.

## Types

Responses are plain `dict` objects described by `TypedDict` classes in `empowsec.models`
(for example `PartnerCompany`, `CompanyUserDetail`, `GovernanceReport`, `SiemConnector`), so editors complete the
field names and mypy/pyright check them. Nothing is validated or dropped at runtime: fields the API
adds later are kept. Date-times are ISO 8601 strings as the API sends them. The package ships
`py.typed`.

In update methods, a field you leave out is not sent; `None` sends `null`, which clears fields such
as `phone` or `job_title`.

## Examples

| Script | API | What it does |
|---|---|---|
| [`examples/list_companies.py`](https://github.com/empowsec/empowsec-python/blob/main/examples/list_companies.py) | Partner | Table of every company with seat use |
| [`examples/sync_seats_from_csv.py`](https://github.com/empowsec/empowsec-python/blob/main/examples/sync_seats_from_csv.py) | Partner | Set seat allocations from a CSV (dry run unless `--apply`) |
| [`examples/export_phishing_report.py`](https://github.com/empowsec/empowsec-python/blob/main/examples/export_phishing_report.py) | Company | Phishing report per campaign to CSV |

```bash
export EMPOWSEC_API_KEY="csk_..."
python examples/export_phishing_report.py --start 2026-09-01 --end 2026-11-30 -o phishing.csv
```

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `ConfigurationError: No credentials` | Pass `api_key=` or set `EMPOWSEC_API_KEY` (or the two OAuth variables). |
| `AuthenticationError` 401 `UNAUTHORIZED` | The key is wrong, revoked or for the other API (`rsk_` keys work only with `PartnerClient`, `csk_` keys only with `CompanyClient`). |
| `AuthenticationError` 401 `invalid_client` | Wrong OAuth client ID or secret, or the OAuth client is inactive. |
| `PermissionDeniedError` 403 `FORBIDDEN` "Missing required scope" | Add one of `error.required_scopes` to the key or OAuth client. |
| 403 `API_NOT_INCLUDED` | API access is not part of the plan; contact your empowsec partner or support. |
| 403 on governance calls | The company does not have the mail security capability. |
| `RateLimitError` 429 | More than 60 requests a minute for this credential. Lower concurrency, or raise `max_retries`. |
| `InvitationSentError` | The address already has an empowsec account; the person joins once they accept. |
| `ValidationError` on a date | Use `YYYY-MM-DD` or ISO 8601 (`2026-11-30T23:59:59Z`); `to_date` must not be before `from_date`. |
| `ValidationError` on `token` or `authorization_header` when changing a connector's `endpoint_url` | Send the saved credential again with the new address (it is never sent to an address it was not entered for). |
| `UnprocessableEntityError` `SIEM_CONNECTOR_LIMIT_REACHED` | The organization has 10 connectors; delete one first. |
| `GoneError` `EXPORT_EXPIRED` on `exports.download` | The export is past `expires_at`; create a new one. |
| `ChecksumMismatchError` | The downloaded bytes changed in transit or storage; download again and do not use the file. |

## Development

```bash
python -m venv .venv
.venv/bin/pip install -e . --group dev        # pip 25.1+; or: pip install -e . pytest pytest-cov respx pyyaml mypy ruff build twine types-PyYAML
.venv/bin/pytest                               # offline: respx answers from the spec's examples
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/mypy
.venv/bin/python -m build && .venv/bin/twine check dist/*
```

The tests never reach the network. `spec/empowsec-api.yaml` is a copy of the public OpenAPI
description; `python scripts/update_spec.py` refreshes it, and `tests/test_parity.py` and
`tests/test_models.py` then report operations or fields that changed. See
[CONTRIBUTING.md](https://github.com/empowsec/empowsec-python/blob/main/CONTRIBUTING.md).

## Links

- API documentation: <https://app.empowsec.com/docs>
- OpenAPI description: <https://app.empowsec.com/docs/api/openapi.yaml> (also `.json`)
- Error codes: <https://www.empowsec.com/docs/errors>
- Security issues: see [SECURITY.md](https://github.com/empowsec/empowsec-python/blob/main/SECURITY.md)

## License

[MIT](https://github.com/empowsec/empowsec-python/blob/main/LICENSE). Copyright (c) 2026 empowsec Corporation. Use of the empowsec API is governed by the
[empowsec Terms of Service](https://www.empowsec.com/en/terms).
