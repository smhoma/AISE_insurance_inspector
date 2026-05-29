"""
Backend claim inspection pipeline used by FastAPI background jobs.
"""

from __future__ import annotations

import time
from pathlib import Path

from openai import OpenAI

from agent_module import run_agent
from audio_module import transcribe_audio
from config_module import AppSettings
from metrics_module import (
    MetricsRecorder,
    estimate_audio_cost,
    estimate_reasoning_cost,
    estimate_tts_cost,
    estimate_vision_cost,
)
from model_io import to_pretty_json
from policy_module import build_policy_context
from schemas import CaseResult, ProcessingStatus
from storage_module import ASSESSMENT_FILENAME, TTS_FILENAME
from tts_module import TTSModule
from vision_module import analyze_image


def run_inspection(
    claim_id: str,
    audio_path: Path,
    image_paths: list[Path],
    client: OpenAI,
    settings: AppSettings,
    output_dir: Path,
    generate_tts: bool = False,
) -> CaseResult:
    output_dir.mkdir(parents=True, exist_ok=True)
    metrics = MetricsRecorder(settings)

    stage_start = time.perf_counter()
    transcript = transcribe_audio(audio_path, client)
    metrics.add_stage(
        "audio_transcription",
        stage_start,
        transcript.status,
        estimate_audio_cost(transcript.duration_seconds, settings),
        {
            "source_file": str(audio_path),
            "duration_seconds": transcript.duration_seconds,
            "language": transcript.language,
            "model": transcript.model,
            "preprocessing": transcript.preprocessing,
        },
    )

    stage_start = time.perf_counter()
    vision_assessments = [analyze_image(path, client) for path in image_paths]
    metrics.add_stage(
        "vision_analysis",
        stage_start,
        aggregate_status([assessment.status for assessment in vision_assessments]),
        estimate_vision_cost(len(image_paths), settings),
        {
            "image_count": len(image_paths),
            "successful_images": sum(assessment.status == ProcessingStatus.SUCCEEDED for assessment in vision_assessments),
            "models": ["gpt-4o"],
        },
    )

    stage_start = time.perf_counter()
    policy_context = build_policy_context(transcript.text, vision_assessments)
    metrics.add_stage(
        "policy_context",
        stage_start,
        ProcessingStatus.SUCCEEDED,
        0.0,
        {
            "triggered_rules": [rule.rule_id for rule in policy_context.rules_applied if rule.triggered],
            "required_documents": policy_context.required_documents,
        },
    )

    stage_start = time.perf_counter()
    final_assessment = run_agent(claim_id, transcript, vision_assessments, policy_context, client)
    metrics.add_stage(
        "reasoning",
        stage_start,
        final_assessment.processing_status,
        estimate_reasoning_cost(settings),
        {
            "decision": final_assessment.decision.value,
            "recommended_action": final_assessment.recommended_action.value,
            "fraud_risk_score": final_assessment.fraud_risk_score,
        },
    )

    tts_output_path: str | None = None
    if generate_tts:
        stage_start = time.perf_counter()
        tts_path = output_dir / TTS_FILENAME
        tts_success = TTSModule(client=client).text_to_speech(final_assessment.reason_fa, tts_path)
        if tts_success:
            tts_output_path = str(tts_path)
        metrics.add_stage(
            "tts",
            stage_start,
            ProcessingStatus.SUCCEEDED if tts_success else ProcessingStatus.FAILED,
            estimate_tts_cost(final_assessment.reason_fa, settings),
            {"output_path": tts_output_path},
        )

    result = CaseResult(
        claim_id=claim_id,
        transcript=transcript,
        vision_assessments=vision_assessments,
        policy_context=policy_context,
        final_assessment=final_assessment,
        tts_output_path=tts_output_path,
        metrics=metrics.finalize(),
    )

    (output_dir / ASSESSMENT_FILENAME).write_text(to_pretty_json(result), encoding="utf-8")
    return result


def aggregate_status(statuses: list[ProcessingStatus]) -> ProcessingStatus:
    if not statuses or all(status == ProcessingStatus.FAILED for status in statuses):
        return ProcessingStatus.FAILED
    if any(status == ProcessingStatus.FAILED for status in statuses):
        return ProcessingStatus.PARTIAL
    return ProcessingStatus.SUCCEEDED
