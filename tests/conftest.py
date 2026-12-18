"""Shared fixtures. Every test runs offline: respx answers all requests and refuses unmocked ones."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
import respx

from empowsec import CompanyClient, PartnerClient

BASE_URL = "https://api.empowsec.test"
PARTNER_KEY = "rsk_test_EXAMPLEpartnerKEY0000000000000000"
COMPANY_KEY = "csk_test_EXAMPLEcompanyKEY0000000000000000"


@pytest.fixture(autouse=True)
def _clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("EMPOWSEC_API_KEY", "EMPOWSEC_CLIENT_ID", "EMPOWSEC_CLIENT_SECRET", "EMPOWSEC_BASE_URL"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def api() -> Iterator[respx.MockRouter]:
    with respx.mock(base_url=BASE_URL, assert_all_called=False, assert_all_mocked=True) as router:
        yield router


@pytest.fixture
def partner(api: respx.MockRouter) -> Iterator[PartnerClient]:
    with PartnerClient(PARTNER_KEY, base_url=BASE_URL) as client:
        yield client


@pytest.fixture
def company(api: respx.MockRouter) -> Iterator[CompanyClient]:
    with CompanyClient(COMPANY_KEY, base_url=BASE_URL) as client:
        yield client


@pytest.fixture
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Record retry waits instead of sleeping."""
    waits: list[float] = []

    async def fake_async_sleep(delay: float) -> None:
        waits.append(delay)

    monkeypatch.setattr("time.sleep", waits.append)
    monkeypatch.setattr("asyncio.sleep", fake_async_sleep)
    return waits
