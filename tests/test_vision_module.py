from __future__ import annotations

import json
import unittest
from pathlib import Path

from schemas import ProcessingStatus, Severity
from tests.helpers import FakeClient
from vision_module import analyze_image


class VisionModuleTests(unittest.TestCase):
    def test_vision_analysis_returns_validated_schema(self):
        response = {
            "image_id": "ignored.png",
            "source_file": "ignored.png",
            "status": "succeeded",
            "image_quality": "clear",
            "summary_en": "Front bumper and headlight damage.",
            "summary_fa": "خسارت سپر جلو و چراغ دیده می شود.",
            "findings": [
                {
                    "part": "front bumper",
                    "location": "front-right",
                    "damage_type": "dent",
                    "severity": "moderate",
                    "confidence": 0.91,
                    "repair_complexity": "medium",
                    "estimated_cost": {"currency": "USD", "min": 400, "max": 900, "basis": "model_estimate"},
                    "evidence": "Visible denting near the front-right bumper.",
                    "pre_existing_indicators": False,
                    "fraud_indicators": [],
                }
            ],
            "overall_confidence": 0.88,
            "needs_manual_review": False,
            "error": None,
        }
        client = FakeClient([json.dumps(response, ensure_ascii=False)])
        assessment = analyze_image(Path("data and ouputs/case1.png"), client)
        self.assertEqual(assessment.status, ProcessingStatus.SUCCEEDED)
        self.assertEqual(assessment.image_id, "case1.png")
        self.assertEqual(assessment.findings[0].severity, Severity.MODERATE)


if __name__ == "__main__":
    unittest.main()
