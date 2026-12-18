"""Retries with backoff on 429 and 5xx, honouring Retry-After."""

from __future__ import annotations

import asyncio
import datetime as dt
import email.utils

import httpx
import pytest
import respx

from conftest import BASE_URL, COMPANY_KEY, PARTNER_KEY
from empowsec import (
    APITimeoutError,
    AsyncCompanyClient,
    CompanyClient,
    InternalServerError,
    PartnerClient,
    RateLimitError,
)
from empowsec._base_client import parse_retry_after

SUMMARY = "/api/v1/reseller/seats/summary"
COMPANIES = "/api/v1/reseller/companies"
OK = httpx.Response(200, json={"data": {"total_pool": 5}})
TOO_MANY = {"message": "Too many requests.", "error": {"code": "TOO_MANY_REQUESTS", "message": "Too many requests."}}


def test_server_error_on_get_is_retried_with_backoff(api: respx.MockRouter, no_sleep: list[float]) -> None:
    route = api.get(SUMMARY).mock(side_effect=[httpx.Response(503), httpx.Response(502), OK])
    with PartnerClient(PARTNER_KEY, base_url=BASE_URL) as client:
        assert dict(client.seats.summary()) == {"total_pool": 5}
    assert route.call_count == 3
    assert len(no_sleep) == 2
    assert 0.375 <= no_sleep[0] <= 0.5
    assert 0.75 <= no_sleep[1] <= 1.0


def test_retry_after_seconds_is_honoured_for_every_method(api: respx.MockRouter, no_sleep: list[float]) -> None:
    limited = httpx.Response(429, json=TOO_MANY, headers={"Retry-After": "3"})
    created = httpx.Response(201, json={"data": {"id": 1}, "message": "Company created successfully."})
    route = api.post(COMPANIES).mock(side_effect=[limited, created])
    with PartnerClient(PARTNER_KEY, base_url=BASE_URL) as client:
        company = client.companies.create(name="A", contact_email="a@example.com", seat_limit_type="unlimited")
    assert company["id"] == 1
    assert route.call_count == 2
    assert no_sleep == [3.0]


def test_retry_after_http_date(api: respx.MockRouter, no_sleep: list[float]) -> None:
    later = dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=30)
    limited = httpx.Response(429, json=TOO_MANY, headers={"Retry-After": email.utils.format_datetime(later)})
    api.get(SUMMARY).mock(side_effect=[limited, OK])
    with PartnerClient(PARTNER_KEY, base_url=BASE_URL) as client:
        client.seats.summary()
    assert 25 <= no_sleep[0] <= 30


def test_retry_after_longer_than_max_wait_raises_at_once(api: respx.MockRouter, no_sleep: list[float]) -> None:
    route = api.get(SUMMARY).mock(return_value=httpx.Response(429, json=TOO_MANY, headers={"Retry-After": "120"}))
    with PartnerClient(PARTNER_KEY, base_url=BASE_URL, max_retry_wait=60) as client:
        with pytest.raises(RateLimitError) as caught:
            client.seats.summary()
    assert caught.value.retry_after == 120.0
    assert caught.value.code == "TOO_MANY_REQUESTS"
    assert route.call_count == 1
    assert no_sleep == []


def test_rate_limit_after_retries_are_used_up(api: respx.MockRouter, no_sleep: list[float]) -> None:
    route = api.get(SUMMARY).mock(return_value=httpx.Response(429, json=TOO_MANY, headers={"Retry-After": "1"}))
    with PartnerClient(PARTNER_KEY, base_url=BASE_URL, max_retries=3) as client:
        with pytest.raises(RateLimitError):
            client.seats.summary()
    assert route.call_count == 4
    assert no_sleep == [1.0, 1.0, 1.0]


def test_server_error_on_post_is_not_retried(api: respx.MockRouter, no_sleep: list[float]) -> None:
    route = api.post(COMPANIES).mock(return_value=httpx.Response(500, json={"message": "Server Error"}))
    with PartnerClient(PARTNER_KEY, base_url=BASE_URL) as client:
        with pytest.raises(InternalServerError):
            client.companies.create(name="A", contact_email="a@example.com", seat_limit_type="soft")
    assert route.call_count == 1
    assert no_sleep == []


def test_max_retries_zero(api: respx.MockRouter, no_sleep: list[float]) -> None:
    route = api.get(SUMMARY).mock(return_value=httpx.Response(503))
    with PartnerClient(PARTNER_KEY, base_url=BASE_URL, max_retries=0) as client:
        with pytest.raises(InternalServerError):
            client.seats.summary()
    assert route.call_count == 1


def test_connect_error_is_retried_even_for_post(api: respx.MockRouter, no_sleep: list[float]) -> None:
    created = httpx.Response(201, json={"data": {"id": 2}, "message": "ok"})
    route = api.post(COMPANIES).mock(side_effect=[httpx.ConnectError("refused"), created])
    with PartnerClient(PARTNER_KEY, base_url=BASE_URL) as client:
        client.companies.create(name="B", contact_email="b@example.com", seat_limit_type="hard", seat_limit=5)
    assert route.call_count == 2


def test_read_timeout_on_post_is_not_retried(api: respx.MockRouter, no_sleep: list[float]) -> None:
    route = api.post(COMPANIES).mock(side_effect=httpx.ReadTimeout("slow"))
    with PartnerClient(PARTNER_KEY, base_url=BASE_URL) as client:
        with pytest.raises(APITimeoutError):
            client.companies.create(name="C", contact_email="c@example.com", seat_limit_type="hard")
    assert route.call_count == 1


def test_read_timeout_on_get_is_retried(api: respx.MockRouter, no_sleep: list[float]) -> None:
    route = api.get(SUMMARY).mock(side_effect=[httpx.ReadTimeout("slow"), OK])
    with PartnerClient(PARTNER_KEY, base_url=BASE_URL) as client:
        client.seats.summary()
    assert route.call_count == 2


def test_backoff_is_capped(no_sleep: list[float]) -> None:
    client = CompanyClient(COMPANY_KEY, base_url=BASE_URL, max_retry_wait=5)
    delays = [client._transport._backoff(attempt) for attempt in range(10)]
    client.close()
    assert all(0 < delay <= 5 for delay in delays)
    assert delays[-1] == pytest.approx(5, rel=0.3)


def test_async_retries(api: respx.MockRouter, no_sleep: list[float]) -> None:
    limited = httpx.Response(429, json=TOO_MANY, headers={"Retry-After": "2"})
    report = httpx.Response(200, json={"data": {"summary": {"total_users": 3}}})
    route = api.get("/api/v1/company/reports/risk-scores").mock(
        side_effect=[httpx.ConnectError("down"), limited, httpx.Response(504), report]
    )

    async def run() -> object:
        async with AsyncCompanyClient(COMPANY_KEY, base_url=BASE_URL, max_retries=3) as client:
            return await client.reports.risk_scores()

    assert asyncio.run(run()) == {"summary": {"total_users": 3}}
    assert route.call_count == 4
    assert no_sleep[1] == 2.0


def test_async_errors_after_retries(api: respx.MockRouter, no_sleep: list[float]) -> None:
    api.get("/api/v1/company/reports/risk-scores").mock(side_effect=httpx.ReadTimeout("slow"))

    async def run() -> object:
        async with AsyncCompanyClient(COMPANY_KEY, base_url=BASE_URL, max_retries=1) as client:
            return await client.reports.risk_scores()

    with pytest.raises(APITimeoutError):
        asyncio.run(run())
    assert len(no_sleep) == 1


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        (None, None),
        ("", None),
        ("abc", None),
        ("5", 5.0),
        ("-5", 0.0),
        ("2.5", 2.5),
        ("Wed, 21 Oct 2015 07:28:00 GMT", 0.0),
    ],
)
def test_parse_retry_after(header: str | None, expected: float | None) -> None:
    assert parse_retry_after(header) == expected


def test_parse_retry_after_naive_date() -> None:
    later = dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=100)
    value = later.strftime("%a, %d %b %Y %H:%M:%S")  # no zone: read as UTC
    parsed = parse_retry_after(value)
    assert parsed is not None
    assert 95 <= parsed <= 100
