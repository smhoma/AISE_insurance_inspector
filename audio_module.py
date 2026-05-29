"""
Audio transcription module.

The primary path uses Whisper with automatic language detection and verbose JSON
metadata when the provider supports it. Before transcription, the module tries
to normalize audio with ffmpeg without modifying the uploaded source file.
"""

from __future__ import annotations

import base64
import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Callable, TypeVar

from openai import OpenAI

from model_io import extract_json_object
from schemas import ProcessingStatus, TranscriptMetadata, TranscriptSegment


T = TypeVar("T")


def transcribe_audio(
    audio_path: str | Path,
    client: OpenAI,
    max_retries: int = 3,
    base_delay_seconds: float = 0.5,
) -> TranscriptMetadata:
    path = Path(audio_path)
    if not path.exists():
        return _failed(path, f"Audio file not found: {path}")
    if path.stat().st_size == 0:
        return _failed(path, f"Audio file is empty: {path}")

    duration_seconds = probe_audio_duration(path)
    prepared_path, preprocessing, cleanup = _prepare_audio_for_transcription(path)

    try:
        errors: list[str] = []

        whisper_result = _try_whisper(
            prepared_path,
            original_path=path,
            duration_seconds=duration_seconds,
            preprocessing=preprocessing,
            client=client,
            max_retries=max_retries,
            base_delay_seconds=base_delay_seconds,
        )
        if whisper_result.status == ProcessingStatus.SUCCEEDED:
            print(f"[OK] Whisper transcription succeeded for {path.name}")
            return whisper_result
        if whisper_result.error:
            errors.append(whisper_result.error)

        print("[INFO] Whisper failed. Trying Gemini Flash audio transcription...")
        gemini_result = _try_gemini(
            prepared_path,
            original_path=path,
            duration_seconds=duration_seconds,
            preprocessing=preprocessing,
            client=client,
            max_retries=max_retries,
            base_delay_seconds=base_delay_seconds,
        )
        if gemini_result.status == ProcessingStatus.SUCCEEDED:
            print(f"[OK] Gemini Flash transcription succeeded for {path.name}")
            return gemini_result
        if gemini_result.error:
            errors.append(gemini_result.error)

        return _failed(
            path,
            " | ".join(errors) or "All audio transcription providers failed.",
            duration_seconds=duration_seconds,
            preprocessing=preprocessing,
        )
    finally:
        if cleanup is not None:
            cleanup.cleanup()


def probe_audio_duration(path: str | Path) -> float | None:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None

    try:
        result = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(path),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
        return float(result.stdout.strip())
    except Exception:
        return None


def _prepare_audio_for_transcription(path: Path) -> tuple[Path, list[str], tempfile.TemporaryDirectory | None]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return path, ["ffmpeg_not_available_original_audio_used"], None

    tmpdir = tempfile.TemporaryDirectory(prefix="claim_audio_")
    output_path = Path(tmpdir.name) / "normalized.wav"
    command = [
        ffmpeg,
        "-y",
        "-i",
        str(path),
        "-af",
        "loudnorm=I=-16:TP=-1.5:LRA=11,afftdn",
        "-ar",
        "16000",
        "-ac",
        "1",
        str(output_path),
    ]

    try:
        subprocess.run(command, check=True, capture_output=True, text=True, timeout=30)
        return output_path, ["ffmpeg_loudnorm_afftdn_16khz_mono"], tmpdir
    except Exception as exc:
        tmpdir.cleanup()
        return path, [f"audio_preprocessing_failed_original_used: {exc}"], None


def _try_whisper(
    path: Path,
    original_path: Path,
    duration_seconds: float | None,
    preprocessing: list[str],
    client: OpenAI,
    max_retries: int,
    base_delay_seconds: float,
) -> TranscriptMetadata:
    try:
        response = _with_retries(
            lambda: _create_whisper_transcription(path, client, verbose=True),
            max_retries=max_retries,
            base_delay_seconds=base_delay_seconds,
        )
    except Exception as verbose_exc:
        try:
            response = _with_retries(
                lambda: _create_whisper_transcription(path, client, verbose=False),
                max_retries=max_retries,
                base_delay_seconds=base_delay_seconds,
            )
        except Exception as simple_exc:
            return _failed(
                original_path,
                f"Whisper error: verbose={verbose_exc}; simple={simple_exc}",
                model="whisper-1",
                duration_seconds=duration_seconds,
                preprocessing=preprocessing,
            )

    text = getattr(response, "text", "") or _value_from_mapping(response, "text", "")
    text = text.strip()
    if not text:
        return _failed(
            original_path,
            "Whisper returned an empty transcript.",
            model="whisper-1",
            duration_seconds=duration_seconds,
            preprocessing=preprocessing,
        )

    language = getattr(response, "language", None) or _value_from_mapping(response, "language", "unknown")
    response_duration = getattr(response, "duration", None) or _value_from_mapping(response, "duration", duration_seconds)
    segments = _extract_segments(response)

    return TranscriptMetadata(
        status=ProcessingStatus.SUCCEEDED,
        text=text,
        language=language or "unknown",
        source_file=str(original_path),
        model="whisper-1",
        duration_seconds=response_duration or duration_seconds,
        segments=segments,
        preprocessing=preprocessing,
    )


def _create_whisper_transcription(path: Path, client: OpenAI, verbose: bool):
    with path.open("rb") as audio_file:
        kwargs = {
            "model": "whisper-1",
            "file": audio_file,
        }
        if verbose:
            kwargs["response_format"] = "verbose_json"
            kwargs["timestamp_granularities"] = ["segment"]
        return client.audio.transcriptions.create(**kwargs)


def _try_gemini(
    path: Path,
    original_path: Path,
    duration_seconds: float | None,
    preprocessing: list[str],
    client: OpenAI,
    max_retries: int,
    base_delay_seconds: float,
) -> TranscriptMetadata:
    try:
        audio_b64 = base64.b64encode(path.read_bytes()).decode("ascii")

        response = _with_retries(
            lambda: client.chat.completions.create(
                model="gemini-2.0-flash",
                temperature=0.1,
                response_format={"type": "json_object"},
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "audio",
                                "audio": {
                                    "data": audio_b64,
                                    "format": path.suffix.lstrip(".") or "wav",
                                },
                            },
                            {
                                "type": "text",
                                "text": (
                                    "Transcribe this incident description exactly. Return only JSON with "
                                    '{"text": "...", "language": "fa|en|es|unknown"}.'
                                ),
                            },
                        ],
                    }
                ],
            ),
            max_retries=max_retries,
            base_delay_seconds=base_delay_seconds,
        )

        content = response.choices[0].message.content.strip()
        text, language = _parse_gemini_transcription(content)
        if not text:
            return _failed(
                original_path,
                "Gemini returned an empty transcript.",
                model="gemini-2.0-flash",
                duration_seconds=duration_seconds,
                preprocessing=preprocessing,
            )
        return TranscriptMetadata(
            status=ProcessingStatus.SUCCEEDED,
            text=text,
            language=language,
            source_file=str(original_path),
            model="gemini-2.0-flash",
            duration_seconds=duration_seconds,
            preprocessing=preprocessing,
        )
    except Exception as exc:
        return _failed(
            original_path,
            f"Gemini Flash error: {exc}",
            model="gemini-2.0-flash",
            duration_seconds=duration_seconds,
            preprocessing=preprocessing,
        )


def _parse_gemini_transcription(content: str) -> tuple[str, str]:
    try:
        data = extract_json_object(content)
        text = str(data.get("text", "")).strip()
        language = str(data.get("language", "unknown")).strip() or "unknown"
        return text, language
    except Exception:
        return content.strip(), "unknown"


def _extract_segments(response) -> list[TranscriptSegment]:
    raw_segments = getattr(response, "segments", None) or _value_from_mapping(response, "segments", [])
    segments: list[TranscriptSegment] = []
    for item in raw_segments or []:
        start = _value_from_mapping(item, "start", None)
        end = _value_from_mapping(item, "end", None)
        text = _value_from_mapping(item, "text", "")
        if start is None or end is None:
            continue
        segments.append(
            TranscriptSegment(
                start_seconds=float(start),
                end_seconds=float(end),
                text=str(text).strip(),
            )
        )
    return segments


def _with_retries(call: Callable[[], T], max_retries: int, base_delay_seconds: float) -> T:
    last_error: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            return call()
        except Exception as exc:
            last_error = exc
            if attempt < max_retries and base_delay_seconds > 0:
                time.sleep(base_delay_seconds * (2 ** (attempt - 1)))
    if last_error is None:
        raise RuntimeError("retry call failed without an exception")
    raise last_error


def _value_from_mapping(value, key: str, default=None):
    if isinstance(value, dict):
        return value.get(key, default)
    model_dump = getattr(value, "model_dump", None)
    if callable(model_dump):
        return model_dump().get(key, default)
    try:
        return value[key]
    except Exception:
        return default


def _failed(
    path: Path,
    error: str,
    model: str | None = None,
    duration_seconds: float | None = None,
    preprocessing: list[str] | None = None,
) -> TranscriptMetadata:
    print(f"[WARN] {error}")
    return TranscriptMetadata(
        status=ProcessingStatus.FAILED,
        text="",
        language="unknown",
        source_file=str(path),
        model=model,
        duration_seconds=duration_seconds,
        preprocessing=preprocessing or [],
        error=error,
    )
