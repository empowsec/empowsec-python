"""Automatic pagination of the list endpoints."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx
import pytest
import respx

from conftest import BASE_URL, COMPANY_KEY
from empowsec import AsyncCompanyClient, AsyncPage, CompanyClient, PartnerClient, SyncPage

USERS = "/api/v1/company/users"


def _page(current: int, last: int, ids: list[int], per_page: int = 2) -> dict[str, Any]:
    return {
        "data": [{"id": i, "email": f"user{i}@example.com"} for i in ids],
        "meta": {"current_page": current, "last_page": last, "per_page": per_page, "total": 5},
    }


def _paged(request: httpx.Request) -> httpx.Response:
    page = int(request.url.params.get("page", "1"))
    pages = {1: [1, 2], 2: [3, 4], 3: [5]}
    return httpx.Response(200, json=_page(page, 3, pages[page]))


def test_iterating_walks_every_page(company: CompanyClient, api: respx.MockRouter) -> None:
    route = api.get(USERS).mock(side_effect=_paged)
    page = company.users.list(per_page=2, active=True)
    assert isinstance(page, SyncPage)
    assert [user["id"] for user in page.data] == [1, 2]
    assert (page.current_page, page.last_page, page.total) == (1, 3, 5)
    assert [user["id"] for user in page] == [1, 2, 3, 4, 5]
    queries = [dict(call.request.url.params) for call in route.calls]
    assert queries[0] == {"per_page": "2", "active": "true"}
    assert queries[1] == {"per_page": "2", "active": "true", "page": "2"}
    assert queries[2] == {"per_page": "2", "active": "true", "page": "3"}
    assert repr(page) == "SyncPage(current_page=1, items=2, total=5)"


def test_page_by_page(company: CompanyClient, api: respx.MockRouter) -> None:
    api.get(USERS).mock(side_effect=_paged)
    pages = list(company.users.list(page=2).iter_pages())
    assert [p.current_page for p in pages] == [2, 3]
    assert pages[-1].has_next_page() is False
    assert pages[-1].next_page() is None
    assert len(company.users.list().to_list()) == 5


def test_empty_page_stops(company: CompanyClient, api: respx.MockRouter) -> None:
    api.get(USERS).mock(return_value=httpx.Response(200, json=_page(1, 9, [])))
    assert company.users.list().to_list() == []


def test_repeated_page_number_stops(company: CompanyClient, api: respx.MockRouter) -> None:
    route = api.get(USERS).mock(return_value=httpx.Response(200, json=_page(1, 3, [1])))
    assert [user["id"] for user in company.users.list()] == [1]
    assert route.call_count == 2


def test_missing_or_broken_meta(company: CompanyClient, api: respx.MockRouter) -> None:
    api.get(USERS).mock(return_value=httpx.Response(200, json={"data": [{"id": 1}], "meta": {"current_page": "x"}}))
    page = company.users.list()
    assert page.has_next_page() is False
    api.get(USERS).mock(return_value=httpx.Response(200, json={"unexpected": True}))
    assert company.users.list().data == []


def test_partner_users_of_one_company(api: respx.MockRouter) -> None:
    route = api.get("/api/v1/reseller/companies/101/users").mock(side_effect=_paged)
    with PartnerClient("rsk_x", base_url=BASE_URL) as client:
        assert len(list(client.companies.users.list(101, per_page=2))) == 5
    assert route.call_count == 3


def test_async_iteration_and_await(api: respx.MockRouter) -> None:
    api.get(USERS).mock(side_effect=_paged)

    async def run() -> tuple[list[int], AsyncPage[Any], list[int], list[int]]:
        async with AsyncCompanyClient(COMPANY_KEY, base_url=BASE_URL) as client:
            every = [user["id"] async for user in client.users.list(per_page=2)]
            first = await client.users.list(per_page=2)
            pages = [page.current_page async for page in first.iter_pages()]
            listed = [user["id"] for user in await first.to_list()]
            return every, first, pages, listed

    every, first, pages, listed = asyncio.run(run())
    assert every == [1, 2, 3, 4, 5]
    assert isinstance(first, AsyncPage)
    assert (first.current_page, first.last_page, first.total) == (1, 3, 5)
    assert pages == [1, 2, 3]
    assert listed == [1, 2, 3, 4, 5]
    assert repr(first) == "AsyncPage(current_page=1, items=2, total=5)"


def test_async_last_page(api: respx.MockRouter) -> None:
    api.get(USERS).mock(return_value=httpx.Response(200, json=_page(3, 3, [5])))

    async def run() -> object:
        async with AsyncCompanyClient(COMPANY_KEY, base_url=BASE_URL) as client:
            page = await client.users.list(page=3)
            return await page.next_page()

    assert asyncio.run(run()) is None


@pytest.mark.parametrize("current", [1, 2])
def test_has_next_page(current: int) -> None:
    def fetch(page: int) -> SyncPage[int]:
        raise AssertionError("not fetched")

    page = SyncPage([1], {"current_page": current, "last_page": 2, "per_page": 1, "total": 2}, fetch)
    assert page.has_next_page() is (current == 1)
