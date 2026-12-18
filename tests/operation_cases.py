"""One case per API operation: the client call, the request it must send and what it returns.

Request bodies are compared with the request examples of the spec; answers are the spec's success
examples. ``test_parity.py`` checks that this table covers every operation and every public method.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Any, Literal, Optional

from spec_helpers import request_example

Result = Literal["data", "page", "message", "raw", "none", "file"]
"""What the method returns: ``data`` of the answer, a page, its ``message``, the whole body, ``None``
(204 No Content) or a downloaded file."""


@dataclass(frozen=True)
class Case:
    operation_id: str
    api: Literal["partner", "company"]
    method: str
    """Attribute path on the client, for example ``companies.users.create``."""
    args: tuple[Any, ...] = ()
    kwargs: dict[str, Any] = field(default_factory=dict)
    path: dict[str, Any] = field(default_factory=dict)
    query: dict[str, str] = field(default_factory=dict)
    body: Optional[dict[str, Any]] = None
    """The JSON body the request must carry; ``None`` = no body. Defaults to the spec's request example."""
    result: Result = "data"
    use_spec_body: bool = False

    def expected_body(self) -> Optional[dict[str, Any]]:
        if self.use_spec_body:
            example: dict[str, Any] = request_example(self.operation_id)
            return example
        return self.body


CASES: list[Case] = [
    # Partner API -----------------------------------------------------------------------------------------
    Case(
        "partnerIssueToken",
        "partner",
        "oauth.issue_token",
        kwargs={"client_id": "9b3c1f52-5d0e-4c43-9a51-0c2f0e7a1d11", "client_secret": "EXAMPLE-client-secret"},
        use_spec_body=True,
        result="raw",
    ),
    Case(
        "partnerListCompanies",
        "partner",
        "companies.list",
        kwargs={"search": "Acme", "status": "active", "per_page": 20},
        query={"search": "Acme", "status": "active", "per_page": "20"},
        result="page",
    ),
    Case(
        "partnerCreateCompany",
        "partner",
        "companies.create",
        kwargs={
            "name": "Acme Corp",
            "contact_email": "it-admin@acme.example.com",
            "phone": "+1 555 0100",
            "website": "https://acme.example.com",
            "industry": "Manufacturing",
            "seat_limit": 100,
            "seat_limit_type": "hard",
        },
        use_spec_body=True,
    ),
    Case("partnerGetCompany", "partner", "companies.get", args=(101,), path={"company": 101}),
    Case(
        "partnerUpdateCompany",
        "partner",
        "companies.update",
        args=(101,),
        kwargs={"name": "Acme Corporation", "seat_limit": 120},
        path={"company": 101},
        use_spec_body=True,
    ),
    Case(
        "partnerPatchCompany",
        "partner",
        "companies.patch",
        args=(101,),
        kwargs={"seat_limit": 120},
        path={"company": 101},
        use_spec_body=True,
    ),
    Case("partnerDeleteCompany", "partner", "companies.delete", args=(101,), path={"company": 101}, result="message"),
    Case(
        "partnerSuspendCompany",
        "partner",
        "companies.suspend",
        args=(101,),
        kwargs={"reason": "Contract on hold until the renewal is signed."},
        path={"company": 101},
        use_spec_body=True,
    ),
    Case("partnerUnsuspendCompany", "partner", "companies.unsuspend", args=(101,), path={"company": 101}),
    Case("partnerGetSeatSummary", "partner", "seats.summary"),
    Case("partnerGetCompanySeats", "partner", "companies.seats.get", args=(101,), path={"company": 101}),
    Case(
        "partnerUpdateCompanySeats",
        "partner",
        "companies.seats.update",
        args=(101,),
        kwargs={"seat_limit": 150, "seat_limit_type": "hard"},
        path={"company": 101},
        use_spec_body=True,
    ),
    Case("partnerSyncCompanySeats", "partner", "companies.seats.sync", args=(101,), path={"company": 101}),
    Case(
        "partnerListUsers",
        "partner",
        "companies.users.list",
        args=(101,),
        kwargs={"search": "jane", "role": "End User", "active": True, "page": 1},
        path={"company": 101},
        query={"search": "jane", "role": "End User", "active": "true", "page": "1"},
        result="page",
    ),
    Case(
        "partnerCreateUser",
        "partner",
        "companies.users.create",
        args=(101,),
        kwargs={
            "name": "Jane Doe",
            "email": "jane.doe@acme.example.com",
            "password": "Example-Passw0rd",
            "role": "End User",
            "job_title": "Analyst",
            "department": "Finance",
            "is_active": True,
        },
        path={"company": 101},
        use_spec_body=True,
    ),
    Case("partnerGetUser", "partner", "companies.users.get", args=(101, 5501), path={"company": 101, "user": 5501}),
    Case(
        "partnerUpdateUser",
        "partner",
        "companies.users.update",
        args=(101, 5501),
        kwargs={"job_title": "Senior Analyst", "department": "Finance"},
        path={"company": 101, "user": 5501},
        use_spec_body=True,
    ),
    Case(
        "partnerPatchUser",
        "partner",
        "companies.users.patch",
        args=(101, 5501),
        kwargs={"job_title": "Senior Analyst"},
        path={"company": 101, "user": 5501},
        use_spec_body=True,
    ),
    Case(
        "partnerRemoveUser",
        "partner",
        "companies.users.remove",
        args=(101, 5501),
        path={"company": 101, "user": 5501},
        result="message",
    ),
    Case("partnerUsageReport", "partner", "reports.usage"),
    Case(
        "partnerTrainingReport",
        "partner",
        "reports.training",
        kwargs={"start_date": dt.date(2026, 9, 1), "end_date": "2026-11-30"},
        query={"start_date": "2026-09-01", "end_date": "2026-11-30"},
    ),
    Case(
        "partnerPhishingReport",
        "partner",
        "reports.phishing",
        kwargs={"start_date": "2026-09-01"},
        query={"start_date": "2026-09-01"},
    ),
    Case(
        "partnerSmsReport",
        "partner",
        "reports.sms",
        kwargs={"end_date": dt.date(2026, 11, 30)},
        query={"end_date": "2026-11-30"},
    ),
    Case("partnerVoiceReport", "partner", "reports.voice"),
    Case(
        "partnerListDeadAccounts",
        "partner",
        "dead_accounts.list",
        kwargs={"company_id": 101, "status": "inactive", "email": "acme.example.com", "per_page": 20},
        query={"company_id": "101", "status": "inactive", "email": "acme.example.com", "per_page": "20"},
        result="page",
    ),
    Case("partnerGetDeadAccount", "partner", "dead_accounts.get", args=(42,), path={"lifecycle": 42}),
    Case("partnerDismissDeadAccount", "partner", "dead_accounts.dismiss", args=(42,), path={"lifecycle": 42}),
    Case("partnerReactivateDeadAccount", "partner", "dead_accounts.reactivate", args=(42,), path={"lifecycle": 42}),
    Case("partnerRemoveDeadAccountNow", "partner", "dead_accounts.remove_now", args=(42,), path={"lifecycle": 42}),
    # Company API -----------------------------------------------------------------------------------------
    Case(
        "companyIssueToken",
        "company",
        "oauth.issue_token",
        kwargs={
            "client_id": "4f6d2a10-8c3b-4e71-b0a2-6d9e5c1f7a22",
            "client_secret": "EXAMPLE-client-secret",
            "scopes": ["users:read", "training:read"],
        },
        use_spec_body=True,
        result="raw",
    ),
    Case(
        "companyListUsers",
        "company",
        "users.list",
        kwargs={"search": "jane", "role": "End User", "department": "Finance", "active": False, "per_page": 50},
        query={"search": "jane", "role": "End User", "department": "Finance", "active": "false", "per_page": "50"},
        result="page",
    ),
    Case(
        "companyCreateUser",
        "company",
        "users.create",
        kwargs={
            "name": "Jane Doe",
            "email": "jane.doe@acme.example.com",
            "role": "End User",
            "job_title": "Analyst",
            "department": "Finance",
            "office_location": "Berlin",
            "send_invite": True,
        },
        use_spec_body=True,
    ),
    Case(
        "companyBulkCreateUsers",
        "company",
        "users.bulk_create",
        args=(
            [
                {"name": "Jane Doe", "email": "jane.doe@acme.example.com", "role": "End User", "department": "Finance"},
                {
                    "name": "John Roe",
                    "email": "john.roe@acme.example.com",
                    "department": "Sales",
                    "office_location": "Berlin",
                },
            ],
        ),
        kwargs={"send_invite": True},
        use_spec_body=True,
    ),
    Case(
        "companyGetUser",
        "company",
        "users.get",
        args=(42,),
        kwargs={"include_summary": False},
        path={"user": 42},
        query={"include_summary": "false"},
    ),
    Case(
        "companyUpdateUser",
        "company",
        "users.update",
        args=(42,),
        kwargs={"job_title": "Senior Analyst", "department": "Finance", "office_location": "Munich"},
        path={"user": 42},
        use_spec_body=True,
    ),
    Case("companyRemoveUser", "company", "users.remove", args=(42,), path={"user": 42}, result="message"),
    Case("companyGetUserTraining", "company", "users.training", args=(42,), path={"user": 42}),
    Case(
        "companyTrainingReport",
        "company",
        "reports.training",
        kwargs={"start_date": "2026-09-01", "end_date": dt.date(2026, 11, 30)},
        query={"start_date": "2026-09-01", "end_date": "2026-11-30"},
    ),
    Case("companyGetUserPhishing", "company", "users.phishing", args=(42,), path={"user": 42}),
    Case(
        "companyPhishingReport",
        "company",
        "reports.phishing",
        kwargs={"start_date": dt.date(2026, 9, 1)},
        query={"start_date": "2026-09-01"},
    ),
    Case("companySmsReport", "company", "reports.sms"),
    Case(
        "companyVoiceReport",
        "company",
        "reports.voice",
        kwargs={"start_date": "2026-09-01", "end_date": "2026-11-30"},
        query={"start_date": "2026-09-01", "end_date": "2026-11-30"},
    ),
    Case("companyRiskScores", "company", "reports.risk_scores"),
    Case(
        "companyGovernanceReport",
        "company",
        "reports.governance",
        kwargs={"from_date": "2026-11-01", "to_date": dt.date(2026, 11, 30), "mode": "cyber_insurance"},
        query={"from": "2026-11-01", "to": "2026-11-30", "mode": "cyber_insurance"},
    ),
    Case(
        "companyListGovernanceEvidence",
        "company",
        "governance.evidence",
        kwargs={
            "from_date": dt.date(2026, 11, 1),
            "to_date": dt.datetime(2026, 11, 30, 23, 59, 59, tzinfo=dt.timezone.utc),
            "capability": "mail_security",
            "event_type": "mail.quarantine.released",
            "severity": "info",
            "actor_email_hash": "3f" * 32,
            "resource_type": "quarantine_item",
            "redaction_profile": "standard",
            "limit": 100,
        },
        query={
            "from": "2026-11-01",
            "to": "2026-11-30T23:59:59+00:00",
            "capability": "mail_security",
            "event_type": "mail.quarantine.released",
            "severity": "info",
            "actor_email_hash": "3f" * 32,
            "resource_type": "quarantine_item",
            "redaction_profile": "standard",
            "limit": "100",
        },
    ),
    Case("companyListCompliancePacks", "company", "governance.compliance_packs.list"),
    Case("companyGetControlEvidence", "company", "governance.controls.evidence", args=(31,), path={"control": 31}),
    Case("companySiemHealth", "company", "governance.siem_connectors.health"),
    Case("companyListSiemConnectors", "company", "governance.siem_connectors.list"),
    Case(
        "companyCreateSiemConnector",
        "company",
        "governance.siem_connectors.create",
        kwargs={
            "name": "Splunk production",
            "type": "splunk_hec",
            "endpoint_url": "https://splunk.example.com:8088/services/collector/event",
            "token": "11111111-2222-3333-4444-555555555555",
            "filters": {"severities": ["warning", "critical"]},
        },
        use_spec_body=True,
    ),
    Case("companyGetSiemConnector", "company", "governance.siem_connectors.get", args=(7,), path={"connector": 7}),
    Case(
        "companyUpdateSiemConnector",
        "company",
        "governance.siem_connectors.update",
        args=(7,),
        kwargs={"name": "Splunk EU", "remove_signing_secret": True},
        path={"connector": 7},
        use_spec_body=True,
    ),
    Case(
        "companyDeleteSiemConnector",
        "company",
        "governance.siem_connectors.delete",
        args=(7,),
        path={"connector": 7},
        result="none",
    ),
    Case("companyPauseSiemConnector", "company", "governance.siem_connectors.pause", args=(7,), path={"connector": 7}),
    Case(
        "companyResumeSiemConnector", "company", "governance.siem_connectors.resume", args=(7,), path={"connector": 7}
    ),
    Case(
        "companyTestSiemConnector",
        "company",
        "governance.siem_connectors.test",
        args=(7,),
        path={"connector": 7},
    ),
    Case(
        "companyListSiemDeliveries",
        "company",
        "governance.siem_connectors.deliveries",
        args=(7,),
        kwargs={"status": "dead_letter", "limit": 50},
        path={"connector": 7},
        query={"status": "dead_letter", "limit": "50"},
    ),
    Case(
        "companyRetrySiemDeliveries",
        "company",
        "governance.siem_connectors.retry_deliveries",
        args=(7,),
        path={"connector": 7},
    ),
    Case(
        "companyRetrySiemDelivery",
        "company",
        "governance.siem_connectors.retry_delivery",
        args=(7, 9001),
        path={"connector": 7, "delivery": 9001},
    ),
    Case("companyListEvidenceExports", "company", "governance.exports.list"),
    Case(
        "companyCreateEvidenceExport",
        "company",
        "governance.exports.create",
        kwargs={"from_date": dt.date(2026, 11, 1), "to_date": "2026-11-30", "capability": "mail_security"},
        use_spec_body=True,
    ),
    Case(
        "companyDownloadEvidenceExport",
        "company",
        "governance.exports.download",
        args=(16,),
        path={"export": 16},
        result="file",
    ),
]
