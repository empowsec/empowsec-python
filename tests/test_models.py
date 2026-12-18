"""The TypedDict models against the schemas of the OpenAPI description."""

from __future__ import annotations

from typing import Any

import pytest

from empowsec import models
from spec_helpers import object_schema, pointer, success_example

S = "/components/schemas"
P = "/paths"


def _response_data(path: str, method: str, status: str = "200") -> str:
    escaped = path.replace("/", "~1")
    return f"{P}/{escaped}/{method}/responses/{status}/content/application~1json/schema/properties/data"


# model -> JSON pointer of its schema in the spec
MODEL_SCHEMAS: dict[str, str] = {
    "PaginationMeta": f"{S}/PaginationMeta",
    "DateRange": f"{S}/DateRange",
    "TrueUp": f"{S}/TrueUp",
    "PartnerTokenResponse": f"{S}/PartnerTokenResponse",
    "CompanyTokenResponse": f"{S}/CompanyTokenResponse",
    "PartnerCompany": f"{S}/PartnerCompany",
    "PartnerCompanyDetail": f"{S}/PartnerCompanyDetail",
    "SeatSummary": f"{S}/SeatSummary",
    "CompanySeats": f"{S}/CompanySeats",
    "SeatAllocation": _response_data("/api/v1/reseller/companies/{company}/seats", "patch"),
    "SeatSyncResult": _response_data("/api/v1/reseller/companies/{company}/seats/sync", "post"),
    "PartnerUser": f"{S}/PartnerUser",
    "PartnerUserDetail": f"{S}/PartnerUserDetail",
    "PartnerUsageSummary": f"{S}/PartnerUsageReport/properties/summary",
    "PartnerUsageCompanySeats": f"{S}/PartnerUsageReport/properties/companies/items/properties/seats",
    "PartnerUsageCompany": f"{S}/PartnerUsageReport/properties/companies/items",
    "PartnerUsageReport": f"{S}/PartnerUsageReport",
    "PartnerTrainingSummary": f"{S}/PartnerTrainingReport/properties/summary",
    "PartnerTrainingByCompany": f"{S}/PartnerTrainingReport/properties/by_company/items",
    "PartnerTrainingReport": f"{S}/PartnerTrainingReport",
    "PartnerPhishingSummary": f"{S}/PartnerPhishingReport/properties/summary",
    "PartnerPhishingByCompany": f"{S}/PartnerPhishingReport/properties/by_company/items",
    "PartnerPhishingReport": f"{S}/PartnerPhishingReport",
    "PartnerSmsSummary": f"{S}/PartnerSmsReport/properties/summary",
    "PartnerSmsByCompany": f"{S}/PartnerSmsReport/properties/by_company/items",
    "PartnerSmsReport": f"{S}/PartnerSmsReport",
    "PartnerVoiceSummary": f"{S}/PartnerVoiceReport/properties/summary",
    "PartnerVoiceByCompany": f"{S}/PartnerVoiceReport/properties/by_company/items",
    "PartnerVoiceReport": f"{S}/PartnerVoiceReport",
    "DeadAccountCompany": f"{S}/DeadAccountLifecycle/properties/company",
    "DeadAccountUser": f"{S}/DeadAccountLifecycle/properties/user",
    "DeadAccountEvidenceCounts": f"{S}/DeadAccountLifecycle/properties/evidence_counts",
    "DeadAccountTimestamps": f"{S}/DeadAccountLifecycle/properties/timestamps",
    "DeadAccountPolicy": f"{S}/DeadAccountLifecycle/properties/policy",
    "MailboxBillingExclusion": f"{S}/DeadAccountLifecycle/properties/mailbox_billing_exclusion",
    "DeadAccountEvidence": f"{S}/DeadAccountLifecycle/properties/recent_evidence/items",
    "DeadAccountActions": f"{S}/DeadAccountLifecycle/properties/available_actions",
    "DeadAccountLifecycle": f"{S}/DeadAccountLifecycle",
    "CompanyUser": f"{S}/CompanyUser",
    "CompanyUserDetail": f"{S}/CompanyUserDetail",
    "UserTrainingSummary": f"{S}/CompanyUserDetail/allOf/1/properties/training_summary",
    "UserPhishingSummary": f"{S}/CompanyUserDetail/allOf/1/properties/phishing_summary",
    "BulkUserInput": f"{S}/CompanyBulkCreate/properties/users/items",
    "BulkUserRow": f"{S}/CompanyBulkResult/properties/data/properties/users/items",
    "BulkCreateResult": f"{S}/CompanyBulkResult/properties/data",
    "TrainingCourse": f"{S}/UserTraining/properties/assignments/items/properties/course",
    "TrainingProgress": f"{S}/UserTraining/properties/assignments/items/properties/progress/items",
    "QuizAttempt": f"{S}/UserTraining/properties/assignments/items/properties/quiz_attempts/items",
    "TrainingAssignment": f"{S}/UserTraining/properties/assignments/items",
    "UserTrainingTotals": f"{S}/UserTraining/properties/summary",
    "UserTraining": f"{S}/UserTraining",
    "CompanyTrainingSummary": f"{S}/CompanyTrainingReport/properties/summary",
    "TrainingByTriggerType": f"{S}/CompanyTrainingReport/properties/by_trigger_type/items",
    "TrainingByDepartment": f"{S}/CompanyTrainingReport/properties/by_department/items",
    "TrainingMonth": f"{S}/CompanyTrainingReport/properties/monthly_trend/items",
    "CompanyTrainingReport": f"{S}/CompanyTrainingReport",
    "PhishingCampaignRef": f"{S}/UserPhishing/properties/attempts/items/properties/campaign",
    "PhishingAttempt": f"{S}/UserPhishing/properties/attempts/items",
    "UserPhishingTotals": f"{S}/UserPhishing/properties/summary",
    "UserPhishing": f"{S}/UserPhishing",
    "CompanyPhishingSummary": f"{S}/CompanyPhishingReport/properties/summary",
    "PhishingByCampaign": f"{S}/CompanyPhishingReport/properties/by_campaign/items",
    "PhishingByDepartment": f"{S}/CompanyPhishingReport/properties/by_department/items",
    "PhishingMonth": f"{S}/CompanyPhishingReport/properties/monthly_trend/items",
    "CompanyPhishingReport": f"{S}/CompanyPhishingReport",
    "CompanySmsSummary": f"{S}/CompanySmsReport/properties/summary",
    "SmsByCampaign": f"{S}/CompanySmsReport/properties/by_campaign/items",
    "SmsByDepartment": f"{S}/CompanySmsReport/properties/by_department/items",
    "SmsMonth": f"{S}/CompanySmsReport/properties/monthly_trend/items",
    "CompanySmsReport": f"{S}/CompanySmsReport",
    "CompanyVoiceSummary": f"{S}/CompanyVoiceReport/properties/summary",
    "VoiceByCampaign": f"{S}/CompanyVoiceReport/properties/by_campaign/items",
    "VoiceByDepartment": f"{S}/CompanyVoiceReport/properties/by_department/items",
    "VoiceMonth": f"{S}/CompanyVoiceReport/properties/monthly_trend/items",
    "CompanyVoiceReport": f"{S}/CompanyVoiceReport",
    "RiskDistribution": f"{S}/RiskScoreReport/properties/summary/properties/distribution",
    "RiskSummary": f"{S}/RiskScoreReport/properties/summary",
    "TopRiskUser": f"{S}/RiskScoreReport/properties/top_risk_users/items",
    "RiskByDepartment": f"{S}/RiskScoreReport/properties/by_department/items",
    "RiskScoreReport": f"{S}/RiskScoreReport",
    "GovernanceControl": f"{S}/GovernanceControl",
    "ReportPeriod": f"{S}/GovernanceReport/properties/report_period",
    "GovernanceSummary": f"{S}/GovernanceReport/properties/summary",
    "GovernanceCapabilities": f"{S}/GovernanceReport/properties/capabilities",
    "EvidenceMatrixRow": f"{S}/GovernanceReport/properties/evidence_matrix/items",
    "AuditTrailEntry": f"{S}/GovernanceReport/properties/operational_audit_trail/items",
    "UnavailableControl": f"{S}/GovernanceReport/properties/unavailable/items",
    "GovernanceReport": f"{S}/GovernanceReport",
    "GovernanceEvidenceEvent": f"{S}/GovernanceEvidenceEvent",
    "ComplianceMapping": f"{S}/CompliancePack/properties/controls/items/properties/mappings/items",
    "ComplianceControl": f"{S}/CompliancePack/properties/controls/items",
    "CompliancePack": f"{S}/CompliancePack",
    "ControlRef": f"{S}/ControlEvidence/properties/control",
    "ControlEvidenceLink": f"{S}/ControlEvidence/properties/evidence/items",
    "ControlEvidence": f"{S}/ControlEvidence",
    "SiemConnectorHealth": f"{S}/SiemConnectorHealth",
    "SiemConnector": f"{S}/SiemConnector",
    "SiemConnectorCredentials": f"{S}/SiemConnector/properties/credentials",
    "SiemConnectorFilters": f"{S}/SiemConnectorFilters",
    "SiemConnectorFiltersInput": f"{S}/SiemConnectorFiltersInput",
    "SiemConnectorLastTest": f"{S}/SiemConnector/properties/last_test",
    "SiemDelivery": f"{S}/SiemDelivery",
    "SiemTestResult": f"{S}/SiemTestResult",
    "SiemRetryResult": "/components/responses/SiemRetryAccepted/content/application~1json/schema/properties/data",
    "EvidenceExport": f"{S}/EvidenceExport",
    "EvidenceExportBundle": f"{S}/EvidenceExportBundle",
    "EvidenceBundleCompany": f"{S}/EvidenceExportBundle/properties/company",
    "EvidenceBundlePack": f"{S}/EvidenceExportBundle/properties/pack/anyOf/0",
    "EvidenceBundlePrivacy": f"{S}/EvidenceExportBundle/properties/privacy",
    "EvidenceBundleEvent": f"{S}/EvidenceExportBundle/properties/events/items",
    "EvidenceExportCreated": _response_data("/api/v1/company/governance/evidence-exports", "post", "202"),
}

TYPED_DICTS = sorted(name for name in models.__all__ if isinstance(getattr(models, name), type))


def test_every_model_is_mapped() -> None:
    assert set(TYPED_DICTS) == set(MODEL_SCHEMAS)


@pytest.mark.parametrize("name", TYPED_DICTS)
def test_model_matches_schema(name: str) -> None:
    model: Any = getattr(models, name)
    properties, required = object_schema(pointer(MODEL_SCHEMAS[name]))
    keys = set(model.__required_keys__) | set(model.__optional_keys__)
    assert keys == properties, f"{name}: fields differ from the spec"
    assert set(model.__required_keys__) == required, f"{name}: required fields differ from the spec"


@pytest.mark.parametrize(
    ("operation_id", "model"),
    [
        ("partnerGetCompany", "PartnerCompanyDetail"),
        ("partnerGetUser", "PartnerUserDetail"),
        ("partnerGetDeadAccount", "DeadAccountLifecycle"),
        ("companyGetUser", "CompanyUserDetail"),
        ("companyGovernanceReport", "GovernanceReport"),
        ("companyRiskScores", "RiskScoreReport"),
        ("companyGetSiemConnector", "SiemConnector"),
        ("companyTestSiemConnector", "SiemTestResult"),
    ],
)
def test_success_examples_carry_the_model_fields(operation_id: str, model: str) -> None:
    _, body = success_example(operation_id)
    typed: Any = getattr(models, model)
    assert set(typed.__required_keys__) <= set(body["data"])


@pytest.mark.parametrize(
    ("operation_id", "model"),
    [("companyListSiemConnectors", "SiemConnector"), ("companyListSiemDeliveries", "SiemDelivery")],
)
def test_list_examples_carry_the_model_fields(operation_id: str, model: str) -> None:
    _, body = success_example(operation_id)
    typed: Any = getattr(models, model)
    assert set(typed.__required_keys__) <= set(body["data"][0])


def test_download_example_carries_the_bundle_fields() -> None:
    _, body = success_example("companyDownloadEvidenceExport")
    assert set(models.EvidenceExportBundle.__required_keys__) <= set(body)
    assert set(models.EvidenceBundleEvent.__required_keys__) <= set(body["events"][0])
