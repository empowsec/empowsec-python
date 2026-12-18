"""Typed Python client for the EmpowSec Partner API and Company API.

Copyright (c) 2026 EmpowSec Corporation. MIT License.

Quick start::

    from empowsec import CompanyClient

    with CompanyClient() as client:  # reads EMPOWSEC_API_KEY
        for user in client.users.list(active=True):
            print(user["email"], user["department"])

API documentation: https://app.empowsec.com/docs
"""

from __future__ import annotations

from . import models
from ._client import AsyncCompanyClient, AsyncPartnerClient, CompanyClient, PartnerClient
from ._types import NOT_GIVEN, NotGiven
from ._version import __version__
from .downloads import EvidenceExportFile
from .errors import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    ChecksumMismatchError,
    ConfigurationError,
    ConflictError,
    EmpowSecError,
    ErrorCode,
    GoneError,
    InternalServerError,
    InvitationSentError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    UnprocessableEntityError,
    ValidationError,
)
from .pagination import AsyncPage, AsyncPaginator, SyncPage

__all__ = [
    "NOT_GIVEN",
    "APIConnectionError",
    "APIError",
    "APITimeoutError",
    "AsyncCompanyClient",
    "AsyncPage",
    "AsyncPaginator",
    "AsyncPartnerClient",
    "AuthenticationError",
    "BadRequestError",
    "ChecksumMismatchError",
    "CompanyClient",
    "ConfigurationError",
    "ConflictError",
    "EmpowSecError",
    "ErrorCode",
    "EvidenceExportFile",
    "GoneError",
    "InternalServerError",
    "InvitationSentError",
    "NotFoundError",
    "NotGiven",
    "PartnerClient",
    "PermissionDeniedError",
    "RateLimitError",
    "SyncPage",
    "UnprocessableEntityError",
    "ValidationError",
    "__version__",
    "models",
]
