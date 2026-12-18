"""API keys and OAuth client credentials (token fetch, reuse, renewal)."""

from __future__ import annotations

import asyncio
import json

import httpx
import pytest
import respx

from conftest import BASE_URL
from empowsec import (
    AsyncCompanyClient,
    AsyncPartnerClient,
    AuthenticationError,
    CompanyClient,
    EmpowSecError,
    PartnerClient,
)

PARTNER_TOKEN_URL = "/api/v1/reseller/oauth/token"
COMPANY_TOKEN_URL = "/api/v1/company/oauth/token"
PAGE = {"data": [], "meta": {"current_page": 1, "last_page": 1, "per_page": 20, "total": 0}}


def _token(value: str, expires_in: int = 86400) -> httpx.Response:
    return httpx.Response(
        200, json={"access_token": value, "token_type": "Bearer", "expires_in": expires_in, "scope": "*"}
    )


def test_oauth_token_is_fetched_once_and_reused(api: respx.MockRouter) -> None:
    token_route = api.post(PARTNER_TOKEN_URL).mock(return_value=_token("rst_first"))
    companies = api.get("/api/v1/reseller/companies").mock(return_value=httpx.Response(200, json=PAGE))
    with PartnerClient(client_id="client-1", client_secret="secret-1", base_url=BASE_URL) as client:
        client.companies.list()
        client.companies.list()
    assert token_route.call_count == 1
    token_request = token_route.calls[0].request
    assert "authorization" not in token_request.headers
    assert json.loads(token_request.content) == {
        "grant_type": "client_credentials",
        "client_id": "client-1",
        "client_secret": "secret-1",
    }
    assert all(call.request.headers["authorization"] == "Bearer rst_first" for call in companies.calls)


def test_oauth_scopes_are_requested(api: respx.MockRouter) -> None:
    token_route = api.post(COMPANY_TOKEN_URL).mock(return_value=_token("cst_scoped"))
    api.get("/api/v1/company/users").mock(return_value=httpx.Response(200, json=PAGE))
    with CompanyClient(
        client_id="c", client_secret="s", scopes=["users:read", "training:read"], base_url=BASE_URL
    ) as client:
        client.users.list()
    assert json.loads(token_route.calls[0].request.content)["scope"] == "users:read training:read"


def test_token_close_to_expiry_is_renewed(api: respx.MockRouter) -> None:
    token_route = api.post(COMPANY_TOKEN_URL).mock(side_effect=[_token("cst_a", 30), _token("cst_b", 30)])
    users = api.get("/api/v1/company/users").mock(return_value=httpx.Response(200, json=PAGE))
    with CompanyClient(client_id="c", client_secret="s", base_url=BASE_URL) as client:
        client.users.list()
        client.users.list()
    assert token_route.call_count == 2
    assert [call.request.headers["authorization"] for call in users.calls] == ["Bearer cst_a", "Bearer cst_b"]


def test_revoked_token_is_renewed_once_on_401(api: respx.MockRouter) -> None:
    token_route = api.post(COMPANY_TOKEN_URL).mock(side_effect=[_token("cst_old"), _token("cst_new")])
    unauthorized = httpx.Response(401, json={"error": {"code": "UNAUTHORIZED", "message": "Invalid or expired"}})
    users = api.get("/api/v1/company/users").mock(side_effect=[unauthorized, httpx.Response(200, json=PAGE)])
    with CompanyClient(client_id="c", client_secret="s", base_url=BASE_URL) as client:
        page = client.users.list()
    assert page.data == []
    assert token_route.call_count == 2
    assert users.calls[1].request.headers["authorization"] == "Bearer cst_new"


def test_second_401_after_renewal_raises(api: respx.MockRouter) -> None:
    api.post(COMPANY_TOKEN_URL).mock(side_effect=[_token("cst_1"), _token("cst_2")])
    unauthorized = httpx.Response(401, json={"error": {"code": "UNAUTHORIZED", "message": "Invalid or expired"}})
    users = api.get("/api/v1/company/users").mock(return_value=unauthorized)
    with CompanyClient(client_id="c", client_secret="s", base_url=BASE_URL) as client:
        with pytest.raises(AuthenticationError) as caught:
            client.users.list()
    assert caught.value.code == "UNAUTHORIZED"
    assert users.call_count == 2


def test_api_key_401_is_not_retried(api: respx.MockRouter) -> None:
    unauthorized = httpx.Response(401, json={"error": {"code": "UNAUTHORIZED", "message": "Invalid or expired"}})
    route = api.get("/api/v1/company/users").mock(return_value=unauthorized)
    with CompanyClient("csk_revoked", base_url=BASE_URL) as client:
        with pytest.raises(AuthenticationError):
            client.users.list()
    assert route.call_count == 1


def test_wrong_client_secret(api: respx.MockRouter) -> None:
    api.post(PARTNER_TOKEN_URL).mock(
        return_value=httpx.Response(
            401, json={"error": "invalid_client", "error_description": "Invalid client credentials."}
        )
    )
    with PartnerClient(client_id="c", client_secret="wrong", base_url=BASE_URL) as client:
        with pytest.raises(AuthenticationError) as caught:
            client.seats.summary()
    assert caught.value.code == "invalid_client"
    assert caught.value.message == "Invalid client credentials."
    assert caught.value.required_scopes == ()


def test_token_answer_without_token(api: respx.MockRouter) -> None:
    api.post(PARTNER_TOKEN_URL).mock(return_value=httpx.Response(200, json={"unexpected": True}))
    with PartnerClient(client_id="c", client_secret="s", base_url=BASE_URL) as client:
        with pytest.raises(EmpowSecError, match="access token"):
            client.seats.summary()


def test_issue_token_uses_the_clients_own_credentials(api: respx.MockRouter) -> None:
    route = api.post(COMPANY_TOKEN_URL).mock(return_value=_token("cst_manual"))
    with CompanyClient(client_id="c", client_secret="s", scopes=["users:read"], base_url=BASE_URL) as client:
        assert client.oauth.issue_token()["access_token"] == "cst_manual"
        client.oauth.issue_token(scopes=["reports:read"])
    assert json.loads(route.calls[0].request.content)["scope"] == "users:read"
    assert json.loads(route.calls[1].request.content) == {
        "grant_type": "client_credentials",
        "client_id": "c",
        "client_secret": "s",
        "scope": "reports:read",
    }


def test_async_oauth_flow(api: respx.MockRouter) -> None:
    token_route = api.post(PARTNER_TOKEN_URL).mock(return_value=_token("rst_async"))
    summary = {"data": {"total_pool": 1}}
    route = api.get("/api/v1/reseller/seats/summary").mock(return_value=httpx.Response(200, json=summary))

    async def run() -> None:
        async with AsyncPartnerClient(client_id="c", client_secret="s", base_url=BASE_URL) as client:
            await asyncio.gather(client.seats.summary(), client.seats.summary(), client.seats.summary())
            assert (await client.oauth.issue_token())["access_token"] == "rst_async"

    asyncio.run(run())
    assert token_route.call_count == 2  # one shared by the three concurrent calls, one explicit
    assert {call.request.headers["authorization"] for call in route.calls} == {"Bearer rst_async"}


def test_async_revoked_token_is_renewed(api: respx.MockRouter) -> None:
    api.post(COMPANY_TOKEN_URL).mock(side_effect=[_token("cst_old"), _token("cst_new")])
    unauthorized = httpx.Response(401, json={"error": {"code": "UNAUTHORIZED", "message": "Revoked"}})
    route = api.get("/api/v1/company/reports/risk-scores").mock(
        side_effect=[unauthorized, httpx.Response(200, json={"data": {"summary": {}}})]
    )

    async def run() -> object:
        async with AsyncCompanyClient(client_id="c", client_secret="s", base_url=BASE_URL) as client:
            return await client.reports.risk_scores()

    assert asyncio.run(run()) == {"summary": {}}
    assert route.calls[1].request.headers["authorization"] == "Bearer cst_new"
