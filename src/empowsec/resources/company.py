"""Company API resources: ``/api/v1/company``.

Each method notes the scope it needs; where two are listed, either one is enough. ``*`` grants every
Company API scope except ``users:assign_management_roles``, which must be selected by name.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any, List, Optional, cast  # noqa: UP035 - list() methods shadow the builtin

from .. import _operations as ops
from .._base_client import AsyncTransport, SyncTransport, build_body
from .._types import NOT_GIVEN, DateLike, DateTimeLike, Omittable
from ..downloads import EvidenceExportFile
from ..errors import UnprocessableEntityError
from ..models import (
    BulkCreateResult,
    BulkUserInput,
    CompanyPhishingReport,
    CompanySmsReport,
    CompanyTokenResponse,
    CompanyTrainingReport,
    CompanyUser,
    CompanyUserDetail,
    CompanyVoiceReport,
    CompliancePack,
    ControlEvidence,
    EvidenceExport,
    EvidenceExportCreated,
    GovernanceEvidenceEvent,
    GovernanceMode,
    GovernanceReport,
    RiskScoreReport,
    SiemConnector,
    SiemConnectorFiltersInput,
    SiemConnectorHealth,
    SiemConnectorType,
    SiemDelivery,
    SiemDeliveryStatus,
    SiemRetryResult,
    SiemTestResult,
    UserPhishing,
    UserTraining,
)
from ..pagination import AsyncPaginator, SyncPage
from ._base import AsyncResource, SyncResource, message_of, token_body

__all__ = [
    "AsyncComplianceControls",
    "AsyncCompliancePacks",
    "AsyncEvidenceExports",
    "AsyncGovernance",
    "AsyncOAuth",
    "AsyncReports",
    "AsyncSiemConnectors",
    "AsyncUsers",
    "ComplianceControls",
    "CompliancePacks",
    "EvidenceExports",
    "Governance",
    "OAuth",
    "Reports",
    "SiemConnectors",
    "Users",
]

MAX_BULK_USERS = 100


def _user_fields(
    name: Omittable[str],
    email: Omittable[str],
    password: Omittable[Optional[str]],
    role: Omittable[str],
    job_title: Omittable[Optional[str]],
    department: Omittable[Optional[str]],
    office_location: Omittable[Optional[str]],
    is_active: Omittable[bool],
) -> dict[str, Any]:
    return build_body(
        {
            "name": name,
            "email": email,
            "password": password,
            "role": role,
            "job_title": job_title,
            "department": department,
            "office_location": office_location,
            "is_active": is_active,
        }
    )


def _bulk_body(users: Iterable[BulkUserInput], send_invite: Omittable[bool]) -> dict[str, Any]:
    rows = [dict(row) for row in users]
    if not rows or len(rows) > MAX_BULK_USERS:
        raise ValueError(f"bulk_create() takes 1 to {MAX_BULK_USERS} users per request, got {len(rows)}.")
    return build_body({"users": rows, "send_invite": send_invite})


def _bulk_result(error: UnprocessableEntityError) -> Optional[BulkCreateResult]:
    """The per-row result of a bulk request in which no row was created (a 422 with the 201 body)."""
    body = error.body
    if isinstance(body, dict) and isinstance(body.get("data"), dict) and isinstance(body["data"].get("users"), list):
        return cast(BulkCreateResult, body["data"])
    return None


def _dates(start_date: Optional[DateLike], end_date: Optional[DateLike]) -> dict[str, Any]:
    return {"start_date": start_date, "end_date": end_date}


def _evidence_params(
    from_date: Optional[DateTimeLike],
    to_date: Optional[DateTimeLike],
    capability: Optional[str],
    event_type: Optional[str],
    severity: Optional[str],
    actor_email_hash: Optional[str],
    resource_type: Optional[str],
    redaction_profile: Optional[str],
    limit: Optional[int],
) -> dict[str, Any]:
    return {
        "from": from_date,
        "to": to_date,
        "capability": capability,
        "event_type": event_type,
        "severity": severity,
        "actor_email_hash": actor_email_hash,
        "resource_type": resource_type,
        "redaction_profile": redaction_profile,
        "limit": limit,
    }


def _export_body(
    from_date: Omittable[Optional[DateTimeLike]],
    to_date: Omittable[Optional[DateTimeLike]],
    capability: Omittable[Optional[str]],
    event_type: Omittable[Optional[str]],
    pack_id: Omittable[Optional[int]],
) -> dict[str, Any]:
    return build_body(
        {
            "from": from_date,
            "to": to_date,
            "capability": capability,
            "event_type": event_type,
            "pack_id": pack_id,
        }
    )


def _connector_path(connector_id: int) -> dict[str, Any]:
    return {"connector": connector_id}


def _deliveries_params(status: Optional[SiemDeliveryStatus], limit: Optional[int]) -> dict[str, Any]:
    return {"status": status, "limit": limit}


# Synchronous -------------------------------------------------------------------------------------------


class OAuth(SyncResource):
    def issue_token(
        self,
        *,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
    ) -> CompanyTokenResponse:
        """Exchange an OAuth client ID and secret for an access token (``cst_...``, valid 24 hours).

        You rarely need this: a client created with ``client_id``/``client_secret`` fetches and renews
        tokens itself. Without arguments it uses the client's own OAuth credentials. No scope needed.
        """
        body = token_body(self._transport, client_id, client_secret, scopes)
        return cast(CompanyTokenResponse, self._request(ops.COMPANY_ISSUE_TOKEN, json=body))


class Users(SyncResource):
    """Members of your company, with their training and phishing data."""

    def list(
        self,
        *,
        search: Optional[str] = None,
        role: Optional[str] = None,
        department: Optional[str] = None,
        active: Optional[bool] = None,
        page: Optional[int] = None,
        per_page: Optional[int] = None,
    ) -> SyncPage[CompanyUser]:
        """List members. Iterating the result walks every page. Scope ``users:read``.

        Args:
            search: Partial match on name or e-mail address.
            role: Role label: ``End User``, ``Company Admin`` or a custom role name.
            department: Department name (exact match).
            active: Only active (``True``) or inactive (``False``) members.
            per_page: Items per page, 1-100 (default 20).
        """
        params = {
            "search": search,
            "role": role,
            "department": department,
            "active": active,
            "per_page": per_page,
            "page": page,
        }
        return self._page(ops.COMPANY_LIST_USERS, params=params)

    def create(
        self,
        *,
        name: str,
        email: str,
        role: str = "End User",
        password: Omittable[Optional[str]] = NOT_GIVEN,
        job_title: Omittable[Optional[str]] = NOT_GIVEN,
        department: Omittable[Optional[str]] = NOT_GIVEN,
        office_location: Omittable[Optional[str]] = NOT_GIVEN,
        is_active: Omittable[bool] = NOT_GIVEN,
        send_invite: Omittable[bool] = NOT_GIVEN,
    ) -> CompanyUser:
        """Add a member. Scope ``users:write`` (a custom role with management permissions also needs
        ``users:assign_management_roles``).

        ``send_invite=True`` e-mails a new account an invitation to set its password. An address that
        already has an account gets an invitation instead: :class:`~empowsec.InvitationSentError`.
        Other refusals arrive as :class:`~empowsec.UnprocessableEntityError` with ``code``
        ``ALREADY_MEMBER`` (the address is already a member), ``ADMIN_PROTECTED``, ``SEAT_LIMIT_REACHED``,
        ``SSO_DOMAIN_CLAIMED``, ``ADDRESS_ON_OTHER_ORGANIZATION_DOMAIN``, ``PARTNER_TEAM_ACCOUNT`` or
        ``RESERVED_ADDRESS``.
        """
        body = _user_fields(name, email, password, role, job_title, department, office_location, is_active)
        body.update(build_body({"send_invite": send_invite}))
        return cast(CompanyUser, self._data(ops.COMPANY_CREATE_USER, json=body))

    def bulk_create(
        self, users: Iterable[BulkUserInput], *, send_invite: Omittable[bool] = NOT_GIVEN
    ) -> BulkCreateResult:
        """Add 1 to 100 members in one request. Scope ``users:write``.

        Every row of the result has a ``status``: ``created``, ``attached``, ``invitation_sent``,
        ``skipped`` (already a member, ``code`` ``ALREADY_MEMBER``) or ``failed`` (with ``reason`` and usually
        ``code``; ``EMAIL_ALREADY_EXISTS`` means the account was created elsewhere at the same moment, so send
        that row again). The result is
        returned also when no row was created (the API answers 422 with the same body then).
        A request refused as a whole raises :class:`~empowsec.UnprocessableEntityError`:
        ``SEAT_LIMIT_REACHED`` (``details["requested"]``) or ``SSO_DOMAIN_CLAIMED``
        (``details["blocked_emails"]``).
        """
        body = _bulk_body(users, send_invite)
        try:
            return cast(BulkCreateResult, self._data(ops.COMPANY_BULK_CREATE_USERS, json=body))
        except UnprocessableEntityError as error:
            result = _bulk_result(error)
            if result is None:
                raise
            return result

    def get(self, user_id: int, *, include_summary: Optional[bool] = None) -> CompanyUserDetail:
        """One member with risk score and, unless ``include_summary=False``, training and phishing
        summaries. Scope ``users:read``."""
        return cast(
            CompanyUserDetail,
            self._data(
                ops.COMPANY_GET_USER,
                path_params={"user": user_id},
                params={"include_summary": include_summary},
            ),
        )

    def update(
        self,
        user_id: int,
        *,
        name: Omittable[str] = NOT_GIVEN,
        email: Omittable[str] = NOT_GIVEN,
        password: Omittable[Optional[str]] = NOT_GIVEN,
        role: Omittable[str] = NOT_GIVEN,
        job_title: Omittable[Optional[str]] = NOT_GIVEN,
        department: Omittable[Optional[str]] = NOT_GIVEN,
        office_location: Omittable[Optional[str]] = NOT_GIVEN,
        is_active: Omittable[bool] = NOT_GIVEN,
    ) -> CompanyUser:
        """Change a member; only the fields you pass are sent, ``None`` clears a field.
        Scope ``users:write``.

        ``is_active=False`` deactivates the member, ``True`` reactivates (subject to seats). Refusals:
        ``ADMIN_PROTECTED``, ``GLOBAL_FIELDS_LOCKED``, ``EMAIL_DOMAIN_NOT_OWNED``, ``EMPLOYEE_EMAIL_LOCKED``,
        ``SEAT_LIMIT_REACHED`` (422) and ``USER_ABOVE_OWN`` (403).
        """
        body = _user_fields(name, email, password, role, job_title, department, office_location, is_active)
        return cast(CompanyUser, self._data(ops.COMPANY_UPDATE_USER, path_params={"user": user_id}, json=body))

    def remove(self, user_id: int) -> str:
        """Remove a member and return the API's message. Scope ``users:delete``.

        Company Admins cannot be removed with an API credential (422 ``ADMIN_PROTECTED``).
        """
        return message_of(self._request(ops.COMPANY_REMOVE_USER, path_params={"user": user_id}))

    def training(self, user_id: int) -> UserTraining:
        """The member's course assignments with module progress and quiz attempts, newest first.
        Scope ``users:read`` or ``training:read``."""
        return cast(UserTraining, self._data(ops.COMPANY_GET_USER_TRAINING, path_params={"user": user_id}))

    def phishing(self, user_id: int) -> UserPhishing:
        """The member's phishing simulations, newest first. Scope ``users:read`` or ``phishing:read``."""
        return cast(UserPhishing, self._data(ops.COMPANY_GET_USER_PHISHING, path_params={"user": user_id}))


class Reports(SyncResource):
    """Aggregate reports of your company.

    The training, phishing, SMS and voice reports cover campaigns and assignments created in the range
    (default: the last three months); pass ``start_date``/``end_date`` as ``datetime.date`` or
    ``YYYY-MM-DD``.
    """

    def training(
        self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None
    ) -> CompanyTrainingReport:
        """Training summary, by trigger type, department and month.
        Scope ``reports:read`` or ``training:read``."""
        return cast(
            CompanyTrainingReport,
            self._data(ops.COMPANY_TRAINING_REPORT, params=_dates(start_date, end_date)),
        )

    def phishing(
        self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None
    ) -> CompanyPhishingReport:
        """E-mail phishing summary, by campaign, department and month.
        Scope ``reports:read`` or ``phishing:read``."""
        return cast(
            CompanyPhishingReport,
            self._data(ops.COMPANY_PHISHING_REPORT, params=_dates(start_date, end_date)),
        )

    def sms(self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None) -> CompanySmsReport:
        """SMS simulation report. Scope ``reports:read`` or ``phishing:read``."""
        return cast(CompanySmsReport, self._data(ops.COMPANY_SMS_REPORT, params=_dates(start_date, end_date)))

    def voice(
        self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None
    ) -> CompanyVoiceReport:
        """Voice simulation report. Scope ``reports:read`` or ``phishing:read``."""
        return cast(CompanyVoiceReport, self._data(ops.COMPANY_VOICE_REPORT, params=_dates(start_date, end_date)))

    def risk_scores(self) -> RiskScoreReport:
        """Risk score distribution, the 10 highest scores and the average per department.
        Scope ``reports:read`` or ``phishing:read``."""
        return cast(RiskScoreReport, self._data(ops.COMPANY_RISK_SCORES))

    def governance(
        self,
        *,
        from_date: Optional[DateLike] = None,
        to_date: Optional[DateLike] = None,
        mode: Optional[GovernanceMode] = None,
    ) -> GovernanceReport:
        """Mail-security governance report: summary, controls, evidence matrix and audit trail.
        Scope ``reports:read`` or ``mail_security.governance:read``; needs the mail security capability.

        Args:
            from_date: Start date (default 30 days ago). The range cannot exceed 366 days.
            to_date: End date (default today, not in the future).
            mode: ``all`` (default), ``generic_controls``, ``cyber_insurance`` or ``framework_crosswalk``.
        """
        params = {"from": from_date, "to": to_date, "mode": mode}
        return cast(GovernanceReport, self._data(ops.COMPANY_GOVERNANCE_REPORT, params=params))


class CompliancePacks(SyncResource):
    def list(self) -> List[CompliancePack]:
        """Compliance packs with each control's status and evidence mappings.
        Scope ``governance:read`` or ``mail_security.governance:read``."""
        return cast("List[CompliancePack]", self._data(ops.COMPANY_LIST_COMPLIANCE_PACKS))


class ComplianceControls(SyncResource):
    def evidence(self, control_id: int) -> ControlEvidence:
        """Up to 250 evidence events linked to one compliance control, newest first.
        Scope ``governance:read`` or ``mail_security.governance:read``."""
        return cast(ControlEvidence, self._data(ops.COMPANY_GET_CONTROL_EVIDENCE, path_params={"control": control_id}))


class SiemConnectors(SyncResource):
    """Your organization's SIEM connectors: every new evidence event that matches a connector's filters is
    sent to it, one HTTPS request per event.

    Managing connectors needs scope ``governance.siem:write``, which also lists them, shows deliveries and
    sends test events. Listing, :meth:`get`, :meth:`deliveries` and :meth:`health` also accept
    ``governance:read`` or ``mail_security.governance:read``; :meth:`test` also ``governance:write`` or
    ``mail_security.governance:write``. Secrets are write-only: answers only say whether one is set.
    """

    def list(self) -> List[SiemConnector]:
        """Every connector, oldest first, with status, waiting and failed events and the last test.
        Scope ``governance.siem:write``, ``governance:read`` or ``mail_security.governance:read``."""
        return cast("List[SiemConnector]", self._data(ops.COMPANY_LIST_SIEM_CONNECTORS))

    def create(
        self,
        *,
        name: str,
        type: SiemConnectorType,
        endpoint_url: str,
        token: Omittable[str] = NOT_GIVEN,
        authorization_header: Omittable[str] = NOT_GIVEN,
        signing_secret: Omittable[str] = NOT_GIVEN,
        filters: Omittable[SiemConnectorFiltersInput] = NOT_GIVEN,
    ) -> SiemConnector:
        """Add a connector. Scope ``governance.siem:write``.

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
        """
        body = build_body(
            {
                "name": name,
                "type": type,
                "endpoint_url": endpoint_url,
                "token": token,
                "authorization_header": authorization_header,
                "signing_secret": signing_secret,
                "filters": filters,
            }
        )
        return cast(SiemConnector, self._data(ops.COMPANY_CREATE_SIEM_CONNECTOR, json=body))

    def get(self, connector_id: int) -> SiemConnector:
        """One connector. Scope ``governance.siem:write``, ``governance:read`` or
        ``mail_security.governance:read``."""
        return cast(
            SiemConnector, self._data(ops.COMPANY_GET_SIEM_CONNECTOR, path_params=_connector_path(connector_id))
        )

    def update(
        self,
        connector_id: int,
        *,
        name: Omittable[str] = NOT_GIVEN,
        endpoint_url: Omittable[Optional[str]] = NOT_GIVEN,
        token: Omittable[Optional[str]] = NOT_GIVEN,
        authorization_header: Omittable[Optional[str]] = NOT_GIVEN,
        remove_authorization_header: Omittable[bool] = NOT_GIVEN,
        signing_secret: Omittable[Optional[str]] = NOT_GIVEN,
        remove_signing_secret: Omittable[bool] = NOT_GIVEN,
        filters: Omittable[SiemConnectorFiltersInput] = NOT_GIVEN,
    ) -> SiemConnector:
        """Change a connector; only the fields you pass are sent. Scope ``governance.siem:write``.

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
        """
        body = build_body(
            {
                "name": name,
                "endpoint_url": endpoint_url,
                "token": token,
                "authorization_header": authorization_header,
                "remove_authorization_header": remove_authorization_header,
                "signing_secret": signing_secret,
                "remove_signing_secret": remove_signing_secret,
                "filters": filters,
            }
        )
        return cast(
            SiemConnector,
            self._data(ops.COMPANY_UPDATE_SIEM_CONNECTOR, path_params=_connector_path(connector_id), json=body),
        )

    def delete(self, connector_id: int) -> None:
        """Delete a connector and its credentials. Events that have not reached it yet are dropped; the record
        of delivered events is kept. Scope ``governance.siem:write``."""
        self._request(ops.COMPANY_DELETE_SIEM_CONNECTOR, path_params=_connector_path(connector_id))

    def pause(self, connector_id: int) -> SiemConnector:
        """Stop sending at once. Waiting events are kept and go out on :meth:`resume`; events recorded while
        paused are not queued for the connector. Scope ``governance.siem:write``."""
        return cast(
            SiemConnector, self._data(ops.COMPANY_PAUSE_SIEM_CONNECTOR, path_params=_connector_path(connector_id))
        )

    def resume(self, connector_id: int) -> SiemConnector:
        """Start sending again, beginning with the events that waited. Scope ``governance.siem:write``."""
        return cast(
            SiemConnector, self._data(ops.COMPANY_RESUME_SIEM_CONNECTOR, path_params=_connector_path(connector_id))
        )

    def test(self, connector_id: int) -> SiemTestResult:
        """Send one real test event (type ``governance.siem_test``) now and return the endpoint's answer.
        Scope ``governance.siem:write``, ``governance:write`` or ``mail_security.governance:write``.

        The call succeeds whatever the endpoint answered: check ``ok``. ``status`` is the endpoint's HTTP
        status, ``None`` when nothing was sent or nothing answered; ``error_code`` is ``None`` when the test
        passed, ``NOT_SENT`` (EmpowSec refused to send, for example a private address), ``NO_RESPONSE`` (the
        endpoint could not be reached) or ``HTTP_ERROR`` (it answered outside 2xx). A passing test also ends
        the connector's wait after failures. Up to 5 tests per connector a minute and 30 per organization an
        hour (:class:`~empowsec.RateLimitError` beyond that).
        """
        return cast(
            SiemTestResult, self._data(ops.COMPANY_TEST_SIEM_CONNECTOR, path_params=_connector_path(connector_id))
        )

    def health(self) -> List[SiemConnectorHealth]:
        """Delivery health of your SIEM connectors. Scope ``governance:read`` or
        ``mail_security.governance:read``."""
        return cast("List[SiemConnectorHealth]", self._data(ops.COMPANY_SIEM_HEALTH))

    def deliveries(
        self, connector_id: int, *, status: Optional[SiemDeliveryStatus] = None, limit: Optional[int] = None
    ) -> List[SiemDelivery]:
        """The connector's deliveries, newest first. Scope ``governance.siem:write``, ``governance:read`` or
        ``mail_security.governance:read``.

        Args:
            status: Only ``pending``, ``sending``, ``delivered``, ``failed`` (tried again at
                ``next_attempt_at``), ``dead_letter`` (given up) or ``disabled`` (not sent) deliveries.
            limit: Number of deliveries, 1-250 (default 50).
        """
        return cast(
            "List[SiemDelivery]",
            self._data(
                ops.COMPANY_LIST_SIEM_DELIVERIES,
                path_params=_connector_path(connector_id),
                params=_deliveries_params(status, limit),
            ),
        )

    def retry_deliveries(self, connector_id: int) -> SiemRetryResult:
        """Queue every ``failed``, ``dead_letter`` and ``disabled`` delivery of the connector again, each with
        a fresh set of attempts (sent now, or on resume when paused). Expired events are not resent.
        Scope ``governance.siem:write``."""
        return cast(
            SiemRetryResult,
            self._data(ops.COMPANY_RETRY_SIEM_DELIVERIES, path_params=_connector_path(connector_id)),
        )

    def retry_delivery(self, connector_id: int, delivery_id: int) -> SiemRetryResult:
        """Queue one ``failed``, ``dead_letter`` or ``disabled`` delivery again. ``retried`` is 0 when it was
        in another state or has expired. Scope ``governance.siem:write``."""
        path = {"connector": connector_id, "delivery": delivery_id}
        return cast(SiemRetryResult, self._data(ops.COMPANY_RETRY_SIEM_DELIVERY, path_params=path))


class EvidenceExports(SyncResource):
    def list(self) -> List[EvidenceExport]:
        """The latest 100 evidence exports and their status. ``status`` is ``expired`` once ``expires_at``
        has passed. Scope ``governance:read`` or ``mail_security.governance:read``."""
        return cast("List[EvidenceExport]", self._data(ops.COMPANY_LIST_EVIDENCE_EXPORTS))

    def create(
        self,
        *,
        from_date: Omittable[Optional[DateTimeLike]] = NOT_GIVEN,
        to_date: Omittable[Optional[DateTimeLike]] = NOT_GIVEN,
        capability: Omittable[Optional[str]] = NOT_GIVEN,
        event_type: Omittable[Optional[str]] = NOT_GIVEN,
        pack_id: Omittable[Optional[int]] = NOT_GIVEN,
    ) -> EvidenceExportCreated:
        """Create an evidence export for auditors: a JSON file of up to 5,000 evidence events with its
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
        """
        body = _export_body(from_date, to_date, capability, event_type, pack_id)
        return cast(EvidenceExportCreated, self._data(ops.COMPANY_CREATE_EVIDENCE_EXPORT, json=body))

    def download(self, export_id: int) -> EvidenceExportFile:
        """Download the file of a ``ready`` export. Scope ``governance:read`` or
        ``mail_security.governance:read``.

        Returns an :class:`~empowsec.EvidenceExportFile` with the exact bytes (``content``), the
        ``filename`` and the ``checksum_sha256`` the server sent. Call its ``verify()`` to check the SHA-256
        of the bytes before you use or pass on the file. Each download is recorded as a
        ``governance.evidence_export_downloaded`` evidence event with your credential as the actor.

        Raises :class:`~empowsec.NotFoundError` (no such export), :class:`~empowsec.ConflictError`
        ``EXPORT_NOT_READY`` (pending or failed) or :class:`~empowsec.GoneError` ``EXPORT_EXPIRED`` /
        ``EXPORT_FILE_UNAVAILABLE`` (create a new export).
        """
        response = self._response(ops.COMPANY_DOWNLOAD_EVIDENCE_EXPORT, path_params={"export": export_id})
        return EvidenceExportFile.from_response(export_id, response)


class Governance(SyncResource):
    """Governance evidence for compliance reviews: ``client.governance``.

    Every endpoint needs the mail security capability. The governance report itself is
    :meth:`Reports.governance`.
    """

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport)
        self.compliance_packs = CompliancePacks(transport)
        self.controls = ComplianceControls(transport)
        self.siem_connectors = SiemConnectors(transport)
        self.exports = EvidenceExports(transport)

    def evidence(
        self,
        *,
        from_date: Optional[DateTimeLike] = None,
        to_date: Optional[DateTimeLike] = None,
        capability: Optional[str] = None,
        event_type: Optional[str] = None,
        severity: Optional[str] = None,
        actor_email_hash: Optional[str] = None,
        resource_type: Optional[str] = None,
        redaction_profile: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[GovernanceEvidenceEvent]:
        """Governance evidence events, newest first. Scope ``governance:read`` or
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
        """
        params = _evidence_params(
            from_date,
            to_date,
            capability,
            event_type,
            severity,
            actor_email_hash,
            resource_type,
            redaction_profile,
            limit,
        )
        return cast("List[GovernanceEvidenceEvent]", self._data(ops.COMPANY_LIST_GOVERNANCE_EVIDENCE, params=params))


# Asynchronous ------------------------------------------------------------------------------------------


class AsyncOAuth(AsyncResource):
    async def issue_token(
        self,
        *,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
    ) -> CompanyTokenResponse:
        """See :meth:`OAuth.issue_token`."""
        body = token_body(self._transport, client_id, client_secret, scopes)
        return cast(CompanyTokenResponse, await self._request(ops.COMPANY_ISSUE_TOKEN, json=body))


class AsyncUsers(AsyncResource):
    """See :class:`Users`."""

    def list(
        self,
        *,
        search: Optional[str] = None,
        role: Optional[str] = None,
        department: Optional[str] = None,
        active: Optional[bool] = None,
        page: Optional[int] = None,
        per_page: Optional[int] = None,
    ) -> AsyncPaginator[CompanyUser]:
        """See :meth:`Users.list`. ``await`` it for one page or ``async for`` over every member."""
        params = {
            "search": search,
            "role": role,
            "department": department,
            "active": active,
            "per_page": per_page,
            "page": page,
        }
        return self._page(ops.COMPANY_LIST_USERS, params=params)

    async def create(
        self,
        *,
        name: str,
        email: str,
        role: str = "End User",
        password: Omittable[Optional[str]] = NOT_GIVEN,
        job_title: Omittable[Optional[str]] = NOT_GIVEN,
        department: Omittable[Optional[str]] = NOT_GIVEN,
        office_location: Omittable[Optional[str]] = NOT_GIVEN,
        is_active: Omittable[bool] = NOT_GIVEN,
        send_invite: Omittable[bool] = NOT_GIVEN,
    ) -> CompanyUser:
        """See :meth:`Users.create`."""
        body = _user_fields(name, email, password, role, job_title, department, office_location, is_active)
        body.update(build_body({"send_invite": send_invite}))
        return cast(CompanyUser, await self._data(ops.COMPANY_CREATE_USER, json=body))

    async def bulk_create(
        self, users: Iterable[BulkUserInput], *, send_invite: Omittable[bool] = NOT_GIVEN
    ) -> BulkCreateResult:
        """See :meth:`Users.bulk_create`."""
        body = _bulk_body(users, send_invite)
        try:
            return cast(BulkCreateResult, await self._data(ops.COMPANY_BULK_CREATE_USERS, json=body))
        except UnprocessableEntityError as error:
            result = _bulk_result(error)
            if result is None:
                raise
            return result

    async def get(self, user_id: int, *, include_summary: Optional[bool] = None) -> CompanyUserDetail:
        """See :meth:`Users.get`."""
        return cast(
            CompanyUserDetail,
            await self._data(
                ops.COMPANY_GET_USER,
                path_params={"user": user_id},
                params={"include_summary": include_summary},
            ),
        )

    async def update(
        self,
        user_id: int,
        *,
        name: Omittable[str] = NOT_GIVEN,
        email: Omittable[str] = NOT_GIVEN,
        password: Omittable[Optional[str]] = NOT_GIVEN,
        role: Omittable[str] = NOT_GIVEN,
        job_title: Omittable[Optional[str]] = NOT_GIVEN,
        department: Omittable[Optional[str]] = NOT_GIVEN,
        office_location: Omittable[Optional[str]] = NOT_GIVEN,
        is_active: Omittable[bool] = NOT_GIVEN,
    ) -> CompanyUser:
        """See :meth:`Users.update`."""
        body = _user_fields(name, email, password, role, job_title, department, office_location, is_active)
        return cast(CompanyUser, await self._data(ops.COMPANY_UPDATE_USER, path_params={"user": user_id}, json=body))

    async def remove(self, user_id: int) -> str:
        """See :meth:`Users.remove`."""
        return message_of(await self._request(ops.COMPANY_REMOVE_USER, path_params={"user": user_id}))

    async def training(self, user_id: int) -> UserTraining:
        """See :meth:`Users.training`."""
        return cast(UserTraining, await self._data(ops.COMPANY_GET_USER_TRAINING, path_params={"user": user_id}))

    async def phishing(self, user_id: int) -> UserPhishing:
        """See :meth:`Users.phishing`."""
        return cast(UserPhishing, await self._data(ops.COMPANY_GET_USER_PHISHING, path_params={"user": user_id}))


class AsyncReports(AsyncResource):
    """See :class:`Reports`."""

    async def training(
        self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None
    ) -> CompanyTrainingReport:
        return cast(
            CompanyTrainingReport,
            await self._data(ops.COMPANY_TRAINING_REPORT, params=_dates(start_date, end_date)),
        )

    async def phishing(
        self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None
    ) -> CompanyPhishingReport:
        return cast(
            CompanyPhishingReport,
            await self._data(ops.COMPANY_PHISHING_REPORT, params=_dates(start_date, end_date)),
        )

    async def sms(
        self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None
    ) -> CompanySmsReport:
        return cast(CompanySmsReport, await self._data(ops.COMPANY_SMS_REPORT, params=_dates(start_date, end_date)))

    async def voice(
        self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None
    ) -> CompanyVoiceReport:
        return cast(
            CompanyVoiceReport,
            await self._data(ops.COMPANY_VOICE_REPORT, params=_dates(start_date, end_date)),
        )

    async def risk_scores(self) -> RiskScoreReport:
        return cast(RiskScoreReport, await self._data(ops.COMPANY_RISK_SCORES))

    async def governance(
        self,
        *,
        from_date: Optional[DateLike] = None,
        to_date: Optional[DateLike] = None,
        mode: Optional[GovernanceMode] = None,
    ) -> GovernanceReport:
        params = {"from": from_date, "to": to_date, "mode": mode}
        return cast(GovernanceReport, await self._data(ops.COMPANY_GOVERNANCE_REPORT, params=params))


class AsyncCompliancePacks(AsyncResource):
    async def list(self) -> List[CompliancePack]:
        """See :meth:`CompliancePacks.list`."""
        return cast("List[CompliancePack]", await self._data(ops.COMPANY_LIST_COMPLIANCE_PACKS))


class AsyncComplianceControls(AsyncResource):
    async def evidence(self, control_id: int) -> ControlEvidence:
        """See :meth:`ComplianceControls.evidence`."""
        return cast(
            ControlEvidence,
            await self._data(ops.COMPANY_GET_CONTROL_EVIDENCE, path_params={"control": control_id}),
        )


class AsyncSiemConnectors(AsyncResource):
    """See :class:`SiemConnectors`."""

    async def list(self) -> List[SiemConnector]:
        """See :meth:`SiemConnectors.list`."""
        return cast("List[SiemConnector]", await self._data(ops.COMPANY_LIST_SIEM_CONNECTORS))

    async def create(
        self,
        *,
        name: str,
        type: SiemConnectorType,
        endpoint_url: str,
        token: Omittable[str] = NOT_GIVEN,
        authorization_header: Omittable[str] = NOT_GIVEN,
        signing_secret: Omittable[str] = NOT_GIVEN,
        filters: Omittable[SiemConnectorFiltersInput] = NOT_GIVEN,
    ) -> SiemConnector:
        """See :meth:`SiemConnectors.create`."""
        body = build_body(
            {
                "name": name,
                "type": type,
                "endpoint_url": endpoint_url,
                "token": token,
                "authorization_header": authorization_header,
                "signing_secret": signing_secret,
                "filters": filters,
            }
        )
        return cast(SiemConnector, await self._data(ops.COMPANY_CREATE_SIEM_CONNECTOR, json=body))

    async def get(self, connector_id: int) -> SiemConnector:
        """See :meth:`SiemConnectors.get`."""
        return cast(
            SiemConnector,
            await self._data(ops.COMPANY_GET_SIEM_CONNECTOR, path_params=_connector_path(connector_id)),
        )

    async def update(
        self,
        connector_id: int,
        *,
        name: Omittable[str] = NOT_GIVEN,
        endpoint_url: Omittable[Optional[str]] = NOT_GIVEN,
        token: Omittable[Optional[str]] = NOT_GIVEN,
        authorization_header: Omittable[Optional[str]] = NOT_GIVEN,
        remove_authorization_header: Omittable[bool] = NOT_GIVEN,
        signing_secret: Omittable[Optional[str]] = NOT_GIVEN,
        remove_signing_secret: Omittable[bool] = NOT_GIVEN,
        filters: Omittable[SiemConnectorFiltersInput] = NOT_GIVEN,
    ) -> SiemConnector:
        """See :meth:`SiemConnectors.update` (changing ``endpoint_url`` needs the saved credential again)."""
        body = build_body(
            {
                "name": name,
                "endpoint_url": endpoint_url,
                "token": token,
                "authorization_header": authorization_header,
                "remove_authorization_header": remove_authorization_header,
                "signing_secret": signing_secret,
                "remove_signing_secret": remove_signing_secret,
                "filters": filters,
            }
        )
        return cast(
            SiemConnector,
            await self._data(ops.COMPANY_UPDATE_SIEM_CONNECTOR, path_params=_connector_path(connector_id), json=body),
        )

    async def delete(self, connector_id: int) -> None:
        """See :meth:`SiemConnectors.delete`."""
        await self._request(ops.COMPANY_DELETE_SIEM_CONNECTOR, path_params=_connector_path(connector_id))

    async def pause(self, connector_id: int) -> SiemConnector:
        """See :meth:`SiemConnectors.pause`."""
        return cast(
            SiemConnector,
            await self._data(ops.COMPANY_PAUSE_SIEM_CONNECTOR, path_params=_connector_path(connector_id)),
        )

    async def resume(self, connector_id: int) -> SiemConnector:
        """See :meth:`SiemConnectors.resume`."""
        return cast(
            SiemConnector,
            await self._data(ops.COMPANY_RESUME_SIEM_CONNECTOR, path_params=_connector_path(connector_id)),
        )

    async def test(self, connector_id: int) -> SiemTestResult:
        """See :meth:`SiemConnectors.test`."""
        return cast(
            SiemTestResult,
            await self._data(ops.COMPANY_TEST_SIEM_CONNECTOR, path_params=_connector_path(connector_id)),
        )

    async def health(self) -> List[SiemConnectorHealth]:
        """See :meth:`SiemConnectors.health`."""
        return cast("List[SiemConnectorHealth]", await self._data(ops.COMPANY_SIEM_HEALTH))

    async def deliveries(
        self, connector_id: int, *, status: Optional[SiemDeliveryStatus] = None, limit: Optional[int] = None
    ) -> List[SiemDelivery]:
        """See :meth:`SiemConnectors.deliveries`."""
        return cast(
            "List[SiemDelivery]",
            await self._data(
                ops.COMPANY_LIST_SIEM_DELIVERIES,
                path_params=_connector_path(connector_id),
                params=_deliveries_params(status, limit),
            ),
        )

    async def retry_deliveries(self, connector_id: int) -> SiemRetryResult:
        """See :meth:`SiemConnectors.retry_deliveries`."""
        return cast(
            SiemRetryResult,
            await self._data(ops.COMPANY_RETRY_SIEM_DELIVERIES, path_params=_connector_path(connector_id)),
        )

    async def retry_delivery(self, connector_id: int, delivery_id: int) -> SiemRetryResult:
        """See :meth:`SiemConnectors.retry_delivery`."""
        path = {"connector": connector_id, "delivery": delivery_id}
        return cast(SiemRetryResult, await self._data(ops.COMPANY_RETRY_SIEM_DELIVERY, path_params=path))


class AsyncEvidenceExports(AsyncResource):
    async def list(self) -> List[EvidenceExport]:
        """See :meth:`EvidenceExports.list`."""
        return cast("List[EvidenceExport]", await self._data(ops.COMPANY_LIST_EVIDENCE_EXPORTS))

    async def create(
        self,
        *,
        from_date: Omittable[Optional[DateTimeLike]] = NOT_GIVEN,
        to_date: Omittable[Optional[DateTimeLike]] = NOT_GIVEN,
        capability: Omittable[Optional[str]] = NOT_GIVEN,
        event_type: Omittable[Optional[str]] = NOT_GIVEN,
        pack_id: Omittable[Optional[int]] = NOT_GIVEN,
    ) -> EvidenceExportCreated:
        """See :meth:`EvidenceExports.create`."""
        body = _export_body(from_date, to_date, capability, event_type, pack_id)
        return cast(EvidenceExportCreated, await self._data(ops.COMPANY_CREATE_EVIDENCE_EXPORT, json=body))

    async def download(self, export_id: int) -> EvidenceExportFile:
        """See :meth:`EvidenceExports.download`; call ``verify()`` on the result."""
        response = await self._response(ops.COMPANY_DOWNLOAD_EVIDENCE_EXPORT, path_params={"export": export_id})
        return EvidenceExportFile.from_response(export_id, response)


class AsyncGovernance(AsyncResource):
    """See :class:`Governance`."""

    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.compliance_packs = AsyncCompliancePacks(transport)
        self.controls = AsyncComplianceControls(transport)
        self.siem_connectors = AsyncSiemConnectors(transport)
        self.exports = AsyncEvidenceExports(transport)

    async def evidence(
        self,
        *,
        from_date: Optional[DateTimeLike] = None,
        to_date: Optional[DateTimeLike] = None,
        capability: Optional[str] = None,
        event_type: Optional[str] = None,
        severity: Optional[str] = None,
        actor_email_hash: Optional[str] = None,
        resource_type: Optional[str] = None,
        redaction_profile: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[GovernanceEvidenceEvent]:
        """See :meth:`Governance.evidence`."""
        params = _evidence_params(
            from_date,
            to_date,
            capability,
            event_type,
            severity,
            actor_email_hash,
            resource_type,
            redaction_profile,
            limit,
        )
        return cast(
            "list[GovernanceEvidenceEvent]",
            await self._data(ops.COMPANY_LIST_GOVERNANCE_EVIDENCE, params=params),
        )
