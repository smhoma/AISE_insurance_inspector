"""
Helpers for JSON-only LLM calls and Pydantic serialization.
"""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import BaseModel, ValidationError


def extract_json_object(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?", "", cleaned, flags=re.IGNORECASE).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise
        data = json.loads(cleaned[start : end + 1])

    if not isinstance(data, dict):
        raise ValueError("model output must be a JSON object")
    return data


def parse_model_json(model_type: type[BaseModel], text: str) -> BaseModel:
    data = extract_json_object(text)
    try:
        return model_type.model_validate(data)
    except ValidationError as exc:
        raise ValueError(str(exc)) from exc


def to_json_dict(model: BaseModel) -> dict[str, Any]:
    return model.model_dump(mode="json")


def to_pretty_json(model: BaseModel) -> str:
    return json.dumps(to_json_dict(model), ensure_ascii=False, indent=2)
