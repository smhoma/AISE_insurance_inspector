from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from gradio_ui import create_interface, inspect_claim


class GradioUiTests(unittest.TestCase):
    def test_create_interface_returns_gradio_blocks(self):
        interface = create_interface()
        try:
            self.assertEqual(type(interface).__name__, "Blocks")
        finally:
            close = getattr(interface, "close", None)
            if callable(close):
                close()

    def test_inspect_claim_uses_fastapi_helpers(self):
        result = {
            "claim_id": "claim_test",
            "final_assessment": {
                "decision": "Approved",
                "recommended_action": "approve",
                "fraud_risk_score": 7,
                "reason_fa": "خسارت قابل تایید است.",
            },
            "metrics": {"total_duration_ms": 123, "total_estimated_cost_usd": 0.02},
            "tts_output_path": None,
        }

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            audio_path = tmp_path / "incident.mp3"
            image_path = tmp_path / "damage.png"
            audio_path.write_bytes(b"audio")
            image_path.write_bytes(b"image")

            with (
                patch("gradio_ui.DEFAULT_OUTPUT_DIR", tmp_path / "outputs"),
                patch("gradio_ui._submit_claim", return_value={"claim_id": "claim_test"}) as submit,
                patch("gradio_ui._poll_claim_status", return_value={"status": "succeeded", "result_available": True}),
                patch("gradio_ui._fetch_claim_result", return_value=result),
            ):
                outputs = inspect_claim(str(audio_path), [str(image_path)], "cust-1", False, "http://api.test")

                self.assertEqual(outputs[0], "Approved")
                self.assertEqual(outputs[1], "approve")
                self.assertEqual(outputs[2], 7)
                self.assertEqual(outputs[4]["total_duration_ms"], 123)
                self.assertTrue(Path(outputs[7]).exists())
                submit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
