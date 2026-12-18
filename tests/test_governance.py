"""Governance details beyond the per-operation cases: export downloads, SIEM connector bodies, dates."""

from __future__ import annotations

import asyncio
import datetime as dt
import gzip
import hashlib
import json
import logging
from typing import Any

import httpx
import pytest
import respx

from conftest import BASE_URL, COMPANY_KEY
from empowsec import (
    AsyncCompanyClient,
    ChecksumMismatchError,
    CompanyClient,
    ConflictError,
    ErrorCode,
    EvidenceExportFile,
    GoneError,
    UnprocessableEntityError,
    ValidationError,
)

DOWNLOAD_URL = BASE_URL + "/api/v1/company/governance/evidence-exports/16/download"
CONNECTOR_URL = BASE_URL + "/api/v1/company/governance/siem-connectors/7"
FILE = b'{"schema_version": "2026-05-19", "events": []}\n'
FILE_SHA256 = hashlib.sha256(FILE).hexdigest()


def _download_response(content: bytes = FILE, **headers: str) -> httpx.Response:
    base = {
        "Content-Type": "application/json",
        "Content-Disposition": "attachment; filename=empowsec-evidence-export-16-2026-11-30.json",
        "X-EmpowSec-Checksum-SHA256": hashlib.sha256(content).hexdigest(),
    }
    base.update({key.replace("_", "-"): value for key, value in headers.items()})
    return httpx.Response(200, content=content, headers={k: v for k, v in base.items() if v})


def _file(checksum: str | None = FILE_SHA256, content: bytes = FILE) -> EvidenceExportFile:
    return EvidenceExportFile(16, content, "f.json", checksum)


# Evidence export download --------------------------------------------------------------------------------


def test_download_keeps_the_exact_bytes(api: respx.MockRouter, company: CompanyClient) -> None:
    content = b'{\r\n  "b": 1,\n  "a": "\\u00e9"\r\n}'
    api.get(DOWNLOAD_URL).mock(return_value=_download_response(content))
    file = company.governance.exports.download(16)
    assert file.content == content
    assert file.sha256 == hashlib.sha256(content).hexdigest()
    assert file.verify() == file.sha256
    assert file.content_type == "application/json"
    assert "content=" not in repr(file)


def test_download_after_gzip_decoding(api: respx.MockRouter, company: CompanyClient) -> None:
    api.get(DOWNLOAD_URL).mock(
        return_value=httpx.Response(
            200,
            content=gzip.compress(FILE),
            headers={"Content-Encoding": "gzip", "X-EmpowSec-Checksum-SHA256": FILE_SHA256},
        )
    )
    file = company.governance.exports.download(16)
    assert file.content == FILE
    assert file.filename is None
    file.verify()


def test_download_retries_a_server_error(api: respx.MockRouter, no_sleep: list[float]) -> None:
    route = api.get(DOWNLOAD_URL).mock(side_effect=[httpx.Response(503), _download_response()])
    with CompanyClient(COMPANY_KEY, base_url=BASE_URL) as client:
        file = client.governance.exports.download(16)
    assert route.call_count == 2
    assert len(no_sleep) == 1
    assert file.verify() == FILE_SHA256


def test_download_errors(api: respx.MockRouter, company: CompanyClient) -> None:
    body = {"message": "Not ready.", "error": {"code": "EXPORT_NOT_READY", "message": "Not ready."}}
    api.get(DOWNLOAD_URL).mock(return_value=httpx.Response(409, json=body))
    with pytest.raises(ConflictError) as not_ready:
        company.governance.exports.download(16)
    assert not_ready.value.code == ErrorCode.EXPORT_NOT_READY

    body = {"message": "Expired.", "error": {"code": "EXPORT_EXPIRED", "message": "Expired."}}
    api.get(DOWNLOAD_URL).mock(return_value=httpx.Response(410, json=body))
    with pytest.raises(GoneError) as expired:
        company.governance.exports.download(16)
    assert expired.value.code == ErrorCode.EXPORT_EXPIRED


def test_download_does_not_log_the_content(
    api: respx.MockRouter, company: CompanyClient, caplog: pytest.LogCaptureFixture
) -> None:
    api.get(DOWNLOAD_URL).mock(return_value=_download_response())
    with caplog.at_level(logging.DEBUG, logger="empowsec"):
        company.governance.exports.download(16)
    assert "schema_version" not in caplog.text
    assert COMPANY_KEY not in caplog.text


def test_async_download(api: respx.MockRouter) -> None:
    api.get(DOWNLOAD_URL).mock(return_value=_download_response())

    async def run() -> EvidenceExportFile:
        async with AsyncCompanyClient(COMPANY_KEY, base_url=BASE_URL) as client:
            return await client.governance.exports.download(16)

    file = asyncio.run(run())
    assert file.filename == "empowsec-evidence-export-16-2026-11-30.json"
    assert file.verify() == FILE_SHA256
    assert file.json() == json.loads(FILE)


def test_verify_detects_a_changed_file() -> None:
    file = _file(content=FILE + b" ")
    with pytest.raises(ChecksumMismatchError, match="Do not use this file") as caught:
        file.verify()
    assert caught.value.expected == FILE_SHA256
    assert caught.value.actual == hashlib.sha256(FILE + b" ").hexdigest()


def test_verify_against_the_listed_checksum_too() -> None:
    file = _file()
    assert file.verify(FILE_SHA256.upper()) == FILE_SHA256
    with pytest.raises(ChecksumMismatchError) as caught:
        file.verify("0" * 64)
    assert caught.value.expected == "0" * 64


def test_verify_with_the_listed_checksum_only() -> None:
    file = _file(checksum=None)
    assert file.verify(FILE_SHA256) == FILE_SHA256
    with pytest.raises(ChecksumMismatchError, match="cannot be verified") as caught:
        file.verify()
    assert caught.value.expected is None


def test_verify_refuses_a_malformed_checksum() -> None:
    with pytest.raises(ChecksumMismatchError):
        _file(checksum="not-a-sha256").verify()


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        (
            'attachment; filename="empowsec-evidence-export-16-2026-11-30.json"',
            "empowsec-evidence-export-16-2026-11-30.json",
        ),
        ("attachment;filename=export.json; size=10", "export.json"),
        ("attachment; filename=../../etc/passwd", None),
        ('attachment; filename="C:\\\\temp\\\\x.json"', None),
        ("attachment", None),
    ],
)
def test_filename_from_content_disposition(header: str, expected: str | None) -> None:
    response = httpx.Response(200, content=FILE, headers={"Content-Disposition": header})
    assert EvidenceExportFile.from_response(16, response).filename == expected


def test_checksum_header_is_normalized() -> None:
    response = httpx.Response(200, content=FILE, headers={"X-EmpowSec-Checksum-SHA256": f" {FILE_SHA256.upper()} "})
    assert EvidenceExportFile.from_response(16, response).checksum_sha256 == FILE_SHA256
    blank = httpx.Response(200, content=FILE, headers={"X-EmpowSec-Checksum-SHA256": " "})
    assert EvidenceExportFile.from_response(16, blank).checksum_sha256 is None


# SIEM connectors ----------------------------------------------------------------------------------------


def _capture(api: respx.MockRouter, method: str, url: str, response: httpx.Response) -> list[Any]:
    bodies: list[Any] = []

    def answer(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content) if request.content else None)
        return response

    api.route(method=method, url=url).mock(side_effect=answer)
    return bodies


def test_new_address_is_sent_with_the_credential(api: respx.MockRouter, company: CompanyClient) -> None:
    bodies = _capture(api, "PATCH", CONNECTOR_URL, httpx.Response(200, json={"data": {"id": 7}}))
    company.governance.siem_connectors.update(
        7, endpoint_url="https://siem.example.com/hook/abc", authorization_header="Bearer example-token"
    )
    assert bodies == [
        {"endpoint_url": "https://siem.example.com/hook/abc", "authorization_header": "Bearer example-token"}
    ]


def test_new_address_without_the_credential_is_refused(api: respx.MockRouter, company: CompanyClient) -> None:
    message = "Enter the token again for the new address."
    body = {
        "message": message,
        "errors": {"token": [message]},
        "error": {"code": "VALIDATION_ERROR", "message": message},
    }
    api.patch(CONNECTOR_URL).mock(return_value=httpx.Response(422, json=body))
    with pytest.raises(ValidationError) as caught:
        company.governance.siem_connectors.update(
            7, endpoint_url="https://splunk2.example.com:8088/services/collector/event"
        )
    assert caught.value.errors == {"token": [message]}


def test_update_sends_none_and_filters(api: respx.MockRouter, company: CompanyClient) -> None:
    bodies = _capture(api, "PATCH", CONNECTOR_URL, httpx.Response(200, json={"data": {"id": 7}}))
    company.governance.siem_connectors.update(
        7, signing_secret=None, filters={"capabilities": ["phishing"], "severities": []}
    )
    assert bodies == [{"signing_secret": None, "filters": {"capabilities": ["phishing"], "severities": []}}]


def test_connector_limit(api: respx.MockRouter, company: CompanyClient) -> None:
    message = "Your organization already has 10 SIEM connectors, the most it can have."
    body = {"message": message, "error": {"code": "SIEM_CONNECTOR_LIMIT_REACHED", "message": message}}
    api.post(BASE_URL + "/api/v1/company/governance/siem-connectors").mock(return_value=httpx.Response(422, json=body))
    with pytest.raises(UnprocessableEntityError) as caught:
        company.governance.siem_connectors.create(name="Hook", type="webhook", endpoint_url="https://siem.example.com/")
    assert caught.value.code == ErrorCode.SIEM_CONNECTOR_LIMIT_REACHED
    assert not isinstance(caught.value, ValidationError)


def test_deliveries_without_filters(api: respx.MockRouter, company: CompanyClient) -> None:
    route = api.get(CONNECTOR_URL + "/deliveries").mock(return_value=httpx.Response(200, json={"data": []}))
    assert company.governance.siem_connectors.deliveries(7) == []
    assert route.calls.last.request.url.query == b""


# Dates ---------------------------------------------------------------------------------------------------


def test_evidence_dates_and_moments(api: respx.MockRouter, company: CompanyClient) -> None:
    route = api.get(BASE_URL + "/api/v1/company/governance/evidence").mock(
        return_value=httpx.Response(200, json={"data": []})
    )
    company.governance.evidence(from_date=dt.datetime(2026, 12, 1, 10, 0), to_date=dt.date(2026, 12, 1))
    assert dict(route.calls.last.request.url.params) == {"from": "2026-12-01T10:00:00", "to": "2026-12-01"}
    company.governance.evidence(from_date="2026-12-01T10:00:00Z", to_date="2026-12-01T23:59:59.5+02:00")
    assert dict(route.calls.last.request.url.params) == {
        "from": "2026-12-01T10:00:00Z",
        "to": "2026-12-01T23:59:59.5+02:00",
    }


def test_export_moments_in_the_body(api: respx.MockRouter, company: CompanyClient) -> None:
    bodies = _capture(
        api,
        "POST",
        BASE_URL + "/api/v1/company/governance/evidence-exports",
        httpx.Response(202, json={"data": {"id": 16}}),
    )
    company.governance.exports.create(
        from_date=dt.datetime(2026, 12, 1, 10, 0, tzinfo=dt.timezone.utc), to_date=dt.date(2026, 12, 1)
    )
    assert bodies == [{"from": "2026-12-01T10:00:00+00:00", "to": "2026-12-01"}]
