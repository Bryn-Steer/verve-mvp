# Verve Backend API

FastAPI backend for the Verve driving-school pilot. Sprint 1 provides local infrastructure, project scaffold, database wiring, and health checks.

## Prerequisites

- Python 3.11+
- Docker and Docker Compose
- `curl` (optional, for manual health checks)

## Quick start

### 1. Start local infrastructure

From the **repository root**:

```bash
docker compose up -d
```

This starts:

| Service    | Purpose              | URL / port                          |
|-----------|----------------------|-------------------------------------|
| PostgreSQL | Application database | `localhost:5432`                    |
| MinIO      | S3-compatible storage | API `localhost:9000`, console `9001` |
| ElasticMQ  | SQS-compatible queue  | `localhost:9324`                    |

MinIO creates the `verve-uploads` bucket automatically via the `minio-init` service.

Verify containers:

```bash
docker compose ps
```

### 2. Configure the API

```bash
cd backend
cp .env.example .env
```

Edit `.env` if your ports or credentials differ.

### 3. Create a virtual environment and install dependencies

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

### 4. Run database migrations

```bash
alembic upgrade head
```

### 5. Seed pilot data (optional)

```bash
python scripts/seed_pilot.py
```

### 6. Run the API

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Interactive docs (when `DEBUG=true`): http://localhost:8000/docs

### 7. Check health and auth

```bash
curl http://localhost:8000/health
curl http://localhost:8000/v1/health
```

Expected response:

```json
{"status":"ok","version":"0.1.0"}
```

After seeding, log in as the instructor:

```bash
curl -s -X POST http://localhost:8000/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"instructor@pilot-school.co.uk","password":"PilotTest2026!"}'
```

## Run tests

```bash
cd backend
source .venv/bin/activate
alembic upgrade head
pytest -v
```

## Run the AI worker (Sprint 5+)

In a **second terminal**, with Docker Compose and migrations running:

```bash
cd ai-worker
python3 -m venv .venv
source .venv/bin/activate
pip install -e ../backend
pip install -e .
export $(grep -v '^#' ../backend/.env | xargs)   # load DATABASE_URL, SQS_* etc.

python -m worker
```

One-shot (process available queue messages then exit):

```bash
WORKER_ONCE=true python -m worker
```

See [ai-worker/README.md](../ai-worker/README.md) for details.

## Project layout

```
backend/
├── alembic/              # Database migrations
├── app/
│   ├── api/              # Route modules (Sprint 2+)
│   ├── core/             # Settings and shared config
│   ├── db/               # SQLAlchemy engine, session, Base
│   ├── models/           # ORM models (Sprint 2+)
│   ├── services/         # Business logic (Sprint 2+)
│   ├── tests/
│   └── main.py           # FastAPI application entrypoint
├── docker/               # ElasticMQ config for compose
├── .env.example
├── alembic.ini
└── pyproject.toml
```

## Useful commands

```bash
# Stop infrastructure
docker compose down

# Stop and remove volumes (resets DB and MinIO data)
docker compose down -v

# Lint (after installing dev dependencies)
ruff check app

# Create a new migration (when models exist)
alembic revision --autogenerate -m "description"
alembic upgrade head
```

## Environment variables

See `.env.example` for all supported settings. Required for Sprint 1:

- `DATABASE_URL` — PostgreSQL connection string
- `APP_VERSION` — returned by `/health`

S3 and SQS settings are defined for upcoming sprints; the API does not use them yet.

## Troubleshooting

**Port 5432 already in use**  
Change the host port in `docker-compose.yml` or stop the other PostgreSQL instance.

**MinIO bucket missing**  
Re-run init: `docker compose up minio-init`

**ElasticMQ not healthy**  
Check logs: `docker compose logs elasticmq`

**Import errors when running uvicorn**  
Run commands from the `backend/` directory with the virtualenv activated.
