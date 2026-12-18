"""Typed shapes of the API's request and response bodies.

Responses are returned as plain ``dict`` objects; these ``TypedDict`` classes describe them for type
checkers and editors. Nothing is validated or dropped at runtime, so fields the API adds later stay
available. Names follow the schemas of the OpenAPI description (``spec/empowsec-api.yaml``);
``tests/test_models.py`` checks every class against it.

Date-time values are ISO 8601 strings as the API sends them (for example
``2026-11-29T10:00:00+00:00``); dates are ``YYYY-MM-DD`` strings.
"""

from __future__ import annotations

from typing import Any, Literal, Optional, TypedDict, Union

__all__ = [
    "AuditTrailEntry",
    "BulkCreateResult",
    "BulkUserInput",
    "BulkUserRow",
    "CompanyPhishingReport",
    "CompanyPhishingSummary",
    "CompanySeats",
    "CompanySmsReport",
    "CompanySmsSummary",
    "CompanyTokenResponse",
    "CompanyTrainingReport",
    "CompanyTrainingSummary",
    "CompanyUser",
    "CompanyUserDetail",
    "CompanyVoiceReport",
    "CompanyVoiceSummary",
    "ComplianceControl",
    "ComplianceMapping",
    "CompliancePack",
    "ControlEvidence",
    "ControlEvidenceLink",
    "ControlRef",
    "DateRange",
    "DeadAccountActions",
    "DeadAccountCompany",
    "DeadAccountEvidence",
    "DeadAccountEvidenceCounts",
    "DeadAccountLifecycle",
    "DeadAccountPolicy",
    "DeadAccountStatus",
    "DeadAccountTimestamps",
    "DeadAccountUser",
    "EvidenceBundleCompany",
    "EvidenceBundleEvent",
    "EvidenceBundlePack",
    "EvidenceBundlePrivacy",
    "EvidenceExport",
    "EvidenceExportBundle",
    "EvidenceExportCreated",
    "EvidenceMatrixRow",
    "GovernanceCapabilities",
    "GovernanceControl",
    "GovernanceEvidenceEvent",
    "GovernanceMode",
    "GovernanceReport",
    "GovernanceSummary",
    "MailboxBillingExclusion",
    "PaginationMeta",
    "PartnerCompany",
    "PartnerCompanyDetail",
    "PartnerPhishingByCompany",
    "PartnerPhishingReport",
    "PartnerPhishingSummary",
    "PartnerSmsByCompany",
    "PartnerSmsReport",
    "PartnerSmsSummary",
    "PartnerTokenResponse",
    "PartnerTrainingByCompany",
    "PartnerTrainingReport",
    "PartnerTrainingSummary",
    "PartnerUsageCompany",
    "PartnerUsageCompanySeats",
    "PartnerUsageReport",
    "PartnerUsageSummary",
    "PartnerUser",
    "PartnerUserDetail",
    "PartnerVoiceByCompany",
    "PartnerVoiceReport",
    "PartnerVoiceSummary",
    "PhishingAttempt",
    "PhishingByCampaign",
    "PhishingByDepartment",
    "PhishingCampaignRef",
    "PhishingMonth",
    "QuizAttempt",
    "ReportPeriod",
    "RiskByDepartment",
    "RiskDistribution",
    "RiskScoreReport",
    "RiskSummary",
    "SeatAllocation",
    "SeatLimitType",
    "SeatSummary",
    "SeatSyncResult",
    "SiemCapability",
    "SiemConnector",
    "SiemConnectorCredentials",
    "SiemConnectorFilters",
    "SiemConnectorFiltersInput",
    "SiemConnectorHealth",
    "SiemConnectorLastTest",
    "SiemConnectorType",
    "SiemDelivery",
    "SiemDeliveryStatus",
    "SiemRetryResult",
    "SiemSeverity",
    "SiemTestErrorCode",
    "SiemTestResult",
    "SmsByCampaign",
    "SmsByDepartment",
    "SmsMonth",
    "TopRiskUser",
    "TrainingAssignment",
    "TrainingByDepartment",
    "TrainingByTriggerType",
    "TrainingCourse",
    "TrainingMonth",
    "TrainingProgress",
    "TrueUp",
    "UnavailableControl",
    "UserPhishing",
    "UserPhishingSummary",
    "UserPhishingTotals",
    "UserTraining",
    "UserTrainingSummary",
    "UserTrainingTotals",
    "VoiceByCampaign",
    "VoiceByDepartment",
    "VoiceMonth",
]

JsonObject = dict[str, Any]
"""A free-form JSON object."""

SeatLimitType = Literal["hard", "soft", "unlimited"]
"""How a company seat limit is enforced (request value; answers may also carry ``None``)."""
DeadAccountStatus = Literal["active", "suspected", "inactive", "removal_blocked", "removed"]
GovernanceMode = Literal["all", "generic_controls", "cyber_insurance", "framework_crosswalk"]
SiemConnectorType = Literal["webhook", "splunk_hec", "sentinel_log_analytics", "elastic_ecs"]
"""The types of SIEM connector that can be created (older connectors may carry another type)."""
SiemCapability = Literal["phishing", "training", "risk", "mail_security", "governance"]
SiemSeverity = Literal["info", "warning", "critical"]
SiemDeliveryStatus = Literal["pending", "sending", "delivered", "failed", "dead_letter", "disabled"]
SiemTestErrorCode = Literal["NOT_SENT", "NO_RESPONSE", "HTTP_ERROR"]
"""Why a connector test failed: ``NOT_SENT`` (EmpowSec refused to send), ``NO_RESPONSE`` (the endpoint could
not be reached) or ``HTTP_ERROR`` (it answered outside 2xx)."""


# Shared ------------------------------------------------------------------------------------------------


class PaginationMeta(TypedDict):
    current_page: int
    last_page: int
    per_page: int
    total: int


class DateRange(TypedDict):
    start: str
    end: str


class TrueUp(TypedDict):
    needs_true_up: bool
    overage: int


class PartnerTokenResponse(TypedDict):
    access_token: str
    token_type: str
    expires_in: int
    scope: str


class CompanyTokenResponse(TypedDict):
    access_token: str
    token_type: str
    expires_in: int
    expires_at: str
    scope: str


# Partner API: companies and seats ----------------------------------------------------------------------


class PartnerCompany(TypedDict):
    id: int
    name: str
    contact_email: Optional[str]
    status: str
    seat_limit: Optional[int]
    seat_limit_type: Optional[str]
    seats_used: Optional[int]
    created_at: str
    updated_at: str
    is_own_organization: bool


class PartnerCompanyDetail(PartnerCompany):
    phone: Optional[str]
    website: Optional[str]
    industry: Optional[str]
    user_count: int
    can_override_branding: Optional[bool]
    suspended_at: Optional[str]
    suspension_reason: Optional[str]
    suspension_source: Optional[str]
    can_unsuspend: bool


class SeatSummary(TypedDict):
    total_pool: int
    total_allocated: int
    total_used: int
    available_to_allocate: int
    utilization_percent: float
    true_up: TrueUp


class CompanySeats(TypedDict):
    company_id: int
    company_name: str
    seat_limit: Optional[int]
    seat_limit_type: Optional[str]
    seats_used: Optional[int]
    available: Optional[int]
    is_over_limit: bool
    utilization_percent: Optional[float]


class SeatAllocation(TypedDict):
    company_id: int
    seat_limit: Optional[int]
    seat_limit_type: Optional[str]
    seats_used: int


class SeatSyncResult(TypedDict):
    company_id: int
    seats_used: int


# Partner API: users ------------------------------------------------------------------------------------


class PartnerUser(TypedDict):
    id: int
    name: str
    email: str
    is_active: bool
    role: Optional[str]
    job_title: Optional[str]
    department: Optional[str]
    created_at: str


class PartnerUserDetail(PartnerUser):
    phone: Optional[str]
    last_login_at: Optional[str]
    email_verified_at: Optional[str]
    email_verified_for_company: bool
    email_verified_for_simulations: bool


# Partner API: reports ----------------------------------------------------------------------------------


class PartnerUsageSummary(TypedDict):
    total_pool: int
    total_allocated: int
    total_used: int
    available_to_allocate: int
    utilization_percent: float


class PartnerUsageCompanySeats(TypedDict):
    limit: Optional[int]
    limit_type: Optional[str]
    used: Optional[int]
    utilization_percent: Optional[float]


class PartnerUsageCompany(TypedDict):
    id: int
    name: str
    status: Optional[str]
    seats: PartnerUsageCompanySeats


class PartnerUsageReport(TypedDict):
    summary: PartnerUsageSummary
    true_up: TrueUp
    companies: list[PartnerUsageCompany]


class PartnerTrainingSummary(TypedDict):
    total_assignments: int
    completed: int
    in_progress: int
    overdue: int
    completion_rate: float


class PartnerTrainingByCompany(TypedDict):
    company_id: int
    total_assignments: int
    completed: int
    completion_rate: float


class PartnerTrainingReport(TypedDict):
    date_range: DateRange
    summary: PartnerTrainingSummary
    by_company: list[PartnerTrainingByCompany]


class PartnerPhishingSummary(TypedDict):
    total_campaigns: int
    emails_sent: int
    emails_opened: int
    links_clicked: int
    reported: int
    open_rate: float
    click_rate: float
    report_rate: float
    skipped_unverified: int


class PartnerPhishingByCompany(TypedDict):
    company_id: int
    campaigns: int
    emails_sent: int
    links_clicked: int
    click_rate: float
    skipped_unverified: int


class PartnerPhishingReport(TypedDict):
    date_range: DateRange
    summary: PartnerPhishingSummary
    by_company: list[PartnerPhishingByCompany]


class PartnerSmsSummary(TypedDict):
    total_campaigns: int
    messages_sent: int
    delivered: int
    links_clicked: int
    replied: int
    opted_out: int
    delivery_rate: float
    click_rate: float
    reply_rate: float
    not_sent: int


class PartnerSmsByCompany(TypedDict):
    company_id: int
    campaigns: int
    messages_sent: int
    delivered: int
    links_clicked: int
    click_rate: float
    not_sent: int


class PartnerSmsReport(TypedDict):
    date_range: DateRange
    channel: str
    summary: PartnerSmsSummary
    by_company: list[PartnerSmsByCompany]


class PartnerVoiceSummary(TypedDict):
    total_campaigns: int
    calls_dialed: int
    answered: int
    voicemail: int
    dtmf: int
    opted_out: int
    answer_rate: float
    dtmf_rate: float
    not_placed: int


class PartnerVoiceByCompany(TypedDict):
    company_id: int
    campaigns: int
    calls_dialed: int
    answered: int
    dtmf: int
    answer_rate: float
    not_placed: int


class PartnerVoiceReport(TypedDict):
    date_range: DateRange
    channel: str
    summary: PartnerVoiceSummary
    by_company: list[PartnerVoiceByCompany]


# Partner API: dead accounts ----------------------------------------------------------------------------


class DeadAccountCompany(TypedDict):
    id: int
    name: str


class DeadAccountUser(TypedDict):
    id: int
    name: str
    email: str
    is_active: bool


class DeadAccountEvidenceCounts(TypedDict):
    mail_hard_bounces: int
    phishing_bounced_campaigns: int


class DeadAccountTimestamps(TypedDict):
    first_suspected_at: Optional[str]
    suspected_at: Optional[str]
    inactive_at: Optional[str]
    removal_due_at: Optional[str]
    removal_blocked_at: Optional[str]
    removed_at: Optional[str]
    last_evidence_at: Optional[str]
    reset_at: Optional[str]


class DeadAccountPolicy(TypedDict):
    id: Optional[int]
    source_key: Optional[str]
    source_type: Optional[str]
    source_id: Optional[int]


class MailboxBillingExclusion(TypedDict):
    excluded_from_billing: bool
    reason: Optional[str]
    excluded_at: Optional[str]


class DeadAccountEvidence(TypedDict):
    id: int
    source: str
    evidence_type: str
    occurred_at: Optional[str]
    campaign_id: Optional[int]
    metadata: Union[JsonObject, list[Any], None]


class DeadAccountActions(TypedDict):
    dismiss: bool
    reactivate: bool
    remove_now: bool


class DeadAccountLifecycle(TypedDict):
    id: int
    status: str
    company: Optional[DeadAccountCompany]
    user: Optional[DeadAccountUser]
    email: str
    evidence_counts: DeadAccountEvidenceCounts
    timestamps: DeadAccountTimestamps
    status_reason: Optional[str]
    removal_blocked_reason: Optional[str]
    policy: DeadAccountPolicy
    mailbox_billing_exclusion: MailboxBillingExclusion
    recent_evidence: list[DeadAccountEvidence]
    available_actions: DeadAccountActions


# Company API: users ------------------------------------------------------------------------------------


class CompanyUser(TypedDict):
    id: int
    name: str
    email: str
    is_active: bool
    role: Optional[str]
    job_title: Optional[str]
    department: Optional[str]
    office_location: Optional[str]
    created_at: str


class UserTrainingSummary(TypedDict):
    total_assigned: int
    completed: int
    in_progress: int
    overdue: int
    completion_rate: float


class UserPhishingSummary(TypedDict):
    campaigns_targeted: int
    clicked: int
    reported: int
    click_rate: float


class _CompanyUserDetailBase(CompanyUser):
    phone: Optional[str]
    last_login_at: Optional[str]
    email_verified_at: Optional[str]
    risk_score: Optional[int]
    email_verified_for_company: bool
    email_verified_for_simulations: bool


class CompanyUserDetail(_CompanyUserDetailBase, total=False):
    """One member with details. The two summaries are left out with ``include_summary=False``."""

    training_summary: UserTrainingSummary
    phishing_summary: UserPhishingSummary


class _BulkUserInputBase(TypedDict):
    name: str
    email: str


class BulkUserInput(_BulkUserInputBase, total=False):
    """One row of ``CompanyClient.users.bulk_create()``."""

    role: Optional[str]
    job_title: Optional[str]
    department: Optional[str]
    office_location: Optional[str]


class _BulkUserRowBase(TypedDict):
    email: str
    status: str


class BulkUserRow(_BulkUserRowBase, total=False):
    """``status`` is ``created``, ``attached``, ``invitation_sent``, ``skipped`` or ``failed``.

    A ``skipped`` row (already a member) has ``code`` ``ALREADY_MEMBER``. A ``failed`` row has ``reason`` and
    usually ``code``, for example ``ADMIN_PROTECTED`` or ``EMAIL_ALREADY_EXISTS`` (the account was created
    elsewhere at the same moment: send the row again).
    """

    id: int
    code: str
    reason: str


class BulkCreateResult(TypedDict):
    created: int
    invited: int
    failed: int
    users: list[BulkUserRow]


# Company API: training ---------------------------------------------------------------------------------


class TrainingCourse(TypedDict):
    id: Optional[int]
    title: Optional[str]
    category: Optional[str]


class TrainingProgress(TypedDict):
    training_id: int
    training_title: Optional[str]
    training_type: Optional[str]
    is_completed: bool
    quiz_score: Optional[float]
    last_position_seconds: Optional[int]


class QuizAttempt(TypedDict):
    score: Optional[float]
    passed: bool
    attempted_at: Optional[str]


class TrainingAssignment(TypedDict):
    id: int
    course: TrainingCourse
    status: str
    trigger_type: Optional[str]
    due_at: Optional[str]
    completed_at: Optional[str]
    is_overdue: bool
    is_escalated: bool
    escalated_at: Optional[str]
    progress: list[TrainingProgress]
    quiz_attempts: list[QuizAttempt]
    best_score: Optional[float]
    attempt_count: int
    created_at: str


class UserTrainingTotals(TypedDict):
    total_assignments: int
    completed: int
    in_progress: int
    overdue: int
    completion_rate: float


class UserTraining(TypedDict):
    user_id: int
    summary: UserTrainingTotals
    assignments: list[TrainingAssignment]


class CompanyTrainingSummary(TypedDict):
    total_assignments: int
    completed: int
    in_progress: int
    assigned: int
    overdue: int
    escalated: int
    completion_rate: float


class TrainingByTriggerType(TypedDict):
    trigger_type: str
    total: int
    completed: int
    completion_rate: float


class TrainingByDepartment(TypedDict):
    department: str
    total: int
    completed: int
    completion_rate: float


class TrainingMonth(TypedDict):
    month: str
    assigned: int
    completed: int


class CompanyTrainingReport(TypedDict):
    date_range: DateRange
    summary: CompanyTrainingSummary
    by_trigger_type: list[TrainingByTriggerType]
    by_department: list[TrainingByDepartment]
    monthly_trend: list[TrainingMonth]


# Company API: phishing ---------------------------------------------------------------------------------


class PhishingCampaignRef(TypedDict):
    id: Optional[int]
    title: Optional[str]


class PhishingAttempt(TypedDict):
    campaign: PhishingCampaignRef
    sent_at: Optional[str]
    is_opened: bool
    opened_at: Optional[str]
    is_clicked: bool
    clicked_at: Optional[str]
    is_reported: bool
    reported_at: Optional[str]
    is_replied: bool
    replied_at: Optional[str]


class UserPhishingTotals(TypedDict):
    total_campaigns: int
    opened: int
    clicked: int
    reported: int
    replied: int
    click_rate: float
    report_rate: float


class UserPhishing(TypedDict):
    user_id: int
    summary: UserPhishingTotals
    attempts: list[PhishingAttempt]


class CompanyPhishingSummary(TypedDict):
    total_campaigns: int
    total_emails_sent: int
    opened: int
    clicked: int
    reported: int
    replied: int
    open_rate: float
    click_rate: float
    report_rate: float
    reply_rate: float
    skipped_unverified: int
    delivery_uncertain: int


class PhishingByCampaign(TypedDict):
    campaign_id: int
    campaign_name: Optional[str]
    sent: int
    opened: int
    clicked: int
    reported: int
    click_rate: float
    skipped_unverified: int
    created_at: str
    delivery_uncertain: int


class PhishingByDepartment(TypedDict):
    department: str
    sent: int
    clicked: int
    click_rate: float


class PhishingMonth(TypedDict):
    month: str
    sent: int
    clicked: int
    reported: int


class CompanyPhishingReport(TypedDict):
    date_range: DateRange
    summary: CompanyPhishingSummary
    by_campaign: list[PhishingByCampaign]
    by_department: list[PhishingByDepartment]
    monthly_trend: list[PhishingMonth]


class CompanySmsSummary(TypedDict):
    total_campaigns: int
    total_messages_sent: int
    delivered: int
    clicked: int
    replied: int
    opted_out: int
    delivery_rate: float
    click_rate: float
    reply_rate: float
    opt_out_rate: float
    not_sent: int


class SmsByCampaign(TypedDict):
    campaign_id: int
    campaign_name: Optional[str]
    sent: int
    delivered: int
    clicked: int
    replied: int
    opted_out: int
    click_rate: float
    not_sent: int
    created_at: str


class SmsByDepartment(TypedDict):
    department: str
    sent: int
    clicked: int
    click_rate: float


class SmsMonth(TypedDict):
    month: str
    sent: int
    delivered: int
    clicked: int
    replied: int


class CompanySmsReport(TypedDict):
    date_range: DateRange
    channel: str
    summary: CompanySmsSummary
    by_campaign: list[SmsByCampaign]
    by_department: list[SmsByDepartment]
    monthly_trend: list[SmsMonth]


class CompanyVoiceSummary(TypedDict):
    total_campaigns: int
    total_calls: int
    answered: int
    voicemail: int
    dtmf: int
    clicked: int
    opted_out: int
    answer_rate: float
    voicemail_rate: float
    dtmf_rate: float
    opt_out_rate: float
    not_placed: int


class VoiceByCampaign(TypedDict):
    campaign_id: int
    campaign_name: Optional[str]
    dialed: int
    answered: int
    voicemail: int
    dtmf: int
    opted_out: int
    answer_rate: float
    not_placed: int
    created_at: str


class VoiceByDepartment(TypedDict):
    department: str
    dialed: int
    answered: int
    answer_rate: float


class VoiceMonth(TypedDict):
    month: str
    dialed: int
    answered: int
    voicemail: int
    dtmf: int


class CompanyVoiceReport(TypedDict):
    date_range: DateRange
    channel: str
    summary: CompanyVoiceSummary
    by_campaign: list[VoiceByCampaign]
    by_department: list[VoiceByDepartment]
    monthly_trend: list[VoiceMonth]


class RiskDistribution(TypedDict):
    low: int
    medium: int
    high: int
    critical: int


class RiskSummary(TypedDict):
    total_users: int
    average_risk_score: float
    distribution: RiskDistribution


class TopRiskUser(TypedDict):
    id: int
    name: str
    email: str
    department: Optional[str]
    risk_score: int


class RiskByDepartment(TypedDict):
    department: str
    user_count: int
    average_risk_score: float


class RiskScoreReport(TypedDict):
    summary: RiskSummary
    top_risk_users: list[TopRiskUser]
    by_department: list[RiskByDepartment]


# Company API: governance -------------------------------------------------------------------------------


class GovernanceControl(TypedDict):
    id: str
    title: str
    category: str
    status: str
    score: int
    evidence: list[str]
    frameworks: list[str]
    owner: str
    last_observed_at: Optional[str]
    unavailable_reason: Optional[str]


ReportPeriod = TypedDict("ReportPeriod", {"from": str, "to": str})


class GovernanceSummary(TypedDict):
    governance_score: int
    protected_domains: int
    active_domains: int
    identity_average_score: Optional[float]
    messages_reviewed: int
    delivered: int
    quarantined: int
    rejected: int
    deferred: int
    open_threats: int
    critical_threats: int
    held_quarantine: int
    reported_emails: int
    training_completion_rate: Optional[float]
    phishing_report_rate: Optional[float]
    average_risk_score: Optional[float]
    audit_events: int


class GovernanceCapabilities(TypedDict):
    training: bool
    phishing: bool
    risk_scores: bool
    mail_security: bool


class EvidenceMatrixRow(TypedDict):
    control_id: str
    title: str
    status: str
    score: int
    frameworks: list[str]
    evidence_count: int


class AuditTrailEntry(TypedDict):
    type: str
    action: Optional[str]
    status: Optional[str]
    subject: Optional[str]
    actor: Optional[str]
    created_at: Optional[str]


class UnavailableControl(TypedDict):
    control_id: str
    title: str
    reason: str


class GovernanceReport(TypedDict):
    mode: str
    report_period: ReportPeriod
    generated_at: str
    summary: GovernanceSummary
    capabilities: GovernanceCapabilities
    control_evidence: list[GovernanceControl]
    evidence_matrix: list[EvidenceMatrixRow]
    operational_audit_trail: list[AuditTrailEntry]
    unavailable: list[UnavailableControl]


class GovernanceEvidenceEvent(TypedDict):
    id: str
    event_type: str
    capability: Optional[str]
    source_type: Optional[str]
    severity: Optional[str]
    occurred_at: Optional[str]
    actor_type: Optional[str]
    actor_id: Optional[str]
    actor_email_hash: Optional[str]
    resource_type: Optional[str]
    resource_id: Optional[str]
    resource: Union[JsonObject, list[Any]]
    payload: Union[JsonObject, list[Any]]
    payload_hash: Optional[str]
    redaction_profile: Optional[str]
    schema_version: Optional[str]
    expires_at: Optional[str]


class ComplianceMapping(TypedDict):
    capability: Optional[str]
    event_type: Optional[str]
    freshness_days: Optional[int]


class ComplianceControl(TypedDict):
    id: int
    control_key: str
    title: str
    status: str
    last_evidence_at: Optional[str]
    evidence_count: int
    mappings: list[ComplianceMapping]


class CompliancePack(TypedDict):
    id: int
    slug: str
    name: str
    framework: Optional[str]
    version: Optional[str]
    enabled: bool
    enabled_at: Optional[str]
    controls: list[ComplianceControl]


class ControlRef(TypedDict):
    id: int
    control_key: str
    title: str


class ControlEvidenceLink(TypedDict):
    link_type: str
    linked_at: Optional[str]
    event: Optional[GovernanceEvidenceEvent]


class ControlEvidence(TypedDict):
    control: ControlRef
    evidence: list[ControlEvidenceLink]


class SiemConnectorHealth(TypedDict):
    id: int
    name: str
    type: str
    schema_profile: Optional[str]
    redaction_profile: Optional[str]
    enabled: bool
    delivery_state: Optional[str]
    last_test_at: Optional[str]
    last_test_status: Optional[str]
    last_delivery_at: Optional[str]
    pending_deliveries_count: int
    failed_deliveries_count: int
    dead_letter_count: Optional[int]


class SiemConnectorCredentials(TypedDict):
    """Whether secrets are saved; the secrets themselves are never returned."""

    authorization_set: bool
    signing_secret_set: bool


class SiemConnectorFilters(TypedDict):
    """Which events a connector receives. An empty list means all; an event is sent when it matches every
    non-empty list."""

    capabilities: list[str]
    event_types: list[str]
    severities: list[str]


class SiemConnectorFiltersInput(TypedDict, total=False):
    """The ``filters`` of :meth:`~empowsec.resources.company.SiemConnectors.create` and ``update``."""

    capabilities: list[SiemCapability]
    event_types: list[str]
    severities: list[SiemSeverity]


class SiemConnectorLastTest(TypedDict):
    at: Optional[str]
    status: Optional[str]
    """``passed`` or ``failed``; ``None`` before the first test."""
    http_status: Optional[int]
    error: Optional[str]


class SiemConnector(TypedDict):
    """A SIEM connector. ``endpoint_url`` is never the full saved address: only ``scheme://host[:port]``,
    followed by ``/...`` (an ellipsis character) when the address has a path, query or fragment."""

    id: int
    name: str
    type: str
    status: str
    """``active``, ``paused`` or ``failing`` (waits until ``next_attempt_at``)."""
    enabled: bool
    endpoint_url: Optional[str]
    endpoint_host: Optional[str]
    endpoint_url_masked: bool
    schema_profile: Optional[str]
    credentials: SiemConnectorCredentials
    filters: SiemConnectorFilters
    delivery_state: Optional[str]
    last_delivery_at: Optional[str]
    last_error: Optional[str]
    last_error_at: Optional[str]
    consecutive_failures: int
    next_attempt_at: Optional[str]
    backlog_count: int
    failed_count: int
    dead_letter_count: Optional[int]
    last_test: SiemConnectorLastTest
    created_at: Optional[str]
    updated_at: Optional[str]


class SiemDelivery(TypedDict):
    """One event sent (or to be sent) to a connector. ``status`` is one of :data:`SiemDeliveryStatus`."""

    id: int
    connector_id: Optional[int]
    event_id: Optional[str]
    event_type: str
    status: str
    attempt_count: int
    max_attempts: int
    response_status: Optional[int]
    last_error: Optional[str]
    next_attempt_at: Optional[str]
    delivered_at: Optional[str]
    dead_lettered_at: Optional[str]
    created_at: Optional[str]
    updated_at: Optional[str]


class SiemTestResult(TypedDict):
    """The answer of a connector test: one real test event was sent.

    ``ok`` says whether the endpoint accepted it; ``status`` is the endpoint's HTTP status (``None`` when
    nothing was sent or nothing answered); ``error_code`` is ``None`` when it passed, otherwise one of
    :data:`SiemTestErrorCode`.
    """

    ok: bool
    status: Optional[int]
    body: str
    error: Optional[str]
    error_code: Optional[str]
    event_id: str
    event_type: str
    tested_at: str


class SiemRetryResult(TypedDict):
    retried: int
    """Number of deliveries queued again."""


class EvidenceExport(TypedDict):
    id: int
    export_type: str
    status: str
    checksum_sha256: Optional[str]
    generated_at: Optional[str]
    expires_at: Optional[str]
    metadata: Union[JsonObject, list[Any]]


class EvidenceBundleCompany(TypedDict):
    id: int
    name: str


class EvidenceBundlePack(TypedDict):
    id: int
    slug: str
    version: Optional[str]
    framework: Optional[str]


class EvidenceBundlePrivacy(TypedDict):
    profile: str
    full_message_exported: bool
    attachment_contents_exported: bool


class EvidenceBundleEvent(TypedDict):
    id: str
    event_type: str
    capability: str
    severity: Optional[str]
    occurred_at: Optional[str]
    payload_hash: Optional[str]
    checksum_sha256: str


class EvidenceExportBundle(TypedDict):
    """The file of an evidence export (:meth:`~empowsec.EvidenceExportFile.json`)."""

    schema_version: str
    generated_at: str
    company: EvidenceBundleCompany
    pack: Optional[EvidenceBundlePack]
    filters: Union[JsonObject, list[Any]]
    privacy: EvidenceBundlePrivacy
    events: list[EvidenceBundleEvent]
    generated_by: JsonObject
    """``{"user_id": ..., "email_hash": ...}`` for a person, ``{"system": True}`` for the Company API."""
    disclaimer: str


class EvidenceExportCreated(TypedDict):
    id: int
    status: str
    checksum_sha256: Optional[str]
    generated_at: Optional[str]
