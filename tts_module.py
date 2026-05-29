"""
Optional text-to-speech output module.
"""

from __future__ import annotations

import os
from pathlib import Path

from openai import OpenAI


class TTSModule:
    def __init__(self, client: OpenAI | None = None, base_url: str | None = None, api_key: str | None = None):
        self.client = client or OpenAI(
            base_url=base_url or os.getenv("OPENAI_BASE_URL", "https://api.gapgpt.app/v1"),
            api_key=api_key or os.getenv("OPENAI_API_KEY"),
        )

    def text_to_speech(self, text: str, output_path: str | Path, voice: str = "alloy") -> bool:
        if not text.strip():
            print("[WARN] TTS skipped because text is empty.")
            return False

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        try:
            response = self.client.audio.speech.create(
                model="tts-1",
                voice=voice,
                input=text,
            )
            response.stream_to_file(path)
            print(f"[OK] Audio saved to: {path}")
            return True
        except Exception as exc:
            print(f"[WARN] TTS failed: {exc}")
            return False
