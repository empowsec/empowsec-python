"""Every API operation, called through the sync and the async clients against the spec's examples."""

from __future__ import annotations

import asyncio
import hashlib
import json
from functools import reduce
from typing import Any

import httpx
import pytest
import respx

from conftest import BASE_URL, COMPANY_KEY, PARTNER_KEY
from empowsec import (
    AsyncCompanyClient,
    AsyncPage,
    AsyncPartnerClient,
    CompanyClient,
    EvidenceExportFile,
    PartnerClient,
    SyncPage,
)
from operation_cases import CASES, Case
from spec_helpers import operations, success_example, success_headers


def _file_bytes(case: Case) -> bytes:
    """The file a download answers with: the spec's example, serialized."""
    _, body = success_example(case.operation_id)
    return json.dumps(body, indent=2).encode("utf-8")


def _answer(case: Case) -> httpx.Response:
    status, body = success_example(case.operation_id)
    if case.result == "file":
        content = _file_bytes(case)
        headers = {
            **success_headers(case.operation_id),
            "Content-Type": "application/json",
            "X-EmpowSec-Checksum-SHA256": hashlib.sha256(content).hexdigest(),
        }
        return httpx.Response(status, content=content, headers=headers)
    if body is None:
        return httpx.Response(status)
    return httpx.Response(status, json=body)


def _route(router: respx.MockRouter, case: Case, captured: list[httpx.Request]) -> respx.Route:
    spec_operation = operations()[case.operation_id]
    path = spec_operation.path.format(**case.path)

    def answer(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return _answer(case)

    return router.route(method=spec_operation.method, url=BASE_URL + path).mock(side_effect=answer)


def _expected(case: Case) -> Any:
    _, body = success_example(case.operation_id)
    if case.result == "data":
        return body["data"]
    if case.result == "message":
        return body["message"]
    return body


def _check_request(case: Case, request: httpx.Request) -> None:
    spec_operation = operations()[case.operation_id]
    assert request.method == spec_operation.method
    assert dict(request.url.params) == case.query
    assert request.headers["accept"] == "application/json"
    assert request.headers["user-agent"].startswith("empowsec-python/0.1.0 ")
    if spec_operation.scopes:
        key = PARTNER_KEY if case.api == "partner" else COMPANY_KEY
        assert request.headers["authorization"] == f"Bearer {key}"
    else:
        assert "authorization" not in request.headers
    expected_body = case.expected_body()
    if expected_body is None:
        assert request.content == b""
        assert "content-type" not in request.headers
    else:
        assert request.headers["content-type"] == "application/json"
        assert json.loads(request.content) == expected_body


def _check_result(case: Case, result: Any) -> None:
    if case.result == "none":
        assert result is None
        return
    if case.result == "file":
        content = _file_bytes(case)
        assert isinstance(result, EvidenceExportFile)
        assert result.export_id == case.args[0]
        assert result.content == content
        assert result.filename == f"empowsec-evidence-export-{case.args[0]}-2026-11-30.json"
        assert result.checksum_sha256 == hashlib.sha256(content).hexdigest()
        assert result.verify() == result.checksum_sha256
        assert result.json() == success_example(case.operation_id)[1]
        return
    expected = _expected(case)
    if case.result == "page":
        assert isinstance(result, (SyncPage, AsyncPage))
        assert result.data == expected["data"]
        assert result.meta == expected["meta"]
    else:
        assert result == expected


@pytest.mark.parametrize("case", CASES, ids=[case.operation_id for case in CASES])
def test_sync_operation(case: Case, api: respx.MockRouter) -> None:
    captured: list[httpx.Request] = []
    route = _route(api, case, captured)
    client_class: type[Any] = PartnerClient if case.api == "partner" else CompanyClient
    key = PARTNER_KEY if case.api == "partner" else COMPANY_KEY
    with client_class(key, base_url=BASE_URL) as client:
        method = reduce(getattr, case.method.split("."), client)
        result = method(*case.args, **case.kwargs)
    assert route.call_count == 1
    _check_request(case, captured[0])
    _check_result(case, result)


@pytest.mark.parametrize("case", CASES, ids=[case.operation_id for case in CASES])
def test_async_operation(case: Case, api: respx.MockRouter) -> None:
    captured: list[httpx.Request] = []
    route = _route(api, case, captured)
    client_class: type[Any] = AsyncPartnerClient if case.api == "partner" else AsyncCompanyClient
    key = PARTNER_KEY if case.api == "partner" else COMPANY_KEY

    async def run() -> Any:
        async with client_class(key, base_url=BASE_URL) as client:
            method = reduce(getattr, case.method.split("."), client)
            return await method(*case.args, **case.kwargs)

    result = asyncio.run(run())
    assert route.call_count == 1
    _check_request(case, captured[0])
    _check_result(case, result)
