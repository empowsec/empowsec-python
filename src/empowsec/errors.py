"""Exceptions raised by the EmpowSec client.

Every answer outside 2xx becomes an :class:`APIError` subclass chosen by HTTP status, carrying the
API's machine-readable ``code`` (for example ``SEAT_LIMIT_REACHED``), the ``message``, the
``details`` object, field-level validation ``errors`` and, when the server sends one, the request id.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional

import httpx

__all__ = [
    "APIConnectionError",
    "APIError",
    "APITimeoutError",
    "AuthenticationError",
    "BadRequestError",
    "ChecksumMismatchError",
    "ConfigurationError",
    "ConflictError",
    "EmpowSecError",
    "ErrorCode",
    "GoneError",
    "InternalServerError",
    "InvitationSentError",
    "NotFoundError",
    "PermissionDeniedError",
    "RateLimitError",
    "UnprocessableEntityError",
    "ValidationError",
]


class ErrorCode:
    """Error codes the EmpowSec API documents (``error.code``).

    Plain string constants: compare them with :attr:`APIError.code`. New codes may appear in the API
    at any time, so treat unknown codes like the HTTP status class they arrive with.
    """

    UNAUTHORIZED = "UNAUTHORIZED"
    INVALID_CLIENT = "invalid_client"
    FORBIDDEN = "FORBIDDEN"
    ACCOUNT_SUSPENDED = "ACCOUNT_SUSPENDED"
    API_NOT_INCLUDED = "API_NOT_INCLUDED"
    NOT_FOUND = "NOT_FOUND"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    TOO_MANY_REQUESTS = "TOO_MANY_REQUESTS"
    # Partner API
    INSUFFICIENT_SEATS = "INSUFFICIENT_SEATS"
    COMPANY_LIMIT_REACHED = "COMPANY_LIMIT_REACHED"
    HAS_ACTIVE_USERS = "HAS_ACTIVE_USERS"
    SUSPENSION_NOT_RESELLER = "SUSPENSION_NOT_RESELLER"
    LAST_ADMIN = "LAST_ADMIN"
    MAILBOX_SYNC_FAILED = "MAILBOX_SYNC_FAILED"
    DEAD_ACCOUNT_ACTION_UNAVAILABLE = "DEAD_ACCOUNT_ACTION_UNAVAILABLE"
    DEAD_ACCOUNT_REMOVAL_BLOCKED = "DEAD_ACCOUNT_REMOVAL_BLOCKED"
    # Users (both APIs)
    INVITATION_SENT = "INVITATION_SENT"
    ADDRESS_ON_OTHER_ORGANIZATION_DOMAIN = "ADDRESS_ON_OTHER_ORGANIZATION_DOMAIN"
    PARTNER_TEAM_ACCOUNT = "PARTNER_TEAM_ACCOUNT"
    RESERVED_ADDRESS = "RESERVED_ADDRESS"
    SSO_DOMAIN_CLAIMED = "SSO_DOMAIN_CLAIMED"
    SEAT_LIMIT_REACHED = "SEAT_LIMIT_REACHED"
    GLOBAL_FIELDS_LOCKED = "GLOBAL_FIELDS_LOCKED"
    EMAIL_DOMAIN_NOT_OWNED = "EMAIL_DOMAIN_NOT_OWNED"
    EMPLOYEE_EMAIL_LOCKED = "EMPLOYEE_EMAIL_LOCKED"
    USER_ABOVE_OWN = "USER_ABOVE_OWN"
    ALREADY_MEMBER = "ALREADY_MEMBER"
    """The address is already a member of the company (422 from ``create``; the ``code`` of a ``skipped``
    bulk row)."""
    EMAIL_ALREADY_EXISTS = "EMAIL_ALREADY_EXISTS"
    """A ``failed`` bulk row: the account was created elsewhere at the same moment; send the row again."""
    # Company API
    ADMIN_PROTECTED = "ADMIN_PROTECTED"
    MANAGEMENT_ROLE_SCOPE_REQUIRED = "MANAGEMENT_ROLE_SCOPE_REQUIRED"
    # Company API: governance
    SIEM_CONNECTOR_LIMIT_REACHED = "SIEM_CONNECTOR_LIMIT_REACHED"
    """422: the organization already has the most SIEM connectors it can have (10)."""
    EXPORT_NOT_READY = "EXPORT_NOT_READY"
    """409: the evidence export is pending or failed."""
    EXPORT_EXPIRED = "EXPORT_EXPIRED"
    """410: the evidence export is past ``expires_at``; create a new export."""
    EXPORT_FILE_UNAVAILABLE = "EXPORT_FILE_UNAVAILABLE"
    """410: the file of the evidence export is no longer available; create a new export."""


class EmpowSecError(Exception):
    """Base class of every exception this package raises."""


class ConfigurationError(EmpowSecError, ValueError):
    """The client was set up wrongly (missing credentials, an insecure base URL, ...)."""


class APIConnectionError(EmpowSecError):
    """The request did not get an HTTP answer (DNS, TLS, connection reset, ...)."""

    def __init__(self, message: str, *, request: httpx.Request | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.request = request


class APITimeoutError(APIConnectionError):
    """The request timed out."""


class APIError(EmpowSecError):
    """The API answered with an error status.

    Attributes:
        status_code: The HTTP status.
        code: ``error.code`` from the body (``invalid_client`` for the OAuth token endpoints), or
            ``None`` when the body had none.
        message: The human-readable message.
        details: ``error.details`` (an empty dict when absent), for example
            ``{"available": 10, "requested_increase": 20}`` for ``INSUFFICIENT_SEATS``.
        errors: Field-level validation messages, ``{"email": ["..."]}``. Taken from ``errors`` (Company
            API) or from ``error.details`` of a ``VALIDATION_ERROR`` (Partner API).
        request_id: The ``X-Request-Id`` response header, when the server sends one.
        body: The decoded JSON body (or the raw text when it was not JSON).
        headers: The response headers.
        method: The HTTP method of the request.
        url: The request URL.
        required_scopes: The scopes of which the operation needs one (empty for the token endpoints).
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        code: str | None = None,
        details: Mapping[str, Any] | None = None,
        errors: Mapping[str, Sequence[str]] | None = None,
        request_id: str | None = None,
        body: Any = None,
        headers: httpx.Headers | None = None,
        method: str = "",
        url: str = "",
        required_scopes: Sequence[str] = (),
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details: dict[str, Any] = dict(details or {})
        self.errors: dict[str, list[str]] = {key: list(value) for key, value in (errors or {}).items()}
        self.request_id = request_id
        self.body = body
        self.headers = headers if headers is not None else httpx.Headers()
        self.method = method
        self.url = url
        self.required_scopes: tuple[str, ...] = tuple(required_scopes)

    def __str__(self) -> str:
        text = f"{self.status_code}"
        if self.code:
            text += f" {self.code}"
        text += f": {self.message}"
        if self.errors:
            fields = "; ".join(f"{field}: {' '.join(msgs)}" for field, msgs in self.errors.items())
            text += f" ({fields})"
        if self.request_id:
            text += f" [request id {self.request_id}]"
        return text

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(status_code={self.status_code!r}, code={self.code!r}, "
            f"message={self.message!r}, request_id={self.request_id!r})"
        )


class BadRequestError(APIError):
    """HTTP 400."""


class AuthenticationError(APIError):
    """HTTP 401: missing, invalid, expired or revoked credentials (``UNAUTHORIZED``), or a wrong OAuth
    client ID or secret (``invalid_client``)."""


class PermissionDeniedError(APIError):
    """HTTP 403: a missing scope (``FORBIDDEN``), a suspended or inactive account, API access not
    in the plan (``API_NOT_INCLUDED``) or an endpoint-specific refusal such as ``USER_ABOVE_OWN``.

    :attr:`required_scopes` lists the scopes of which the operation needs one.
    """


class NotFoundError(APIError):
    """HTTP 404: the resource does not exist or does not belong to your account."""


class ConflictError(APIError):
    """HTTP 409, for example ``EXPORT_NOT_READY`` when downloading an evidence export."""


class GoneError(APIError):
    """HTTP 410: the resource existed but is gone for good, for example an evidence export that
    expired (``EXPORT_EXPIRED``) or whose file is no longer available (``EXPORT_FILE_UNAVAILABLE``)."""


class UnprocessableEntityError(APIError):
    """HTTP 422: the request was understood but refused; see :attr:`code` (for example
    ``SEAT_LIMIT_REACHED``, ``INSUFFICIENT_SEATS``, ``LAST_ADMIN``)."""


class ValidationError(UnprocessableEntityError):
    """HTTP 422 ``VALIDATION_ERROR``: :attr:`errors` lists the invalid fields and their messages."""


class InvitationSentError(UnprocessableEntityError):
    """HTTP 422 ``INVITATION_SENT``: the address already has an account, so EmpowSec sent an invitation
    instead. The person joins the company once they accept.

    Attributes:
        invitation: ``{"email": ..., "expires_at": ..., "mailed": ...}`` from the answer.
    """

    @property
    def invitation(self) -> Optional[dict[str, Any]]:
        if isinstance(self.body, dict):
            invitation = self.body.get("invitation")
            if isinstance(invitation, dict):
                return invitation
        return None


class RateLimitError(APIError):
    """HTTP 429 ``TOO_MANY_REQUESTS``, raised once the client's retries are used up.

    Attributes:
        retry_after: Seconds the server asked to wait (``Retry-After``), or ``None``.
    """

    def __init__(self, message: str, *, retry_after: float | None = None, **kwargs: Any) -> None:
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class InternalServerError(APIError):
    """HTTP 5xx, raised once the client's retries are used up."""


class ChecksumMismatchError(EmpowSecError):
    """A downloaded file does not match its SHA-256 checksum, or there was no checksum to compare.

    Raised by :meth:`empowsec.EvidenceExportFile.verify`. Do not use the file: download it again, and
    contact EmpowSec support if the mismatch persists.

    Attributes:
        expected: The checksum the file should have (lower-case hex), or ``None`` when none was known.
        actual: The SHA-256 (lower-case hex) of the bytes received.
    """

    def __init__(self, message: str, *, expected: Optional[str], actual: str) -> None:
        super().__init__(message)
        self.message = message
        self.expected = expected
        self.actual = actual
