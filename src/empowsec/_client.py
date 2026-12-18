"""The four public clients."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from types import TracebackType
from typing import Any, Optional, TypeVar

import httpx

from ._base_client import (
    DEFAULT_MAX_RETRIES,
    DEFAULT_MAX_RETRY_WAIT,
    DEFAULT_TIMEOUT,
    ApiKind,
    AsyncTransport,
    SyncTransport,
    TimeoutTypes,
    resolve_base_url,
    resolve_credentials,
)
from .resources import company as _company
from .resources import partner as _partner

__all__ = ["AsyncCompanyClient", "AsyncPartnerClient", "CompanyClient", "PartnerClient"]

_CLIENT_DOC = """
    Credentials, in this order: ``api_key``; ``client_id`` + ``client_secret`` (OAuth client credentials,
    tokens are fetched and renewed automatically); the environment variables ``EMPOWSEC_API_KEY``, then
    ``EMPOWSEC_CLIENT_ID`` + ``EMPOWSEC_CLIENT_SECRET``.

    Args:
        api_key: An API key ({key_prefix}...).
        client_id: An OAuth client ID.
        client_secret: The OAuth client secret.
        scopes: Scopes to request for OAuth tokens (default: every scope of the OAuth client).
        base_url: The API origin, default ``https://app.empowsec.com`` or ``EMPOWSEC_BASE_URL``.
        timeout: Seconds, or an :class:`httpx.Timeout` (default 30 s, 10 s to connect).
        max_retries: Retries after 429 and 5xx answers and connection errors (default 2). 5xx answers
            and read errors are retried for GET, PUT, PATCH and DELETE only; 429 for every method.
        max_retry_wait: The longest ``Retry-After`` in seconds the client waits for (default 60); a
            longer one raises :class:`~empowsec.RateLimitError` at once.
        http_client: Your own ``httpx`` client (for proxies or custom CA bundles). It is not closed by
            :meth:`close`.
        default_headers: Extra headers for every request.
"""


def _kwargs(
    api: ApiKind,
    api_key: Optional[str],
    client_id: Optional[str],
    client_secret: Optional[str],
    scopes: Optional[Sequence[str]],
    base_url: Optional[str],
    timeout: TimeoutTypes,
    max_retries: int,
    max_retry_wait: float,
    default_headers: Optional[Mapping[str, str]],
) -> dict[str, Any]:
    return {
        "api": api,
        "credentials": resolve_credentials(
            api_key=api_key, client_id=client_id, client_secret=client_secret, scopes=scopes
        ),
        "base_url": resolve_base_url(base_url),
        "timeout": timeout,
        "max_retries": max_retries,
        "max_retry_wait": max_retry_wait,
        "default_headers": default_headers,
    }


_S = TypeVar("_S", bound="_SyncClient")
_A = TypeVar("_A", bound="_AsyncClient")


class _SyncClient:
    _transport: SyncTransport

    @property
    def base_url(self) -> str:
        return self._transport.base_url

    def close(self) -> None:
        """Close the HTTP connections (not those of an ``http_client`` you passed in)."""
        self._transport.close()

    def __enter__(self: _S) -> _S:
        return self

    def __exit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc: Optional[BaseException],
        traceback: Optional[TracebackType],
    ) -> None:
        self.close()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(base_url={self.base_url!r}, credentials={self._transport.credentials!r})"


class _AsyncClient:
    _transport: AsyncTransport

    @property
    def base_url(self) -> str:
        return self._transport.base_url

    async def close(self) -> None:
        """Close the HTTP connections (not those of an ``http_client`` you passed in)."""
        await self._transport.close()

    async def __aenter__(self: _A) -> _A:
        return self

    async def __aexit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc: Optional[BaseException],
        traceback: Optional[TracebackType],
    ) -> None:
        await self.close()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(base_url={self.base_url!r}, credentials={self._transport.credentials!r})"


class PartnerClient(_SyncClient):
    """Client of the Partner (Reseller) API, for MSPs and resellers managing several companies.

    Example::

        from empowsec import PartnerClient

        with PartnerClient() as client:  # reads EMPOWSEC_API_KEY
            for company in client.companies.list():
                print(company["id"], company["name"], company["seats_used"])
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        base_url: Optional[str] = None,
        timeout: TimeoutTypes = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        max_retry_wait: float = DEFAULT_MAX_RETRY_WAIT,
        http_client: Optional[httpx.Client] = None,
        default_headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        options = _kwargs(
            "partner",
            api_key,
            client_id,
            client_secret,
            scopes,
            base_url,
            timeout,
            max_retries,
            max_retry_wait,
            default_headers,
        )
        self._transport = SyncTransport(http_client=http_client, **options)
        self.oauth = _partner.OAuth(self._transport)
        self.companies = _partner.Companies(self._transport)
        self.seats = _partner.Seats(self._transport)
        self.reports = _partner.Reports(self._transport)
        self.dead_accounts = _partner.DeadAccounts(self._transport)


class CompanyClient(_SyncClient):
    """Client of the Company API, for one organization: users, training, phishing and governance data.

    Example::

        from empowsec import CompanyClient

        with CompanyClient() as client:  # reads EMPOWSEC_API_KEY
            report = client.reports.phishing(start_date="2026-09-01")
            print(report["summary"]["click_rate"])
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        base_url: Optional[str] = None,
        timeout: TimeoutTypes = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        max_retry_wait: float = DEFAULT_MAX_RETRY_WAIT,
        http_client: Optional[httpx.Client] = None,
        default_headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        options = _kwargs(
            "company",
            api_key,
            client_id,
            client_secret,
            scopes,
            base_url,
            timeout,
            max_retries,
            max_retry_wait,
            default_headers,
        )
        self._transport = SyncTransport(http_client=http_client, **options)
        self.oauth = _company.OAuth(self._transport)
        self.users = _company.Users(self._transport)
        self.reports = _company.Reports(self._transport)
        self.governance = _company.Governance(self._transport)


class AsyncPartnerClient(_AsyncClient):
    """Async client of the Partner (Reseller) API; the same namespaces as :class:`PartnerClient`.

    Example::

        async with AsyncPartnerClient() as client:
            async for company in client.companies.list():
                print(company["name"])
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        base_url: Optional[str] = None,
        timeout: TimeoutTypes = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        max_retry_wait: float = DEFAULT_MAX_RETRY_WAIT,
        http_client: Optional[httpx.AsyncClient] = None,
        default_headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        options = _kwargs(
            "partner",
            api_key,
            client_id,
            client_secret,
            scopes,
            base_url,
            timeout,
            max_retries,
            max_retry_wait,
            default_headers,
        )
        self._transport = AsyncTransport(http_client=http_client, **options)
        self.oauth = _partner.AsyncOAuth(self._transport)
        self.companies = _partner.AsyncCompanies(self._transport)
        self.seats = _partner.AsyncSeats(self._transport)
        self.reports = _partner.AsyncReports(self._transport)
        self.dead_accounts = _partner.AsyncDeadAccounts(self._transport)


class AsyncCompanyClient(_AsyncClient):
    """Async client of the Company API; the same namespaces as :class:`CompanyClient`.

    Example::

        async with AsyncCompanyClient() as client:
            async for user in client.users.list(active=True):
                print(user["email"])
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        base_url: Optional[str] = None,
        timeout: TimeoutTypes = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        max_retry_wait: float = DEFAULT_MAX_RETRY_WAIT,
        http_client: Optional[httpx.AsyncClient] = None,
        default_headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        options = _kwargs(
            "company",
            api_key,
            client_id,
            client_secret,
            scopes,
            base_url,
            timeout,
            max_retries,
            max_retry_wait,
            default_headers,
        )
        self._transport = AsyncTransport(http_client=http_client, **options)
        self.oauth = _company.AsyncOAuth(self._transport)
        self.users = _company.AsyncUsers(self._transport)
        self.reports = _company.AsyncReports(self._transport)
        self.governance = _company.AsyncGovernance(self._transport)


for _cls, _prefix in (
    (PartnerClient, "``rsk_``"),
    (AsyncPartnerClient, "``rsk_``"),
    (CompanyClient, "``csk_``"),
    (AsyncCompanyClient, "``csk_``"),
):
    _cls.__doc__ = (_cls.__doc__ or "") + _CLIENT_DOC.format(key_prefix=_prefix)
