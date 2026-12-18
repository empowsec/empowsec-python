"""Credentials, base URL and client settings."""

from __future__ import annotations

import pytest

from conftest import BASE_URL
from empowsec import NOT_GIVEN, AsyncCompanyClient, CompanyClient, ConfigurationError, NotGiven, PartnerClient
from empowsec._base_client import (
    ApiKeyCredentials,
    ClientCredentials,
    build_body,
    build_query,
    format_path,
    resolve_base_url,
    resolve_credentials,
)
from empowsec._operations import PARTNER_GET_COMPANY


def _resolve(**kwargs: object) -> object:
    defaults: dict[str, object] = {"api_key": None, "client_id": None, "client_secret": None, "scopes": None}
    defaults.update(kwargs)
    return resolve_credentials(**defaults)  # type: ignore[arg-type]


def test_explicit_api_key_wins_over_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMPOWSEC_API_KEY", "csk_from_env")
    credentials = _resolve(api_key="csk_explicit")
    assert isinstance(credentials, ApiKeyCredentials)
    assert credentials.authorization() == "Bearer csk_explicit"


def test_api_key_and_oauth_together_are_refused() -> None:
    with pytest.raises(ConfigurationError, match="either"):
        _resolve(api_key="csk_x", client_id="id")


def test_environment_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMPOWSEC_API_KEY", " csk_from_env ")
    credentials = _resolve()
    assert isinstance(credentials, ApiKeyCredentials)
    assert credentials.authorization() == "Bearer csk_from_env"


def test_environment_oauth(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMPOWSEC_CLIENT_ID", "client-1")
    monkeypatch.setenv("EMPOWSEC_CLIENT_SECRET", "secret-1")
    credentials = _resolve(scopes=["users:read"])
    assert isinstance(credentials, ClientCredentials)
    assert credentials.token_request_body() == {
        "grant_type": "client_credentials",
        "client_id": "client-1",
        "client_secret": "secret-1",
        "scope": "users:read",
    }


def test_explicit_client_id_with_secret_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMPOWSEC_CLIENT_SECRET", "secret-env")
    credentials = _resolve(client_id="client-explicit")
    assert isinstance(credentials, ClientCredentials)
    assert credentials.client_id == "client-explicit"
    assert credentials.token_request_body()["client_secret"] == "secret-env"


def test_api_key_in_environment_wins_over_oauth_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMPOWSEC_API_KEY", "rsk_env")
    monkeypatch.setenv("EMPOWSEC_CLIENT_ID", "client-1")
    assert isinstance(_resolve(), ApiKeyCredentials)


@pytest.mark.parametrize(
    "kwargs",
    [{}, {"api_key": ""}, {"api_key": "   "}, {"client_id": "only-id"}, {"client_secret": "only-secret"}],
)
def test_missing_credentials(kwargs: dict[str, object]) -> None:
    with pytest.raises(ConfigurationError):
        _resolve(**kwargs)


def test_missing_credentials_message_names_the_variables() -> None:
    with pytest.raises(ConfigurationError, match="EMPOWSEC_API_KEY"):
        CompanyClient()


def test_base_url_default_environment_and_trailing_slash(monkeypatch: pytest.MonkeyPatch) -> None:
    assert resolve_base_url(None) == "https://app.empowsec.com"
    monkeypatch.setenv("EMPOWSEC_BASE_URL", "https://eu.empowsec.test/")
    assert resolve_base_url(None) == "https://eu.empowsec.test"
    assert resolve_base_url("https://other.empowsec.test//") == "https://other.empowsec.test"
    client = PartnerClient("rsk_x")
    assert client.base_url == "https://eu.empowsec.test"
    client.close()


@pytest.mark.parametrize("url", ["http://localhost:8080", "http://127.0.0.1:4010", "http://[::1]:4010"])
def test_plain_http_is_allowed_for_loopback_only(url: str) -> None:
    assert resolve_base_url(url) == url


@pytest.mark.parametrize(
    "url",
    ["http://app.empowsec.com", "ftp://app.empowsec.com", "app.empowsec.com", "https://", "https://x.test/?a=1"],
)
def test_insecure_or_invalid_base_urls_are_refused(url: str) -> None:
    with pytest.raises(ConfigurationError):
        resolve_base_url(url)


def test_negative_max_retries_is_refused() -> None:
    with pytest.raises(ConfigurationError):
        CompanyClient("csk_x", base_url=BASE_URL, max_retries=-1)


def test_not_given_is_a_falsy_singleton() -> None:
    assert NotGiven() is NOT_GIVEN
    assert not NOT_GIVEN
    assert repr(NOT_GIVEN) == "NOT_GIVEN"


def test_body_drops_not_given_but_keeps_none() -> None:
    import datetime as dt

    body = build_body({"a": NOT_GIVEN, "b": None, "c": dt.date(2026, 1, 2), "d": [{"x": NOT_GIVEN, "y": 1}]})
    assert body == {"b": None, "c": "2026-01-02", "d": [{"y": 1}]}


def test_query_drops_none_and_formats_booleans() -> None:
    assert list(build_query({"a": None, "b": True, "c": False, "d": 3}).multi_items()) == [
        ("b", "true"),
        ("c", "false"),
        ("d", "3"),
    ]


def test_path_parameters_are_escaped() -> None:
    assert format_path(PARTNER_GET_COMPANY, {"company": "1/../2"}) == "/api/v1/reseller/companies/1%2F..%2F2"
    with pytest.raises(ValueError, match="path parameter"):
        format_path(PARTNER_GET_COMPANY, {"company": ".."})


def test_issue_token_without_credentials_on_an_api_key_client() -> None:
    client = CompanyClient("csk_x", base_url=BASE_URL)
    with pytest.raises(ConfigurationError, match="client_id"):
        client.oauth.issue_token()
    client.close()


def test_async_client_context_and_repr() -> None:
    import asyncio

    async def run() -> str:
        async with AsyncCompanyClient("csk_secret_value", base_url=BASE_URL) as client:
            return repr(client)

    text = asyncio.run(run())
    assert "csk_secret_value" not in text
    assert "<redacted>" in text
