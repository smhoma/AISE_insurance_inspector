"""
Application settings and runtime client creation.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


@dataclass(frozen=True)
class AppSettings:
    openai_api_key: str | None
    openai_base_url: str
    storage_dir: Path
    database_path: Path
    max_images: int = 5
    max_upload_mb: int = 25
    cost_target_usd: float = 0.25
    latency_target_ms: int = 8000
    audio_cost_per_minute_usd: float = 0.006
    vision_cost_per_image_usd: float = 0.005
    llm_cost_per_claim_usd: float = 0.01
    tts_cost_per_1k_chars_usd: float = 0.015
    allowed_image_types: set[str] = field(default_factory=lambda: {"image/jpeg", "image/png", "image/webp"})
    allowed_audio_types: set[str] = field(
        default_factory=lambda: {
            "audio/mpeg",
            "audio/mp3",
            "audio/wav",
            "audio/x-wav",
            "audio/mp4",
            "audio/m4a",
            "application/octet-stream",
        }
    )

    @property
    def api_key_configured(self) -> bool:
        return bool(self.openai_api_key)

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


def load_settings() -> AppSettings:
    load_dotenv()
    storage_dir = Path(os.getenv("CLAIMS_STORAGE_DIR", "storage")).resolve()
    database_path = Path(os.getenv("CLAIMS_DB_PATH", storage_dir / "claims.db")).resolve()
    return AppSettings(
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        openai_base_url=os.getenv("OPENAI_BASE_URL", "https://api.gapgpt.app/v1"),
        storage_dir=storage_dir,
        database_path=database_path,
        max_images=int(os.getenv("MAX_IMAGES_PER_CLAIM", "5")),
        max_upload_mb=int(os.getenv("MAX_UPLOAD_MB", "25")),
        cost_target_usd=float(os.getenv("COST_TARGET_USD", "0.25")),
        latency_target_ms=int(os.getenv("LATENCY_TARGET_MS", "8000")),
        audio_cost_per_minute_usd=float(os.getenv("AUDIO_COST_PER_MINUTE_USD", "0.006")),
        vision_cost_per_image_usd=float(os.getenv("VISION_COST_PER_IMAGE_USD", "0.005")),
        llm_cost_per_claim_usd=float(os.getenv("LLM_COST_PER_CLAIM_USD", "0.01")),
        tts_cost_per_1k_chars_usd=float(os.getenv("TTS_COST_PER_1K_CHARS_USD", "0.015")),
    )


def build_openai_client(settings: AppSettings | None = None) -> OpenAI:
    resolved = settings or load_settings()
    if not resolved.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is required for claim processing.")
    return OpenAI(api_key=resolved.openai_api_key, base_url=resolved.openai_base_url)
