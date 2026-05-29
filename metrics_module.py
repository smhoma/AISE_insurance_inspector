"""
Latency and cost estimation helpers for claim processing.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

from config_module import AppSettings
from schemas import PipelineMetrics, ProcessingStatus, StageMetric


@dataclass
class MetricsRecorder:
    settings: AppSettings
    started_at: float = field(default_factory=time.perf_counter)
    stages: list[StageMetric] = field(default_factory=list)

    def add_stage(
        self,
        name: str,
        started_at: float,
        status: ProcessingStatus,
        estimated_cost_usd: float = 0.0,
        details: dict | None = None,
    ) -> None:
        duration_ms = int(round((time.perf_counter() - started_at) * 1000))
        self.stages.append(
            StageMetric(
                name=name,
                status=status,
                duration_ms=max(duration_ms, 0),
                estimated_cost_usd=round(max(estimated_cost_usd, 0.0), 6),
                details=details or {},
            )
        )

    def finalize(self) -> PipelineMetrics:
        total_duration_ms = int(round((time.perf_counter() - self.started_at) * 1000))
        total_cost = sum(stage.estimated_cost_usd for stage in self.stages)
        return PipelineMetrics(
            total_duration_ms=max(total_duration_ms, 0),
            total_estimated_cost_usd=round(total_cost, 6),
            cost_target_usd=self.settings.cost_target_usd,
            latency_target_ms=self.settings.latency_target_ms,
            stages=self.stages,
        )


def estimate_audio_cost(duration_seconds: float | None, settings: AppSettings) -> float:
    if not duration_seconds:
        return 0.0
    return (duration_seconds / 60.0) * settings.audio_cost_per_minute_usd


def estimate_vision_cost(image_count: int, settings: AppSettings) -> float:
    return max(image_count, 0) * settings.vision_cost_per_image_usd


def estimate_reasoning_cost(settings: AppSettings) -> float:
    return settings.llm_cost_per_claim_usd


def estimate_tts_cost(text: str, settings: AppSettings) -> float:
    chars = len(text or "")
    return (chars / 1000.0) * settings.tts_cost_per_1k_chars_usd


def file_size_bytes(path: str | Path) -> int:
    try:
        return Path(path).stat().st_size
    except OSError:
        return 0
