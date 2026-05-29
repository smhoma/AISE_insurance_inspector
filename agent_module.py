"""
Reasoning agent for structured insurance claim inspection.
"""

from __future__ import annotations

import json
import logging

from openai import OpenAI

from model_io import extract_json_object, to_json_dict
from schemas import (
    ClaimAssessment,
    ConsistencyCheck,
    Decision,
    PolicyContext,
    ProcessingStatus,
    RecommendedAction,
    RepairCostRange,
    Severity,
    TranscriptMetadata,
    VisionAssessment,
)


logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """
You are an insurance claim reasoning engine. Compare the customer's transcript,
the structured visual findings, and the local policy context.

Return only one valid JSON object. Do not include markdown.

Required final JSON fields:
- claim_id
- decision: "Approved", "Manual Inspection", or "Fraud Detected"
- recommended_action: "approve", "inspect", or "investigate"
- processing_status: "succeeded", "partial", or "failed"
- language
- damaged_parts
  damaged_parts must be a list of strings only.
  Correct: ["front bumper", "rear bumper"]
  Wrong: [{"part": "front bumper", "severity": "moderate"}]
- primary_damage_location
- severity: "none", "minor", "moderate", "severe", or "unknown"
- repair_cost_range: {"currency": "USD", "min": int, "max": int, "basis": "model_estimate"}
- consistency_check: {
    "is_consistent": bool,
    "confidence": 0.0,
    "mismatches": [],
    "explanation_en": "...",
    "explanation_fa": "..."
  }
- fraud_risk_score: integer 0-100
- fraud_indicators
- policy_context
- next_steps
- required_documents
- expected_processing_timeline
- reason_en
- reason_fa
- errors

Decision policy:
- Approve only when the story, visible damage, and policy rules are consistent.
- Use Manual Inspection when evidence is incomplete, glass must be separated, or documents are required.
- Use Fraud Detected only when there is a strong mismatch, old/pre-existing damage is claimed as new, or unrelated damages are bundled.
- Never invent hidden evidence. Base every conclusion on the provided transcript, image findings, and policy context.
- Persian reason_fa must be empathetic and user-facing.
"""


def run_agent(
    claim_id: str,
    transcript: TranscriptMetadata,
    vision_assessments: list[VisionAssessment],
    policy_context: PolicyContext,
    client: OpenAI,
    max_retries: int = 2,
) -> ClaimAssessment:
    if transcript.status == ProcessingStatus.FAILED and all(
        assessment.status == ProcessingStatus.FAILED for assessment in vision_assessments
    ):
        return build_manual_review_assessment(
            claim_id=claim_id,
            transcript=transcript,
            vision_assessments=vision_assessments,
            policy_context=policy_context,
            status=ProcessingStatus.FAILED,
            errors=["Transcript and image analysis both failed."],
        )

    payload = {
        "claim_id": claim_id,
        "transcript": to_json_dict(transcript),
        "vision_assessments": [to_json_dict(assessment) for assessment in vision_assessments],
        "policy_context": to_json_dict(policy_context),
    }

    last_error = ""
    for attempt in range(1, max_retries + 1):
        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                temperature=0.1,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": (
                            "Generate the final structured claim assessment for this JSON input:\n"
                            f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
                        ),
                    },
                ],
            )
            content = response.choices[0].message.content
            assessment = _parse_claim_response(content, claim_id, policy_context)
            print(f"[OK] Final claim assessment generated: {claim_id}")
            return assessment
        except Exception as exc:
            last_error = str(exc)
            logger.warning("Agent attempt %s failed for %s: %s", attempt, claim_id, last_error)

    return build_manual_review_assessment(
        claim_id=claim_id,
        transcript=transcript,
        vision_assessments=vision_assessments,
        policy_context=policy_context,
        status=ProcessingStatus.FAILED,
        errors=[f"Final assessment failed after {max_retries} attempts: {last_error}"],
    )


def _parse_claim_response(content: str, claim_id: str, policy_context: PolicyContext) -> ClaimAssessment:
    data = extract_json_object(content)
    data["claim_id"] = claim_id
    data["policy_context"] = to_json_dict(policy_context)
    data.setdefault("processing_status", ProcessingStatus.SUCCEEDED.value)
    data.setdefault("errors", [])
    data = _normalize_claim_payload(data)
    assessment = ClaimAssessment.model_validate(data)
    return _apply_decision_guardrails(assessment)


def _normalize_claim_payload(data: dict) -> dict:
    damaged_parts = data.get("damaged_parts", [])
    if isinstance(damaged_parts, list):
        normalized_parts = []
        for item in damaged_parts:
            if isinstance(item, str):
                normalized_parts.append(item)
            elif isinstance(item, dict):
                part = item.get("part") or item.get("name") or item.get("component")
                if part:
                    normalized_parts.append(str(part))
        data["damaged_parts"] = sorted(set(part.strip() for part in normalized_parts if part and part.strip()))

    repair_cost = data.get("repair_cost_range")
    if not isinstance(repair_cost, dict):
        data["repair_cost_range"] = {"currency": "USD", "min": 0, "max": 0, "basis": "model_estimate"}

    consistency = data.get("consistency_check")
    if not isinstance(consistency, dict):
        data["consistency_check"] = {
            "is_consistent": False,
            "confidence": 0.0,
            "mismatches": ["missing_or_invalid_consistency_check"],
            "explanation_en": "The model did not return a valid consistency check.",
            "explanation_fa": "مدل بررسی تطابق معتبر برنگرداند.",
        }

    return data


def _apply_decision_guardrails(assessment: ClaimAssessment) -> ClaimAssessment:
    triggered = {rule.rule_id: rule for rule in assessment.policy_context.rules_applied if rule.triggered}
    fraud_indicators = list(assessment.fraud_indicators)
    risk = assessment.fraud_risk_score

    if "PRE_EXISTING_RUST" in triggered:
        risk = max(risk, 65)
        fraud_indicators.append("pre_existing_damage_or_rust")
    if "UNRELATED_DAMAGE" in triggered:
        risk = max(risk, 35)
        fraud_indicators.append("possible_unrelated_or_mismatched_damage")
    if "VANDALISM_THEFT" in triggered:
        risk = max(risk, 25)
    if not assessment.consistency_check.is_consistent:
        risk = max(risk, 30)
    if assessment.processing_status == ProcessingStatus.FAILED:
        risk = max(risk, 25)
        fraud_indicators.append("automated_assessment_failed")

    recommended_action = assessment.recommended_action
    decision = assessment.decision
    if risk >= 65:
        recommended_action = RecommendedAction.INVESTIGATE
        decision = Decision.FRAUD_DETECTED
    elif risk >= 30 or assessment.required_documents or any(rule.effect != "allow" for rule in triggered.values()):
        recommended_action = RecommendedAction.INSPECT
        decision = Decision.MANUAL_INSPECTION
    elif assessment.consistency_check.is_consistent and assessment.processing_status == ProcessingStatus.SUCCEEDED:
        recommended_action = RecommendedAction.APPROVE
        decision = Decision.APPROVED

    updated = assessment.model_copy(
        update={
            "decision": decision,
            "recommended_action": recommended_action,
            "fraud_risk_score": min(100, max(0, risk)),
            "fraud_indicators": sorted(set(fraud_indicators)),
        }
    )
    return updated.model_copy(update={"reason_fa": build_reason_fa(updated)})


def build_manual_review_assessment(
    claim_id: str,
    transcript: TranscriptMetadata,
    vision_assessments: list[VisionAssessment],
    policy_context: PolicyContext,
    status: ProcessingStatus,
    errors: list[str],
) -> ClaimAssessment:
    successful_findings = [
        finding
        for assessment in vision_assessments
        if assessment.status == ProcessingStatus.SUCCEEDED
        for finding in assessment.findings
    ]
    damaged_parts = sorted({finding.part for finding in successful_findings})
    required_documents = sorted(set(policy_context.required_documents + ["additional_photos_or_adjuster_review"]))

    risk = _fallback_fraud_risk(policy_context, errors)
    fraud_indicators = ["automated_assessment_failed"] if errors else []
    if any(rule.rule_id == "UNRELATED_DAMAGE" and rule.triggered for rule in policy_context.rules_applied):
        fraud_indicators.append("possible_unrelated_or_mismatched_damage")
    if any(rule.rule_id == "PRE_EXISTING_RUST" and rule.triggered for rule in policy_context.rules_applied):
        fraud_indicators.append("pre_existing_damage_or_rust")

    assessment = ClaimAssessment(
        claim_id=claim_id,
        decision=Decision.MANUAL_INSPECTION,
        recommended_action=RecommendedAction.INSPECT,
        processing_status=status,
        language=transcript.language,
        damaged_parts=damaged_parts,
        primary_damage_location=successful_findings[0].location if successful_findings else "unknown",
        severity=successful_findings[0].severity if successful_findings else Severity.UNKNOWN,
        repair_cost_range=RepairCostRange(currency="USD", min=0, max=0, basis="manual_review_required"),
        consistency_check=ConsistencyCheck(
            is_consistent=False,
            confidence=0.0,
            mismatches=errors,
            explanation_en="The automated assessment could not be completed reliably.",
            explanation_fa="ارزیابی خودکار با اطمینان کافی کامل نشد.",
        ),
        fraud_risk_score=risk,
        fraud_indicators=sorted(set(fraud_indicators)),
        policy_context=policy_context,
        next_steps=[
            "Route the claim to a human adjuster.",
            "Ask the customer for any missing documents or clearer photos.",
        ],
        required_documents=required_documents,
        expected_processing_timeline="Manual review is required before a timeline can be confirmed.",
        reason_en="The automated AI workflow did not produce a reliable validated assessment.",
        reason_fa="",
        errors=errors,
    )
    return assessment.model_copy(update={"reason_fa": build_reason_fa(assessment)})


def _fallback_fraud_risk(policy_context: PolicyContext, errors: list[str]) -> int:
    triggered = {rule.rule_id for rule in policy_context.rules_applied if rule.triggered}
    risk = 25 if errors else 10
    if "UNRELATED_DAMAGE" in triggered:
        risk = max(risk, 35)
    if "PRE_EXISTING_RUST" in triggered:
        risk = max(risk, 65)
    if "VANDALISM_THEFT" in triggered:
        risk = max(risk, 25)
    return risk


def build_reason_fa(assessment: ClaimAssessment) -> str:
    parts = "، ".join(assessment.damaged_parts) if assessment.damaged_parts else "قطعه مشخصی ثبت نشده است"
    triggered_rules = [rule for rule in assessment.policy_context.rules_applied if rule.triggered]
    rule_text = (
        "؛ ".join(rule.description_fa for rule in triggered_rules)
        if triggered_rules
        else "هیچ قانون محدودکننده خاصی در بررسی اولیه فعال نشده است."
    )
    documents = "، ".join(assessment.required_documents) if assessment.required_documents else "در حال حاضر مدرک اضافه ای ثبت نشده است."
    mismatches = "؛ ".join(assessment.consistency_check.mismatches) if assessment.consistency_check.mismatches else "مورد ناسازگار مشخصی ثبت نشده است."
    cost = assessment.repair_cost_range

    return (
        f"بر اساس توضیحات ثبت شده و تصاویر ارسالی، قطعات آسیب دیده شامل {parts} است. "
        f"شدت کلی خسارت در این مرحله «{assessment.severity.value}» و محل اصلی خسارت "
        f"«{assessment.primary_damage_location}» ارزیابی شده است. "
        f"بازه تقریبی هزینه تعمیر {cost.min} تا {cost.max} {cost.currency} است و این عدد فقط تخمین اولیه مدل است. "
        f"نتیجه بررسی تطابق روایت و تصویر: {assessment.consistency_check.explanation_fa} "
        f"موارد نیازمند توجه: {mismatches}. "
        f"قوانین بیمه ای مرتبط: {rule_text} "
        f"امتیاز ریسک تقلب {assessment.fraud_risk_score} از 100 است؛ این عدد به معنی اثبات تقلب نیست و فقط برای اولویت بندی بررسی کارشناسی استفاده می شود. "
        f"اقدام پیشنهادی سیستم «{assessment.recommended_action.value}» است. "
        f"مدارک یا پیگیری لازم: {documents}. "
        f"زمان بندی تقریبی: {assessment.expected_processing_timeline}."
    )
