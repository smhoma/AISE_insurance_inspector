# Smart Insurance Inspector

AI-assisted vehicle claim inspection prototype with:

- Gradio upload UI
- FastAPI upload gateway
- local filesystem claim storage
- SQLite claim status tracking
- structured JSON outputs
- stage-level latency and estimated cost metrics
- Persian project report generation

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
```

Set `OPENAI_API_KEY` in `.env`. `OPENAI_BASE_URL` defaults to GapGPT-compatible OpenAI API routing.

## Run The API

Start the FastAPI app. It serves both the API and the Gradio UI.

```bash
uvicorn api_app:app --host 0.0.0.0 --port 8000 --reload
```

Health check:

```bash
curl http://localhost:8000/health
```

Gradio UI:

```text
http://localhost:8000/ui
```

Set `FASTAPI_BASE_URL` in `.env` if the UI should submit to an API address other than `http://127.0.0.1:8000`.

The Gradio UI accepts one incident audio file, 1-5 vehicle damage photos, an optional customer ID, and an optional Persian TTS response toggle. It submits the claim to FastAPI, polls the claim status endpoint, then displays the decision, recommended action, fraud score, Persian explanation, metrics, full assessment JSON, optional generated audio path, and a local copy of the JSON output.

Create a claim:

```bash
curl -X POST http://localhost:8000/claims \
  -F "customer_id=sample-customer" \
  -F "tts=false" \
  -F "audio=@data and ouputs/case1.mp3;type=audio/mpeg" \
  -F "images=@data and ouputs/case1.png;type=image/png"
```

Check status:

```bash
curl http://localhost:8000/claims/<claim_id>
```

Fetch result:

```bash
curl http://localhost:8000/claims/<claim_id>/result
```

The API accepts one audio file and 1-5 vehicle damage images. Processing runs through FastAPI `BackgroundTasks`, stores raw uploads under `storage/claims/<claim_id>/inputs`, and writes the final JSON result under `storage/claims/<claim_id>/outputs`.

Every result JSON includes a `metrics` object with:

- total duration
- total estimated cost
- configured latency and cost targets
- per-stage timing and estimated cost for audio, vision, policy context, reasoning, and optional TTS

The cost values are configurable estimates, not billing-grade accounting. Override them with:

```bash
COST_TARGET_USD=0.25
LATENCY_TARGET_MS=8000
AUDIO_COST_PER_MINUTE_USD=0.006
VISION_COST_PER_IMAGE_USD=0.005
LLM_COST_PER_CLAIM_USD=0.01
TTS_COST_PER_1K_CHARS_USD=0.015
```

## Tests

```bash
python -m unittest discover -v
```

The unit tests mock API/model behavior and do not call external AI services.

## Current Limitations

- Background processing uses FastAPI in-process tasks, not Celery/RQ.
- Storage is local filesystem only, with a clean adapter boundary for later S3/GCS replacement.
- SQLite is used for the deployable demo; Postgres is a better production target.
- Audio now tries ffmpeg normalization and automatic language detection, but confidence values depend on provider support.
- Cost estimation is model-generated and should be treated as approximate until connected to market repair data.
