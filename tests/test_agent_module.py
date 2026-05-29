from __future__ import annotations

import json
import unittest

from agent_module import build_manual_review_assessment, run_agent
from policy_module import build_policy_context
from schemas import ProcessingStatus, TranscriptMetadata
from tests.helpers import FakeClient, finding, vision_with_findings


class AgentModuleTests(unittest.TestCase):
    def test_agent_retries_invalid_json_then_validates_final_assessment(self):
        transcript = TranscriptMetadata(
            status=ProcessingStatus.SUCCEEDED,
            text="I hit a pole while leaving the parking lot.",
            language="en",
            source_file="case1.mp3",
            model="whisper-1",
        )
        vision = vision_with_findings([finding(part="front bumper", damage_type="dent")])
        policy = build_policy_context(transcript.text, [vision])
        valid_response = {
            "claim_id": "will_be_overridden",
            "decision": "Approved",
            "recommended_action": "approve",
            "processing_status": "succeeded",
            "language": "en",
            "damaged_parts": ["front bumper"],
            "primary_damage_location": "front",
            "severity": "moderate",
            "repair_cost_range": {"currency": "USD", "min": 400, "max": 900, "basis": "model_estimate"},
            "consistency_check": {
                "is_consistent": True,
                "confidence": 0.88,
                "mismatches": [],
                "explanation_en": "The story matches the visible front impact.",
                "explanation_fa": "روایت با خسارت جلوی خودرو تطابق دارد.",
            },
            "fraud_risk_score": 8,
            "fraud_indicators": [],
            "policy_context": {},
            "next_steps": ["Proceed with normal claim handling."],
            "required_documents": [],
            "expected_processing_timeline": "1-2 business days",
            "reason_en": "The claim is consistent with the visible damage.",
            "reason_fa": "خسارت اعلام شده با تصویر مطابقت دارد.",
            "errors": [],
        }
        client = FakeClient(["not-json", json.dumps(valid_response, ensure_ascii=False)])

        assessment = run_agent("case1", transcript, [vision], policy, client)

        self.assertEqual(client.chat.completions.calls, 2)
        self.assertEqual(assessment.claim_id, "case1")
        self.assertEqual(assessment.decision.value, "Approved")
        self.assertEqual(assessment.fraud_risk_score, 8)
        self.assertIn("قطعات آسیب دیده", assessment.reason_fa)

    def test_agent_normalizes_damaged_part_objects(self):
        transcript = TranscriptMetadata(
            status=ProcessingStatus.SUCCEEDED,
            text="I was hit in the rear bumper.",
            language="en",
            source_file="case2.mp3",
            model="whisper-1",
        )
        vision = vision_with_findings([finding(part="rear bumper", damage_type="dent")])
        policy = build_policy_context(transcript.text, [vision])
        valid_response = {
            "claim_id": "ignored",
            "decision": "Approved",
            "recommended_action": "approve",
            "processing_status": "succeeded",
            "language": "en",
            "damaged_parts": [{"part": "rear bumper", "location": "rear", "severity": "moderate"}],
            "primary_damage_location": "rear",
            "severity": "moderate",
            "repair_cost_range": {"currency": "USD", "min": 300, "max": 700, "basis": "model_estimate"},
            "consistency_check": {
                "is_consistent": True,
                "confidence": 0.9,
                "mismatches": [],
                "explanation_en": "The rear impact story matches the rear bumper damage.",
                "explanation_fa": "روایت برخورد از عقب با آسیب سپر عقب همخوان است.",
            },
            "fraud_risk_score": 5,
            "fraud_indicators": [],
            "policy_context": {},
            "next_steps": ["Proceed with normal handling."],
            "required_documents": [],
            "expected_processing_timeline": "1-2 business days",
            "reason_en": "Consistent claim.",
            "reason_fa": "خسارت با روایت همخوان است.",
            "errors": [],
        }
        client = FakeClient([json.dumps(valid_response, ensure_ascii=False)])

        assessment = run_agent("case2", transcript, [vision], policy, client)

        self.assertEqual(assessment.damaged_parts, ["rear bumper"])
        self.assertEqual(assessment.decision.value, "Approved")
        self.assertGreater(len(assessment.reason_fa), 250)

    def test_manual_review_fallback_uses_nonzero_risk(self):
        transcript = TranscriptMetadata(
            status=ProcessingStatus.SUCCEEDED,
            text="The front is damaged but photos show rear damage.",
            language="en",
            source_file="case3.mp3",
            model="whisper-1",
        )
        vision = vision_with_findings([finding(part="rear bumper", damage_type="dent")])
        policy = build_policy_context(transcript.text, [vision])

        assessment = build_manual_review_assessment(
            claim_id="case3",
            transcript=transcript,
            vision_assessments=[vision],
            policy_context=policy,
            status=ProcessingStatus.FAILED,
            errors=["forced fallback"],
        )

        self.assertGreaterEqual(assessment.fraud_risk_score, 25)
        self.assertIn("automated_assessment_failed", assessment.fraud_indicators)
        self.assertIn("امتیاز ریسک تقلب", assessment.reason_fa)


if __name__ == "__main__":
    unittest.main()
