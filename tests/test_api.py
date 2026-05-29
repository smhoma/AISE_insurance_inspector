from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from api_app import create_app
from config_module import AppSettings


class FakeProcessor:
    def __init__(self, repository, storage):
        self.repository = repository
        self.storage = storage
        self.calls: list[tuple[str, bool]] = []

    def process_claim(self, claim_id: str, generate_tts: bool = False) -> None:
        self.calls.append((claim_id, generate_tts))
        result_path = self.storage.result_path(claim_id)
        result_path.write_text(f'{{"claim_id": "{claim_id}", "ok": true}}', encoding="utf-8")
        self.repository.update_claim(claim_id, status="succeeded", result_path=str(result_path))


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        settings = AppSettings(
            openai_api_key="test-key",
            openai_base_url="https://example.test/v1",
            storage_dir=root / "storage",
            database_path=root / "claims.db",
        )
        self.app = create_app(settings)
        self.fake_processor = FakeProcessor(self.app.state.repository, self.app.state.storage)
        self.app.state.process_claim = self.fake_processor.process_claim
        self.client = TestClient(self.app)

    def tearDown(self):
        self.tmp.cleanup()

    def test_health_reports_runtime_config(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["api_key_configured"])
        self.assertEqual(body["max_images"], 5)

    def test_create_claim_persists_uploads_and_returns_result(self):
        response = self.client.post(
            "/claims",
            data={"customer_id": "cust-1", "tts": "false"},
            files=[
                ("audio", ("incident.mp3", b"audio-bytes", "audio/mpeg")),
                ("images", ("damage.png", b"image-bytes", "image/png")),
            ],
        )

        self.assertEqual(response.status_code, 202)
        body = response.json()
        claim_id = body["claim_id"]
        self.assertEqual(body["status"], "queued")
        self.assertEqual(self.fake_processor.calls, [(claim_id, False)])

        status_response = self.client.get(f"/claims/{claim_id}")
        self.assertEqual(status_response.status_code, 200)
        self.assertEqual(status_response.json()["status"], "succeeded")
        self.assertTrue(status_response.json()["result_available"])

        result_response = self.client.get(f"/claims/{claim_id}/result")
        self.assertEqual(result_response.status_code, 200)
        self.assertEqual(result_response.json(), {"claim_id": claim_id, "ok": True})

    def test_rejects_too_many_images(self):
        files = [("audio", ("incident.mp3", b"audio-bytes", "audio/mpeg"))]
        files.extend(("images", (f"damage{i}.png", b"image-bytes", "image/png")) for i in range(6))

        response = self.client.post("/claims", files=files)

        self.assertEqual(response.status_code, 422)
        self.assertIn("Upload between 1 and 5 images", response.json()["detail"])

    def test_rejects_unsupported_content_type(self):
        response = self.client.post(
            "/claims",
            files=[
                ("audio", ("incident.txt", b"not audio", "text/plain")),
                ("images", ("damage.png", b"image-bytes", "image/png")),
            ],
        )

        self.assertEqual(response.status_code, 415)


if __name__ == "__main__":
    unittest.main()
