"""Secrets never reach logs or reprs; redirects are not followed."""

from __future__ import annotations

import logging

import httpx
import pytest
import respx

from conftest import BASE_URL
from empowsec import APIError, CompanyClient, PartnerClient
from empowsec._base_client import ApiKeyCredentials, ClientCredentials, redact_headers

SECRET_KEY = "csk_live_DO_NOT_LOG_0123456789"
CLIENT_SECRET = "secret-DO-NOT-LOG-9876"
ACCESS_TOKEN = "rst_TOKEN_DO_NOT_LOG_5555"
PAGE = {"data": [], "meta": {"current_page": 1, "last_page": 1, "per_page": 20, "total": 0}}


def test_debug_logs_carry_no_credentials(api: respx.MockRouter, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, logger="empowsec")
    api.get("/api/v1/company/users").mock(return_value=httpx.Response(200, json=PAGE, headers={"X-Request-Id": "r1"}))
    api.post("/api/v1/reseller/oauth/token").mock(
        return_value=httpx.Response(200, json={"access_token": ACCESS_TOKEN, "expires_in": 86400})
    )
    api.get("/api/v1/reseller/companies").mock(return_value=httpx.Response(200, json=PAGE))
    with CompanyClient(SECRET_KEY, base_url=BASE_URL) as company:
        company.users.list(search="jane.doe@example.com")
    with PartnerClient(client_id="client-1", client_secret=CLIENT_SECRET, base_url=BASE_URL) as partner:
        partner.companies.list()
    text = caplog.text
    assert "HTTP GET" in text
    assert "<redacted>" in text
    assert "request_id=r1" in text
    for secret in (SECRET_KEY, CLIENT_SECRET, ACCESS_TOKEN, "jane.doe@example.com"):
        assert secret not in text


def test_reprs_carry_no_credentials() -> None:
    texts = [
        repr(CompanyClient(SECRET_KEY, base_url=BASE_URL)),
        repr(PartnerClient(client_id="client-1", client_secret=CLIENT_SECRET, base_url=BASE_URL)),
        repr(ApiKeyCredentials(SECRET_KEY)),
        repr(ClientCredentials("client-1", CLIENT_SECRET)),
    ]
    for text in texts:
        assert SECRET_KEY not in text
        assert CLIENT_SECRET not in text
        assert "<redacted>" in text


def test_redact_headers() -> None:
    redacted = redact_headers({"Authorization": "Bearer x", "X-API-Key": "y", "Cookie": "z", "Accept": "a"})
    assert redacted == {"Authorization": "<redacted>", "X-API-Key": "<redacted>", "Cookie": "<redacted>", "Accept": "a"}


def test_redirects_are_not_followed(api: respx.MockRouter) -> None:
    api.get("/api/v1/company/users").mock(
        return_value=httpx.Response(302, headers={"Location": "https://elsewhere.example.com/"})
    )
    with CompanyClient(SECRET_KEY, base_url=BASE_URL) as client:
        with pytest.raises(APIError) as caught:
            client.users.list()
    assert caught.value.status_code == 302
    assert len(api.calls) == 1


def test_own_http_client_is_not_closed(api: respx.MockRouter) -> None:
    api.get("/api/v1/company/users").mock(return_value=httpx.Response(200, json=PAGE))
    http = httpx.Client()
    with CompanyClient(SECRET_KEY, base_url=BASE_URL, http_client=http, default_headers={"X-Team": "it"}) as client:
        client.users.list()
    assert not http.is_closed
    assert api.calls[0].request.headers["x-team"] == "it"
    http.close()


def test_tls_verification_is_on_by_default() -> None:
    client = CompanyClient(SECRET_KEY, base_url=BASE_URL)
    transport = client._transport._http._transport
    pool = getattr(transport, "_pool", None)
    ssl_context = getattr(pool, "_ssl_context", None)
    if ssl_context is not None:
        import ssl

        assert ssl_context.verify_mode == ssl.CERT_REQUIRED
        assert ssl_context.check_hostname is True
    client.close()
