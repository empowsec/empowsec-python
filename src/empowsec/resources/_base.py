"""Base classes of the resource namespaces."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional, Union

import httpx

from .._base_client import AsyncTransport, ClientCredentials, SyncTransport
from .._operations import Operation
from ..errors import ConfigurationError
from ..models import PaginationMeta
from ..pagination import AsyncPage, AsyncPaginator, SyncPage

_EMPTY_META: PaginationMeta = {"current_page": 1, "last_page": 1, "per_page": 0, "total": 0}


def token_body(
    transport: Union[SyncTransport, AsyncTransport],
    client_id: Optional[str],
    client_secret: Optional[str],
    scopes: Optional[Sequence[str]],
) -> dict[str, Any]:
    """The body of a token request: the given credentials, or the client's own OAuth credentials."""
    configured = transport.credentials
    if client_id is None and client_secret is None and isinstance(configured, ClientCredentials):
        return (configured if scopes is None else configured.with_scopes(scopes)).token_request_body()
    if not client_id or not client_secret:
        raise ConfigurationError("issue_token() needs client_id and client_secret (or a client set up with them).")
    return ClientCredentials(client_id, client_secret, scopes).token_request_body()


def unwrap(body: Any) -> Any:
    """The ``data`` member of an answer (the whole body when it has none)."""
    if isinstance(body, dict) and "data" in body:
        return body["data"]
    return body


def message_of(body: Any) -> str:
    if isinstance(body, dict) and isinstance(body.get("message"), str):
        return str(body["message"])
    return ""


def _page_parts(body: Any) -> tuple[list[Any], PaginationMeta]:
    data = unwrap(body)
    meta = body.get("meta") if isinstance(body, dict) else None
    return (data if isinstance(data, list) else []), (meta if isinstance(meta, dict) else _EMPTY_META)  # type: ignore[return-value]


class SyncResource:
    def __init__(self, transport: SyncTransport) -> None:
        self._transport = transport

    def _request(
        self,
        operation: Operation,
        *,
        path_params: Optional[Mapping[str, Any]] = None,
        params: Optional[Mapping[str, Any]] = None,
        json: Optional[Mapping[str, Any]] = None,
    ) -> Any:
        return self._transport.request(operation, path_params=path_params, params=params, json=json)

    def _response(self, operation: Operation, *, path_params: Optional[Mapping[str, Any]] = None) -> httpx.Response:
        """The successful response itself, for answers that are files rather than JSON data."""
        return self._transport.send(operation, path_params=path_params)

    def _data(
        self,
        operation: Operation,
        *,
        path_params: Optional[Mapping[str, Any]] = None,
        params: Optional[Mapping[str, Any]] = None,
        json: Optional[Mapping[str, Any]] = None,
    ) -> Any:
        return unwrap(self._request(operation, path_params=path_params, params=params, json=json))

    def _page(
        self,
        operation: Operation,
        *,
        path_params: Optional[Mapping[str, Any]] = None,
        params: Mapping[str, Any],
    ) -> SyncPage[Any]:
        def fetch(page: Optional[int]) -> SyncPage[Any]:
            body = self._request(operation, path_params=path_params, params={**params, "page": page})
            data, meta = _page_parts(body)
            return SyncPage(data, meta, fetch)

        return fetch(params.get("page"))


class AsyncResource:
    def __init__(self, transport: AsyncTransport) -> None:
        self._transport = transport

    async def _request(
        self,
        operation: Operation,
        *,
        path_params: Optional[Mapping[str, Any]] = None,
        params: Optional[Mapping[str, Any]] = None,
        json: Optional[Mapping[str, Any]] = None,
    ) -> Any:
        return await self._transport.request(operation, path_params=path_params, params=params, json=json)

    async def _response(
        self, operation: Operation, *, path_params: Optional[Mapping[str, Any]] = None
    ) -> httpx.Response:
        """The successful response itself, for answers that are files rather than JSON data."""
        return await self._transport.send(operation, path_params=path_params)

    async def _data(
        self,
        operation: Operation,
        *,
        path_params: Optional[Mapping[str, Any]] = None,
        params: Optional[Mapping[str, Any]] = None,
        json: Optional[Mapping[str, Any]] = None,
    ) -> Any:
        return unwrap(await self._request(operation, path_params=path_params, params=params, json=json))

    def _page(
        self,
        operation: Operation,
        *,
        path_params: Optional[Mapping[str, Any]] = None,
        params: Mapping[str, Any],
    ) -> AsyncPaginator[Any]:
        async def fetch(page: Optional[int]) -> AsyncPage[Any]:
            body = await self._request(operation, path_params=path_params, params={**params, "page": page})
            data, meta = _page_parts(body)
            return AsyncPage(data, meta, fetch)

        return AsyncPaginator(fetch, params.get("page"))
