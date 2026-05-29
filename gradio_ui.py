"""
Gradio frontend factory for the Smart Insurance Inspector FastAPI service.
"""

from __future__ import annotations

import json
import mimetypes
import os
import time
from pathlib import Path

import gradio as gr
import httpx
from dotenv import load_dotenv


DEFAULT_OUTPUT_DIR = Path("outputs/gradio")
DEFAULT_API_BASE_URL = "http://127.0.0.1:8000"
DEFAULT_POLL_INTERVAL_SECONDS = 2.0
DEFAULT_POLL_TIMEOUT_SECONDS = 300.0


def create_interface() -> gr.Blocks:
    load_dotenv()
    with gr.Blocks(title="Smart Insurance Inspector") as interface:
        gr.Markdown("# Smart Insurance Inspector")

        with gr.Row():
            audio_input = gr.Audio(label="Incident audio", sources=["upload"], type="filepath")
            image_input = gr.File(
                label="Damage photos",
                file_count="multiple",
                file_types=["image"],
                type="filepath",
            )

        with gr.Row():
            customer_id = gr.Textbox(label="Customer ID", value="sample-customer")
            tts_enabled = gr.Checkbox(label="Generate Persian audio response", value=False)

        api_base_url = gr.State(os.getenv("FASTAPI_BASE_URL", DEFAULT_API_BASE_URL))

        submit = gr.Button("Analyze Claim", variant="primary")

        with gr.Row():
            decision_output = gr.Textbox(label="Decision")
            action_output = gr.Textbox(label="Recommended action")
            fraud_output = gr.Number(label="Fraud risk score", precision=0)

        reason_fa_output = gr.Textbox(label="Persian explanation", lines=5)
        metrics_output = gr.JSON(label="Metrics")
        result_output = gr.JSON(label="Full assessment JSON")
        audio_output = gr.Audio(label="Generated Persian response", type="filepath")
        json_file_output = gr.File(label="Assessment JSON file")

        submit.click(
            fn=inspect_claim,
            inputs=[audio_input, image_input, customer_id, tts_enabled, api_base_url],
            outputs=[
                decision_output,
                action_output,
                fraud_output,
                reason_fa_output,
                metrics_output,
                result_output,
                audio_output,
                json_file_output,
            ],
        )

    return interface


def inspect_claim(
    audio_path: str | None,
    image_paths: list[str] | None,
    customer_id: str,
    generate_tts: bool,
    api_base_url: str | None = None,
) -> tuple[str, str, int, str, dict, dict, str | None, str | None]:
    try:
        if not audio_path:
            raise ValueError("Audio file is required.")
        normalized_images = [str(path) for path in image_paths or [] if path]
        if not normalized_images:
            raise ValueError("At least one image is required.")
        if len(normalized_images) > 5:
            raise ValueError("Upload at most 5 images.")

        load_dotenv()
        api_base = _normalize_api_base_url(api_base_url)
        accepted = _submit_claim(
            api_base_url=api_base,
            audio_path=Path(audio_path),
            image_paths=[Path(path) for path in normalized_images],
            customer_id=customer_id,
            generate_tts=generate_tts,
        )
        claim_id = accepted["claim_id"]
        status = _poll_claim_status(api_base, claim_id)
        if status.get("status") == "failed":
            raise RuntimeError(status.get("error") or "Claim processing failed.")

        result_json = _fetch_claim_result(api_base, claim_id)
        result_path = _write_gradio_result_copy(claim_id, result_json)

        final = result_json.get("final_assessment", {})
        metrics = result_json.get("metrics") or {}

        tts_output_path = result_json.get("tts_output_path") or status.get("tts_output_path")

        return (
            str(final.get("decision", "")),
            str(final.get("recommended_action", "")),
            int(final.get("fraud_risk_score") or 0),
            str(final.get("reason_fa", "")),
            metrics,
            result_json,
            tts_output_path,
            str(result_path),
        )
    except Exception as exc:
        error_payload = {"status": "failed", "error": str(exc)}
        return (
            "Error",
            "inspect",
            0,
            "پردازش پرونده ناموفق بود. لطفا ورودی ها و تنظیمات API را بررسی کنید.",
            {},
            error_payload,
            None,
            None,
        )


def _submit_claim(
    api_base_url: str,
    audio_path: Path,
    image_paths: list[Path],
    customer_id: str,
    generate_tts: bool,
) -> dict:
    files = []
    handles = []
    try:
        audio_handle = audio_path.open("rb")
        handles.append(audio_handle)
        files.append(("audio", (audio_path.name, audio_handle, _content_type(audio_path, "audio/mpeg"))))

        for image_path in image_paths:
            image_handle = image_path.open("rb")
            handles.append(image_handle)
            files.append(("images", (image_path.name, image_handle, _content_type(image_path, "image/png"))))

        response = httpx.post(
            f"{api_base_url}/claims",
            data={"customer_id": customer_id.strip() or "sample-customer", "tts": str(generate_tts).lower()},
            files=files,
            timeout=60.0,
        )
        response.raise_for_status()
        return response.json()
    finally:
        for handle in handles:
            handle.close()


def _poll_claim_status(api_base_url: str, claim_id: str) -> dict:
    timeout_seconds = float(os.getenv("GRADIO_POLL_TIMEOUT_SECONDS", str(DEFAULT_POLL_TIMEOUT_SECONDS)))
    interval_seconds = float(os.getenv("GRADIO_POLL_INTERVAL_SECONDS", str(DEFAULT_POLL_INTERVAL_SECONDS)))
    deadline = time.monotonic() + timeout_seconds
    last_status: dict = {}

    while time.monotonic() < deadline:
        response = httpx.get(f"{api_base_url}/claims/{claim_id}", timeout=30.0)
        response.raise_for_status()
        last_status = response.json()
        if last_status.get("status") == "failed" or last_status.get("result_available"):
            return last_status
        time.sleep(interval_seconds)

    status_text = last_status.get("status", "unknown")
    raise TimeoutError(f"Claim {claim_id} did not finish within {int(timeout_seconds)} seconds. Last status: {status_text}.")


def _fetch_claim_result(api_base_url: str, claim_id: str) -> dict:
    response = httpx.get(f"{api_base_url}/claims/{claim_id}/result", timeout=60.0)
    response.raise_for_status()
    return response.json()


def _write_gradio_result_copy(claim_id: str, result: dict) -> Path:
    DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    result_path = DEFAULT_OUTPUT_DIR / f"{claim_id}_assessment.json"
    result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result_path


def _normalize_api_base_url(api_base_url: str) -> str:
    resolved = (api_base_url or os.getenv("FASTAPI_BASE_URL") or DEFAULT_API_BASE_URL).strip().rstrip("/")
    if not resolved:
        return DEFAULT_API_BASE_URL
    return resolved


def _content_type(path: Path, default: str) -> str:
    return mimetypes.guess_type(path.name)[0] or default
