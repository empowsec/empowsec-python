"""Pages of list endpoints, with automatic pagination.

Iterating a page yields its items and then the items of every following page, fetching them as
needed. ``page.data`` holds only the items of that one page.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Generator, Iterator
from typing import Any, Callable, Generic, Optional, TypeVar

from .models import PaginationMeta

__all__ = ["AsyncPage", "AsyncPaginator", "SyncPage"]

T = TypeVar("T")


def _has_next(meta: PaginationMeta) -> bool:
    try:
        return int(meta["current_page"]) < int(meta["last_page"])
    except (KeyError, TypeError, ValueError):
        return False


class SyncPage(Generic[T]):
    """One page of a list endpoint.

    Example::

        page = client.companies.list(per_page=100)
        print(page.total)          # items across all pages
        for company in page:       # every company, page after page
            print(company["name"])
    """

    def __init__(self, data: list[T], meta: PaginationMeta, fetch: Callable[[int], SyncPage[T]]) -> None:
        self.data = data
        self.meta = meta
        self._fetch = fetch

    @property
    def current_page(self) -> int:
        return int(self.meta["current_page"])

    @property
    def last_page(self) -> int:
        return int(self.meta["last_page"])

    @property
    def total(self) -> int:
        return int(self.meta["total"])

    def has_next_page(self) -> bool:
        return _has_next(self.meta) and bool(self.data)

    def next_page(self) -> Optional[SyncPage[T]]:
        """The following page, or ``None`` on the last page."""
        if not self.has_next_page():
            return None
        return self._fetch(self.current_page + 1)

    def iter_pages(self) -> Iterator[SyncPage[T]]:
        """This page and every following page."""
        page: Optional[SyncPage[T]] = self
        seen: set[int] = set()
        while page is not None and page.current_page not in seen:
            seen.add(page.current_page)
            yield page
            page = page.next_page()

    def __iter__(self) -> Iterator[T]:
        for page in self.iter_pages():
            yield from page.data

    def to_list(self) -> list[T]:
        """Every item of this and the following pages."""
        return list(self)

    def __repr__(self) -> str:
        meta = self.meta
        return f"SyncPage(current_page={meta.get('current_page')}, items={len(self.data)}, total={meta.get('total')})"


class AsyncPage(Generic[T]):
    """One page of a list endpoint of an async client. ``async for`` iterates every following page too."""

    def __init__(self, data: list[T], meta: PaginationMeta, fetch: Callable[[int], Awaitable[AsyncPage[T]]]) -> None:
        self.data = data
        self.meta = meta
        self._fetch = fetch

    @property
    def current_page(self) -> int:
        return int(self.meta["current_page"])

    @property
    def last_page(self) -> int:
        return int(self.meta["last_page"])

    @property
    def total(self) -> int:
        return int(self.meta["total"])

    def has_next_page(self) -> bool:
        return _has_next(self.meta) and bool(self.data)

    async def next_page(self) -> Optional[AsyncPage[T]]:
        if not self.has_next_page():
            return None
        return await self._fetch(self.current_page + 1)

    async def iter_pages(self) -> AsyncIterator[AsyncPage[T]]:
        page: Optional[AsyncPage[T]] = self
        seen: set[int] = set()
        while page is not None and page.current_page not in seen:
            seen.add(page.current_page)
            yield page
            page = await page.next_page()

    async def __aiter__(self) -> AsyncIterator[T]:
        async for page in self.iter_pages():
            for item in page.data:
                yield item

    async def to_list(self) -> list[T]:
        return [item async for item in self]

    def __repr__(self) -> str:
        meta = self.meta
        return f"AsyncPage(current_page={meta.get('current_page')}, items={len(self.data)}, total={meta.get('total')})"


class AsyncPaginator(Generic[T]):
    """What async ``list()`` calls return: ``await`` it for the first page, or ``async for`` over it
    for every item of every page.

    Example::

        async for user in client.users.list(department="Finance"):
            print(user["email"])

        first_page = await client.users.list(per_page=50)
    """

    def __init__(self, fetch: Callable[[int | None], Awaitable[AsyncPage[T]]], first_page: int | None) -> None:
        self._fetch = fetch
        self._first_page = first_page

    def __await__(self) -> Generator[Any, None, AsyncPage[T]]:
        return self._fetch(self._first_page).__await__()

    async def __aiter__(self) -> AsyncIterator[T]:
        page = await self._fetch(self._first_page)
        async for item in page:
            yield item
