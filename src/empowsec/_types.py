"""Small shared types: the ``NOT_GIVEN`` sentinel and value aliases."""

from __future__ import annotations

import datetime as _dt
from typing import Literal, TypeVar, Union

__all__ = [
    "NOT_GIVEN",
    "DateLike",
    "DateTimeLike",
    "NotGiven",
    "Omittable",
    "SeatLimitTypeInput",
]

_T = TypeVar("_T")


class NotGiven:
    """Marks a request field that was not passed, as opposed to one passed as ``None``.

    Update calls send only the fields you pass. Passing ``None`` sends JSON ``null``, which
    clears fields such as ``phone`` or ``job_title``; leaving a field out keeps its value.
    """

    _instance: NotGiven | None = None

    def __new__(cls) -> NotGiven:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __bool__(self) -> bool:
        return False

    def __repr__(self) -> str:
        return "NOT_GIVEN"

    def __reduce__(self) -> str:
        return "NOT_GIVEN"


NOT_GIVEN = NotGiven()
"""Default of every optional request-body field."""

Omittable = Union[_T, NotGiven]
"""A request-body field that may be left out."""

DateLike = Union[_dt.date, str]
"""A calendar date: a :class:`datetime.date` or a ``YYYY-MM-DD`` string."""

DateTimeLike = Union[_dt.datetime, _dt.date, str]
"""A date or a moment: :class:`datetime.datetime`, :class:`datetime.date` or a string, either ``YYYY-MM-DD``
or ISO 8601 ``YYYY-MM-DDTHH:MM[:SS[.ffffff]]`` with ``Z`` or an offset (none means UTC). A ``datetime``
without a time zone is sent as is, so the API reads it as UTC. Other spellings answer 422."""

SeatLimitTypeInput = Literal["hard", "soft", "unlimited"]
"""How a company seat limit is enforced (the same as :data:`empowsec.models.SeatLimitType`)."""
