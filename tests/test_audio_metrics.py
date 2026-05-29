from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from audio_module import transcribe_audio
from config_module import AppSettings
from metrics_module import MetricsRecorder, estimate_audio_cost, estimate_tts_cost, estimate_vision_cost
from schemas import ProcessingStatus


class FakeAudioTranscriptions:
    def __init__(self):
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError("temporary provider error")
        return SimpleNamespace(
            text="سلام، سپر جلو آسیب دیده است.",
            language="fa",
            duration=12.5,
            segments=[{"start": 0.0, "end": 3.2, "text": "سلام، سپر جلو آسیب دیده است."}],
        )


class FakeAudioClient:
    def __init__(self):
        self.audio = SimpleNamespace(transcriptions=FakeAudioTranscriptions())


class AudioAndMetricsTests(unittest.TestCase):
    def test_transcribe_audio_retries_and_keeps_metadata(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            audio_path = Path(tmpdir) / "incident.mp3"
            audio_path.write_bytes(b"not-real-audio-but-openable")
            client = FakeAudioClient()

            transcript = transcribe_audio(audio_path, client, max_retries=2, base_delay_seconds=0)

        self.assertEqual(transcript.status, ProcessingStatus.SUCCEEDED)
        self.assertEqual(transcript.language, "fa")
        self.assertEqual(transcript.duration_seconds, 12.5)
        self.assertEqual(len(transcript.segments), 1)
        self.assertEqual(client.audio.transcriptions.calls, 2)
        self.assertTrue(transcript.preprocessing)

    def test_metrics_recorder_totals_stage_costs(self):
        settings = AppSettings(
            openai_api_key="test-key",
            openai_base_url="https://example.test/v1",
            storage_dir=Path("storage"),
            database_path=Path("storage/claims.db"),
        )
        recorder = MetricsRecorder(settings)
        started_at = recorder.started_at

        recorder.add_stage(
            "audio_transcription",
            started_at,
            ProcessingStatus.SUCCEEDED,
            estimate_audio_cost(60, settings),
            {"duration_seconds": 60},
        )
        recorder.add_stage(
            "vision_analysis",
            started_at,
            ProcessingStatus.SUCCEEDED,
            estimate_vision_cost(2, settings),
            {"image_count": 2},
        )
        recorder.add_stage(
            "tts",
            started_at,
            ProcessingStatus.SUCCEEDED,
            estimate_tts_cost("x" * 1000, settings),
            {"chars": 1000},
        )

        metrics = recorder.finalize()

        self.assertEqual(len(metrics.stages), 3)
        self.assertAlmostEqual(metrics.total_estimated_cost_usd, 0.006 + 0.01 + 0.015, places=6)
        self.assertTrue(metrics.within_cost_target)


if __name__ == "__main__":
    unittest.main()
