"""The API operations this client calls, one entry per operation of the OpenAPI description.

``tests/test_parity.py`` checks this table against ``spec/empowsec-api.yaml`` (method, path,
operationId and scopes) and checks that a public method calls every entry. To support a new
operation: add it here, add the method that calls it, add the method to the operation tests.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

__all__ = ["OPERATIONS", "Operation"]

HttpMethod = Literal["GET", "POST", "PUT", "PATCH", "DELETE"]


@dataclass(frozen=True)
class Operation:
    """One API operation."""

    operation_id: str
    method: HttpMethod
    path: str
    scopes: tuple[str, ...] = ()
    """The scopes of which a credential needs one (empty: the endpoint takes no credential)."""

    @property
    def authenticated(self) -> bool:
        return bool(self.scopes)


def _op(operation_id: str, method: HttpMethod, path: str, *scopes: str) -> Operation:
    return Operation(operation_id, method, path, tuple(scopes))


_R = "/api/v1/reseller"
_C = "/api/v1/company"
_GOV_READ = ("governance:read", "mail_security.governance:read")
_GOV_WRITE = ("governance:write", "mail_security.governance:write")
_SIEM = "governance.siem:write"
_SIEM_PATH = f"{_C}/governance/siem-connectors/{{connector}}"

# Partner (Reseller) API --------------------------------------------------------------------------------
PARTNER_ISSUE_TOKEN = _op("partnerIssueToken", "POST", f"{_R}/oauth/token")
PARTNER_LIST_COMPANIES = _op("partnerListCompanies", "GET", f"{_R}/companies", "companies:read")
PARTNER_CREATE_COMPANY = _op("partnerCreateCompany", "POST", f"{_R}/companies", "companies:write")
PARTNER_GET_COMPANY = _op("partnerGetCompany", "GET", f"{_R}/companies/{{company}}", "companies:read")
PARTNER_UPDATE_COMPANY = _op("partnerUpdateCompany", "PUT", f"{_R}/companies/{{company}}", "companies:write")
PARTNER_PATCH_COMPANY = _op("partnerPatchCompany", "PATCH", f"{_R}/companies/{{company}}", "companies:write")
PARTNER_DELETE_COMPANY = _op("partnerDeleteCompany", "DELETE", f"{_R}/companies/{{company}}", "companies:delete")
PARTNER_SUSPEND_COMPANY = _op("partnerSuspendCompany", "POST", f"{_R}/companies/{{company}}/suspend", "companies:write")
PARTNER_UNSUSPEND_COMPANY = _op(
    "partnerUnsuspendCompany", "POST", f"{_R}/companies/{{company}}/unsuspend", "companies:write"
)
PARTNER_GET_SEAT_SUMMARY = _op("partnerGetSeatSummary", "GET", f"{_R}/seats/summary", "seats:read")
PARTNER_GET_COMPANY_SEATS = _op("partnerGetCompanySeats", "GET", f"{_R}/companies/{{company}}/seats", "seats:read")
PARTNER_UPDATE_COMPANY_SEATS = _op(
    "partnerUpdateCompanySeats", "PATCH", f"{_R}/companies/{{company}}/seats", "seats:write"
)
PARTNER_SYNC_COMPANY_SEATS = _op(
    "partnerSyncCompanySeats", "POST", f"{_R}/companies/{{company}}/seats/sync", "seats:write"
)
PARTNER_LIST_USERS = _op("partnerListUsers", "GET", f"{_R}/companies/{{company}}/users", "users:read")
PARTNER_CREATE_USER = _op("partnerCreateUser", "POST", f"{_R}/companies/{{company}}/users", "users:write")
PARTNER_GET_USER = _op("partnerGetUser", "GET", f"{_R}/companies/{{company}}/users/{{user}}", "users:read")
PARTNER_UPDATE_USER = _op("partnerUpdateUser", "PUT", f"{_R}/companies/{{company}}/users/{{user}}", "users:write")
PARTNER_PATCH_USER = _op("partnerPatchUser", "PATCH", f"{_R}/companies/{{company}}/users/{{user}}", "users:write")
PARTNER_REMOVE_USER = _op("partnerRemoveUser", "DELETE", f"{_R}/companies/{{company}}/users/{{user}}", "users:delete")
PARTNER_USAGE_REPORT = _op("partnerUsageReport", "GET", f"{_R}/reports/usage", "reports:read")
PARTNER_TRAINING_REPORT = _op("partnerTrainingReport", "GET", f"{_R}/reports/training", "reports:read")
PARTNER_PHISHING_REPORT = _op("partnerPhishingReport", "GET", f"{_R}/reports/phishing", "reports:read")
PARTNER_SMS_REPORT = _op("partnerSmsReport", "GET", f"{_R}/reports/phishing-sms", "reports:read")
PARTNER_VOICE_REPORT = _op("partnerVoiceReport", "GET", f"{_R}/reports/phishing-voice", "reports:read")
PARTNER_LIST_DEAD_ACCOUNTS = _op("partnerListDeadAccounts", "GET", f"{_R}/dead-accounts", "reports:read")
PARTNER_GET_DEAD_ACCOUNT = _op("partnerGetDeadAccount", "GET", f"{_R}/dead-accounts/{{lifecycle}}", "reports:read")
PARTNER_DISMISS_DEAD_ACCOUNT = _op(
    "partnerDismissDeadAccount", "POST", f"{_R}/dead-accounts/{{lifecycle}}/dismiss", "users:write"
)
PARTNER_REACTIVATE_DEAD_ACCOUNT = _op(
    "partnerReactivateDeadAccount", "POST", f"{_R}/dead-accounts/{{lifecycle}}/reactivate", "users:write"
)
PARTNER_REMOVE_DEAD_ACCOUNT_NOW = _op(
    "partnerRemoveDeadAccountNow", "DELETE", f"{_R}/dead-accounts/{{lifecycle}}/remove-now", "users:delete"
)

# Company API -------------------------------------------------------------------------------------------
COMPANY_ISSUE_TOKEN = _op("companyIssueToken", "POST", f"{_C}/oauth/token")
COMPANY_LIST_USERS = _op("companyListUsers", "GET", f"{_C}/users", "users:read")
COMPANY_CREATE_USER = _op("companyCreateUser", "POST", f"{_C}/users", "users:write")
COMPANY_BULK_CREATE_USERS = _op("companyBulkCreateUsers", "POST", f"{_C}/users/bulk", "users:write")
COMPANY_GET_USER = _op("companyGetUser", "GET", f"{_C}/users/{{user}}", "users:read")
COMPANY_UPDATE_USER = _op("companyUpdateUser", "PUT", f"{_C}/users/{{user}}", "users:write")
COMPANY_REMOVE_USER = _op("companyRemoveUser", "DELETE", f"{_C}/users/{{user}}", "users:delete")
COMPANY_GET_USER_TRAINING = _op(
    "companyGetUserTraining", "GET", f"{_C}/users/{{user}}/training", "users:read", "training:read"
)
COMPANY_TRAINING_REPORT = _op("companyTrainingReport", "GET", f"{_C}/reports/training", "reports:read", "training:read")
COMPANY_GET_USER_PHISHING = _op(
    "companyGetUserPhishing", "GET", f"{_C}/users/{{user}}/phishing", "users:read", "phishing:read"
)
COMPANY_PHISHING_REPORT = _op("companyPhishingReport", "GET", f"{_C}/reports/phishing", "reports:read", "phishing:read")
COMPANY_SMS_REPORT = _op("companySmsReport", "GET", f"{_C}/reports/phishing-sms", "reports:read", "phishing:read")
COMPANY_VOICE_REPORT = _op("companyVoiceReport", "GET", f"{_C}/reports/phishing-voice", "reports:read", "phishing:read")
COMPANY_RISK_SCORES = _op("companyRiskScores", "GET", f"{_C}/reports/risk-scores", "reports:read", "phishing:read")
COMPANY_GOVERNANCE_REPORT = _op(
    "companyGovernanceReport",
    "GET",
    f"{_C}/reports/governance",
    "reports:read",
    "mail_security.governance:read",
)
COMPANY_LIST_GOVERNANCE_EVIDENCE = _op("companyListGovernanceEvidence", "GET", f"{_C}/governance/evidence", *_GOV_READ)
COMPANY_LIST_COMPLIANCE_PACKS = _op(
    "companyListCompliancePacks", "GET", f"{_C}/governance/compliance-packs", *_GOV_READ
)
COMPANY_GET_CONTROL_EVIDENCE = _op(
    "companyGetControlEvidence",
    "GET",
    f"{_C}/governance/compliance-controls/{{control}}/evidence",
    *_GOV_READ,
)
COMPANY_SIEM_HEALTH = _op("companySiemHealth", "GET", f"{_C}/governance/siem-connectors/health", *_GOV_READ)
COMPANY_LIST_SIEM_CONNECTORS = _op(
    "companyListSiemConnectors", "GET", f"{_C}/governance/siem-connectors", _SIEM, *_GOV_READ
)
COMPANY_CREATE_SIEM_CONNECTOR = _op("companyCreateSiemConnector", "POST", f"{_C}/governance/siem-connectors", _SIEM)
COMPANY_GET_SIEM_CONNECTOR = _op("companyGetSiemConnector", "GET", _SIEM_PATH, _SIEM, *_GOV_READ)
COMPANY_UPDATE_SIEM_CONNECTOR = _op("companyUpdateSiemConnector", "PATCH", _SIEM_PATH, _SIEM)
COMPANY_DELETE_SIEM_CONNECTOR = _op("companyDeleteSiemConnector", "DELETE", _SIEM_PATH, _SIEM)
COMPANY_PAUSE_SIEM_CONNECTOR = _op("companyPauseSiemConnector", "POST", f"{_SIEM_PATH}/pause", _SIEM)
COMPANY_RESUME_SIEM_CONNECTOR = _op("companyResumeSiemConnector", "POST", f"{_SIEM_PATH}/resume", _SIEM)
COMPANY_TEST_SIEM_CONNECTOR = _op("companyTestSiemConnector", "POST", f"{_SIEM_PATH}/test", _SIEM, *_GOV_WRITE)
COMPANY_LIST_SIEM_DELIVERIES = _op("companyListSiemDeliveries", "GET", f"{_SIEM_PATH}/deliveries", _SIEM, *_GOV_READ)
COMPANY_RETRY_SIEM_DELIVERIES = _op("companyRetrySiemDeliveries", "POST", f"{_SIEM_PATH}/deliveries/retry", _SIEM)
COMPANY_RETRY_SIEM_DELIVERY = _op(
    "companyRetrySiemDelivery", "POST", f"{_SIEM_PATH}/deliveries/{{delivery}}/retry", _SIEM
)
COMPANY_LIST_EVIDENCE_EXPORTS = _op(
    "companyListEvidenceExports", "GET", f"{_C}/governance/evidence-exports", *_GOV_READ
)
COMPANY_CREATE_EVIDENCE_EXPORT = _op(
    "companyCreateEvidenceExport", "POST", f"{_C}/governance/evidence-exports", *_GOV_WRITE
)
COMPANY_DOWNLOAD_EVIDENCE_EXPORT = _op(
    "companyDownloadEvidenceExport", "GET", f"{_C}/governance/evidence-exports/{{export}}/download", *_GOV_READ
)

OPERATIONS: dict[str, Operation] = {
    value.operation_id: value for value in list(globals().values()) if isinstance(value, Operation)
}
"""Every operation, by operationId."""
