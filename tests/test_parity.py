"""The client against the OpenAPI description: every operation implemented, called and tested."""

from __future__ import annotations

import inspect
from collections import Counter
from typing import Any

from conftest import BASE_URL
from empowsec import AsyncCompanyClient, AsyncPartnerClient, CompanyClient, PartnerClient
from empowsec._operations import OPERATIONS
from empowsec.resources._base import AsyncResource, SyncResource
from operation_cases import CASES
from spec_helpers import load_spec, operations


def _public_methods(obj: Any, prefix: str = "") -> set[str]:
    """Dotted paths of every public method reachable from a client through its resources."""
    found: set[str] = set()
    for name, value in vars(obj).items():
        if name.startswith("_"):
            continue
        if isinstance(value, (SyncResource, AsyncResource)):
            found |= _public_methods(value, f"{prefix}{name}.")
    for name, _member in inspect.getmembers(type(obj), inspect.isfunction):
        if not name.startswith("_") and isinstance(obj, (SyncResource, AsyncResource)):
            found.add(prefix + name)
    return found


def test_spec_is_openapi_31_with_mit_licence() -> None:
    spec = load_spec()
    assert spec["openapi"].startswith("3.1")
    assert spec["info"]["license"]["identifier"] == "MIT"
    assert spec["info"]["contact"]["name"] == "EmpowSec Corporation"


def test_every_spec_operation_is_in_the_registry() -> None:
    spec_ops = operations()
    assert set(OPERATIONS) == set(spec_ops), "operationIds differ between the spec and _operations.py"
    for operation_id, spec_operation in spec_ops.items():
        operation = OPERATIONS[operation_id]
        assert operation.method == spec_operation.method, operation_id
        assert operation.path == spec_operation.path, operation_id
        assert frozenset(operation.scopes) == spec_operation.scopes, operation_id


def test_every_operation_is_tested_exactly_once() -> None:
    counts = Counter(case.operation_id for case in CASES)
    assert set(counts) == set(operations())
    assert [operation_id for operation_id, count in counts.items() if count > 1] == []


def test_every_public_method_is_tested() -> None:
    partner = PartnerClient("rsk_x", base_url=BASE_URL)
    company = CompanyClient("csk_x", base_url=BASE_URL)
    tested = {(case.api, case.method) for case in CASES}
    methods = {("partner", path) for path in _public_methods(partner)} | {
        ("company", path) for path in _public_methods(company)
    }
    assert methods == tested
    partner.close()
    company.close()


def test_async_clients_mirror_sync_clients() -> None:
    pairs = [
        (PartnerClient("rsk_x", base_url=BASE_URL), AsyncPartnerClient("rsk_x", base_url=BASE_URL)),
        (CompanyClient("csk_x", base_url=BASE_URL), AsyncCompanyClient("csk_x", base_url=BASE_URL)),
    ]
    for sync_client, async_client in pairs:
        sync_methods = _public_methods(sync_client)
        assert sync_methods == _public_methods(async_client)
        for path in sync_methods:
            sync_method = _resolve(sync_client, path)
            async_method = _resolve(async_client, path)
            sync_parameters = inspect.signature(sync_method).parameters
            assert sync_parameters == inspect.signature(async_method).parameters, path
        sync_client.close()


def _resolve(obj: Any, path: str) -> Any:
    for part in path.split("."):
        obj = getattr(obj, part)
    return obj
