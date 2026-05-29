"""
FastAPI input gateway for vehicle claim processing.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
import gradio as gr

from config_module import AppSettings, build_openai_client, load_settings
from database_module import ClaimRecord, ClaimRepository
from gradio_ui import create_interface
from inspection_service import run_inspection
from schemas import ClaimAcceptedResponse, ClaimStatusResponse
from storage_module import LocalClaimStorage


def create_app(settings: AppSettings | None = None) -> FastAPI:
    resolved_settings = settings or load_settings()
    storage = LocalClaimStorage(resolved_settings.storage_dir)
    repository = ClaimRepository(resolved_settings.database_path)

    app = FastAPI(
        title="Smart Insurance Inspector API",
        version="0.2.0",
        description="Upload vehicle damage photos and incident audio, then track structured claim assessment results.",
    )
    app.state.settings = resolved_settings
    app.state.storage = storage
    app.state.repository = repository
    app.state.process_claim = lambda claim_id, generate_tts=False: _process_claim_background(
        settings=resolved_settings,
        repository=repository,
        storage=storage,
        claim_id=claim_id,
        generate_tts=generate_tts,
    )

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "api_key_configured": resolved_settings.api_key_configured,
            "storage_dir": str(resolved_settings.storage_dir),
            "database_path": str(resolved_settings.database_path),
            "max_images": resolved_settings.max_images,
            "max_upload_mb": resolved_settings.max_upload_mb,
            "latency_target_ms": resolved_settings.latency_target_ms,
            "cost_target_usd": resolved_settings.cost_target_usd,
        }

    @app.post("/claims", response_model=ClaimAcceptedResponse, status_code=202)
    async def create_claim(
        request: Request,
        background_tasks: BackgroundTasks,
        audio: Annotated[UploadFile, File(...)],
        images: Annotated[list[UploadFile], File(...)],
        customer_id: Annotated[str, Form()] = "sample-customer",
        tts: Annotated[bool, Form()] = False,
    ) -> ClaimAcceptedResponse:
        if not images:
            raise HTTPException(status_code=422, detail="At least one damage image is required.")
        if len(images) > resolved_settings.max_images:
            raise HTTPException(
                status_code=422,
                detail=f"Upload between 1 and {resolved_settings.max_images} images.",
            )

        _validate_upload(audio, resolved_settings.allowed_audio_types, "audio")
        for image in images:
            _validate_upload(image, resolved_settings.allowed_image_types, "image")

        claim_id = f"claim_{uuid4().hex}"
        audio_path = storage.save_upload_bytes(
            claim_id,
            f"audio_{audio.filename}",
            await _read_upload(audio, resolved_settings.max_upload_bytes),
        )
        image_paths = []
        for index, image in enumerate(images, start=1):
            image_paths.append(
                storage.save_upload_bytes(
                    claim_id,
                    f"image_{index}_{image.filename}",
                    await _read_upload(image, resolved_settings.max_upload_bytes),
                )
            )

        repository.create_claim(
            claim_id=claim_id,
            customer_id=customer_id.strip() or "sample-customer",
            audio_path=str(audio_path),
            image_paths=[str(path) for path in image_paths],
        )

        background_tasks.add_task(app.state.process_claim, claim_id, tts)

        return ClaimAcceptedResponse(
            claim_id=claim_id,
            status="queued",
            status_url=str(request.url_for("get_claim_status", claim_id=claim_id)),
            result_url=str(request.url_for("get_claim_result", claim_id=claim_id)),
        )

    @app.get("/claims/{claim_id}", response_model=ClaimStatusResponse)
    def get_claim_status(request: Request, claim_id: str) -> ClaimStatusResponse:
        record = _get_record_or_404(repository, claim_id)
        return _status_response(request, record)

    @app.get("/claims/{claim_id}/result")
    def get_claim_result(claim_id: str) -> JSONResponse:
        record = _get_record_or_404(repository, claim_id)
        if record.status == "failed":
            raise HTTPException(status_code=409, detail=record.error or "Claim processing failed.")
        if not record.result_path:
            return JSONResponse(status_code=202, content={"claim_id": claim_id, "status": record.status})

        path = Path(record.result_path)
        if not path.exists():
            raise HTTPException(status_code=404, detail="Result file is missing from storage.")
        return JSONResponse(content=json.loads(path.read_text(encoding="utf-8")))

    gr.mount_gradio_app(app, create_interface(), path="/ui")
    return app


def _validate_upload(upload: UploadFile, allowed_types: set[str], kind: str) -> None:
    if not upload.filename:
        raise HTTPException(status_code=422, detail=f"{kind} upload must include a filename.")
    if upload.content_type not in allowed_types:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported {kind} content type: {upload.content_type}",
        )


async def _read_upload(upload: UploadFile, max_bytes: int) -> bytes:
    data = await upload.read()
    if not data:
        raise HTTPException(status_code=422, detail=f"Uploaded file is empty: {upload.filename}")
    if len(data) > max_bytes:
        raise HTTPException(status_code=413, detail=f"Uploaded file exceeds {max_bytes} bytes: {upload.filename}")
    return data


def _get_record_or_404(repository: ClaimRepository, claim_id: str) -> ClaimRecord:
    try:
        return repository.get_claim(claim_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Claim not found.") from exc


def _status_response(request: Request, record: ClaimRecord) -> ClaimStatusResponse:
    return ClaimStatusResponse(
        claim_id=record.claim_id,
        customer_id=record.customer_id,
        status=record.status,
        result_available=bool(record.result_path),
        result_url=str(request.url_for("get_claim_result", claim_id=record.claim_id)),
        tts_output_path=record.tts_output_path,
        error=record.error,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _process_claim_background(
    settings: AppSettings,
    repository: ClaimRepository,
    storage: LocalClaimStorage,
    claim_id: str,
    generate_tts: bool = False,
) -> None:
    try:
        record = repository.update_claim(claim_id, status="processing", error=None)
        result = run_inspection(
            claim_id=claim_id,
            audio_path=Path(record.audio_path),
            image_paths=[Path(path) for path in record.image_paths],
            client=build_openai_client(settings),
            settings=settings,
            output_dir=storage.output_dir(claim_id),
            generate_tts=generate_tts,
        )
        repository.update_claim(
            claim_id,
            status="succeeded",
            result_path=str(storage.result_path(claim_id)),
            tts_output_path=result.tts_output_path,
            error=None,
        )
    except Exception as exc:
        repository.update_claim(claim_id, status="failed", error=str(exc))


app = create_app()
