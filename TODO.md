# TODO

## Production Infrastructure

- [ ] Replace FastAPI `BackgroundTasks` with Celery, RQ, Arq, or another external worker queue.
- [ ] Add Redis or RabbitMQ for durable job queueing.
- [ ] Replace local filesystem storage with an S3/GCS-compatible storage adapter.
- [ ] Replace SQLite with Postgres for production.
- [ ] Add database migrations, likely with Alembic.
- [ ] Add deployment configuration for the chosen platform, such as Kubernetes, Render, Fly.io, Railway, or a managed VM/service runner.

## API And Product Gaps

- [ ] Add an endpoint to download or serve generated TTS MP3 files.
- [ ] Add claim listing and search endpoints.
- [ ] Add customer and policy management endpoints.
- [ ] Add auth or API-key protection for production use.
- [ ] Add rate limits and upload abuse protection.

## Policy And Business Logic

- [ ] Replace local policy rules with real policy records in the database.
- [ ] Store policy terms, coverages, exclusions, deductibles, and customer policy IDs.
- [ ] Further improve fraud logic with real policy data, historical claim patterns, and calibrated risk thresholds.
- [ ] Add stronger cross-image aggregation and damage deduplication.
- [ ] Add bounding boxes or damage localization if required by the final spec.

## Audio And ML Quality

- [ ] Add custom transcript confidence scoring when the transcription provider does not return confidence.
- [ ] Test and tune live multilingual support beyond the current Persian-focused sample data.
- [ ] Add advanced voice activity detection and silence trimming before transcription.
- [ ] Add provider-specific retry policies and retry classification for transient errors.

## Testing And Validation

- [ ] Add a live five-case integration test using real OpenAI/GapGPT calls.
- [ ] Verify deployment runtime behavior on the chosen hosting platform.
- [ ] Add load and concurrency testing against the 100 concurrent claims target.
- [ ] Add golden expected outputs for sample and synthetic cases.
- [ ] Add end-to-end API tests with stored fixture outputs.
- [ ] Add calibration tests for fraud risk score ranges across approved, inspect, and investigate cases.
- [ ] Add regression tests using saved real output JSON files from `outputs/gradio/`.

## Operations

- [ ] Add structured JSON logging.
- [ ] Add a monitoring or metrics endpoint for service-level metrics.
- [ ] Persist cost and latency metrics in the database for trend analysis.
- [ ] Add error alerting for failed background jobs.
- [ ] Run a security review for file uploads, storage paths, and secrets.
