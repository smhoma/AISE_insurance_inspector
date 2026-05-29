"""
Shared structured models for the insurance inspection pipeline.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator


class ProcessingStatus(str, Enum):
    SUCCEEDED = "succeeded"
    PARTIAL = "partial"
    FAILED = "failed"


class Severity(str, Enum):
    NONE = "none"
    MINOR = "minor"
    MODERATE = "moderate"
    SEVERE = "severe"
    UNKNOWN = "unknown"


class Decision(str, Enum):
    APPROVED = "Approved"
    MANUAL_INSPECTION = "Manual Inspection"
    FRAUD_DETECTED = "Fraud Detected"


class RecommendedAction(str, Enum):
    APPROVE = "approve"
    INSPECT = "inspect"
    INVESTIGATE = "investigate"


class RepairCostRange(BaseModel):
    currency: str = Field(default="USD", min_length=3, max_length=3)
    min: int = Field(ge=0)
    max: int = Field(ge=0)
    basis: str = Field(default="model_estimate")

    @model_validator(mode="after")
    def validate_range(self) -> "RepairCostRange":
        if self.max < self.min:
            raise ValueError("repair cost max must be greater than or equal to min")
        return self


class TranscriptSegment(BaseModel):
    start_seconds: float = Field(ge=0.0)
    end_seconds: float = Field(ge=0.0)
    text: str

    @model_validator(mode="after")
    def validate_segment_range(self) -> "TranscriptSegment":
        if self.end_seconds < self.start_seconds:
            raise ValueError("segment end must be greater than or equal to start")
        return self


class TranscriptMetadata(BaseModel):
    status: ProcessingStatus
    text: str = ""
    language: str = "unknown"
    source_file: str
    model: str | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    duration_seconds: float | None = Field(default=None, ge=0.0)
    segments: list[TranscriptSegment] = Field(default_factory=list)
    preprocessing: list[str] = Field(default_factory=list)
    error: str | None = None

    @field_validator("text")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()


class DamageFinding(BaseModel):
    part: str
    location: str
    damage_type: str
    severity: Severity
    confidence: float = Field(ge=0.0, le=1.0)
    repair_complexity: Literal["low", "medium", "high", "unknown"] = "unknown"
    estimated_cost: RepairCostRange
    evidence: str
    pre_existing_indicators: bool = False
    fraud_indicators: list[str] = Field(default_factory=list)

    @field_validator("part", "location", "damage_type", "evidence")
    @classmethod
    def require_non_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("field cannot be empty")
        return value


class VisionAssessment(BaseModel):
    image_id: str
    source_file: str
    status: ProcessingStatus
    image_quality: Literal["clear", "usable", "poor", "unknown"] = "unknown"
    summary_en: str
    summary_fa: str
    findings: list[DamageFinding] = Field(default_factory=list)
    overall_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    needs_manual_review: bool = False
    error: str | None = None


class PolicyRuleEvaluation(BaseModel):
    rule_id: str
    title_en: str
    title_fa: str
    triggered: bool
    effect: Literal["allow", "inspect", "investigate", "exclude", "require_document"]
    description_en: str
    description_fa: str


class PolicyContext(BaseModel):
    policy_id: str = "LOCAL-DEMO-POLICY"
    customer_id: str = "sample-customer"
    coverage_summary_en: str
    coverage_summary_fa: str
    rules_applied: list[PolicyRuleEvaluation] = Field(default_factory=list)
    exclusions: list[str] = Field(default_factory=list)
    required_documents: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class ConsistencyCheck(BaseModel):
    is_consistent: bool
    confidence: float = Field(ge=0.0, le=1.0)
    mismatches: list[str] = Field(default_factory=list)
    explanation_en: str
    explanation_fa: str


class ClaimAssessment(BaseModel):
    claim_id: str
    decision: Decision
    recommended_action: RecommendedAction
    processing_status: ProcessingStatus = ProcessingStatus.SUCCEEDED
    language: str = "unknown"
    damaged_parts: list[str] = Field(default_factory=list)
    primary_damage_location: str = "unknown"
    severity: Severity = Severity.UNKNOWN
    repair_cost_range: RepairCostRange
    consistency_check: ConsistencyCheck
    fraud_risk_score: int = Field(ge=0, le=100)
    fraud_indicators: list[str] = Field(default_factory=list)
    policy_context: PolicyContext
    next_steps: list[str] = Field(default_factory=list)
    required_documents: list[str] = Field(default_factory=list)
    expected_processing_timeline: str
    reason_en: str
    reason_fa: str
    errors: list[str] = Field(default_factory=list)

    @field_validator("damaged_parts", "next_steps", "required_documents", mode="before")
    @classmethod
    def ensure_list(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [value]
        return value


class StageMetric(BaseModel):
    name: str
    status: ProcessingStatus
    duration_ms: int = Field(ge=0)
    estimated_cost_usd: float = Field(default=0.0, ge=0.0)
    details: dict[str, Any] = Field(default_factory=dict)


class PipelineMetrics(BaseModel):
    total_duration_ms: int = Field(ge=0)
    total_estimated_cost_usd: float = Field(default=0.0, ge=0.0)
    cost_target_usd: float = Field(default=0.25, ge=0.0)
    latency_target_ms: int = Field(default=8000, ge=0)
    stages: list[StageMetric] = Field(default_factory=list)

    @property
    def within_cost_target(self) -> bool:
        return self.total_estimated_cost_usd <= self.cost_target_usd

    @property
    def within_latency_target(self) -> bool:
        return self.total_duration_ms <= self.latency_target_ms


class CaseResult(BaseModel):
    claim_id: str
    transcript: TranscriptMetadata
    vision_assessments: list[VisionAssessment]
    policy_context: PolicyContext
    final_assessment: ClaimAssessment
    tts_output_path: str | None = None
    metrics: PipelineMetrics | None = None


class ClaimAcceptedResponse(BaseModel):
    claim_id: str
    status: str
    status_url: str
    result_url: str


class ClaimStatusResponse(BaseModel):
    claim_id: str
    customer_id: str
    status: str
    result_available: bool
    result_url: str
    tts_output_path: str | None
    error: str | None
    created_at: str
    updated_at: str


def validate_model(model_type: type[BaseModel], data: Any) -> BaseModel:
    try:
        return model_type.model_validate(data)
    except ValidationError as exc:
        raise ValueError(str(exc)) from exc
