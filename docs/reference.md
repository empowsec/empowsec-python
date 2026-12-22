# Method reference

Generated from the code by `python tests/test_docs.py`; `tests/test_docs.py` fails when this file is
out of date. Every method exists on the sync clients (`PartnerClient`, `CompanyClient`) and, with
`await`, on the async clients (`AsyncPartnerClient`, `AsyncCompanyClient`). Async `list()` methods
return an `AsyncPaginator`: `await` it for one page or use `async for` over every item.

Return types are the `TypedDict` classes of `empowsec.models`. Where two scopes are listed, either one
is enough.

## Partner API (`PartnerClient`, `/api/v1/reseller`)

### `client.oauth.issue_token(*, client_id=None, client_secret=None, scopes=None)`

`POST /api/v1/reseller/oauth/token` - operation `partnerIssueToken` - scope none - returns `PartnerTokenResponse`

Exchange an OAuth client ID and secret for an access token (``rst_...``, valid 24 hours).

You rarely need this: a client created with ``client_id``/``client_secret`` fetches and renews
tokens itself. Without arguments it uses the client's own OAuth credentials. No scope needed.

### `client.companies.list(*, search=None, status=None, page=None, per_page=None)`

`GET /api/v1/reseller/companies` - operation `partnerListCompanies` - scope `companies:read` - returns `SyncPage[PartnerCompany]`

List your companies. Iterating the result walks every page. Scope ``companies:read``.

Args:
    search: Partial match on the company name.
    status: For example ``active`` or ``suspended``.
    per_page: Items per page, 1-100 (default 20).

### `client.companies.create(*, name, contact_email, seat_limit_type, seat_limit=NOT_GIVEN, phone=NOT_GIVEN, website=NOT_GIVEN, industry=NOT_GIVEN)`

`POST /api/v1/reseller/companies` - operation `partnerCreateCompany` - scope `companies:write` - returns `PartnerCompany`

Create a company. Scope ``companies:write``.

Refusals (422): ``INSUFFICIENT_SEATS``, ``COMPANY_LIMIT_REACHED``, ``VALIDATION_ERROR``.

### `client.companies.get(company_id)`

`GET /api/v1/reseller/companies/{company}` - operation `partnerGetCompany` - scope `companies:read` - returns `PartnerCompanyDetail`

One company with contact, suspension and user-count details. Scope ``companies:read``.

### `client.companies.update(company_id, *, name=NOT_GIVEN, contact_email=NOT_GIVEN, phone=NOT_GIVEN, website=NOT_GIVEN, industry=NOT_GIVEN, seat_limit=NOT_GIVEN, seat_limit_type=NOT_GIVEN)`

`PUT /api/v1/reseller/companies/{company}` - operation `partnerUpdateCompany` - scope `companies:write` - returns `PartnerCompany`

Change a company (``PUT``); only the fields you pass are sent. ``phone``, ``website`` and
``industry`` are cleared with ``None``. Scope ``companies:write``.

### `client.companies.patch(company_id, *, name=NOT_GIVEN, contact_email=NOT_GIVEN, phone=NOT_GIVEN, website=NOT_GIVEN, industry=NOT_GIVEN, seat_limit=NOT_GIVEN, seat_limit_type=NOT_GIVEN)`

`PATCH /api/v1/reseller/companies/{company}` - operation `partnerPatchCompany` - scope `companies:write` - returns `PartnerCompany`

The same as :meth:`update`, sent as ``PATCH``. Scope ``companies:write``.

### `client.companies.delete(company_id)`

`DELETE /api/v1/reseller/companies/{company}` - operation `partnerDeleteCompany` - scope `companies:delete` - returns `str`

Delete a company without active users and return the API's message. Scope ``companies:delete``.

Raises :class:`~empowsec.UnprocessableEntityError` ``HAS_ACTIVE_USERS`` otherwise
(``details["active_users"]``).

### `client.companies.suspend(company_id, *, reason)`

`POST /api/v1/reseller/companies/{company}/suspend` - operation `partnerSuspendCompany` - scope `companies:write` - returns `PartnerCompany`

Suspend a company (``reason`` up to 500 characters). Scope ``companies:write``.

### `client.companies.unsuspend(company_id)`

`POST /api/v1/reseller/companies/{company}/unsuspend` - operation `partnerUnsuspendCompany` - scope `companies:write` - returns `PartnerCompany`

Lift a suspension your partner account set. Scope ``companies:write``.

### `client.seats.summary()`

`GET /api/v1/reseller/seats/summary` - operation `partnerGetSeatSummary` - scope `seats:read` - returns `SeatSummary`

Your seat pool, allocations, use and true-up. Scope ``seats:read``.

### `client.companies.seats.get(company_id)`

`GET /api/v1/reseller/companies/{company}/seats` - operation `partnerGetCompanySeats` - scope `seats:read` - returns `CompanySeats`

The seat limit, seats used and seats available of one company. Scope ``seats:read``.

### `client.companies.seats.update(company_id, *, seat_limit_type, seat_limit=NOT_GIVEN)`

`PATCH /api/v1/reseller/companies/{company}/seats` - operation `partnerUpdateCompanySeats` - scope `seats:write` - returns `SeatAllocation`

Change a company's seat allocation. Scope ``seats:write``.

Leaving ``seat_limit`` out sets 0 (it is ignored for ``unlimited``). Raises
:class:`~empowsec.UnprocessableEntityError` with code ``INSUFFICIENT_SEATS`` when your pool is too
small (``details["available"]``, ``details["requested_increase"]``).

### `client.companies.seats.sync(company_id)`

`POST /api/v1/reseller/companies/{company}/seats/sync` - operation `partnerSyncCompanySeats` - scope `seats:write` - returns `SeatSyncResult`

Recount the company's used seats. Scope ``seats:write``.

### `client.companies.users.list(company_id, *, search=None, role=None, active=None, page=None, per_page=None)`

`GET /api/v1/reseller/companies/{company}/users` - operation `partnerListUsers` - scope `users:read` - returns `SyncPage[PartnerUser]`

List a company's users. Iterating the result walks every page. Scope ``users:read``.

Args:
    search: Partial match on name or e-mail address.
    role: Role name, for example ``End User`` or ``Company Admin``.
    active: Only active (``True``) or inactive (``False``) members.
    per_page: Items per page, 1-100 (default 20).

### `client.companies.users.create(company_id, *, name, email, password, role='End User', job_title=NOT_GIVEN, department=NOT_GIVEN, is_active=NOT_GIVEN)`

`POST /api/v1/reseller/companies/{company}/users` - operation `partnerCreateUser` - scope `users:write` - returns `PartnerUser`

Add a user to a company. Scope ``users:write``.

``role`` is ``End User`` or ``Company Admin``. An address that already has an account gets an
invitation instead: :class:`~empowsec.InvitationSentError` (code ``INVITATION_SENT``).
Other refusals arrive as :class:`~empowsec.UnprocessableEntityError` with ``code``
``ALREADY_MEMBER`` (the address is already a member of the company), ``SEAT_LIMIT_REACHED``,
``SSO_DOMAIN_CLAIMED``, ``ADDRESS_ON_OTHER_ORGANIZATION_DOMAIN``, ``PARTNER_TEAM_ACCOUNT`` or
``RESERVED_ADDRESS``.

### `client.companies.users.get(company_id, user_id)`

`GET /api/v1/reseller/companies/{company}/users/{user}` - operation `partnerGetUser` - scope `users:read` - returns `PartnerUserDetail`

One user of a company, with e-mail verification state. Scope ``users:read``.

### `client.companies.users.update(company_id, user_id, *, name=NOT_GIVEN, email=NOT_GIVEN, password=NOT_GIVEN, role=NOT_GIVEN, job_title=NOT_GIVEN, department=NOT_GIVEN, is_active=NOT_GIVEN)`

`PUT /api/v1/reseller/companies/{company}/users/{user}` - operation `partnerUpdateUser` - scope `users:write` - returns `PartnerUser`

Change a user (``PUT``); only the fields you pass are sent, ``None`` clears a field.
Scope ``users:write``. Refusals: ``LAST_ADMIN``, ``GLOBAL_FIELDS_LOCKED``, ``EMAIL_DOMAIN_NOT_OWNED``,
``EMPLOYEE_EMAIL_LOCKED`` (422) and ``USER_ABOVE_OWN`` (403).

### `client.companies.users.patch(company_id, user_id, *, name=NOT_GIVEN, email=NOT_GIVEN, password=NOT_GIVEN, role=NOT_GIVEN, job_title=NOT_GIVEN, department=NOT_GIVEN, is_active=NOT_GIVEN)`

`PATCH /api/v1/reseller/companies/{company}/users/{user}` - operation `partnerPatchUser` - scope `users:write` - returns `PartnerUser`

The same as :meth:`update`, sent as ``PATCH``. Scope ``users:write``.

### `client.companies.users.remove(company_id, user_id)`

`DELETE /api/v1/reseller/companies/{company}/users/{user}` - operation `partnerRemoveUser` - scope `users:delete` - returns `str`

Remove a user from a company and return the API's message. Scope ``users:delete``.

The account itself is deleted only when it belongs to nothing else.

### `client.reports.usage()`

`GET /api/v1/reseller/reports/usage` - operation `partnerUsageReport` - scope `reports:read` - returns `PartnerUsageReport`

Seat pool, allocation and use, with every company's seats.

### `client.reports.training(*, start_date=None, end_date=None)`

`GET /api/v1/reseller/reports/training` - operation `partnerTrainingReport` - scope `reports:read` - returns `PartnerTrainingReport`

Training completion across your companies, with ``by_company``.

### `client.reports.phishing(*, start_date=None, end_date=None)`

`GET /api/v1/reseller/reports/phishing` - operation `partnerPhishingReport` - scope `reports:read` - returns `PartnerPhishingReport`

E-mail phishing simulation results across your companies, with ``by_company``.

### `client.reports.sms(*, start_date=None, end_date=None)`

`GET /api/v1/reseller/reports/phishing-sms` - operation `partnerSmsReport` - scope `reports:read` - returns `PartnerSmsReport`

SMS simulation results across your companies.

### `client.reports.voice(*, start_date=None, end_date=None)`

`GET /api/v1/reseller/reports/phishing-voice` - operation `partnerVoiceReport` - scope `reports:read` - returns `PartnerVoiceReport`

Voice simulation results across your companies.

### `client.dead_accounts.list(*, company_id=None, status=None, email=None, page=None, per_page=None)`

`GET /api/v1/reseller/dead-accounts` - operation `partnerListDeadAccounts` - scope `reports:read` - returns `SyncPage[DeadAccountLifecycle]`

List lifecycles, most recent evidence first (default: ``inactive`` and ``removal_blocked``).
Iterating the result walks every page. Scope ``reports:read``.

### `client.dead_accounts.get(lifecycle_id)`

`GET /api/v1/reseller/dead-accounts/{lifecycle}` - operation `partnerGetDeadAccount` - scope `reports:read` - returns `DeadAccountLifecycle`

One lifecycle with up to 10 evidence items and the available actions. Scope ``reports:read``.

### `client.dead_accounts.dismiss(lifecycle_id)`

`POST /api/v1/reseller/dead-accounts/{lifecycle}/dismiss` - operation `partnerDismissDeadAccount` - scope `users:write` - returns `DeadAccountLifecycle`

Mark a lifecycle as a false positive. Scope ``users:write``.

### `client.dead_accounts.reactivate(lifecycle_id)`

`POST /api/v1/reseller/dead-accounts/{lifecycle}/reactivate` - operation `partnerReactivateDeadAccount` - scope `users:write` - returns `DeadAccountLifecycle`

Reset a lifecycle to active. Scope ``users:write``.

### `client.dead_accounts.remove_now(lifecycle_id)`

`DELETE /api/v1/reseller/dead-accounts/{lifecycle}/remove-now` - operation `partnerRemoveDeadAccountNow` - scope `users:delete` - returns `DeadAccountLifecycle`

Remove the inactive user from the company now, when policy allows. Scope ``users:delete``.

Raises :class:`~empowsec.UnprocessableEntityError` ``DEAD_ACCOUNT_REMOVAL_BLOCKED`` or
``DEAD_ACCOUNT_ACTION_UNAVAILABLE`` otherwise.

## Company API (`CompanyClient`, `/api/v1/company`)

### `client.oauth.issue_token(*, client_id=None, client_secret=None, scopes=None)`

`POST /api/v1/company/oauth/token` - operation `companyIssueToken` - scope none - returns `CompanyTokenResponse`

Exchange an OAuth client ID and secret for an access token (``cst_...``, valid 24 hours).

You rarely need this: a client created with ``client_id``/``client_secret`` fetches and renews
tokens itself. Without arguments it uses the client's own OAuth credentials. No scope needed.

### `client.users.list(*, search=None, role=None, department=None, active=None, page=None, per_page=None)`

`GET /api/v1/company/users` - operation `companyListUsers` - scope `users:read` - returns `SyncPage[CompanyUser]`

List members. Iterating the result walks every page. Scope ``users:read``.

Args:
    search: Partial match on name or e-mail address.
    role: Role label: ``End User``, ``Company Admin`` or a custom role name.
    department: Department name (exact match).
    active: Only active (``True``) or inactive (``False``) members.
    per_page: Items per page, 1-100 (default 20).

### `client.users.create(*, name, email, role='End User', password=NOT_GIVEN, job_title=NOT_GIVEN, department=NOT_GIVEN, office_location=NOT_GIVEN, is_active=NOT_GIVEN, send_invite=NOT_GIVEN)`

`POST /api/v1/company/users` - operation `companyCreateUser` - scope `users:write` - returns `CompanyUser`

Add a member. Scope ``users:write`` (a custom role with management permissions also needs
``users:assign_management_roles``).

``send_invite=True`` e-mails a new account an invitation to set its password. An address that
already has an account gets an invitation instead: :class:`~empowsec.InvitationSentError`.
Other refusals arrive as :class:`~empowsec.UnprocessableEntityError` with ``code``
``ALREADY_MEMBER`` (the address is already a member), ``ADMIN_PROTECTED``, ``SEAT_LIMIT_REACHED``,
``SSO_DOMAIN_CLAIMED``, ``ADDRESS_ON_OTHER_ORGANIZATION_DOMAIN``, ``PARTNER_TEAM_ACCOUNT`` or
``RESERVED_ADDRESS``.

### `client.users.bulk_create(users, *, send_invite=NOT_GIVEN)`

`POST /api/v1/company/users/bulk` - operation `companyBulkCreateUsers` - scope `users:write` - returns `BulkCreateResult`

Add 1 to 100 members in one request. Scope ``users:write``.

Every row of the result has a ``status``: ``created``, ``attached``, ``invitation_sent``,
``skipped`` (already a member, ``code`` ``ALREADY_MEMBER``) or ``failed`` (with ``reason`` and usually
``code``; ``EMAIL_ALREADY_EXISTS`` means the account was created elsewhere at the same moment, so send
that row again). The result is
returned also when no row was created (the API answers 422 with the same body then).
A request refused as a whole raises :class:`~empowsec.UnprocessableEntityError`:
``SEAT_LIMIT_REACHED`` (``details["requested"]``) or ``SSO_DOMAIN_CLAIMED``
(``details["blocked_emails"]``).

### `client.users.get(user_id, *, include_summary=None)`

`GET /api/v1/company/users/{user}` - operation `companyGetUser` - scope `users:read` - returns `CompanyUserDetail`

One member with risk score and, unless ``include_summary=False``, training and phishing
summaries. Scope ``users:read``.

### `client.users.update(user_id, *, name=NOT_GIVEN, email=NOT_GIVEN, password=NOT_GIVEN, role=NOT_GIVEN, job_title=NOT_GIVEN, department=NOT_GIVEN, office_location=NOT_GIVEN, is_active=NOT_GIVEN)`

`PUT /api/v1/company/users/{user}` - operation `companyUpdateUser` - scope `users:write` - returns `CompanyUser`

Change a member; only the fields you pass are sent, ``None`` clears a field.
Scope ``users:write``.

``is_active=False`` deactivates the member, ``True`` reactivates (subject to seats). Refusals:
``ADMIN_PROTECTED``, ``GLOBAL_FIELDS_LOCKED``, ``EMAIL_DOMAIN_NOT_OWNED``, ``EMPLOYEE_EMAIL_LOCKED``,
``SEAT_LIMIT_REACHED`` (422) and ``USER_ABOVE_OWN`` (403).

### `client.users.remove(user_id)`

`DELETE /api/v1/company/users/{user}` - operation `companyRemoveUser` - scope `users:delete` - returns `str`

Remove a member and return the API's message. Scope ``users:delete``.

Company Admins cannot be removed with an API credential (422 ``ADMIN_PROTECTED``).

### `client.users.training(user_id)`

`GET /api/v1/company/users/{user}/training` - operation `companyGetUserTraining` - scope `users:read` or `training:read` - returns `UserTraining`

The member's course assignments with module progress and quiz attempts, newest first.
Scope ``users:read`` or ``training:read``.

### `client.reports.training(*, start_date=None, end_date=None)`

`GET /api/v1/company/reports/training` - operation `companyTrainingReport` - scope `reports:read` or `training:read` - returns `CompanyTrainingReport`

Training summary, by trigger type, department and month.
Scope ``reports:read`` or ``training:read``.

### `client.users.phishing(user_id)`

`GET /api/v1/company/users/{user}/phishing` - operation `companyGetUserPhishing` - scope `users:read` or `phishing:read` - returns `UserPhishing`

The member's phishing simulations, newest first. Scope ``users:read`` or ``phishing:read``.

### `client.reports.phishing(*, start_date=None, end_date=None)`

`GET /api/v1/company/reports/phishing` - operation `companyPhishingReport` - scope `reports:read` or `phishing:read` - returns `CompanyPhishingReport`

E-mail phishing summary, by campaign, department and month.
Scope ``reports:read`` or ``phishing:read``.

### `client.reports.sms(*, start_date=None, end_date=None)`

`GET /api/v1/company/reports/phishing-sms` - operation `companySmsReport` - scope `reports:read` or `phishing:read` - returns `CompanySmsReport`

SMS simulation report. Scope ``reports:read`` or ``phishing:read``.

### `client.reports.voice(*, start_date=None, end_date=None)`

`GET /api/v1/company/reports/phishing-voice` - operation `companyVoiceReport` - scope `reports:read` or `phishing:read` - returns `CompanyVoiceReport`

Voice simulation report. Scope ``reports:read`` or ``phishing:read``.

### `client.reports.risk_scores()`

`GET /api/v1/company/reports/risk-scores` - operation `companyRiskScores` - scope `reports:read` or `phishing:read` - returns `RiskScoreReport`

Risk score distribution, the 10 highest scores and the average per department.
Scope ``reports:read`` or ``phishing:read``.

### `client.reports.governance(*, from_date=None, to_date=None, mode=None)`

`GET /api/v1/company/reports/governance` - operation `companyGovernanceReport` - scope `reports:read` or `mail_security.governance:read` - returns `GovernanceReport`

Mail-security governance report: summary, controls, evidence matrix and audit trail.
Scope ``reports:read`` or ``mail_security.governance:read``; needs the mail security capability.

Args:
    from_date: Start date (default 30 days ago). The range cannot exceed 366 days.
    to_date: End date (default today, not in the future).
    mode: ``all`` (default), ``generic_controls``, ``cyber_insurance`` or ``framework_crosswalk``.

### `client.governance.evidence(*, from_date=None, to_date=None, capability=None, event_type=None, severity=None, actor_email_hash=None, resource_type=None, redaction_profile=None, limit=None)`

`GET /api/v1/company/governance/evidence` - operation `companyListGovernanceEvidence` - scope `governance:read` or `mail_security.governance:read` - returns `List[GovernanceEvidenceEvent]`

Governance evidence events, newest first. Scope ``governance:read`` or
``mail_security.governance:read``.

Args:
    from_date: Only events on or after this moment; a date alone means 00:00 UTC of that day.
    to_date: Only events up to this moment. A date alone includes that whole day (UTC); a
        ``datetime`` includes events up to and including that moment.
    actor_email_hash: SHA-256 (hex) of the actor's e-mail address.
    limit: Number of events, 1-250 (default 100).

Dates are ``datetime.date``, ``datetime.datetime`` or ISO 8601 strings (``YYYY-MM-DD`` or
``YYYY-MM-DDTHH:MM[:SS[.ffffff]]`` with ``Z`` or an offset); other spellings, or ``to_date`` before
``from_date``, raise :class:`~empowsec.ValidationError`.

### `client.governance.compliance_packs.list()`

`GET /api/v1/company/governance/compliance-packs` - operation `companyListCompliancePacks` - scope `governance:read` or `mail_security.governance:read` - returns `List[CompliancePack]`

Compliance packs with each control's status and evidence mappings.
Scope ``governance:read`` or ``mail_security.governance:read``.

### `client.governance.controls.evidence(control_id)`

`GET /api/v1/company/governance/compliance-controls/{control}/evidence` - operation `companyGetControlEvidence` - scope `governance:read` or `mail_security.governance:read` - returns `ControlEvidence`

Up to 250 evidence events linked to one compliance control, newest first.
Scope ``governance:read`` or ``mail_security.governance:read``.

### `client.governance.siem_connectors.health()`

`GET /api/v1/company/governance/siem-connectors/health` - operation `companySiemHealth` - scope `governance:read` or `mail_security.governance:read` - returns `List[SiemConnectorHealth]`

Delivery health of your SIEM connectors. Scope ``governance:read`` or
``mail_security.governance:read``.

### `client.governance.siem_connectors.list()`

`GET /api/v1/company/governance/siem-connectors` - operation `companyListSiemConnectors` - scope `governance.siem:write` or `governance:read` or `mail_security.governance:read` - returns `List[SiemConnector]`

Every connector, oldest first, with status, waiting and failed events and the last test.
Scope ``governance.siem:write``, ``governance:read`` or ``mail_security.governance:read``.

### `client.governance.siem_connectors.create(*, name, type, endpoint_url, token=NOT_GIVEN, authorization_header=NOT_GIVEN, signing_secret=NOT_GIVEN, filters=NOT_GIVEN)`

`POST /api/v1/company/governance/siem-connectors` - operation `companyCreateSiemConnector` - scope `governance.siem:write` - returns `SiemConnector`

Add a connector. Scope ``governance.siem:write``.

Args:
    name: Up to 120 characters.
    type: ``webhook`` (any HTTPS endpoint), ``splunk_hec`` (``https://<host>:8088/services/collector/event``),
        ``sentinel_log_analytics`` (your relay, a Logic App or Azure Function) or ``elastic_ecs``
        (``https://<host>/<index or data stream>/_doc``).
    endpoint_url: Public HTTPS address; private and internal addresses are refused (422). It is stored
        encrypted and never returned in full: answers show ``scheme://host[:port]`` only.
    token: Required for ``splunk_hec`` (the HEC token) and ``elastic_ecs`` (the encoded API key);
        not accepted for the other types.
    authorization_header: Optional full ``Authorization`` header value for ``webhook`` and
        ``sentinel_log_analytics``.
    signing_secret: Optional, 16-512 characters; each request then carries
        ``X-EmpowSec-Signature: sha256=<HMAC-SHA256 of the body>``.
    filters: ``capabilities``, ``event_types`` and ``severities`` lists; an empty or missing list
        means all.

An organization can have at most 10 connectors: at the limit this raises
:class:`~empowsec.UnprocessableEntityError` with ``code`` ``SIEM_CONNECTOR_LIMIT_REACHED``.

### `client.governance.siem_connectors.get(connector_id)`

`GET /api/v1/company/governance/siem-connectors/{connector}` - operation `companyGetSiemConnector` - scope `governance.siem:write` or `governance:read` or `mail_security.governance:read` - returns `SiemConnector`

One connector. Scope ``governance.siem:write``, ``governance:read`` or
``mail_security.governance:read``.

### `client.governance.siem_connectors.update(connector_id, *, name=NOT_GIVEN, endpoint_url=NOT_GIVEN, token=NOT_GIVEN, authorization_header=NOT_GIVEN, remove_authorization_header=NOT_GIVEN, signing_secret=NOT_GIVEN, remove_signing_secret=NOT_GIVEN, filters=NOT_GIVEN)`

`PATCH /api/v1/company/governance/siem-connectors/{connector}` - operation `companyUpdateSiemConnector` - scope `governance.siem:write` - returns `SiemConnector`

Change a connector; only the fields you pass are sent. Scope ``governance.siem:write``.

Secrets and the address are write-only: an empty or ``None`` ``endpoint_url``, ``token``,
``authorization_header`` or ``signing_secret`` keeps the saved value. ``remove_authorization_header``
and ``remove_signing_secret`` remove one. The type cannot be changed.

**Changing the address:** answers never show the saved address in full, so send the full new
``endpoint_url``. When the connector has a saved credential, send it again with the new address:
``token`` for ``splunk_hec`` and ``elastic_ecs``, ``authorization_header`` (or
``remove_authorization_header=True``) for ``webhook`` and ``sentinel_log_analytics``. Otherwise the
API refuses the change (:class:`~empowsec.ValidationError` on that field), so a secret meant for the
old endpoint is never sent to a new one.

A new address or credential ends the connector's wait after failures and sends waiting events at once.

### `client.governance.siem_connectors.delete(connector_id)`

`DELETE /api/v1/company/governance/siem-connectors/{connector}` - operation `companyDeleteSiemConnector` - scope `governance.siem:write` - returns `None`

Delete a connector and its credentials. Events that have not reached it yet are dropped; the record
of delivered events is kept. Scope ``governance.siem:write``.

### `client.governance.siem_connectors.pause(connector_id)`

`POST /api/v1/company/governance/siem-connectors/{connector}/pause` - operation `companyPauseSiemConnector` - scope `governance.siem:write` - returns `SiemConnector`

Stop sending at once. Waiting events are kept and go out on :meth:`resume`; events recorded while
paused are not queued for the connector. Scope ``governance.siem:write``.

### `client.governance.siem_connectors.resume(connector_id)`

`POST /api/v1/company/governance/siem-connectors/{connector}/resume` - operation `companyResumeSiemConnector` - scope `governance.siem:write` - returns `SiemConnector`

Start sending again, beginning with the events that waited. Scope ``governance.siem:write``.

### `client.governance.siem_connectors.test(connector_id)`

`POST /api/v1/company/governance/siem-connectors/{connector}/test` - operation `companyTestSiemConnector` - scope `governance.siem:write` or `governance:write` or `mail_security.governance:write` - returns `SiemTestResult`

Send one real test event (type ``governance.siem_test``) now and return the endpoint's answer.
Scope ``governance.siem:write``, ``governance:write`` or ``mail_security.governance:write``.

The call succeeds whatever the endpoint answered: check ``ok``. ``status`` is the endpoint's HTTP
status, ``None`` when nothing was sent or nothing answered; ``error_code`` is ``None`` when the test
passed, ``NOT_SENT`` (empowsec refused to send, for example a private address), ``NO_RESPONSE`` (the
endpoint could not be reached) or ``HTTP_ERROR`` (it answered outside 2xx). A passing test also ends
the connector's wait after failures. Up to 5 tests per connector a minute and 30 per organization an
hour (:class:`~empowsec.RateLimitError` beyond that).

### `client.governance.siem_connectors.deliveries(connector_id, *, status=None, limit=None)`

`GET /api/v1/company/governance/siem-connectors/{connector}/deliveries` - operation `companyListSiemDeliveries` - scope `governance.siem:write` or `governance:read` or `mail_security.governance:read` - returns `List[SiemDelivery]`

The connector's deliveries, newest first. Scope ``governance.siem:write``, ``governance:read`` or
``mail_security.governance:read``.

Args:
    status: Only ``pending``, ``sending``, ``delivered``, ``failed`` (tried again at
        ``next_attempt_at``), ``dead_letter`` (given up) or ``disabled`` (not sent) deliveries.
    limit: Number of deliveries, 1-250 (default 50).

### `client.governance.siem_connectors.retry_deliveries(connector_id)`

`POST /api/v1/company/governance/siem-connectors/{connector}/deliveries/retry` - operation `companyRetrySiemDeliveries` - scope `governance.siem:write` - returns `SiemRetryResult`

Queue every ``failed``, ``dead_letter`` and ``disabled`` delivery of the connector again, each with
a fresh set of attempts (sent now, or on resume when paused). Expired events are not resent.
Scope ``governance.siem:write``.

### `client.governance.siem_connectors.retry_delivery(connector_id, delivery_id)`

`POST /api/v1/company/governance/siem-connectors/{connector}/deliveries/{delivery}/retry` - operation `companyRetrySiemDelivery` - scope `governance.siem:write` - returns `SiemRetryResult`

Queue one ``failed``, ``dead_letter`` or ``disabled`` delivery again. ``retried`` is 0 when it was
in another state or has expired. Scope ``governance.siem:write``.

### `client.governance.exports.list()`

`GET /api/v1/company/governance/evidence-exports` - operation `companyListEvidenceExports` - scope `governance:read` or `mail_security.governance:read` - returns `List[EvidenceExport]`

The latest 100 evidence exports and their status. ``status`` is ``expired`` once ``expires_at``
has passed. Scope ``governance:read`` or ``mail_security.governance:read``.

### `client.governance.exports.create(*, from_date=NOT_GIVEN, to_date=NOT_GIVEN, capability=NOT_GIVEN, event_type=NOT_GIVEN, pack_id=NOT_GIVEN)`

`POST /api/v1/company/governance/evidence-exports` - operation `companyCreateEvidenceExport` - scope `governance:write` or `mail_security.governance:write` - returns `EvidenceExportCreated`

Create an evidence export for auditors: a JSON file of up to 5,000 evidence events with its
SHA-256 checksum. It is ``ready`` at once; fetch it with :meth:`download`. Scope ``governance:write``
or ``mail_security.governance:write``.

Args:
    from_date: Only evidence on or after this moment; a date alone means 00:00 UTC of that day.
    to_date: Only evidence up to this moment. A date alone includes that whole day (UTC); a
        ``datetime`` includes evidence up to and including that moment.
    pack_id: Export for one compliance pack; it must be enabled for your company.

Dates are ``datetime.date``, ``datetime.datetime`` or ISO 8601 strings (see
:data:`empowsec._types.DateTimeLike`); other spellings, or ``to_date`` before ``from_date``,
raise :class:`~empowsec.ValidationError`.

### `client.governance.exports.download(export_id)`

`GET /api/v1/company/governance/evidence-exports/{export}/download` - operation `companyDownloadEvidenceExport` - scope `governance:read` or `mail_security.governance:read` - returns `EvidenceExportFile`

Download the file of a ``ready`` export. Scope ``governance:read`` or
``mail_security.governance:read``.

Returns an :class:`~empowsec.EvidenceExportFile` with the exact bytes (``content``), the
``filename`` and the ``checksum_sha256`` the server sent. Call its ``verify()`` to check the SHA-256
of the bytes before you use or pass on the file. Each download is recorded as a
``governance.evidence_export_downloaded`` evidence event with your credential as the actor.

Raises :class:`~empowsec.NotFoundError` (no such export), :class:`~empowsec.ConflictError`
``EXPORT_NOT_READY`` (pending or failed) or :class:`~empowsec.GoneError` ``EXPORT_EXPIRED`` /
``EXPORT_FILE_UNAVAILABLE`` (create a new export).
