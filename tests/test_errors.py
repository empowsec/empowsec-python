"""Error answers become typed exceptions with the API's code, details and field errors."""

from __future__ import annotations

import asyncio
from functools import reduce
from typing import Any

import httpx
import pytest
import respx

from conftest import BASE_URL, COMPANY_KEY, PARTNER_KEY
from empowsec import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    AsyncCompanyClient,
    AuthenticationError,
    BadRequestError,
    CompanyClient,
    ConflictError,
    ErrorCode,
    GoneError,
    InternalServerError,
    InvitationSentError,
    NotFoundError,
    PartnerClient,
    PermissionDeniedError,
    RateLimitError,
    UnprocessableEntityError,
    ValidationError,
)
from operation_cases import CASES
from spec_helpers import error_examples, operations

CASES_BY_ID = {case.operation_id: case for case in CASES}
STATUS_CLASSES: dict[int, type[APIError]] = {
    401: AuthenticationError,
    403: PermissionDeniedError,
    404: NotFoundError,
    409: ConflictError,
    410: GoneError,
    422: UnprocessableEntityError,
    429: RateLimitError,
}
EXAMPLES = error_examples()


def _call(operation_id: str, max_retries: int = 0) -> Any:
    case = CASES_BY_ID[operation_id]
    client_class: type[Any] = PartnerClient if case.api == "partner" else CompanyClient
    key = PARTNER_KEY if case.api == "partner" else COMPANY_KEY
    with client_class(key, base_url=BASE_URL, max_retries=max_retries) as client:
        method = reduce(getattr, case.method.split("."), client)
        return method(*case.args, **case.kwargs)


def _mock(api: respx.MockRouter, operation_id: str, response: httpx.Response) -> respx.Route:
    spec_operation = operations()[operation_id]
    path = spec_operation.path.format(**CASES_BY_ID[operation_id].path)
    return api.route(method=spec_operation.method, url=BASE_URL + path).mock(return_value=response)


@pytest.mark.parametrize(
    ("operation_id", "status", "body"),
    EXAMPLES,
    ids=[f"{operation_id}-{status}-{index}" for index, (operation_id, status, _) in enumerate(EXAMPLES)],
)
def test_documented_error_examples(api: respx.MockRouter, operation_id: str, status: int, body: Any) -> None:
    _mock(api, operation_id, httpx.Response(status, json=body, headers={"Retry-After": "1"}))
    with pytest.raises(STATUS_CLASSES[status]) as caught:
        _call(operation_id)
    error = caught.value
    assert error.status_code == status
    expected_code = body["error"] if isinstance(body["error"], str) else body["error"]["code"]
    assert error.code == expected_code
    assert error.message
    assert set(error.required_scopes) == operations()[operation_id].scopes
    if body.get("errors"):
        assert error.errors == body["errors"]
    if isinstance(body["error"], dict) and body["error"].get("details") and expected_code != "VALIDATION_ERROR":
        assert error.details == body["error"]["details"]


def test_partner_validation_error_fields(api: respx.MockRouter) -> None:
    body = {
        "message": "The seat limit type field is required.",
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "The given data was invalid.",
            "details": {"seat_limit_type": ["The seat limit type field is required."]},
        },
    }
    _mock(api, "partnerCreateCompany", httpx.Response(422, json=body))
    with pytest.raises(ValidationError) as caught:
        _call("partnerCreateCompany")
    assert caught.value.message == "The seat limit type field is required."
    assert caught.value.errors == {"seat_limit_type": ["The seat limit type field is required."]}
    assert "seat_limit_type: The seat limit type field is required." in str(caught.value)


def test_company_validation_error_fields(api: respx.MockRouter) -> None:
    body = {
        "message": "The email field must be a valid email address.",
        "errors": {"email": ["The email field must be a valid email address."]},
        "error": {"code": "VALIDATION_ERROR", "message": "The email field must be a valid email address."},
    }
    _mock(api, "companyCreateUser", httpx.Response(422, json=body))
    with pytest.raises(ValidationError) as caught:
        _call("companyCreateUser")
    assert caught.value.errors == {"email": ["The email field must be a valid email address."]}


def test_invitation_sent(api: respx.MockRouter) -> None:
    invitation = {"email": "jane.doe@acme.example.com", "expires_at": "2026-12-24T10:00:00+00:00", "mailed": True}
    body = {
        "message": "Invitation sent.",
        "errors": {"email": ["Invitation sent."]},
        "error": {"code": "INVITATION_SENT", "message": "Invitation sent."},
        "status": "invitation_sent",
        "invitation": invitation,
    }
    _mock(api, "partnerCreateUser", httpx.Response(422, json=body))
    with pytest.raises(InvitationSentError) as caught:
        _call("partnerCreateUser")
    assert caught.value.code == ErrorCode.INVITATION_SENT
    assert caught.value.invitation == invitation


def test_invitation_without_details() -> None:
    error = InvitationSentError("x", status_code=422, body="not json")
    assert error.invitation is None


def test_bulk_create_returns_the_rows_when_none_was_created(api: respx.MockRouter) -> None:
    result = {
        "created": 0,
        "invited": 0,
        "failed": 1,
        "users": [{"email": "a@example.com", "status": "failed", "code": "PARTNER_TEAM_ACCOUNT", "reason": "No"}],
    }
    _mock(api, "companyBulkCreateUsers", httpx.Response(422, json={"data": result}))
    assert _call("companyBulkCreateUsers") == result


def test_bulk_create_returns_the_rows_async(api: respx.MockRouter) -> None:
    result = {"created": 0, "invited": 0, "failed": 0, "users": [{"email": "a@example.com", "status": "skipped"}]}
    _mock(api, "companyBulkCreateUsers", httpx.Response(422, json={"data": result}))

    async def run() -> Any:
        async with AsyncCompanyClient(COMPANY_KEY, base_url=BASE_URL) as client:
            return await client.users.bulk_create([{"name": "A", "email": "a@example.com"}])

    assert asyncio.run(run()) == result


def test_bulk_create_refused_as_a_whole(api: respx.MockRouter) -> None:
    body = {
        "message": "Your organization has reached its user limit.",
        "error": {
            "code": "SEAT_LIMIT_REACHED",
            "message": "Your organization has reached its user limit.",
            "details": {"seat_limit_type": "hard", "requested": 2},
        },
    }
    _mock(api, "companyBulkCreateUsers", httpx.Response(422, json=body))
    with pytest.raises(UnprocessableEntityError) as caught:
        _call("companyBulkCreateUsers")
    assert caught.value.code == ErrorCode.SEAT_LIMIT_REACHED
    assert caught.value.details["requested"] == 2


def test_bulk_create_refused_as_a_whole_async(api: respx.MockRouter) -> None:
    body = {"error": {"code": "SSO_DOMAIN_CLAIMED", "message": "Claimed", "details": {"blocked_emails": []}}}
    _mock(api, "companyBulkCreateUsers", httpx.Response(422, json=body))

    async def run() -> Any:
        async with AsyncCompanyClient(COMPANY_KEY, base_url=BASE_URL) as client:
            return await client.users.bulk_create([{"name": "A", "email": "a@example.com"}])

    with pytest.raises(UnprocessableEntityError, match="SSO_DOMAIN_CLAIMED"):
        asyncio.run(run())


@pytest.mark.parametrize("count", [0, 101])
def test_bulk_create_size_is_checked_before_sending(company: CompanyClient, count: int) -> None:
    rows = [{"name": f"User {n}", "email": f"user{n}@example.com"} for n in range(count)]
    with pytest.raises(ValueError, match="1 to 100"):
        company.users.bulk_create(rows)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("status", "error_class"),
    [(400, BadRequestError), (409, ConflictError), (418, APIError), (302, APIError)],
)
def test_other_statuses(api: respx.MockRouter, status: int, error_class: type[APIError]) -> None:
    _mock(api, "partnerGetSeatSummary", httpx.Response(status, json={"message": "Nope"}))
    with pytest.raises(error_class) as caught:
        _call("partnerGetSeatSummary")
    assert caught.value.message == "Nope"
    assert caught.value.code is None


def test_request_id_and_text_body(api: respx.MockRouter) -> None:
    _mock(
        api,
        "partnerGetSeatSummary",
        httpx.Response(502, text="<html>Bad gateway</html>", headers={"X-Request-Id": "req-123"}),
    )
    with pytest.raises(InternalServerError) as caught:
        _call("partnerGetSeatSummary")
    error = caught.value
    assert error.request_id == "req-123"
    assert error.message == "<html>Bad gateway</html>"
    assert str(error) == "502: <html>Bad gateway</html> [request id req-123]"
    assert "req-123" in repr(error)
    assert error.method == "GET"
    assert error.url == BASE_URL + "/api/v1/reseller/seats/summary"


def test_empty_error_body_uses_the_reason_phrase(api: respx.MockRouter) -> None:
    _mock(api, "partnerGetSeatSummary", httpx.Response(404))
    with pytest.raises(NotFoundError, match="Not Found"):
        _call("partnerGetSeatSummary")


def test_success_without_json_body(api: respx.MockRouter) -> None:
    _mock(api, "partnerGetSeatSummary", httpx.Response(200, text="not json"))
    with pytest.raises(APIError, match="not JSON"):
        _call("partnerGetSeatSummary")


def test_empty_success_body(api: respx.MockRouter) -> None:
    _mock(api, "partnerDeleteCompany", httpx.Response(204))
    assert _call("partnerDeleteCompany") == ""


def test_connection_error(api: respx.MockRouter) -> None:
    _mock(api, "partnerGetSeatSummary", httpx.Response(200)).side_effect = httpx.ConnectError("refused")
    with pytest.raises(APIConnectionError, match="Could not reach") as caught:
        _call("partnerGetSeatSummary")
    assert caught.value.request is not None


def test_timeout_error(api: respx.MockRouter) -> None:
    _mock(api, "partnerGetSeatSummary", httpx.Response(200)).side_effect = httpx.ReadTimeout("slow")
    with pytest.raises(APITimeoutError, match="timed out"):
        _call("partnerGetSeatSummary")


def test_connection_error_without_request() -> None:
    from empowsec._base_client import BaseTransport

    error = BaseTransport._connection_error(httpx.ConnectError("refused"))
    assert error.request is None
