"""
Vehicle damage vision analysis using structured JSON output.
"""

from __future__ import annotations

import base64
import json
from io import BytesIO
from pathlib import Path

from openai import OpenAI
from PIL import Image

from model_io import extract_json_object
from schemas import ProcessingStatus, RepairCostRange, Severity, VisionAssessment


VISION_SYSTEM_PROMPT = """
You are an insurance vehicle damage inspector. Analyze the image and return
only a valid JSON object. Do not wrap the JSON in markdown.

Return this structure:
{
  "image_id": "filename",
  "source_file": "path",
  "status": "succeeded",
  "image_quality": "clear|usable|poor|unknown",
  "summary_en": "short English image summary",
  "summary_fa": "خلاصه فارسی کوتاه",
  "findings": [
    {
      "part": "front bumper|rear bumper|door|mirror|windshield|roof|...",
      "location": "front-right|rear|left side|roof|...",
      "damage_type": "dent|scratch|broken glass|rust|missing part|...",
      "severity": "none|minor|moderate|severe|unknown",
      "confidence": 0.0,
      "repair_complexity": "low|medium|high|unknown",
      "estimated_cost": {"currency": "USD", "min": 0, "max": 0, "basis": "model_estimate"},
      "evidence": "visible evidence from the image",
      "pre_existing_indicators": false,
      "fraud_indicators": []
    }
  ],
  "overall_confidence": 0.0,
  "needs_manual_review": false,
  "error": null
}

Important:
- Mark rust, corrosion, faded paint, or old exposed metal as pre_existing_indicators=true.
- Use conservative cost ranges; do not claim exact market pricing.
- If no vehicle damage is visible, return an empty findings list and needs_manual_review=true.
"""


def analyze_image(image_path: str | Path, client: OpenAI, max_retries: int = 2) -> VisionAssessment:
    path = Path(image_path)
    if not path.exists():
        return _failed_assessment(path, f"Image file not found: {path}")

    try:
        image_base64 = _prepare_image(path)
    except Exception as exc:
        return _failed_assessment(path, f"Image preprocessing failed: {exc}")

    last_error = ""
    for attempt in range(1, max_retries + 1):
        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                temperature=0.1,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": VISION_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": (
                                    f"Analyze this vehicle claim image. image_id={path.name}. "
                                    f"source_file={path}. Return only the JSON object."
                                ),
                            },
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"},
                            },
                        ],
                    },
                ],
            )
            content = response.choices[0].message.content
            assessment = _parse_vision_response(content, path)
            print(f"[OK] Image analyzed with structured output: {path.name}")
            return assessment
        except Exception as exc:
            last_error = str(exc)
            print(f"[WARN] Vision analysis attempt {attempt} failed for {path.name}: {last_error}")

    return _failed_assessment(path, f"Vision analysis failed after {max_retries} attempts: {last_error}")


def _prepare_image(path: Path) -> str:
    image = Image.open(path).convert("RGB")
    max_size = 1024
    if max(image.size) > max_size:
        ratio = max_size / max(image.size)
        new_size = tuple(int(dim * ratio) for dim in image.size)
        image = image.resize(new_size, Image.Resampling.LANCZOS)

    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=80)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def _parse_vision_response(content: str, path: Path) -> VisionAssessment:
    data = extract_json_object(content)
    data.setdefault("image_id", path.name)
    data.setdefault("source_file", str(path))
    data.setdefault("status", ProcessingStatus.SUCCEEDED.value)
    data.setdefault("image_quality", "unknown")
    data.setdefault("summary_en", "")
    data.setdefault("summary_fa", "")
    data.setdefault("findings", [])
    data.setdefault("overall_confidence", 0.0)
    data.setdefault("needs_manual_review", False)
    data.setdefault("error", None)

    for finding in data.get("findings", []):
        finding.setdefault("severity", Severity.UNKNOWN.value)
        finding.setdefault("confidence", 0.0)
        finding.setdefault("repair_complexity", "unknown")
        finding.setdefault("estimated_cost", {"currency": "USD", "min": 0, "max": 0, "basis": "model_estimate"})
        finding.setdefault("pre_existing_indicators", False)
        finding.setdefault("fraud_indicators", [])

    assessment = VisionAssessment.model_validate(data)
    if assessment.status != ProcessingStatus.SUCCEEDED:
        return assessment

    return assessment.model_copy(
        update={
            "image_id": path.name,
            "source_file": str(path),
            "status": ProcessingStatus.SUCCEEDED,
        }
    )


def _failed_assessment(path: Path, error: str) -> VisionAssessment:
    print(f"[WARN] {error}")
    return VisionAssessment(
        image_id=path.name,
        source_file=str(path),
        status=ProcessingStatus.FAILED,
        image_quality="unknown",
        summary_en="Image analysis failed.",
        summary_fa="تحلیل تصویر ناموفق بود.",
        findings=[],
        overall_confidence=0.0,
        needs_manual_review=True,
        error=error,
    )


def vision_schema_json() -> str:
    return json.dumps(VisionAssessment.model_json_schema(), ensure_ascii=False, indent=2)
