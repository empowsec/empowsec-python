"""HTTP core shared by every client: credentials, request building, retries, OAuth tokens, errors."""

from __future__ import annotations

import asyncio
import datetime as _dt
import email.utils
import logging
import os
import platform
import random
import threading
import time
from collections.abc import Mapping, Sequence
from typing import Any, Literal, Optional, Union
from urllib.parse import quote, urlsplit

import httpx

from . import _operations as ops
from ._operations import Operation
from ._types import NotGiven
from ._version import __version__
from .errors import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    ConfigurationError,
    ConflictError,
    EmpowSecError,
    ErrorCode,
    GoneError,
    InternalServerError,
    InvitationSentError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    UnprocessableEntityError,
    ValidationError,
)

logger = logging.getLogger("empowsec")

ApiKind = Literal["partner", "company"]

DEFAULT_BASE_URL = "https://app.empowsec.com"
DEFAULT_TIMEOUT = httpx.Timeout(30.0, connect=10.0)
DEFAULT_MAX_RETRIES = 2
DEFAULT_MAX_RETRY_WAIT = 60.0

ENV_API_KEY = "EMPOWSEC_API_KEY"
ENV_CLIENT_ID = "EMPOWSEC_CLIENT_ID"
ENV_CLIENT_SECRET = "EMPOWSEC_CLIENT_SECRET"  # noqa: S105 - the name of a variable, not a secret
ENV_BASE_URL = "EMPOWSEC_BASE_URL"

_INITIAL_BACKOFF = 0.5
_MAX_BACKOFF = 8.0
_TOKEN_REFRESH_MARGIN = 60.0
_RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
_IDEMPOTENT_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "PUT", "PATCH", "DELETE"})
_LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
_SECRET_HEADERS = frozenset({"authorization", "x-api-key", "cookie"})

TimeoutTypes = Union[float, httpx.Timeout, None]


# Credentials -------------------------------------------------------------------------------------------


class ApiKeyCredentials:
    """An API key (``rsk_...`` for the Partner API, ``csk_...`` for the Company API)."""

    __slots__ = ("_api_key",)

    def __init__(self, api_key: str) -> None:
        if not api_key or not api_key.strip():
            raise ConfigurationError("The API key is empty.")
        self._api_key = api_key.strip()

    def authorization(self) -> str:
        return f"Bearer {self._api_key}"

    def __repr__(self) -> str:
        return "ApiKeyCredentials(api_key=<redacted>)"


class ClientCredentials:
    """An OAuth client ID and secret, exchanged for access tokens by the client itself."""

    __slots__ = ("_client_secret", "client_id", "scopes")

    def __init__(self, client_id: str, client_secret: str, scopes: Sequence[str] | None = None) -> None:
        if not client_id or not client_secret:
            raise ConfigurationError("OAuth needs both a client ID and a client secret.")
        self.client_id = client_id.strip()
        self._client_secret = client_secret.strip()
        self.scopes: tuple[str, ...] | None = tuple(scopes) if scopes is not None else None

    def token_request_body(self) -> dict[str, Any]:
        body: dict[str, Any] = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self._client_secret,
        }
        if self.scopes:
            body["scope"] = " ".join(self.scopes)
        return body

    def with_scopes(self, scopes: Sequence[str] | None) -> ClientCredentials:
        """The same client with other requested scopes."""
        return ClientCredentials(self.client_id, self._client_secret, scopes)

    def __repr__(self) -> str:
        return f"ClientCredentials(client_id={self.client_id!r}, client_secret=<redacted>, scopes={self.scopes!r})"


Credentials = Union[ApiKeyCredentials, ClientCredentials]


def resolve_credentials(
    *,
    api_key: str | None,
    client_id: str | None,
    client_secret: str | None,
    scopes: Sequence[str] | None,
    environ: Mapping[str, str] | None = None,
) -> Credentials:
    """Pick the credentials: arguments first, then ``EMPOWSEC_API_KEY``, then the OAuth variables."""
    env = os.environ if environ is None else environ
    if api_key is not None:
        if client_id is not None or client_secret is not None:
            raise ConfigurationError("Pass either an API key or an OAuth client ID and secret, not both.")
        return ApiKeyCredentials(api_key)
    if client_id is not None or client_secret is not None:
        return ClientCredentials(
            client_id or env.get(ENV_CLIENT_ID, ""), client_secret or env.get(ENV_CLIENT_SECRET, ""), scopes
        )
    if env.get(ENV_API_KEY):
        return ApiKeyCredentials(env[ENV_API_KEY])
    if env.get(ENV_CLIENT_ID) or env.get(ENV_CLIENT_SECRET):
        return ClientCredentials(env.get(ENV_CLIENT_ID, ""), env.get(ENV_CLIENT_SECRET, ""), scopes)
    raise ConfigurationError(
        f"No credentials: pass api_key=, or client_id= and client_secret=, or set {ENV_API_KEY}, "
        f"or {ENV_CLIENT_ID} and {ENV_CLIENT_SECRET}."
    )


def resolve_base_url(base_url: str | None, environ: Mapping[str, str] | None = None) -> str:
    """The API origin. HTTPS is required, except for loopback addresses (local mock servers)."""
    env = os.environ if environ is None else environ
    url = (base_url or env.get(ENV_BASE_URL) or DEFAULT_BASE_URL).strip().rstrip("/")
    parts = urlsplit(url)
    if parts.scheme not in ("https", "http") or not parts.hostname:
        raise ConfigurationError(f"The base URL must be an absolute https:// URL, got {url!r}.")
    if parts.scheme == "http" and parts.hostname not in _LOOPBACK_HOSTS:
        raise ConfigurationError("The base URL must use https:// (http:// is accepted for localhost only).")
    if parts.query or parts.fragment:
        raise ConfigurationError("The base URL must not carry a query string or fragment.")
    return url


# Request helpers ---------------------------------------------------------------------------------------


def _query_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (_dt.date, _dt.datetime)):
        return value.isoformat()
    return str(value)


def build_query(params: Mapping[str, Any] | None) -> httpx.QueryParams:
    """Query parameters without the ``None`` values."""
    items: list[tuple[str, Union[str, int, float, bool, None]]] = [
        (key, _query_value(value)) for key, value in (params or {}).items() if value is not None
    ]
    return httpx.QueryParams(items)


def _json_value(value: Any) -> Any:
    if isinstance(value, (_dt.date, _dt.datetime)):
        return value.isoformat()
    if isinstance(value, Mapping):
        return {key: _json_value(item) for key, item in value.items() if not isinstance(item, NotGiven)}
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    return value


def build_body(fields: Mapping[str, Any]) -> dict[str, Any]:
    """A JSON body without the fields left as ``NOT_GIVEN``."""
    return {key: _json_value(value) for key, value in fields.items() if not isinstance(value, NotGiven)}


def format_path(operation: Operation, path_params: Mapping[str, Any] | None) -> str:
    values = {key: quote(str(value), safe="") for key, value in (path_params or {}).items()}
    for key, value in values.items():
        if value in ("", ".", ".."):
            raise ValueError(f"Invalid value for the path parameter {key!r}.")
    return operation.path.format(**values)


def redact_headers(headers: Mapping[str, str]) -> dict[str, str]:
    """Headers for debug output, with credentials replaced."""
    return {key: ("<redacted>" if key.lower() in _SECRET_HEADERS else value) for key, value in headers.items()}


def parse_retry_after(value: str | None) -> float | None:
    """Seconds from a ``Retry-After`` header (delta-seconds or an HTTP date)."""
    if value is None or not value.strip():
        return None
    value = value.strip()
    try:
        return max(0.0, float(value))
    except ValueError:
        pass
    try:
        moment = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=_dt.timezone.utc)
    return max(0.0, (moment - _dt.datetime.now(_dt.timezone.utc)).total_seconds())


def _decode_body(response: httpx.Response) -> Any:
    if not response.content:
        return None
    try:
        return response.json()
    except ValueError:
        return response.text


def make_error(operation: Operation, response: httpx.Response) -> APIError:
    """The exception for an error answer."""
    body = _decode_body(response)
    code: str | None = None
    message = ""
    details: dict[str, Any] = {}
    errors: dict[str, list[str]] = {}
    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict):
            code = error.get("code") if isinstance(error.get("code"), str) else None
            message = str(error.get("message") or "")
            if isinstance(error.get("details"), dict):
                details = error["details"]
        elif isinstance(error, str):  # OAuth2 token endpoint: {"error": "invalid_client", ...}
            code = error
            message = str(body.get("error_description") or "")
        if isinstance(body.get("message"), str) and (not message or code == ErrorCode.VALIDATION_ERROR):
            message = body["message"] or message
        if isinstance(body.get("errors"), dict):
            errors = {k: [str(m) for m in v] for k, v in body["errors"].items() if isinstance(v, list)}
        elif code == ErrorCode.VALIDATION_ERROR and details:
            errors = {k: [str(m) for m in v] for k, v in details.items() if isinstance(v, list)}
    elif isinstance(body, str):
        message = body.strip()[:500]
    if not message:
        message = response.reason_phrase or "Request failed"

    status = response.status_code
    error_class: type[APIError]
    if status == 400:
        error_class = BadRequestError
    elif status == 401:
        error_class = AuthenticationError
    elif status == 403:
        error_class = PermissionDeniedError
    elif status == 404:
        error_class = NotFoundError
    elif status == 409:
        error_class = ConflictError
    elif status == 410:
        error_class = GoneError
    elif status == 422:
        if code == ErrorCode.VALIDATION_ERROR:
            error_class = ValidationError
        elif code == ErrorCode.INVITATION_SENT:
            error_class = InvitationSentError
        else:
            error_class = UnprocessableEntityError
    elif status == 429:
        error_class = RateLimitError
    elif status >= 500:
        error_class = InternalServerError
    else:
        error_class = APIError

    kwargs: dict[str, Any] = {
        "status_code": status,
        "code": code,
        "details": details,
        "errors": errors,
        "request_id": response.headers.get("x-request-id"),
        "body": body,
        "headers": response.headers,
        "method": response.request.method,
        "url": str(response.request.url),
        "required_scopes": operation.scopes,
    }
    if error_class is RateLimitError:
        kwargs["retry_after"] = parse_retry_after(response.headers.get("retry-after"))
    return error_class(message, **kwargs)


def _user_agent() -> str:
    return f"empowsec-python/{__version__} python/{platform.python_version()} httpx/{httpx.__version__}"


# Transports --------------------------------------------------------------------------------------------


class _TokenState:
    __slots__ = ("access_token", "expires_at")

    def __init__(self) -> None:
        self.access_token: str | None = None
        self.expires_at = 0.0

    def valid(self) -> bool:
        return self.access_token is not None and time.monotonic() < self.expires_at - _TOKEN_REFRESH_MARGIN

    def store(self, body: Any) -> str:
        if not isinstance(body, dict) or not isinstance(body.get("access_token"), str):
            raise EmpowSecError("The OAuth token endpoint did not return an access token.")
        expires_in = body.get("expires_in")
        lifetime = float(expires_in) if isinstance(expires_in, (int, float)) else 3600.0
        token: str = body["access_token"]
        self.access_token = token
        self.expires_at = time.monotonic() + lifetime
        return token

    def clear(self) -> None:
        self.access_token = None
        self.expires_at = 0.0


class BaseTransport:
    """Settings and decisions shared by the sync and async transports."""

    def __init__(
        self,
        *,
        api: ApiKind,
        credentials: Credentials,
        base_url: str,
        timeout: TimeoutTypes,
        max_retries: int,
        max_retry_wait: float,
        default_headers: Mapping[str, str] | None,
    ) -> None:
        if max_retries < 0:
            raise ConfigurationError("max_retries must be 0 or more.")
        self.api: ApiKind = api
        self.credentials = credentials
        self.base_url = base_url
        self.timeout = timeout if isinstance(timeout, httpx.Timeout) else httpx.Timeout(timeout)
        self.max_retries = max_retries
        self.max_retry_wait = max_retry_wait
        self.default_headers = dict(default_headers or {})
        self.token_operation = ops.PARTNER_ISSUE_TOKEN if api == "partner" else ops.COMPANY_ISSUE_TOKEN
        self._token = _TokenState()

    def __repr__(self) -> str:
        name = type(self).__name__
        return f"{name}(api={self.api!r}, base_url={self.base_url!r}, credentials={self.credentials!r})"

    def _headers(self, authorization: str | None, has_body: bool) -> dict[str, str]:
        headers = {"Accept": "application/json", "User-Agent": _user_agent(), **self.default_headers}
        if has_body:
            headers["Content-Type"] = "application/json"
        if authorization is not None:
            headers["Authorization"] = authorization
        return headers

    def _retry_delay_for_status(self, operation: Operation, attempt: int, response: httpx.Response) -> float | None:
        if attempt >= self.max_retries or response.status_code not in _RETRY_STATUSES:
            return None
        if response.status_code != 429 and operation.method not in _IDEMPOTENT_METHODS:
            return None
        retry_after = parse_retry_after(response.headers.get("retry-after"))
        if retry_after is not None:
            return retry_after if retry_after <= self.max_retry_wait else None
        return self._backoff(attempt)

    def _retry_delay_for_exception(self, operation: Operation, attempt: int, exc: httpx.TransportError) -> float | None:
        if attempt >= self.max_retries:
            return None
        not_sent = isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout))
        if not_sent or operation.method in _IDEMPOTENT_METHODS:
            return self._backoff(attempt)
        return None

    def _backoff(self, attempt: int) -> float:
        delay = min(_MAX_BACKOFF, _INITIAL_BACKOFF * (2**attempt))
        return min(self.max_retry_wait, delay * (1 - 0.25 * random.random()))  # noqa: S311 - jitter only

    @staticmethod
    def _connection_error(exc: httpx.TransportError) -> APIConnectionError:
        try:
            request: httpx.Request | None = exc.request
        except RuntimeError:
            request = None
        if isinstance(exc, httpx.TimeoutException):
            return APITimeoutError(f"The request timed out: {exc}", request=request)
        return APIConnectionError(f"Could not reach the empowsec API: {exc}", request=request)

    @staticmethod
    def _log_request(request: httpx.Request, attempt: int) -> None:
        if logger.isEnabledFor(logging.DEBUG):
            logger.debug(
                "HTTP %s %s (attempt %d) headers=%s",
                request.method,
                request.url.copy_with(query=None),
                attempt + 1,
                redact_headers(request.headers),
            )

    @staticmethod
    def _log_response(response: httpx.Response) -> None:
        logger.debug(
            "HTTP %s %s -> %d%s",
            response.request.method,
            response.request.url.copy_with(query=None),
            response.status_code,
            f" request_id={response.headers['x-request-id']}" if "x-request-id" in response.headers else "",
        )

    def _should_refresh_token(self, operation: Operation, response: httpx.Response, refreshed: bool) -> bool:
        return (
            response.status_code == 401
            and operation.authenticated
            and isinstance(self.credentials, ClientCredentials)
            and not refreshed
        )

    def _decode_success(self, operation: Operation, response: httpx.Response) -> Any:
        if not response.content:
            return None
        try:
            return response.json()
        except ValueError as exc:
            raise APIError(
                "The API answered with a body that is not JSON.",
                status_code=response.status_code,
                body=response.text[:500],
                headers=response.headers,
                method=response.request.method,
                url=str(response.request.url),
                required_scopes=operation.scopes,
            ) from exc


class SyncTransport(BaseTransport):
    """Sends requests with an :class:`httpx.Client`."""

    def __init__(self, *, http_client: httpx.Client | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._owns_http = http_client is None
        self._http = http_client if http_client is not None else httpx.Client(follow_redirects=False)
        self._token_lock = threading.Lock()

    def close(self) -> None:
        if self._owns_http:
            self._http.close()

    def request(
        self,
        operation: Operation,
        *,
        path_params: Mapping[str, Any] | None = None,
        params: Mapping[str, Any] | None = None,
        json: Optional[Mapping[str, Any]] = None,
    ) -> Any:
        """Send the request and return the decoded JSON body (``None`` when it is empty)."""
        response = self.send(operation, path_params=path_params, params=params, json=json)
        return self._decode_success(operation, response)

    def send(
        self,
        operation: Operation,
        *,
        path_params: Mapping[str, Any] | None = None,
        params: Mapping[str, Any] | None = None,
        json: Optional[Mapping[str, Any]] = None,
    ) -> httpx.Response:
        """Send the request with retries and token renewal; return the successful response, body read."""
        url = self.base_url + format_path(operation, path_params)
        query = build_query(params)
        attempt = 0
        refreshed = False
        while True:
            authorization = self._authorization() if operation.authenticated else None
            request = self._http.build_request(
                operation.method,
                url,
                params=query or None,
                json=json,
                headers=self._headers(authorization, json is not None),
                timeout=self.timeout,
            )
            self._log_request(request, attempt)
            try:
                response = self._http.send(request)
            except httpx.TransportError as exc:
                delay = self._retry_delay_for_exception(operation, attempt, exc)
                if delay is None:
                    raise self._connection_error(exc) from exc
                logger.debug("Retrying %s %s in %.2fs after %s", operation.method, url, delay, type(exc).__name__)
                time.sleep(delay)
                attempt += 1
                continue
            self._log_response(response)
            if self._should_refresh_token(operation, response, refreshed):
                refreshed = True
                self._token.clear()
                continue
            if response.is_success:
                return response
            delay = self._retry_delay_for_status(operation, attempt, response)
            if delay is None:
                raise make_error(operation, response)
            logger.debug("Retrying %s %s in %.2fs after HTTP %d", operation.method, url, delay, response.status_code)
            time.sleep(delay)
            attempt += 1

    def issue_token(self, body: Mapping[str, Any]) -> Any:
        return self.request(self.token_operation, json=body)

    def _authorization(self) -> str:
        credentials = self.credentials
        if isinstance(credentials, ApiKeyCredentials):
            return credentials.authorization()
        with self._token_lock:
            if not self._token.valid():
                logger.debug("Requesting an OAuth access token for client %s", credentials.client_id)
                self._token.store(self.issue_token(credentials.token_request_body()))
            return f"Bearer {self._token.access_token}"


class AsyncTransport(BaseTransport):
    """Sends requests with an :class:`httpx.AsyncClient`."""

    def __init__(self, *, http_client: httpx.AsyncClient | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._owns_http = http_client is None
        self._http = http_client if http_client is not None else httpx.AsyncClient(follow_redirects=False)
        self._token_lock: asyncio.Lock | None = None

    async def close(self) -> None:
        if self._owns_http:
            await self._http.aclose()

    async def request(
        self,
        operation: Operation,
        *,
        path_params: Mapping[str, Any] | None = None,
        params: Mapping[str, Any] | None = None,
        json: Optional[Mapping[str, Any]] = None,
    ) -> Any:
        """Send the request and return the decoded JSON body (``None`` when it is empty)."""
        response = await self.send(operation, path_params=path_params, params=params, json=json)
        return self._decode_success(operation, response)

    async def send(
        self,
        operation: Operation,
        *,
        path_params: Mapping[str, Any] | None = None,
        params: Mapping[str, Any] | None = None,
        json: Optional[Mapping[str, Any]] = None,
    ) -> httpx.Response:
        """Send the request with retries and token renewal; return the successful response, body read."""
        url = self.base_url + format_path(operation, path_params)
        query = build_query(params)
        attempt = 0
        refreshed = False
        while True:
            authorization = await self._authorization() if operation.authenticated else None
            request = self._http.build_request(
                operation.method,
                url,
                params=query or None,
                json=json,
                headers=self._headers(authorization, json is not None),
                timeout=self.timeout,
            )
            self._log_request(request, attempt)
            try:
                response = await self._http.send(request)
            except httpx.TransportError as exc:
                delay = self._retry_delay_for_exception(operation, attempt, exc)
                if delay is None:
                    raise self._connection_error(exc) from exc
                logger.debug("Retrying %s %s in %.2fs after %s", operation.method, url, delay, type(exc).__name__)
                await asyncio.sleep(delay)
                attempt += 1
                continue
            self._log_response(response)
            if self._should_refresh_token(operation, response, refreshed):
                refreshed = True
                self._token.clear()
                continue
            if response.is_success:
                return response
            delay = self._retry_delay_for_status(operation, attempt, response)
            if delay is None:
                raise make_error(operation, response)
            logger.debug("Retrying %s %s in %.2fs after HTTP %d", operation.method, url, delay, response.status_code)
            await asyncio.sleep(delay)
            attempt += 1

    async def issue_token(self, body: Mapping[str, Any]) -> Any:
        return await self.request(self.token_operation, json=body)

    async def _authorization(self) -> str:
        credentials = self.credentials
        if isinstance(credentials, ApiKeyCredentials):
            return credentials.authorization()
        if self._token_lock is None:
            self._token_lock = asyncio.Lock()
        async with self._token_lock:
            if not self._token.valid():
                logger.debug("Requesting an OAuth access token for client %s", credentials.client_id)
                self._token.store(await self.issue_token(credentials.token_request_body()))
            return f"Bearer {self._token.access_token}"
