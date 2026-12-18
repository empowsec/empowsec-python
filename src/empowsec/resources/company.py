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
    SiemConnectorHealth,
    SiemConnectorTestResult,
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
    from_date: Optional[DateLike],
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
    from_date: Omittable[Optional[DateLike]],
    to_date: Omittable[Optional[DateLike]],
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
        ``ADMIN_PROTECTED``, ``SEAT_LIMIT_REACHED``, ``SSO_DOMAIN_CLAIMED``,
        ``ADDRESS_ON_OTHER_ORGANIZATION_DOMAIN``, ``PARTNER_TEAM_ACCOUNT`` or ``RESERVED_ADDRESS``.
        """
        body = _user_fields(name, email, password, role, job_title, department, office_location, is_active)
        body.update(build_body({"send_invite": send_invite}))
        return cast(CompanyUser, self._data(ops.COMPANY_CREATE_USER, json=body))

    def bulk_create(
        self, users: Iterable[BulkUserInput], *, send_invite: Omittable[bool] = NOT_GIVEN
    ) -> BulkCreateResult:
        """Add 1 to 100 members in one request. Scope ``users:write``.

        Every row of the result has a ``status``: ``created``, ``attached``, ``invitation_sent``,
        ``skipped`` (already a member) or ``failed`` (with ``reason`` and usually ``code``). The result is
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
    def health(self) -> List[SiemConnectorHealth]:
        """Delivery health of your SIEM connectors. Scope ``governance:read`` or
        ``mail_security.governance:read``."""
        return cast("List[SiemConnectorHealth]", self._data(ops.COMPANY_SIEM_HEALTH))

    def test(self, connector_id: int) -> SiemConnectorTestResult:
        """Check a connector's configuration. ``status`` in the result is 202 (accepted) or 422
        (configuration problem, explained in ``body``). Scope ``governance:write`` or
        ``mail_security.governance:write``."""
        return cast(
            SiemConnectorTestResult,
            self._data(ops.COMPANY_TEST_SIEM_CONNECTOR, path_params={"connector": connector_id}),
        )


class EvidenceExports(SyncResource):
    def list(self) -> List[EvidenceExport]:
        """The latest 100 evidence exports and their status. Scope ``governance:read`` or
        ``mail_security.governance:read``."""
        return cast("List[EvidenceExport]", self._data(ops.COMPANY_LIST_EVIDENCE_EXPORTS))

    def create(
        self,
        *,
        from_date: Omittable[Optional[DateLike]] = NOT_GIVEN,
        to_date: Omittable[Optional[DateLike]] = NOT_GIVEN,
        capability: Omittable[Optional[str]] = NOT_GIVEN,
        event_type: Omittable[Optional[str]] = NOT_GIVEN,
        pack_id: Omittable[Optional[int]] = NOT_GIVEN,
    ) -> EvidenceExportCreated:
        """Create a signed evidence export for auditors. Scope ``governance:write`` or
        ``mail_security.governance:write``.

        ``to_date`` as a date alone means 00:00 UTC of that day: evidence from later that day is left
        out, so pass the following day to include it. ``pack_id`` must be an enabled compliance pack.
        """
        body = _export_body(from_date, to_date, capability, event_type, pack_id)
        return cast(EvidenceExportCreated, self._data(ops.COMPANY_CREATE_EVIDENCE_EXPORT, json=body))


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
        from_date: Optional[DateLike] = None,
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
            from_date: Only events on or after this date.
            to_date: Only events up to this moment. A date alone means 00:00 UTC of that day, so events
                later that day are left out: pass the next day or a ``datetime`` to include it.
            actor_email_hash: SHA-256 (hex) of the actor's e-mail address.
            limit: Number of events, 1-250 (default 100).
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
    async def health(self) -> List[SiemConnectorHealth]:
        """See :meth:`SiemConnectors.health`."""
        return cast("List[SiemConnectorHealth]", await self._data(ops.COMPANY_SIEM_HEALTH))

    async def test(self, connector_id: int) -> SiemConnectorTestResult:
        """See :meth:`SiemConnectors.test`."""
        return cast(
            SiemConnectorTestResult,
            await self._data(ops.COMPANY_TEST_SIEM_CONNECTOR, path_params={"connector": connector_id}),
        )


class AsyncEvidenceExports(AsyncResource):
    async def list(self) -> List[EvidenceExport]:
        """See :meth:`EvidenceExports.list`."""
        return cast("List[EvidenceExport]", await self._data(ops.COMPANY_LIST_EVIDENCE_EXPORTS))

    async def create(
        self,
        *,
        from_date: Omittable[Optional[DateLike]] = NOT_GIVEN,
        to_date: Omittable[Optional[DateLike]] = NOT_GIVEN,
        capability: Omittable[Optional[str]] = NOT_GIVEN,
        event_type: Omittable[Optional[str]] = NOT_GIVEN,
        pack_id: Omittable[Optional[int]] = NOT_GIVEN,
    ) -> EvidenceExportCreated:
        """See :meth:`EvidenceExports.create`."""
        body = _export_body(from_date, to_date, capability, event_type, pack_id)
        return cast(EvidenceExportCreated, await self._data(ops.COMPANY_CREATE_EVIDENCE_EXPORT, json=body))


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
        from_date: Optional[DateLike] = None,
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
