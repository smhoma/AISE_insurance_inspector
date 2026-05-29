"""
Local filesystem storage adapter for claim uploads and outputs.
"""

from __future__ import annotations

import re
from pathlib import Path


ASSESSMENT_FILENAME = "assessment.json"
TTS_FILENAME = "response.mp3"


class LocalClaimStorage:
    def __init__(self, root_dir: str | Path):
        self.root_dir = Path(root_dir)
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def claim_dir(self, claim_id: str) -> Path:
        return self.root_dir / "claims" / claim_id

    def input_dir(self, claim_id: str) -> Path:
        path = self.claim_dir(claim_id) / "inputs"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def output_dir(self, claim_id: str) -> Path:
        path = self.claim_dir(claim_id) / "outputs"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def save_upload_bytes(self, claim_id: str, filename: str, data: bytes) -> Path:
        target = self.input_dir(claim_id) / safe_filename(filename)
        target.write_bytes(data)
        return target

    def result_path(self, claim_id: str) -> Path:
        return self.output_dir(claim_id) / ASSESSMENT_FILENAME

    def tts_path(self, claim_id: str) -> Path:
        return self.output_dir(claim_id) / TTS_FILENAME


def safe_filename(filename: str) -> str:
    name = Path(filename or "upload.bin").name
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    return name or "upload.bin"
