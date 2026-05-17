# Verve MVP

Verve is an AI-assisted driver training and behavioural analytics platform for driving schools. The MVP is designed for a controlled driving-school pilot where instructors can record lesson context, upload dashcam footage and phone telemetry, and receive structured post-lesson coaching feedback.

The current repository contains the backend foundation, upload pipeline, and AI worker skeleton through Sprint 5. Mobile and admin dashboard applications are part of the MVP plan but are not implemented yet.

## Product Purpose

Learner drivers and instructors often rely on subjective memory after a lesson. Verve adds objective post-session feedback by combining:

- Instructor-led lesson sessions
- Learner consent records
- Dual-camera dashcam media
- Phone telemetry
- Cloud upload and processing
- AI-assisted coaching summaries

The pilot hypothesis is that post-session feedback improves learner awareness, instructor coaching quality, and measurable behaviour over time.

Verve is a coaching support product. It is not a driving test system, legal assessment tool, insurance decision engine, or real-time in-car warning product.

## Current MVP Scope

In scope for the MVP:

- Instructor authentication
- Learner profiles
- Consent capture and consent history
- Vehicle records
- Session lifecycle: recording, uploading, processing, complete, failed
- Secure direct upload via S3-compatible presigned URLs
- Local MinIO storage for development
- Local ElasticMQ queue for SQS-compatible job processing
- Placeholder AI worker that creates structured analysis output
- PostgreSQL persistence with Alembic migrations
- Role-based access control for instructors, school admins, and Verve admins
- Cross-school data isolation

Out of scope for the current implementation:

- Real computer vision inference
- Real telemetry analysis
- Mobile application UI
- Admin dashboard UI
- Public app-store deployment
- Insurance, OBD, fleet, or real-time feedback integrations

## Repository Structure

```text
.
├── ai-worker/                 # Python worker process for queued session analysis
├── backend/                   # FastAPI backend, SQLAlchemy models, migrations, tests
├── docs/                      # Product, architecture, database, API, UX, sprint docs
├── docker-compose.yml         # Local PostgreSQL, MinIO, ElasticMQ
└── README.md                  # Repository overview
```

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend API | FastAPI, Python |
| Database | PostgreSQL |
| ORM / migrations | SQLAlchemy, Alembic |
| Auth | JWT, bcrypt password hashing |
| Upload storage | S3-compatible object storage; MinIO locally |
| Queue | SQS-compatible queue; ElasticMQ locally |
| AI worker | Python worker package with placeholder analysis |
| Tests | pytest, FastAPI TestClient |
| Planned mobile app | React Native Expo TypeScript |
| Planned admin dashboard | React / Next.js |

## Backend Architecture

The backend is a modular FastAPI service under `backend/`.

Key modules:

- `app/api/` - HTTP route handlers
- `app/core/` - settings, security, enum helpers, API exceptions
- `app/db/` - SQLAlchemy engine, session dependency, declarative base
- `app/models/` - SQLAlchemy ORM models
- `app/schemas/` - Pydantic request and response models
- `app/services/` - business logic for auth, access control, learners, sessions, uploads, analysis
- `app/tests/` - unit and integration tests
- `alembic/` - database migrations

Implemented backend capabilities:

- `POST /v1/auth/login`
- `GET /v1/me`
- `GET/POST/PATCH /v1/learners`
- `GET/POST /v1/learners/{learner_id}/consent`
- `GET /v1/vehicles`
- `POST/GET/PATCH /v1/sessions`
- `POST /v1/sessions/{session_id}/upload-init`
- `PATCH /v1/sessions/{session_id}/upload-complete`
- `GET /v1/sessions/{session_id}/analysis`
- `/health` and `/v1/health`

## AI Worker Architecture

The AI worker lives under `ai-worker/`. It is intentionally a skeleton at this stage.

Current behaviour:

1. Poll ElasticMQ/SQS for session processing jobs.
2. Deserialize a JSON payload containing `session_id`, optional `media_file_id`, and `pipeline_version`.
3. Validate the job payload.
4. Mark processing state in PostgreSQL.
5. Generate structured placeholder analysis.
6. Write an `analysis_jobs` record and `session_summaries` record.
7. Mark the session as `complete` or `failed`.

Placeholder output includes:

- `session_id`
- `overall_score`
- `risk_events`
- `observations`
- `coaching_points`
- `confidence_score`
- `processing_version`

Future AI logic will plug into the same processing flow and replace placeholder analysis with telemetry and computer vision detectors.

## Local Setup

### Prerequisites

- Python 3.11+
- Docker and Docker Compose
- `curl`

### 1. Start local infrastructure

From the repository root:

```bash
docker compose up -d
```

Check services:

```bash
docker compose ps
```

### 2. Configure backend environment

```bash
cd backend
cp .env.example .env
```

### 3. Install backend dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 4. Run database migrations

```bash
alembic upgrade head
```

### 5. Seed pilot data

```bash
python scripts/seed_pilot.py
```

Seeded login accounts use the password:

```text
PilotTest2026!
```

Example seeded users:

- Verve admin: `verve.admin@verve-pilot.co.uk`
- School admin: `school.admin@pilot-school.co.uk`
- Instructor: `instructor@pilot-school.co.uk`

### 6. Run backend API

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Useful URLs:

- API health: http://localhost:8000/health
- Versioned health: http://localhost:8000/v1/health
- OpenAPI docs: http://localhost:8000/docs

### 7. Run AI worker

In a second terminal:

```bash
cd ai-worker
python3 -m venv .venv
source .venv/bin/activate
pip install -e ../backend
pip install -e .
export $(grep -v '^#' ../backend/.env | xargs)
python -m worker
```

One-shot mode:

```bash
WORKER_ONCE=true python -m worker
```

## Docker Compose Services

| Service | Container | Purpose | Local access |
|---------|-----------|---------|--------------|
| PostgreSQL | `verve-postgres` | Application database | `localhost:5432` |
| MinIO | `verve-minio` | S3-compatible object storage | API `localhost:9000`, console `localhost:9001` |
| MinIO init | `verve-minio-init` | Creates `verve-uploads` bucket | Runs once |
| ElasticMQ | `verve-elasticmq` | SQS-compatible queue | `localhost:9324`, UI/metadata `localhost:9325` |

MinIO local credentials:

```text
Username: minioadmin
Password: minioadmin
Bucket: verve-uploads
```

## Environment Variables

Backend variables are documented in `backend/.env.example`.

Core variables:

| Variable | Purpose |
|----------|---------|
| `APP_ENV` | Runtime environment (`local`, `staging`, `production`) |
| `APP_VERSION` | API version returned by health endpoints |
| `DEBUG` | Enables local debug behaviour |
| `DATABASE_URL` | PostgreSQL connection string |
| `JWT_SECRET` | JWT signing secret; must be changed outside local development |
| `JWT_ALGORITHM` | JWT signing algorithm |
| `JWT_EXPIRE_SECONDS` | Access token lifetime |
| `S3_ENDPOINT_URL` | MinIO/S3 endpoint |
| `S3_ACCESS_KEY_ID` | S3-compatible access key |
| `S3_SECRET_ACCESS_KEY` | S3-compatible secret key |
| `S3_BUCKET_NAME` | Upload bucket |
| `SQS_ENDPOINT_URL` | ElasticMQ/SQS endpoint |
| `SQS_QUEUE_URL` | Processing queue URL |
| `PRESIGN_EXPIRY_SECONDS` | Presigned upload URL lifetime |
| `PIPELINE_VERSION` | Analysis pipeline version written to jobs/results |

## Database Migrations

Apply all migrations:

```bash
cd backend
source .venv/bin/activate
alembic upgrade head
```

Create a new migration:

```bash
alembic revision --autogenerate -m "describe change"
```

Rollback one migration:

```bash
alembic downgrade -1
```

Current migration themes:

- Initial schools, users, learners, consent, vehicles, sessions
- Media files for upload tracking
- Analysis jobs and session summaries

## Tests

Run the backend test suite:

```bash
cd backend
source .venv/bin/activate
alembic upgrade head
pytest -v
```

Current tests cover:

- Health endpoints
- Login and JWT auth
- RBAC helpers
- Learner, consent, vehicle, and session endpoints
- Cross-school access protection
- Upload init and upload complete
- Queue enqueue mocking
- Placeholder analysis processing and analysis retrieval

## Current Sprint Status

| Sprint | Status | Summary |
|--------|--------|---------|
| Sprint 1 | Complete | Backend scaffold, Docker Compose, PostgreSQL, MinIO, ElasticMQ, health checks |
| Sprint 2 | Complete | SQLAlchemy models, initial migrations, JWT auth, RBAC, seed data |
| Sprint 3 | Complete | Learners, consent, vehicles, sessions, session state transitions |
| Sprint 4 | Complete | `media_files`, presigned S3 upload flow, upload completion, queue enqueue |
| Sprint 5 | In progress / backend foundation implemented | AI worker skeleton, placeholder analysis, analysis jobs, session summaries, `GET /analysis` |

## Security Notes

- JWT secrets in `.env.example` are development-only and must be replaced in staging/production.
- Passwords are hashed with bcrypt.
- The mobile/client app never receives cloud credentials; uploads use presigned URLs.
- S3/MinIO bucket access should remain private.
- Role-based access control is enforced for instructor, school admin, and Verve admin roles.
- Cross-school access is hidden as `404` where appropriate to avoid leaking resource existence.
- Raw video retention is intended to be configurable, with a default target of 30 days.
- The analysis output is coaching support only and must not be presented as a legal or test decision.

## Roadmap

Remaining MVP work:

- Implement real telemetry ingestion and analysis for harsh braking/acceleration.
- Add MediaPipe-based cabin video head orientation checks.
- Add YOLO-based road video vehicle detection and basic following-distance heuristic.
- Persist real `AIEvent` records with severity, offsets, confidence, and evidence.
- Improve summary scoring from real event counts.
- Build the React Native Expo instructor app.
- Build the admin dashboard for pilot metrics, failures, queue monitoring, and event validation.
- Add retention job and S3 lifecycle enforcement.
- Add CI workflows for linting, tests, and migration checks.
- Add deployment scripts for staging and pilot production.
- Complete privacy/security review and pilot runbook.

## Reference Documents

Detailed implementation documents live in `docs/`:

- `docs/PRODUCT_REQUIREMENTS.md`
- `docs/SYSTEM_ARCHITECTURE.md`
- `docs/DATABASE_SCHEMA.md`
- `docs/API_CONTRACT.md`
- `docs/MOBILE_APP_SCREENS.md`
- `docs/ADMIN_DASHBOARD_SCREENS.md`
- `docs/MVP_SPRINT_BACKLOG.md`

## License

Proprietary MVP. Do not distribute without permission from the project owner.
