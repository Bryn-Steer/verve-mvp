# Verve AI Worker

Polls the session processing queue (ElasticMQ locally, SQS in production) and runs placeholder post-lesson analysis. Real computer vision is not implemented in this sprint.

## Prerequisites

- Docker Compose running (PostgreSQL, ElasticMQ, MinIO) from the repository root
- Backend migrations applied (`alembic upgrade head` in `backend/`)
- Python 3.11+

## Setup

```bash
cd ai-worker
python3 -m venv .venv
source .venv/bin/activate
pip install -e ../backend
pip install -e .
cp ../backend/.env.example .env   # or symlink ../backend/.env
```

Ensure `DATABASE_URL`, `SQS_ENDPOINT_URL`, and `SQS_QUEUE_URL` match your local Docker stack (same as `backend/.env`).

## Run the worker

From the **ai-worker** directory with the virtualenv activated:

```bash
python -m worker
```

Optional environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `WORKER_POLL_WAIT_SECONDS` | `20` | SQS long-poll wait time |
| `WORKER_MAX_MESSAGES` | `1` | Messages per poll |
| `WORKER_ONCE` | `false` | Set to `true` to process one batch and exit (useful for tests) |

Example one-shot run:

```bash
WORKER_ONCE=true python -m worker
```

## Job payload

Messages on `verve-sessions` queue:

```json
{
  "session_id": "uuid",
  "pipeline_version": "1.0.0",
  "media_file_id": "uuid"
}
```

## What it does

1. Receives a job from the queue
2. Marks `analysis_jobs` as `processing`
3. Generates structured placeholder analysis (scores, risk events, coaching points)
4. Writes `session_summaries` and completes the session
5. On failure, marks the job and session as `failed`

## Logs

The worker logs to stdout: job received, processing started, completed, or failed.
