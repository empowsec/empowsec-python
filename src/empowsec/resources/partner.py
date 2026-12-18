"""Partner (Reseller) API resources: ``/api/v1/reseller``.

Each method notes the scope it needs. A credential with ``*`` has every Partner API scope.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Optional, cast

from .. import _operations as ops
from .._base_client import AsyncTransport, SyncTransport, build_body
from .._types import NOT_GIVEN, DateLike, Omittable, SeatLimitTypeInput
from ..models import (
    CompanySeats,
    DeadAccountLifecycle,
    DeadAccountStatus,
    PartnerCompany,
    PartnerCompanyDetail,
    PartnerPhishingReport,
    PartnerSmsReport,
    PartnerTokenResponse,
    PartnerTrainingReport,
    PartnerUsageReport,
    PartnerUser,
    PartnerUserDetail,
    PartnerVoiceReport,
    SeatAllocation,
    SeatSummary,
    SeatSyncResult,
)
from ..pagination import AsyncPaginator, SyncPage
from ._base import AsyncResource, SyncResource, message_of, token_body

__all__ = [
    "AsyncCompanies",
    "AsyncCompanySeats",
    "AsyncCompanyUsers",
    "AsyncDeadAccounts",
    "AsyncOAuth",
    "AsyncReports",
    "AsyncSeats",
    "Companies",
    "CompanySeatsResource",
    "CompanyUsers",
    "DeadAccounts",
    "OAuth",
    "Reports",
    "Seats",
]


def _company_fields(
    name: Omittable[str],
    contact_email: Omittable[str],
    phone: Omittable[Optional[str]],
    website: Omittable[Optional[str]],
    industry: Omittable[Optional[str]],
    seat_limit: Omittable[Optional[int]],
    seat_limit_type: Omittable[SeatLimitTypeInput],
) -> dict[str, Any]:
    return build_body(
        {
            "name": name,
            "contact_email": contact_email,
            "phone": phone,
            "website": website,
            "industry": industry,
            "seat_limit": seat_limit,
            "seat_limit_type": seat_limit_type,
        }
    )


def _user_fields(
    name: Omittable[str],
    email: Omittable[str],
    password: Omittable[Optional[str]],
    role: Omittable[str],
    job_title: Omittable[Optional[str]],
    department: Omittable[Optional[str]],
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
            "is_active": is_active,
        }
    )


def _dates(start_date: Optional[DateLike], end_date: Optional[DateLike]) -> dict[str, Any]:
    return {"start_date": start_date, "end_date": end_date}


# Synchronous -------------------------------------------------------------------------------------------


class OAuth(SyncResource):
    def issue_token(
        self,
        *,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
    ) -> PartnerTokenResponse:
        """Exchange an OAuth client ID and secret for an access token (``rst_...``, valid 24 hours).

        You rarely need this: a client created with ``client_id``/``client_secret`` fetches and renews
        tokens itself. Without arguments it uses the client's own OAuth credentials. No scope needed.
        """
        body = token_body(self._transport, client_id, client_secret, scopes)
        return cast(PartnerTokenResponse, self._request(ops.PARTNER_ISSUE_TOKEN, json=body))


class CompanySeatsResource(SyncResource):
    def get(self, company_id: int) -> CompanySeats:
        """The seat limit, seats used and seats available of one company. Scope ``seats:read``."""
        return cast(CompanySeats, self._data(ops.PARTNER_GET_COMPANY_SEATS, path_params={"company": company_id}))

    def update(
        self,
        company_id: int,
        *,
        seat_limit_type: SeatLimitTypeInput,
        seat_limit: Omittable[Optional[int]] = NOT_GIVEN,
    ) -> SeatAllocation:
        """Change a company's seat allocation. Scope ``seats:write``.

        Leaving ``seat_limit`` out sets 0 (it is ignored for ``unlimited``). Raises
        :class:`~empowsec.UnprocessableEntityError` with code ``INSUFFICIENT_SEATS`` when your pool is too
        small (``details["available"]``, ``details["requested_increase"]``).
        """
        body = build_body({"seat_limit": seat_limit, "seat_limit_type": seat_limit_type})
        return cast(
            SeatAllocation,
            self._data(ops.PARTNER_UPDATE_COMPANY_SEATS, path_params={"company": company_id}, json=body),
        )

    def sync(self, company_id: int) -> SeatSyncResult:
        """Recount the company's used seats. Scope ``seats:write``."""
        return cast(SeatSyncResult, self._data(ops.PARTNER_SYNC_COMPANY_SEATS, path_params={"company": company_id}))


class CompanyUsers(SyncResource):
    def list(
        self,
        company_id: int,
        *,
        search: Optional[str] = None,
        role: Optional[str] = None,
        active: Optional[bool] = None,
        page: Optional[int] = None,
        per_page: Optional[int] = None,
    ) -> SyncPage[PartnerUser]:
        """List a company's users. Iterating the result walks every page. Scope ``users:read``.

        Args:
            search: Partial match on name or e-mail address.
            role: Role name, for example ``End User`` or ``Company Admin``.
            active: Only active (``True``) or inactive (``False``) members.
            per_page: Items per page, 1-100 (default 20).
        """
        params = {"search": search, "role": role, "active": active, "per_page": per_page, "page": page}
        return self._page(ops.PARTNER_LIST_USERS, path_params={"company": company_id}, params=params)

    def create(
        self,
        company_id: int,
        *,
        name: str,
        email: str,
        password: str,
        role: str = "End User",
        job_title: Omittable[Optional[str]] = NOT_GIVEN,
        department: Omittable[Optional[str]] = NOT_GIVEN,
        is_active: Omittable[bool] = NOT_GIVEN,
    ) -> PartnerUser:
        """Add a user to a company. Scope ``users:write``.

        ``role`` is ``End User`` or ``Company Admin``. An address that already has an account gets an
        invitation instead: :class:`~empowsec.InvitationSentError` (code ``INVITATION_SENT``).
        Other refusals arrive as :class:`~empowsec.UnprocessableEntityError` with ``code``
        ``ALREADY_MEMBER`` (the address is already a member of the company), ``SEAT_LIMIT_REACHED``,
        ``SSO_DOMAIN_CLAIMED``, ``ADDRESS_ON_OTHER_ORGANIZATION_DOMAIN``, ``PARTNER_TEAM_ACCOUNT`` or
        ``RESERVED_ADDRESS``.
        """
        body = _user_fields(name, email, password, role, job_title, department, is_active)
        return cast(PartnerUser, self._data(ops.PARTNER_CREATE_USER, path_params={"company": company_id}, json=body))

    def get(self, company_id: int, user_id: int) -> PartnerUserDetail:
        """One user of a company, with e-mail verification state. Scope ``users:read``."""
        path = {"company": company_id, "user": user_id}
        return cast(PartnerUserDetail, self._data(ops.PARTNER_GET_USER, path_params=path))

    def update(
        self,
        company_id: int,
        user_id: int,
        *,
        name: Omittable[str] = NOT_GIVEN,
        email: Omittable[str] = NOT_GIVEN,
        password: Omittable[Optional[str]] = NOT_GIVEN,
        role: Omittable[str] = NOT_GIVEN,
        job_title: Omittable[Optional[str]] = NOT_GIVEN,
        department: Omittable[Optional[str]] = NOT_GIVEN,
        is_active: Omittable[bool] = NOT_GIVEN,
    ) -> PartnerUser:
        """Change a user (``PUT``); only the fields you pass are sent, ``None`` clears a field.
        Scope ``users:write``. Refusals: ``LAST_ADMIN``, ``GLOBAL_FIELDS_LOCKED``, ``EMAIL_DOMAIN_NOT_OWNED``,
        ``EMPLOYEE_EMAIL_LOCKED`` (422) and ``USER_ABOVE_OWN`` (403)."""
        body = _user_fields(name, email, password, role, job_title, department, is_active)
        path = {"company": company_id, "user": user_id}
        return cast(PartnerUser, self._data(ops.PARTNER_UPDATE_USER, path_params=path, json=body))

    def patch(
        self,
        company_id: int,
        user_id: int,
        *,
        name: Omittable[str] = NOT_GIVEN,
        email: Omittable[str] = NOT_GIVEN,
        password: Omittable[Optional[str]] = NOT_GIVEN,
        role: Omittable[str] = NOT_GIVEN,
        job_title: Omittable[Optional[str]] = NOT_GIVEN,
        department: Omittable[Optional[str]] = NOT_GIVEN,
        is_active: Omittable[bool] = NOT_GIVEN,
    ) -> PartnerUser:
        """The same as :meth:`update`, sent as ``PATCH``. Scope ``users:write``."""
        body = _user_fields(name, email, password, role, job_title, department, is_active)
        path = {"company": company_id, "user": user_id}
        return cast(PartnerUser, self._data(ops.PARTNER_PATCH_USER, path_params=path, json=body))

    def remove(self, company_id: int, user_id: int) -> str:
        """Remove a user from a company and return the API's message. Scope ``users:delete``.

        The account itself is deleted only when it belongs to nothing else.
        """
        path = {"company": company_id, "user": user_id}
        return message_of(self._request(ops.PARTNER_REMOVE_USER, path_params=path))


class Companies(SyncResource):
    """Client companies: ``client.companies``; seats and users of one company under
    ``client.companies.seats`` and ``client.companies.users``."""

    def __init__(self, transport: SyncTransport) -> None:
        super().__init__(transport)
        self.seats = CompanySeatsResource(transport)
        self.users = CompanyUsers(transport)

    def list(
        self,
        *,
        search: Optional[str] = None,
        status: Optional[str] = None,
        page: Optional[int] = None,
        per_page: Optional[int] = None,
    ) -> SyncPage[PartnerCompany]:
        """List your companies. Iterating the result walks every page. Scope ``companies:read``.

        Args:
            search: Partial match on the company name.
            status: For example ``active`` or ``suspended``.
            per_page: Items per page, 1-100 (default 20).
        """
        params = {"search": search, "status": status, "per_page": per_page, "page": page}
        return self._page(ops.PARTNER_LIST_COMPANIES, params=params)

    def create(
        self,
        *,
        name: str,
        contact_email: str,
        seat_limit_type: SeatLimitTypeInput,
        seat_limit: Omittable[Optional[int]] = NOT_GIVEN,
        phone: Omittable[Optional[str]] = NOT_GIVEN,
        website: Omittable[Optional[str]] = NOT_GIVEN,
        industry: Omittable[Optional[str]] = NOT_GIVEN,
    ) -> PartnerCompany:
        """Create a company. Scope ``companies:write``.

        Refusals (422): ``INSUFFICIENT_SEATS``, ``COMPANY_LIMIT_REACHED``, ``VALIDATION_ERROR``.
        """
        body = _company_fields(name, contact_email, phone, website, industry, seat_limit, seat_limit_type)
        return cast(PartnerCompany, self._data(ops.PARTNER_CREATE_COMPANY, json=body))

    def get(self, company_id: int) -> PartnerCompanyDetail:
        """One company with contact, suspension and user-count details. Scope ``companies:read``."""
        return cast(PartnerCompanyDetail, self._data(ops.PARTNER_GET_COMPANY, path_params={"company": company_id}))

    def update(
        self,
        company_id: int,
        *,
        name: Omittable[str] = NOT_GIVEN,
        contact_email: Omittable[str] = NOT_GIVEN,
        phone: Omittable[Optional[str]] = NOT_GIVEN,
        website: Omittable[Optional[str]] = NOT_GIVEN,
        industry: Omittable[Optional[str]] = NOT_GIVEN,
        seat_limit: Omittable[Optional[int]] = NOT_GIVEN,
        seat_limit_type: Omittable[SeatLimitTypeInput] = NOT_GIVEN,
    ) -> PartnerCompany:
        """Change a company (``PUT``); only the fields you pass are sent. ``phone``, ``website`` and
        ``industry`` are cleared with ``None``. Scope ``companies:write``."""
        body = _company_fields(name, contact_email, phone, website, industry, seat_limit, seat_limit_type)
        return cast(
            PartnerCompany,
            self._data(ops.PARTNER_UPDATE_COMPANY, path_params={"company": company_id}, json=body),
        )

    def patch(
        self,
        company_id: int,
        *,
        name: Omittable[str] = NOT_GIVEN,
        contact_email: Omittable[str] = NOT_GIVEN,
        phone: Omittable[Optional[str]] = NOT_GIVEN,
        website: Omittable[Optional[str]] = NOT_GIVEN,
        industry: Omittable[Optional[str]] = NOT_GIVEN,
        seat_limit: Omittable[Optional[int]] = NOT_GIVEN,
        seat_limit_type: Omittable[SeatLimitTypeInput] = NOT_GIVEN,
    ) -> PartnerCompany:
        """The same as :meth:`update`, sent as ``PATCH``. Scope ``companies:write``."""
        body = _company_fields(name, contact_email, phone, website, industry, seat_limit, seat_limit_type)
        return cast(
            PartnerCompany,
            self._data(ops.PARTNER_PATCH_COMPANY, path_params={"company": company_id}, json=body),
        )

    def delete(self, company_id: int) -> str:
        """Delete a company without active users and return the API's message. Scope ``companies:delete``.

        Raises :class:`~empowsec.UnprocessableEntityError` ``HAS_ACTIVE_USERS`` otherwise
        (``details["active_users"]``).
        """
        return message_of(self._request(ops.PARTNER_DELETE_COMPANY, path_params={"company": company_id}))

    def suspend(self, company_id: int, *, reason: str) -> PartnerCompany:
        """Suspend a company (``reason`` up to 500 characters). Scope ``companies:write``."""
        return cast(
            PartnerCompany,
            self._data(ops.PARTNER_SUSPEND_COMPANY, path_params={"company": company_id}, json={"reason": reason}),
        )

    def unsuspend(self, company_id: int) -> PartnerCompany:
        """Lift a suspension your partner account set. Scope ``companies:write``."""
        return cast(PartnerCompany, self._data(ops.PARTNER_UNSUSPEND_COMPANY, path_params={"company": company_id}))


class Seats(SyncResource):
    def summary(self) -> SeatSummary:
        """Your seat pool, allocations, use and true-up. Scope ``seats:read``."""
        return cast(SeatSummary, self._data(ops.PARTNER_GET_SEAT_SUMMARY))


class Reports(SyncResource):
    """Portfolio reports. Every report needs the scope ``reports:read``.

    The training, phishing, SMS and voice reports cover the last three months unless you pass
    ``start_date``/``end_date`` (``datetime.date`` or ``YYYY-MM-DD``).
    """

    def usage(self) -> PartnerUsageReport:
        """Seat pool, allocation and use, with every company's seats."""
        return cast(PartnerUsageReport, self._data(ops.PARTNER_USAGE_REPORT))

    def training(
        self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None
    ) -> PartnerTrainingReport:
        """Training completion across your companies, with ``by_company``."""
        return cast(
            PartnerTrainingReport,
            self._data(ops.PARTNER_TRAINING_REPORT, params=_dates(start_date, end_date)),
        )

    def phishing(
        self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None
    ) -> PartnerPhishingReport:
        """E-mail phishing simulation results across your companies, with ``by_company``."""
        return cast(
            PartnerPhishingReport,
            self._data(ops.PARTNER_PHISHING_REPORT, params=_dates(start_date, end_date)),
        )

    def sms(self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None) -> PartnerSmsReport:
        """SMS simulation results across your companies."""
        return cast(PartnerSmsReport, self._data(ops.PARTNER_SMS_REPORT, params=_dates(start_date, end_date)))

    def voice(
        self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None
    ) -> PartnerVoiceReport:
        """Voice simulation results across your companies."""
        return cast(PartnerVoiceReport, self._data(ops.PARTNER_VOICE_REPORT, params=_dates(start_date, end_date)))


class DeadAccounts(SyncResource):
    """Dead-account lifecycles: addresses that bounce, with remediation actions."""

    def list(
        self,
        *,
        company_id: Optional[int] = None,
        status: Optional[DeadAccountStatus] = None,
        email: Optional[str] = None,
        page: Optional[int] = None,
        per_page: Optional[int] = None,
    ) -> SyncPage[DeadAccountLifecycle]:
        """List lifecycles, most recent evidence first (default: ``inactive`` and ``removal_blocked``).
        Iterating the result walks every page. Scope ``reports:read``."""
        params = {
            "company_id": company_id,
            "status": status,
            "email": email,
            "per_page": per_page,
            "page": page,
        }
        return self._page(ops.PARTNER_LIST_DEAD_ACCOUNTS, params=params)

    def get(self, lifecycle_id: int) -> DeadAccountLifecycle:
        """One lifecycle with up to 10 evidence items and the available actions. Scope ``reports:read``."""
        return cast(
            DeadAccountLifecycle,
            self._data(ops.PARTNER_GET_DEAD_ACCOUNT, path_params={"lifecycle": lifecycle_id}),
        )

    def dismiss(self, lifecycle_id: int) -> DeadAccountLifecycle:
        """Mark a lifecycle as a false positive. Scope ``users:write``."""
        return cast(
            DeadAccountLifecycle,
            self._data(ops.PARTNER_DISMISS_DEAD_ACCOUNT, path_params={"lifecycle": lifecycle_id}),
        )

    def reactivate(self, lifecycle_id: int) -> DeadAccountLifecycle:
        """Reset a lifecycle to active. Scope ``users:write``."""
        return cast(
            DeadAccountLifecycle,
            self._data(ops.PARTNER_REACTIVATE_DEAD_ACCOUNT, path_params={"lifecycle": lifecycle_id}),
        )

    def remove_now(self, lifecycle_id: int) -> DeadAccountLifecycle:
        """Remove the inactive user from the company now, when policy allows. Scope ``users:delete``.

        Raises :class:`~empowsec.UnprocessableEntityError` ``DEAD_ACCOUNT_REMOVAL_BLOCKED`` or
        ``DEAD_ACCOUNT_ACTION_UNAVAILABLE`` otherwise.
        """
        return cast(
            DeadAccountLifecycle,
            self._data(ops.PARTNER_REMOVE_DEAD_ACCOUNT_NOW, path_params={"lifecycle": lifecycle_id}),
        )


# Asynchronous ------------------------------------------------------------------------------------------


class AsyncOAuth(AsyncResource):
    async def issue_token(
        self,
        *,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
    ) -> PartnerTokenResponse:
        """See :meth:`OAuth.issue_token`."""
        body = token_body(self._transport, client_id, client_secret, scopes)
        return cast(PartnerTokenResponse, await self._request(ops.PARTNER_ISSUE_TOKEN, json=body))


class AsyncCompanySeats(AsyncResource):
    async def get(self, company_id: int) -> CompanySeats:
        """See :meth:`CompanySeatsResource.get`."""
        return cast(CompanySeats, await self._data(ops.PARTNER_GET_COMPANY_SEATS, path_params={"company": company_id}))

    async def update(
        self,
        company_id: int,
        *,
        seat_limit_type: SeatLimitTypeInput,
        seat_limit: Omittable[Optional[int]] = NOT_GIVEN,
    ) -> SeatAllocation:
        """See :meth:`CompanySeatsResource.update`."""
        body = build_body({"seat_limit": seat_limit, "seat_limit_type": seat_limit_type})
        return cast(
            SeatAllocation,
            await self._data(ops.PARTNER_UPDATE_COMPANY_SEATS, path_params={"company": company_id}, json=body),
        )

    async def sync(self, company_id: int) -> SeatSyncResult:
        """See :meth:`CompanySeatsResource.sync`."""
        return cast(
            SeatSyncResult,
            await self._data(ops.PARTNER_SYNC_COMPANY_SEATS, path_params={"company": company_id}),
        )


class AsyncCompanyUsers(AsyncResource):
    def list(
        self,
        company_id: int,
        *,
        search: Optional[str] = None,
        role: Optional[str] = None,
        active: Optional[bool] = None,
        page: Optional[int] = None,
        per_page: Optional[int] = None,
    ) -> AsyncPaginator[PartnerUser]:
        """See :meth:`CompanyUsers.list`. ``await`` it for one page or ``async for`` over every user."""
        params = {"search": search, "role": role, "active": active, "per_page": per_page, "page": page}
        return self._page(ops.PARTNER_LIST_USERS, path_params={"company": company_id}, params=params)

    async def create(
        self,
        company_id: int,
        *,
        name: str,
        email: str,
        password: str,
        role: str = "End User",
        job_title: Omittable[Optional[str]] = NOT_GIVEN,
        department: Omittable[Optional[str]] = NOT_GIVEN,
        is_active: Omittable[bool] = NOT_GIVEN,
    ) -> PartnerUser:
        """See :meth:`CompanyUsers.create`."""
        body = _user_fields(name, email, password, role, job_title, department, is_active)
        return cast(
            PartnerUser,
            await self._data(ops.PARTNER_CREATE_USER, path_params={"company": company_id}, json=body),
        )

    async def get(self, company_id: int, user_id: int) -> PartnerUserDetail:
        """See :meth:`CompanyUsers.get`."""
        path = {"company": company_id, "user": user_id}
        return cast(PartnerUserDetail, await self._data(ops.PARTNER_GET_USER, path_params=path))

    async def update(
        self,
        company_id: int,
        user_id: int,
        *,
        name: Omittable[str] = NOT_GIVEN,
        email: Omittable[str] = NOT_GIVEN,
        password: Omittable[Optional[str]] = NOT_GIVEN,
        role: Omittable[str] = NOT_GIVEN,
        job_title: Omittable[Optional[str]] = NOT_GIVEN,
        department: Omittable[Optional[str]] = NOT_GIVEN,
        is_active: Omittable[bool] = NOT_GIVEN,
    ) -> PartnerUser:
        """See :meth:`CompanyUsers.update`."""
        body = _user_fields(name, email, password, role, job_title, department, is_active)
        path = {"company": company_id, "user": user_id}
        return cast(PartnerUser, await self._data(ops.PARTNER_UPDATE_USER, path_params=path, json=body))

    async def patch(
        self,
        company_id: int,
        user_id: int,
        *,
        name: Omittable[str] = NOT_GIVEN,
        email: Omittable[str] = NOT_GIVEN,
        password: Omittable[Optional[str]] = NOT_GIVEN,
        role: Omittable[str] = NOT_GIVEN,
        job_title: Omittable[Optional[str]] = NOT_GIVEN,
        department: Omittable[Optional[str]] = NOT_GIVEN,
        is_active: Omittable[bool] = NOT_GIVEN,
    ) -> PartnerUser:
        """See :meth:`CompanyUsers.patch`."""
        body = _user_fields(name, email, password, role, job_title, department, is_active)
        path = {"company": company_id, "user": user_id}
        return cast(PartnerUser, await self._data(ops.PARTNER_PATCH_USER, path_params=path, json=body))

    async def remove(self, company_id: int, user_id: int) -> str:
        """See :meth:`CompanyUsers.remove`."""
        path = {"company": company_id, "user": user_id}
        return message_of(await self._request(ops.PARTNER_REMOVE_USER, path_params=path))


class AsyncCompanies(AsyncResource):
    """See :class:`Companies`."""

    def __init__(self, transport: AsyncTransport) -> None:
        super().__init__(transport)
        self.seats = AsyncCompanySeats(transport)
        self.users = AsyncCompanyUsers(transport)

    def list(
        self,
        *,
        search: Optional[str] = None,
        status: Optional[str] = None,
        page: Optional[int] = None,
        per_page: Optional[int] = None,
    ) -> AsyncPaginator[PartnerCompany]:
        """See :meth:`Companies.list`. ``await`` it for one page or ``async for`` over every company."""
        params = {"search": search, "status": status, "per_page": per_page, "page": page}
        return self._page(ops.PARTNER_LIST_COMPANIES, params=params)

    async def create(
        self,
        *,
        name: str,
        contact_email: str,
        seat_limit_type: SeatLimitTypeInput,
        seat_limit: Omittable[Optional[int]] = NOT_GIVEN,
        phone: Omittable[Optional[str]] = NOT_GIVEN,
        website: Omittable[Optional[str]] = NOT_GIVEN,
        industry: Omittable[Optional[str]] = NOT_GIVEN,
    ) -> PartnerCompany:
        """See :meth:`Companies.create`."""
        body = _company_fields(name, contact_email, phone, website, industry, seat_limit, seat_limit_type)
        return cast(PartnerCompany, await self._data(ops.PARTNER_CREATE_COMPANY, json=body))

    async def get(self, company_id: int) -> PartnerCompanyDetail:
        """See :meth:`Companies.get`."""
        return cast(
            PartnerCompanyDetail,
            await self._data(ops.PARTNER_GET_COMPANY, path_params={"company": company_id}),
        )

    async def update(
        self,
        company_id: int,
        *,
        name: Omittable[str] = NOT_GIVEN,
        contact_email: Omittable[str] = NOT_GIVEN,
        phone: Omittable[Optional[str]] = NOT_GIVEN,
        website: Omittable[Optional[str]] = NOT_GIVEN,
        industry: Omittable[Optional[str]] = NOT_GIVEN,
        seat_limit: Omittable[Optional[int]] = NOT_GIVEN,
        seat_limit_type: Omittable[SeatLimitTypeInput] = NOT_GIVEN,
    ) -> PartnerCompany:
        """See :meth:`Companies.update`."""
        body = _company_fields(name, contact_email, phone, website, industry, seat_limit, seat_limit_type)
        return cast(
            PartnerCompany,
            await self._data(ops.PARTNER_UPDATE_COMPANY, path_params={"company": company_id}, json=body),
        )

    async def patch(
        self,
        company_id: int,
        *,
        name: Omittable[str] = NOT_GIVEN,
        contact_email: Omittable[str] = NOT_GIVEN,
        phone: Omittable[Optional[str]] = NOT_GIVEN,
        website: Omittable[Optional[str]] = NOT_GIVEN,
        industry: Omittable[Optional[str]] = NOT_GIVEN,
        seat_limit: Omittable[Optional[int]] = NOT_GIVEN,
        seat_limit_type: Omittable[SeatLimitTypeInput] = NOT_GIVEN,
    ) -> PartnerCompany:
        """See :meth:`Companies.patch`."""
        body = _company_fields(name, contact_email, phone, website, industry, seat_limit, seat_limit_type)
        return cast(
            PartnerCompany,
            await self._data(ops.PARTNER_PATCH_COMPANY, path_params={"company": company_id}, json=body),
        )

    async def delete(self, company_id: int) -> str:
        """See :meth:`Companies.delete`."""
        return message_of(await self._request(ops.PARTNER_DELETE_COMPANY, path_params={"company": company_id}))

    async def suspend(self, company_id: int, *, reason: str) -> PartnerCompany:
        """See :meth:`Companies.suspend`."""
        return cast(
            PartnerCompany,
            await self._data(ops.PARTNER_SUSPEND_COMPANY, path_params={"company": company_id}, json={"reason": reason}),
        )

    async def unsuspend(self, company_id: int) -> PartnerCompany:
        """See :meth:`Companies.unsuspend`."""
        return cast(
            PartnerCompany,
            await self._data(ops.PARTNER_UNSUSPEND_COMPANY, path_params={"company": company_id}),
        )


class AsyncSeats(AsyncResource):
    async def summary(self) -> SeatSummary:
        """See :meth:`Seats.summary`."""
        return cast(SeatSummary, await self._data(ops.PARTNER_GET_SEAT_SUMMARY))


class AsyncReports(AsyncResource):
    """See :class:`Reports`."""

    async def usage(self) -> PartnerUsageReport:
        return cast(PartnerUsageReport, await self._data(ops.PARTNER_USAGE_REPORT))

    async def training(
        self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None
    ) -> PartnerTrainingReport:
        return cast(
            PartnerTrainingReport,
            await self._data(ops.PARTNER_TRAINING_REPORT, params=_dates(start_date, end_date)),
        )

    async def phishing(
        self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None
    ) -> PartnerPhishingReport:
        return cast(
            PartnerPhishingReport,
            await self._data(ops.PARTNER_PHISHING_REPORT, params=_dates(start_date, end_date)),
        )

    async def sms(
        self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None
    ) -> PartnerSmsReport:
        return cast(PartnerSmsReport, await self._data(ops.PARTNER_SMS_REPORT, params=_dates(start_date, end_date)))

    async def voice(
        self, *, start_date: Optional[DateLike] = None, end_date: Optional[DateLike] = None
    ) -> PartnerVoiceReport:
        return cast(
            PartnerVoiceReport,
            await self._data(ops.PARTNER_VOICE_REPORT, params=_dates(start_date, end_date)),
        )


class AsyncDeadAccounts(AsyncResource):
    """See :class:`DeadAccounts`."""

    def list(
        self,
        *,
        company_id: Optional[int] = None,
        status: Optional[DeadAccountStatus] = None,
        email: Optional[str] = None,
        page: Optional[int] = None,
        per_page: Optional[int] = None,
    ) -> AsyncPaginator[DeadAccountLifecycle]:
        params = {
            "company_id": company_id,
            "status": status,
            "email": email,
            "per_page": per_page,
            "page": page,
        }
        return self._page(ops.PARTNER_LIST_DEAD_ACCOUNTS, params=params)

    async def get(self, lifecycle_id: int) -> DeadAccountLifecycle:
        return cast(
            DeadAccountLifecycle,
            await self._data(ops.PARTNER_GET_DEAD_ACCOUNT, path_params={"lifecycle": lifecycle_id}),
        )

    async def dismiss(self, lifecycle_id: int) -> DeadAccountLifecycle:
        return cast(
            DeadAccountLifecycle,
            await self._data(ops.PARTNER_DISMISS_DEAD_ACCOUNT, path_params={"lifecycle": lifecycle_id}),
        )

    async def reactivate(self, lifecycle_id: int) -> DeadAccountLifecycle:
        return cast(
            DeadAccountLifecycle,
            await self._data(ops.PARTNER_REACTIVATE_DEAD_ACCOUNT, path_params={"lifecycle": lifecycle_id}),
        )

    async def remove_now(self, lifecycle_id: int) -> DeadAccountLifecycle:
        return cast(
            DeadAccountLifecycle,
            await self._data(ops.PARTNER_REMOVE_DEAD_ACCOUNT_NOW, path_params={"lifecycle": lifecycle_id}),
        )
